"""Unit tests for deterministic Decimal P&L engine, sensitivity grid, and guardrails."""

from decimal import Decimal
from pathlib import Path

from simulator.data.providers import BaselineSnapshotStore
from simulator.domain.engine import (
    build_comparison_rows,
    calculate_pnl,
    generate_sensitivity_matrix,
)
from simulator.domain.guardrails import evaluate_guardrails
from simulator.domain.schemas import ScenarioInputs

BASELINE_PATH = Path(__file__).resolve().parents[1] / "data" / "baseline_femeli.json"


def _load_baseline():
    return BaselineSnapshotStore(BASELINE_PATH).load()


def test_pnl_returns_decimal_and_preserves_accounting_identities():
    baseline = _load_baseline()
    pnl = calculate_pnl(baseline.default_inputs, baseline)

    assert isinstance(pnl.domestic_revenue_b_irr, Decimal)
    assert isinstance(pnl.export_revenue_b_irr, Decimal)
    assert isinstance(pnl.forward_eps_irr, Decimal)
    assert isinstance(pnl.target_price_irr, Decimal)
    assert isinstance(pnl.implied_forward_pe, Decimal)

    assert pnl.domestic_revenue_b_irr + pnl.export_revenue_b_irr == pnl.total_revenue_b_irr
    assert (
        pnl.total_revenue_b_irr - pnl.royalty_cost_b_irr - pnl.operating_cogs_b_irr
        == pnl.gross_profit_b_irr
    )
    assert pnl.gross_profit_b_irr - pnl.sga_and_other_b_irr == pnl.ebt_b_irr
    assert pnl.ebt_b_irr - pnl.tax_b_irr == pnl.net_income_b_irr
    assert (pnl.forward_eps_irr * baseline.default_inputs.target_pe).quantize(
        Decimal("0.01")
    ) == pnl.target_price_irr


def test_monotonicity_across_all_key_drivers():
    baseline = _load_baseline()
    base_inputs = baseline.default_inputs
    base_pnl = calculate_pnl(base_inputs, baseline)

    # Higher FX -> higher revenue, net income, EPS, target price.
    high_fx = calculate_pnl(
        base_inputs.model_copy(update={"fx_rate_irr": base_inputs.fx_rate_irr + Decimal("50000")}),
        baseline,
    )
    assert high_fx.total_revenue_b_irr > base_pnl.total_revenue_b_irr
    assert high_fx.net_income_b_irr > base_pnl.net_income_b_irr
    assert high_fx.target_price_irr > base_pnl.target_price_irr

    # Higher LME -> higher revenue & earnings.
    high_lme = calculate_pnl(
        base_inputs.model_copy(
            update={"lme_copper_usd": base_inputs.lme_copper_usd + Decimal("600")}
        ),
        baseline,
    )
    assert high_lme.total_revenue_b_irr > base_pnl.total_revenue_b_irr
    assert high_lme.net_income_b_irr > base_pnl.net_income_b_irr

    # Higher sales volume -> higher revenue & earnings at normal macro prices.
    high_vol = calculate_pnl(
        base_inputs.model_copy(
            update={"total_sales_ton": base_inputs.total_sales_ton + Decimal("20000")}
        ),
        baseline,
    )
    assert high_vol.total_revenue_b_irr > base_pnl.total_revenue_b_irr
    assert high_vol.net_income_b_irr > base_pnl.net_income_b_irr

    # Higher COGS inflation -> higher COGS, lower gross profit and net income.
    high_inf = calculate_pnl(
        base_inputs.model_copy(
            update={"cogs_inflation_pct": base_inputs.cogs_inflation_pct + Decimal("10")}
        ),
        baseline,
    )
    assert high_inf.operating_cogs_b_irr > base_pnl.operating_cogs_b_irr
    assert high_inf.gross_profit_b_irr < base_pnl.gross_profit_b_irr
    assert high_inf.net_income_b_irr < base_pnl.net_income_b_irr

    # Higher royalty rate -> higher royalty, lower gross profit and net income.
    high_royalty = calculate_pnl(
        base_inputs.model_copy(
            update={"royalty_rate_pct": base_inputs.royalty_rate_pct + Decimal("3")}
        ),
        baseline,
    )
    assert high_royalty.royalty_cost_b_irr > base_pnl.royalty_cost_b_irr
    assert high_royalty.gross_profit_b_irr < base_pnl.gross_profit_b_irr
    assert high_royalty.net_income_b_irr < base_pnl.net_income_b_irr

    # Higher target P/E -> higher target price only, P&L earnings untouched.
    high_pe = calculate_pnl(
        base_inputs.model_copy(update={"target_pe": base_inputs.target_pe + Decimal("2")}),
        baseline,
    )
    assert high_pe.net_income_b_irr == base_pnl.net_income_b_irr
    assert high_pe.forward_eps_irr == base_pnl.forward_eps_irr
    assert high_pe.target_price_irr > base_pnl.target_price_irr


