"""Strict Pydantic v2 schemas using Decimal for financial accuracy."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictDecimalModel(BaseModel):
    """Base model forbidding NaN/Infinity floats and coercing cleanly to Decimal."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class SliderBound(StrictDecimalModel):
    """UI slider configuration bounds for a single model input."""

    min: Decimal
    max: Decimal
    step: Decimal = Field(gt=Decimal("0"))


class MarketDataSnapshot(StrictDecimalModel):
    """Market price and share count snapshot for the target equity."""

    market_price_irr: Decimal = Field(gt=Decimal("0"))
    last_trade_price_irr: Decimal | None = Field(default=None, gt=Decimal("0"))
    total_shares: Decimal = Field(gt=Decimal("0"))
    ttm_eps_irr: Decimal | None = None
    sector_pe: Decimal | None = Field(default=None, gt=Decimal("0"))


class ScenarioInputs(StrictDecimalModel):
    """User-adjustable macro, operational, and valuation assumptions."""

    fx_rate_irr: Decimal = Field(
        gt=Decimal("0"),
        le=Decimal("10000000"),
        description="نرخ ارز تسعیر / دلار (ریال)",
    )
    lme_copper_usd: Decimal = Field(
        ge=Decimal("0"),
        le=Decimal("100000"),
        description="قیمت جهانی مس LME (دلار بر تن)",
    )
    total_sales_ton: Decimal = Field(
        ge=Decimal("0"),
        le=Decimal("5000000"),
        description="حجم فروش سالانه معادل کاتد (تن)",
    )
    export_share_pct: Decimal = Field(
        ge=Decimal("0"),
        le=Decimal("100"),
        description="سهم فروش صادراتی (درصد)",
    )
    cogs_inflation_pct: Decimal = Field(
        ge=Decimal("-50"),
        le=Decimal("300"),
        description="نرخ رشد هزینه انرژی، دستمزد و بهای تمام‌شده (درصد سالانه)",
    )
    royalty_rate_pct: Decimal = Field(
        ge=Decimal("0"),
        le=Decimal("100"),
        description="نرخ مؤثر حقوق دولتی معادن (درصد از فروش)",
    )
    target_pe: Decimal = Field(
        gt=Decimal("0"),
        le=Decimal("100"),
        description="نسبت P/E تحلیلی هدف",
    )


class SliderBoundsConfig(StrictDecimalModel):
    """Bounds for all 7 adjustable scenario sliders."""

    fx_rate_irr: SliderBound
    lme_copper_usd: SliderBound
    total_sales_ton: SliderBound
    export_share_pct: SliderBound
    cogs_inflation_pct: SliderBound
    royalty_rate_pct: SliderBound
    target_pe: SliderBound


class CostAndPricingModel(StrictDecimalModel):
    """Structural production, pricing, cost, and tax parameters."""

    domestic_lme_factor: Decimal = Field(gt=Decimal("0"), le=Decimal("2"))
    export_lme_factor: Decimal = Field(gt=Decimal("0"), le=Decimal("2"))
    baseline_sales_ton: Decimal = Field(gt=Decimal("0"))
    base_fixed_cogs_b_irr: Decimal = Field(ge=Decimal("0"))
    base_variable_cogs_b_irr: Decimal = Field(ge=Decimal("0"))
    base_fixed_sga_b_irr: Decimal = Field(ge=Decimal("0"))
    sga_variable_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    domestic_tax_rate_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    export_tax_rate_pct: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))


class HistoricalBounds(StrictDecimalModel):
    """Historical valuation and operating bounds used for sanity guardrails."""

    pe_min: Decimal
    pe_max: Decimal
    pe_median: Decimal
    gross_margin_min_pct: Decimal
    gross_margin_max_pct: Decimal
    net_margin_min_pct: Decimal
    net_margin_max_pct: Decimal
    fx_rate_min_irr: Decimal
    fx_rate_max_irr: Decimal
    lme_copper_min_usd: Decimal
    lme_copper_max_usd: Decimal
    royalty_min_pct: Decimal
    royalty_max_pct: Decimal
    cogs_inflation_min_pct: Decimal
    cogs_inflation_max_pct: Decimal


class PresetScenario(StrictDecimalModel):
    """Pre-configured macro scenario preset (Bear / Base / Bull)."""

    label_fa: str
    description_fa: str
    inputs: ScenarioInputs


class CodalReferenceRow(StrictDecimalModel):
    """Reference Codal production/sales row for structural accounting validation."""

    product_name: str
    quantity_ton: Decimal = Field(ge=Decimal("0"))
    unit_price_irr: Decimal = Field(ge=Decimal("0"))
    reported_revenue_irr: Decimal = Field(ge=Decimal("0"))


class BaselineSnapshot(StrictDecimalModel):
    """Full verified baseline configuration for an Iranian equity."""

    symbol: str
    company_name_fa: str
    company_name_en: str
    isin: str
    tsetmc_ins_code: str
    as_of_timestamp: str
    market_data: MarketDataSnapshot
    default_inputs: ScenarioInputs
    slider_bounds: SliderBoundsConfig
    cost_and_pricing_model: CostAndPricingModel
    historical_bounds: HistoricalBounds
    presets: dict[str, PresetScenario]
    codal_reference_rows: list[CodalReferenceRow] = Field(default_factory=list)


