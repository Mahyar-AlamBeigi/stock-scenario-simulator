"""Pure deterministic P&L cascade and 2D sensitivity engine using Decimal."""

from decimal import Decimal, ROUND_HALF_UP

from simulator.domain.schemas import (
    BaselineSnapshot,
    PnlBreakdown,
    PnlComparisonRow,
    ScenarioInputs,
    SensitivityCell,
)

TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0")
ZERO_DECIMAL = Decimal("0.00")
ONE = Decimal("1")
HUNDRED = Decimal("100")
BILLION = Decimal("1000000000")
MIN_FX_GRID_FLOOR = Decimal("50000")
MIN_LME_GRID_FLOOR = Decimal("1000")


def quantize_2(value: Decimal) -> Decimal:
    """Round Decimal value to 2 decimal places using financial half-up rounding."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_pnl(inputs: ScenarioInputs, baseline: BaselineSnapshot) -> PnlBreakdown:
    """Compute the full P&L cascade and valuation metrics deterministically with Decimal."""
    model = baseline.cost_and_pricing_model
    market_price = baseline.market_data.market_price_irr
    total_shares = baseline.market_data.total_shares

    export_share = inputs.export_share_pct / HUNDRED
    domestic_share = ONE - export_share

    domestic_sales_ton = quantize_2(inputs.total_sales_ton * domestic_share)
    export_sales_ton = quantize_2(inputs.total_sales_ton - domestic_sales_ton)

    domestic_revenue_b_irr = quantize_2(
        (inputs.total_sales_ton * domestic_share)
        * inputs.lme_copper_usd
        * model.domestic_lme_factor
        * inputs.fx_rate_irr
        / BILLION
    )
    export_revenue_b_irr = quantize_2(
        (inputs.total_sales_ton * export_share)
        * inputs.lme_copper_usd
        * model.export_lme_factor
        * inputs.fx_rate_irr
        / BILLION
    )
    total_revenue_b_irr = quantize_2(domestic_revenue_b_irr + export_revenue_b_irr)

    royalty_rate = inputs.royalty_rate_pct / HUNDRED
    royalty_cost_b_irr = quantize_2(total_revenue_b_irr * royalty_rate)

    inflation_multiplier = ONE + (inputs.cogs_inflation_pct / HUNDRED)
    volume_ratio = inputs.total_sales_ton / model.baseline_sales_ton
    uninflated_cogs = model.base_fixed_cogs_b_irr + (
        model.base_variable_cogs_b_irr * volume_ratio
    )
    operating_cogs_b_irr = quantize_2(uninflated_cogs * inflation_multiplier)

    gross_profit_b_irr = quantize_2(
        total_revenue_b_irr - royalty_cost_b_irr - operating_cogs_b_irr
    )
    gross_margin_pct = (
        quantize_2((gross_profit_b_irr / total_revenue_b_irr) * HUNDRED)
        if total_revenue_b_irr > ZERO
        else ZERO_DECIMAL
    )

    sga_and_other_b_irr = quantize_2(
        (model.base_fixed_sga_b_irr * inflation_multiplier)
        + (total_revenue_b_irr * (model.sga_variable_pct / HUNDRED))
    )

    ebt_b_irr = quantize_2(gross_profit_b_irr - sga_and_other_b_irr)

    blended_tax_rate_pct = quantize_2(
        (domestic_share * model.domestic_tax_rate_pct)
        + (export_share * model.export_tax_rate_pct)
    )
    effective_tax_rate = blended_tax_rate_pct / HUNDRED
    tax_b_irr = (
        quantize_2(ebt_b_irr * effective_tax_rate)
        if ebt_b_irr > ZERO
        else ZERO_DECIMAL
    )

    net_income_b_irr = quantize_2(ebt_b_irr - tax_b_irr)
    net_margin_pct = (
        quantize_2((net_income_b_irr / total_revenue_b_irr) * HUNDRED)
        if total_revenue_b_irr > ZERO
        else ZERO_DECIMAL
    )

    forward_eps_irr = quantize_2((net_income_b_irr * BILLION) / total_shares)
    target_price_irr = quantize_2(forward_eps_irr * inputs.target_pe)
    upside_downside_pct = quantize_2(
        ((target_price_irr - market_price) / market_price) * HUNDRED
    )
    implied_forward_pe = (
        quantize_2(market_price / forward_eps_irr)
        if forward_eps_irr > ZERO
        else None
    )

    return PnlBreakdown(
        domestic_sales_ton=domestic_sales_ton,
        export_sales_ton=export_sales_ton,
        domestic_revenue_b_irr=domestic_revenue_b_irr,
        export_revenue_b_irr=export_revenue_b_irr,
        total_revenue_b_irr=total_revenue_b_irr,
        royalty_cost_b_irr=royalty_cost_b_irr,
        operating_cogs_b_irr=operating_cogs_b_irr,
        gross_profit_b_irr=gross_profit_b_irr,
        gross_margin_pct=gross_margin_pct,
        sga_and_other_b_irr=sga_and_other_b_irr,
        ebt_b_irr=ebt_b_irr,
        effective_tax_rate_pct=blended_tax_rate_pct,
        tax_b_irr=tax_b_irr,
        net_income_b_irr=net_income_b_irr,
        net_margin_pct=net_margin_pct,
        forward_eps_irr=forward_eps_irr,
        target_price_irr=target_price_irr,
        upside_downside_pct=upside_downside_pct,
        implied_forward_pe=implied_forward_pe,
    )


def build_comparison_rows(
    baseline_pnl: PnlBreakdown,
    scenario_pnl: PnlBreakdown,
) -> list[PnlComparisonRow]:
    """Build ordered P&L comparison rows between baseline and user scenario."""
    definitions = [
        ("domestic_revenue_b_irr", "فروش داخلی", "میلیارد ریال"),
        ("export_revenue_b_irr", "فروش صادراتی", "میلیارد ریال"),
        ("total_revenue_b_irr", "درآمد عملیاتی کل", "میلیارد ریال"),
        ("royalty_cost_b_irr", "حقوق دولتی معادن", "میلیارد ریال"),
        ("operating_cogs_b_irr", "بهای تمام‌شده عملیاتی", "میلیارد ریال"),
        ("gross_profit_b_irr", "سود ناخالص", "میلیارد ریال"),
        ("sga_and_other_b_irr", "هزینه‌های اداری، فروش و مالی", "میلیارد ریال"),
        ("tax_b_irr", "مالیات مؤثر عملکرد", "میلیارد ریال"),
        ("net_income_b_irr", "سود خالص", "میلیارد ریال"),
        ("forward_eps_irr", "سود هر سهم تحلیلی (EPS)", "ریال"),
        ("target_price_irr", "قیمت هدف تحلیلی", "ریال"),
    ]

    rows: list[PnlComparisonRow] = []
    for key, label_fa, unit_fa in definitions:
        base_val: Decimal = getattr(baseline_pnl, key)
        scen_val: Decimal = getattr(scenario_pnl, key)
        delta_val = quantize_2(scen_val - base_val)
        delta_pct = (
            quantize_2((delta_val / abs(base_val)) * HUNDRED)
            if base_val != ZERO
            else None
        )
        rows.append(
            PnlComparisonRow(
                key=key,
                label_fa=label_fa,
                unit_fa=unit_fa,
                baseline_value=base_val,
                scenario_value=scen_val,
                delta_value=delta_val,
                delta_pct=delta_pct,
            )
        )
    return rows


def generate_sensitivity_matrix(
    inputs: ScenarioInputs,
    baseline: BaselineSnapshot,
    fx_step_irr: Decimal = Decimal("100000"),
    lme_step_usd: Decimal = Decimal("500"),
) -> tuple[list[Decimal], list[Decimal], list[list[SensitivityCell]], int, int]:
    """Generate a 5x5 matrix with LME copper on rows (high to low) and FX on columns."""
    offsets = [Decimal("-2"), Decimal("-1"), Decimal("0"), Decimal("1"), Decimal("2")]

    # Ensure strictly increasing FX columns while keeping center cell exact.
    effective_fx_step = fx_step_irr
    if inputs.fx_rate_irr - Decimal("2") * effective_fx_step < MIN_FX_GRID_FLOOR:
        max_safe_step = (inputs.fx_rate_irr - MIN_FX_GRID_FLOOR) / Decimal("2")
        effective_fx_step = max(Decimal("1000"), quantize_2(max_safe_step))

    fx_values = [
        quantize_2(inputs.fx_rate_irr + offset * effective_fx_step)
        for offset in offsets
    ]

    # Rows ordered from highest LME at top (+2) to lowest LME at bottom (-2), institutional style.
    effective_lme_step = lme_step_usd
    if inputs.lme_copper_usd - Decimal("2") * effective_lme_step < MIN_LME_GRID_FLOOR:
        max_safe_lme_step = (inputs.lme_copper_usd - MIN_LME_GRID_FLOOR) / Decimal("2")
        effective_lme_step = max(Decimal("50"), quantize_2(max_safe_lme_step))

    lme_offsets_desc = [Decimal("2"), Decimal("1"), Decimal("0"), Decimal("-1"), Decimal("-2")]
    lme_values = [
        quantize_2(max(ZERO, inputs.lme_copper_usd + offset * effective_lme_step))
        for offset in lme_offsets_desc
    ]

    cells: list[list[SensitivityCell]] = []
    active_row_index = 2
    active_col_index = 2

    for row_idx, lme_val in enumerate(lme_values):
        row_cells: list[SensitivityCell] = []
        for col_idx, fx_val in enumerate(fx_values):
            cell_inputs = inputs.model_copy(
                update={
                    "fx_rate_irr": fx_val,
                    "lme_copper_usd": lme_val,
                }
            )
            pnl = calculate_pnl(cell_inputs, baseline)
            row_cells.append(
                SensitivityCell(
                    row_index=row_idx,
                    col_index=col_idx,
                    fx_rate_irr=fx_val,
                    lme_copper_usd=lme_val,
                    forward_eps_irr=pnl.forward_eps_irr,
                    target_price_irr=pnl.target_price_irr,
                    upside_downside_pct=pnl.upside_downside_pct,
                    is_center=(row_idx == active_row_index and col_idx == active_col_index),
                )
            )
        cells.append(row_cells)

    return fx_values, lme_values, cells, active_row_index, active_col_index
