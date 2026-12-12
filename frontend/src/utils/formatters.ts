import {
  DecimalValue,
  ScenarioInputs,
  SimulationResponse,
  SliderBoundsConfig,
} from "../types/simulator";

export function toNum(value: DecimalValue | null | undefined): number {
  if (value === null || value === undefined) return 0;
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

export function formatPersianNumber(
  value: DecimalValue | null | undefined,
  maxFractionDigits = 0,
  minFractionDigits = 0
): string {
  if (value === null || value === undefined) return "—";
  const num = toNum(value);
  return new Intl.NumberFormat("fa-IR", {
    maximumFractionDigits: maxFractionDigits,
    minimumFractionDigits: minFractionDigits,
  }).format(num);
}

export function formatIrr(value: DecimalValue | null | undefined, decimals = 0): string {
  if (value === null || value === undefined) return "—";
  return `${formatPersianNumber(value, decimals, decimals)} ریال`;
}

export function formatBillionIrr(value: DecimalValue | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return formatPersianNumber(value, 0, 0);
}

export function formatSignedPct(value: DecimalValue | null | undefined, decimals = 1): string {
  if (value === null || value === undefined) return "—";
  const num = toNum(value);
  const absFormatted = formatPersianNumber(Math.abs(num), decimals, decimals);
  if (num > 0) return `+${absFormatted}٪`;
  if (num < 0) return `-${absFormatted}٪`;
  return `${absFormatted}٪`;
}

export function formatPe(value: DecimalValue | null | undefined): string {
  if (value === null || value === undefined) return "نامحدود / منفی";
  return `${formatPersianNumber(value, 2, 2)}x`;
}

export function formatTimestampFa(isoTimestamp: string): string {
  const date = new Date(isoTimestamp);
  if (Number.isNaN(date.getTime())) return isoTimestamp;
  return new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

const QUERY_PARAM_KEYS: Record<keyof ScenarioInputs, string> = {
  fx_rate_irr: "fx",
  lme_copper_usd: "lme",
  total_sales_ton: "ton",
  export_share_pct: "exp",
  cogs_inflation_pct: "cogs",
  royalty_rate_pct: "roy",
  target_pe: "pe",
};

export function clampInputValue(
  key: keyof ScenarioInputs,
  rawVal: number,
  bounds: SliderBoundsConfig
): number {
  const min = toNum(bounds[key].min);
  const max = toNum(bounds[key].max);
  if (!Number.isFinite(rawVal)) return min;
  return Math.min(max, Math.max(min, rawVal));
}

export function parseInputsFromSearch(
  search: string,
  defaults: ScenarioInputs,
  bounds: SliderBoundsConfig
): ScenarioInputs {
  const params = new URLSearchParams(search);
  const result: Record<string, number> = {};

  (Object.keys(QUERY_PARAM_KEYS) as (keyof ScenarioInputs)[]).forEach((key) => {
    const paramName = QUERY_PARAM_KEYS[key];
    const raw = params.get(paramName);
    if (raw !== null && raw.trim() !== "" && Number.isFinite(Number(raw))) {
      result[key] = clampInputValue(key, Number(raw), bounds);
    } else {
      result[key] = toNum(defaults[key]);
    }
  });

  return result as unknown as ScenarioInputs;
}

export function serializeInputsToQuery(inputs: ScenarioInputs): string {
  const params = new URLSearchParams();
  (Object.keys(QUERY_PARAM_KEYS) as (keyof ScenarioInputs)[]).forEach((key) => {
    params.set(QUERY_PARAM_KEYS[key], String(inputs[key]));
  });
  return params.toString();
}

export function inputsEqual(a: ScenarioInputs, b: ScenarioInputs): boolean {
  return (Object.keys(QUERY_PARAM_KEYS) as (keyof ScenarioInputs)[]).every(
    (key) => Math.abs(toNum(a[key]) - toNum(b[key])) < 1e-6
  );
}

export function downloadPnlCsv(simulation: SimulationResponse): void {
  const headers = [
    "ردیف صورت سود و زیان",
    "واحد",
    "سناریوی پایه",
    "سناریوی کاربر",
    "تغییر مطلق",
    "تغییر درصدی",
  ];

  const rows = simulation.comparison_rows.map((row) => [
    row.label_fa,
    row.unit_fa,
    String(row.baseline_value),
    String(row.scenario_value),
    String(row.delta_value),
    row.delta_pct !== null ? `${row.delta_pct}%` : "-",
  ]);

  const metaRows = [
    ["نماد", simulation.symbol, "کد ISIN", simulation.isin, "قیمت روز بازار (ریال)", String(simulation.market_price_irr)],
    ["منبع داده", simulation.data_source, "زمان مرجع", simulation.as_of_timestamp, "نرخ ارز سناریو", String(simulation.inputs.fx_rate_irr)],
    [],
    headers,
    ...rows,
  ];

  const csvContent = metaRows
    .map((cols) =>
      cols
        .map((cell) => `"${String(cell ?? "").replace(/"/g, '""')}"`)
        .join(",")
    )
    .join("\r\n");

  // Prepend UTF-8 BOM so Microsoft Excel on Windows displays Persian characters cleanly.
  const blob = new Blob(["\uFEFF" + csvContent], {
    type: "text/csv;charset=utf-8;",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `femeli-scenario-pnl-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
