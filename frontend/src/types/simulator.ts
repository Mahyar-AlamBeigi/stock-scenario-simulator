export type DecimalValue = string | number;

export type DataSourceKind = "live" | "baseline_snapshot" | "custom_override";

export interface SliderBound {
  min: DecimalValue;
  max: DecimalValue;
  step: DecimalValue;
}

export interface ScenarioInputs {
  fx_rate_irr: DecimalValue;
  lme_copper_usd: DecimalValue;
  total_sales_ton: DecimalValue;
  export_share_pct: DecimalValue;
  cogs_inflation_pct: DecimalValue;
  royalty_rate_pct: DecimalValue;
  target_pe: DecimalValue;
}

export interface SliderBoundsConfig {
  fx_rate_irr: SliderBound;
  lme_copper_usd: SliderBound;
  total_sales_ton: SliderBound;
  export_share_pct: SliderBound;
  cogs_inflation_pct: SliderBound;
  royalty_rate_pct: SliderBound;
  target_pe: SliderBound;
}

export interface HistoricalBounds {
  pe_min: DecimalValue;
  pe_max: DecimalValue;
  pe_median: DecimalValue;
  gross_margin_min_pct: DecimalValue;
  gross_margin_max_pct: DecimalValue;
  net_margin_min_pct: DecimalValue;
  net_margin_max_pct: DecimalValue;
  fx_rate_min_irr: DecimalValue;
  fx_rate_max_irr: DecimalValue;
  lme_copper_min_usd: DecimalValue;
  lme_copper_max_usd: DecimalValue;
  royalty_min_pct: DecimalValue;
  royalty_max_pct: DecimalValue;
  cogs_inflation_min_pct: DecimalValue;
  cogs_inflation_max_pct: DecimalValue;
}

export interface PresetScenario {
  label_fa: string;
  description_fa: string;
  inputs: ScenarioInputs;
}

export interface PnlBreakdown {
  domestic_sales_ton: DecimalValue;
  export_sales_ton: DecimalValue;
  domestic_revenue_b_irr: DecimalValue;
  export_revenue_b_irr: DecimalValue;
  total_revenue_b_irr: DecimalValue;
  royalty_cost_b_irr: DecimalValue;
  operating_cogs_b_irr: DecimalValue;
  gross_profit_b_irr: DecimalValue;
  gross_margin_pct: DecimalValue;
  sga_and_other_b_irr: DecimalValue;
  ebt_b_irr: DecimalValue;
  effective_tax_rate_pct: DecimalValue;
  tax_b_irr: DecimalValue;
  net_income_b_irr: DecimalValue;
  net_margin_pct: DecimalValue;
  forward_eps_irr: DecimalValue;
  target_price_irr: DecimalValue;
  upside_downside_pct: DecimalValue;
  implied_forward_pe: DecimalValue | null;
}

export interface PnlComparisonRow {
  key: string;
  label_fa: string;
  unit_fa: string;
  baseline_value: DecimalValue;
  scenario_value: DecimalValue;
  delta_value: DecimalValue;
  delta_pct: DecimalValue | null;
}

export interface GuardrailWarning {
  code: string;
  severity: "warning" | "critical";
  metric: string;
  message_fa: string;
  actual_value: DecimalValue;
  threshold_description_fa: string;
}

export interface BaselineResponse {
  symbol: string;
  company_name_fa: string;
  company_name_en: string;
  isin: string;
  tsetmc_ins_code: string;
  market_price_irr: DecimalValue;
  last_trade_price_irr?: DecimalValue | null;
  total_shares: DecimalValue;
  ttm_eps_irr?: DecimalValue | null;
  sector_pe?: DecimalValue | null;
  default_inputs: ScenarioInputs;
  slider_bounds: SliderBoundsConfig;
  historical_bounds: HistoricalBounds;
  presets: Record<string, PresetScenario>;
  baseline_pnl: PnlBreakdown;
  data_source: DataSourceKind;
  as_of_timestamp: string;
  warnings: string[];
}

export interface SimulationResponse {
  symbol: string;
  company_name_fa: string;
  isin: string;
  market_price_irr: DecimalValue;
  last_trade_price_irr?: DecimalValue | null;
  total_shares: DecimalValue;
  ttm_eps_irr?: DecimalValue | null;
  sector_pe?: DecimalValue | null;
  inputs: ScenarioInputs;
  baseline_inputs: ScenarioInputs;
  scenario: PnlBreakdown;
  baseline: PnlBreakdown;
  comparison_rows: PnlComparisonRow[];
  guardrail_warnings: GuardrailWarning[];
  data_source: DataSourceKind;
  as_of_timestamp: string;
  warnings: string[];
}

export interface SensitivityCell {
  row_index: number;
  col_index: number;
  fx_rate_irr: DecimalValue;
  lme_copper_usd: DecimalValue;
  forward_eps_irr: DecimalValue;
  target_price_irr: DecimalValue;
  upside_downside_pct: DecimalValue;
  is_center: boolean;
}

export interface SensitivityResponse {
  fx_values: DecimalValue[];
  lme_values: DecimalValue[];
  cells: SensitivityCell[][];
  active_row_index: number;
  active_col_index: number;
  market_price_irr: DecimalValue;
  data_source: DataSourceKind;
  as_of_timestamp: string;
  warnings: string[];
}

export interface BaselineRefreshPayload {
  use_live?: boolean;
  reset_to_snapshot?: boolean;
  override_market_price_irr?: DecimalValue | null;
  override_total_shares?: DecimalValue | null;
}