def test_export_share_reduces_effective_tax_rate():
    baseline = _load_baseline()
    low_export = calculate_pnl(
        baseline.default_inputs.model_copy(update={"export_share_pct": Decimal("20")}),
        baseline,
    )
    high_export = calculate_pnl(
        baseline.default_inputs.model_copy(update={"export_share_pct": Decimal("75")}),
        baseline,
    )
    assert high_export.effective_tax_rate_pct < low_export.effective_tax_rate_pct


def test_zero_volume_and_loss_edge_cases():
    baseline = _load_baseline()
    zero_vol_inputs = ScenarioInputs(
        fx_rate_irr=Decimal("2000000"),
        lme_copper_usd=Decimal("12150"),
        total_sales_ton=Decimal("0"),
        export_share_pct=Decimal("45"),
        cogs_inflation_pct=Decimal("35"),
        royalty_rate_pct=Decimal("7"),
        target_pe=Decimal("8"),
    )
    pnl = calculate_pnl(zero_vol_inputs, baseline)

    assert pnl.total_revenue_b_irr == Decimal("0.00")
    assert pnl.royalty_cost_b_irr == Decimal("0.00")
    assert pnl.gross_margin_pct == Decimal("0.00")
    assert pnl.net_margin_pct == Decimal("0.00")
    assert pnl.tax_b_irr == Decimal("0.00")
    assert pnl.net_income_b_irr < Decimal("0.00")
    assert pnl.forward_eps_irr < Decimal("0.00")
    assert pnl.implied_forward_pe is None

    warnings = evaluate_guardrails(zero_vol_inputs, pnl, baseline)
    assert any(w.code == "NEGATIVE_NET_INCOME" and w.severity == "critical" for w in warnings)


def test_sensitivity_matrix_5x5_structure_and_center_consistency():
    baseline = _load_baseline()
    inputs = baseline.default_inputs
    center_pnl = calculate_pnl(inputs, baseline)

    fx_vals, lme_vals, cells, active_row, active_col = generate_sensitivity_matrix(
        inputs, baseline
    )

    assert len(fx_vals) == 5
    assert len(lme_vals) == 5
    assert len(cells) == 5
    assert all(len(row) == 5 for row in cells)
    assert (active_row, active_col) == (2, 2)
    assert fx_vals == sorted(fx_vals)
    assert lme_vals == sorted(lme_vals, reverse=True)

    center_cell = cells[active_row][active_col]
    assert center_cell.is_center is True
    assert center_cell.fx_rate_irr == inputs.fx_rate_irr.quantize(Decimal("0.01"))
    assert center_cell.lme_copper_usd == inputs.lme_copper_usd.quantize(Decimal("0.01"))
    assert center_cell.target_price_irr == center_pnl.target_price_irr

    # Target price increases monotonically across FX columns and up LME rows.
    for row in cells:
        prices = [c.target_price_irr for c in row]
        assert prices == sorted(prices)
    for col_idx in range(5):
        col_prices = [cells[r][col_idx].target_price_irr for r in range(5)]
        assert col_prices == sorted(col_prices, reverse=True)


def test_guardrails_clean_for_presets_and_trigger_on_extremes():
    baseline = _load_baseline()
    for preset_name, preset in baseline.presets.items():
        pnl = calculate_pnl(preset.inputs, baseline)
        warnings = evaluate_guardrails(preset.inputs, pnl, baseline)
        assert warnings == [], f"Expected clean guardrails for preset {preset_name}, got {warnings}"

    extreme = baseline.default_inputs.model_copy(
        update={
            "fx_rate_irr": Decimal("3100000"),
            "lme_copper_usd": Decimal("16000"),
            "cogs_inflation_pct": Decimal("15"),
            "target_pe": Decimal("15.0"),
        }
    )
    extreme_pnl = calculate_pnl(extreme, baseline)
    extreme_warnings = evaluate_guardrails(extreme, extreme_pnl, baseline)
    codes = {w.code for w in extreme_warnings}
    assert "GROSS_MARGIN_ABOVE_HIST_MAX" in codes
    assert "PE_ABOVE_HIST_MAX" in codes
    assert "FX_ABOVE_BAND" in codes
    assert "LME_ABOVE_HIST_BAND" in codes
    assert "COGS_INFLATION_LOW" in codes


def test_comparison_rows_contain_all_pnl_lines():
    baseline = _load_baseline()
    base_pnl = calculate_pnl(baseline.default_inputs, baseline)
    bull_pnl = calculate_pnl(baseline.presets["bull"].inputs, baseline)
    rows = build_comparison_rows(base_pnl, bull_pnl)
    keys = [r.key for r in rows]
    assert "total_revenue_b_irr" in keys
    assert "gross_profit_b_irr" in keys
    assert "net_income_b_irr" in keys
    assert "forward_eps_irr" in keys
    assert "target_price_irr" in keys
