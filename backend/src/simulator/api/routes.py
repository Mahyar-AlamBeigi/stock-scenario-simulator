"""FastAPI endpoints for health, baseline retrieval/refresh, simulation, and sensitivity."""

from fastapi import APIRouter, Depends, Request

from simulator.data.providers import MarketDataService
from simulator.domain.engine import (
    build_comparison_rows,
    calculate_pnl,
    generate_sensitivity_matrix,
)
from simulator.domain.guardrails import evaluate_guardrails
from simulator.domain.schemas import (
    BaselineRefreshRequest,
    BaselineResponse,
    BaselineSnapshot,
    DataSourceKind,
    ScenarioInputs,
    SensitivityRequest,
    SensitivityResponse,
    SimulationResponse,
)

router = APIRouter()


def get_market_data_service(request: Request) -> MarketDataService:
    """Dependency retrieving the application-scoped MarketDataService."""
    return request.app.state.market_data_service


def _build_baseline_response(
    baseline: BaselineSnapshot,
    data_source: DataSourceKind,
    warnings: list[str],
) -> BaselineResponse:
    baseline_pnl = calculate_pnl(baseline.default_inputs, baseline)
    return BaselineResponse(
        symbol=baseline.symbol,
        company_name_fa=baseline.company_name_fa,
        company_name_en=baseline.company_name_en,
        isin=baseline.isin,
        tsetmc_ins_code=baseline.tsetmc_ins_code,
        market_price_irr=baseline.market_data.market_price_irr,
        last_trade_price_irr=baseline.market_data.last_trade_price_irr,
        total_shares=baseline.market_data.total_shares,
        ttm_eps_irr=baseline.market_data.ttm_eps_irr,
        sector_pe=baseline.market_data.sector_pe,
        default_inputs=baseline.default_inputs,
        slider_bounds=baseline.slider_bounds,
        historical_bounds=baseline.historical_bounds,
        presets=baseline.presets,
        baseline_pnl=baseline_pnl,
        data_source=data_source,
        as_of_timestamp=baseline.as_of_timestamp,
        warnings=warnings,
    )


@router.get("/health")
async def health_check(
    service: MarketDataService = Depends(get_market_data_service),
) -> dict[str, str]:
    """Liveness and active baseline status check."""
    baseline, data_source, _ = service.get_state()
    return {
        "status": "ok",
        "symbol": baseline.symbol,
        "isin": baseline.isin,
        "data_source": data_source,
        "as_of_timestamp": baseline.as_of_timestamp,
    }


@router.get("/symbols/femeli/baseline", response_model=BaselineResponse)
async def get_femeli_baseline(
    service: MarketDataService = Depends(get_market_data_service),
) -> BaselineResponse:
    """Return baseline market data, default inputs, slider bounds, presets, and baseline P&L."""
    baseline, data_source, warnings = service.get_state()
    return _build_baseline_response(baseline, data_source, warnings)


@router.post("/baseline/refresh", response_model=BaselineResponse)
async def refresh_baseline(
    payload: BaselineRefreshRequest,
    service: MarketDataService = Depends(get_market_data_service),
) -> BaselineResponse:
    """Trigger live TSETMC/Codal refresh or apply custom demo overrides (fail-closed)."""
    baseline, data_source, warnings = await service.refresh(payload)
    return _build_baseline_response(baseline, data_source, warnings)


@router.post("/simulate", response_model=SimulationResponse)
async def run_simulation(
    inputs: ScenarioInputs,
    service: MarketDataService = Depends(get_market_data_service),
) -> SimulationResponse:
    """Run full deterministic P&L cascade, baseline comparison, and historical guardrails."""
    baseline_snapshot, data_source, data_warnings = service.get_state()
    baseline_pnl = calculate_pnl(baseline_snapshot.default_inputs, baseline_snapshot)
    scenario_pnl = calculate_pnl(inputs, baseline_snapshot)
    comparison_rows = build_comparison_rows(baseline_pnl, scenario_pnl)
    guardrail_warnings = evaluate_guardrails(inputs, scenario_pnl, baseline_snapshot)

    return SimulationResponse(
        symbol=baseline_snapshot.symbol,
        company_name_fa=baseline_snapshot.company_name_fa,
        isin=baseline_snapshot.isin,
        market_price_irr=baseline_snapshot.market_data.market_price_irr,
        last_trade_price_irr=baseline_snapshot.market_data.last_trade_price_irr,
        total_shares=baseline_snapshot.market_data.total_shares,
        ttm_eps_irr=baseline_snapshot.market_data.ttm_eps_irr,
        sector_pe=baseline_snapshot.market_data.sector_pe,
        inputs=inputs,
        baseline_inputs=baseline_snapshot.default_inputs,
        scenario=scenario_pnl,
        baseline=baseline_pnl,
        comparison_rows=comparison_rows,
        guardrail_warnings=guardrail_warnings,
        data_source=data_source,
        as_of_timestamp=baseline_snapshot.as_of_timestamp,
        warnings=data_warnings,
    )


@router.post("/sensitivity", response_model=SensitivityResponse)
async def compute_sensitivity(
    payload: SensitivityRequest,
    service: MarketDataService = Depends(get_market_data_service),
) -> SensitivityResponse:
    """Generate interactive 5x5 FX vs. LME sensitivity matrix."""
    baseline_snapshot, data_source, warnings = service.get_state()
    fx_values, lme_values, cells, active_row, active_col = generate_sensitivity_matrix(
        inputs=payload.inputs,
        baseline=baseline_snapshot,
        fx_step_irr=payload.fx_step_irr,
        lme_step_usd=payload.lme_step_usd,
    )
    return SensitivityResponse(
        fx_values=fx_values,
        lme_values=lme_values,
        cells=cells,
        active_row_index=active_row,
        active_col_index=active_col,
        market_price_irr=baseline_snapshot.market_data.market_price_irr,
        data_source=data_source,
        as_of_timestamp=baseline_snapshot.as_of_timestamp,
        warnings=warnings,
    )