class PnlBreakdown(StrictDecimalModel):
    """Deterministic full P&L cascade and per-share valuation outputs."""

    domestic_sales_ton: Decimal
    export_sales_ton: Decimal
    domestic_revenue_b_irr: Decimal
    export_revenue_b_irr: Decimal
    total_revenue_b_irr: Decimal
    royalty_cost_b_irr: Decimal
    operating_cogs_b_irr: Decimal
    gross_profit_b_irr: Decimal
    gross_margin_pct: Decimal
    sga_and_other_b_irr: Decimal
    ebt_b_irr: Decimal
    effective_tax_rate_pct: Decimal
    tax_b_irr: Decimal
    net_income_b_irr: Decimal
    net_margin_pct: Decimal
    forward_eps_irr: Decimal
    target_price_irr: Decimal
    upside_downside_pct: Decimal
    implied_forward_pe: Decimal | None


class PnlComparisonRow(StrictDecimalModel):
    """Side-by-side comparison line item for UI tables and CSV export."""

    key: str
    label_fa: str
    unit_fa: str
    baseline_value: Decimal
    scenario_value: Decimal
    delta_value: Decimal
    delta_pct: Decimal | None


class GuardrailWarning(StrictDecimalModel):
    """Non-blocking sanity check warning when assumptions exceed historical bounds."""

    code: str
    severity: Literal["warning", "critical"]
    metric: str
    message_fa: str
    actual_value: Decimal
    threshold_description_fa: str


DataSourceKind = Literal["live", "baseline_snapshot", "custom_override"]


class BaselineResponse(StrictDecimalModel):
    """Response payload for GET /symbols/femeli/baseline and POST /baseline/refresh."""

    symbol: str
    company_name_fa: str
    company_name_en: str
    isin: str
    tsetmc_ins_code: str
    market_price_irr: Decimal
    last_trade_price_irr: Decimal | None = None
    total_shares: Decimal
    ttm_eps_irr: Decimal | None = None
    sector_pe: Decimal | None = None
    default_inputs: ScenarioInputs
    slider_bounds: SliderBoundsConfig
    historical_bounds: HistoricalBounds
    presets: dict[str, PresetScenario]
    baseline_pnl: PnlBreakdown
    data_source: DataSourceKind
    as_of_timestamp: str
    warnings: list[str]


class SimulationResponse(StrictDecimalModel):
    """Response payload for POST /simulate."""

    symbol: str
    company_name_fa: str
    isin: str
    market_price_irr: Decimal
    last_trade_price_irr: Decimal | None = None
    total_shares: Decimal
    ttm_eps_irr: Decimal | None = None
    sector_pe: Decimal | None = None
    inputs: ScenarioInputs
    baseline_inputs: ScenarioInputs
    scenario: PnlBreakdown
    baseline: PnlBreakdown
    comparison_rows: list[PnlComparisonRow]
    guardrail_warnings: list[GuardrailWarning]
    data_source: DataSourceKind
    as_of_timestamp: str
    warnings: list[str]


class SensitivityRequest(StrictDecimalModel):
    """Request payload for 2D FX vs. LME sensitivity matrix."""

    inputs: ScenarioInputs
    fx_step_irr: Decimal = Field(default=Decimal("100000"), gt=Decimal("0"), le=Decimal("500000"))
    lme_step_usd: Decimal = Field(default=Decimal("500"), gt=Decimal("0"), le=Decimal("5000"))


class SensitivityCell(StrictDecimalModel):
    """Single cell inside the 5x5 sensitivity heatmap."""

    row_index: int
    col_index: int
    fx_rate_irr: Decimal
    lme_copper_usd: Decimal
    forward_eps_irr: Decimal
    target_price_irr: Decimal
    upside_downside_pct: Decimal
    is_center: bool


class SensitivityResponse(StrictDecimalModel):
    """5x5 matrix comparing LME copper prices (rows) vs FX rates (columns)."""

    fx_values: list[Decimal]
    lme_values: list[Decimal]
    cells: list[list[SensitivityCell]]
    active_row_index: int
    active_col_index: int
    market_price_irr: Decimal
    data_source: DataSourceKind
    as_of_timestamp: str
    warnings: list[str]


class BaselineRefreshRequest(StrictDecimalModel):
    """Presenter trigger to attempt live TSETMC refresh or apply demo overrides."""

    use_live: bool = True
    reset_to_snapshot: bool = False
    override_market_price_irr: Decimal | None = Field(default=None, gt=Decimal("0"))
    override_total_shares: Decimal | None = Field(default=None, gt=Decimal("0"))

    @field_validator("override_market_price_irr", "override_total_shares")
    @classmethod
    def check_finite_decimal(cls, value: Decimal | None) -> Decimal | None:
        """Ensure Decimal values are finite."""
        if value is not None and not value.is_finite():
            raise ValueError("Decimal value must be finite")
        return value
