import { BarChart2, Table2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PnlBreakdown, PnlComparisonRow } from "../types/simulator";
import {
  formatBillionIrr,
  formatPersianNumber,
  formatSignedPct,
  toNum,
} from "../utils/formatters";

interface PnlTableAndChartProps {
  scenario: PnlBreakdown;
  baseline: PnlBreakdown;
  comparisonRows: PnlComparisonRow[];
}

const HIGHLIGHT_KEYS = new Set([
  "total_revenue_b_irr",
  "gross_profit_b_irr",
  "net_income_b_irr",
  "forward_eps_irr",
  "target_price_irr",
]);

export function PnlTableAndChart({
  scenario,
  baseline,
  comparisonRows,
}: PnlTableAndChartProps) {
  const chartData = [
    {
      name: "فروش داخلی",
      scenarioVal: toNum(scenario.domestic_revenue_b_irr),
      baselineVal: toNum(baseline.domestic_revenue_b_irr),
      color: "#38bdf8",
    },
    {
      name: "فروش صادراتی",
      scenarioVal: toNum(scenario.export_revenue_b_irr),
      baselineVal: toNum(baseline.export_revenue_b_irr),
      color: "#818cf8",
    },
    {
      name: "درآمد کل",
      scenarioVal: toNum(scenario.total_revenue_b_irr),
      baselineVal: toNum(baseline.total_revenue_b_irr),
      color: "#0ea5e9",
    },
    {
      name: "حقوق دولتی",
      scenarioVal: toNum(scenario.royalty_cost_b_irr),
      baselineVal: toNum(baseline.royalty_cost_b_irr),
      color: "#f59e0b",
    },
    {
      name: "بهای تمام‌شده",
      scenarioVal: toNum(scenario.operating_cogs_b_irr),
      baselineVal: toNum(baseline.operating_cogs_b_irr),
      color: "#fb7185",
    },
    {
      name: "سود ناخالص",
      scenarioVal: toNum(scenario.gross_profit_b_irr),
      baselineVal: toNum(baseline.gross_profit_b_irr),
      color: "#34d399",
    },
    {
      name: "اداری و مالی",
      scenarioVal: toNum(scenario.sga_and_other_b_irr),
      baselineVal: toNum(baseline.sga_and_other_b_irr),
      color: "#f97316",
    },
    {
      name: "مالیات",
      scenarioVal: toNum(scenario.tax_b_irr),
      baselineVal: toNum(baseline.tax_b_irr),
      color: "#ef4444",
    },
    {
      name: "سود خالص",
      scenarioVal: toNum(scenario.net_income_b_irr),
      baselineVal: toNum(baseline.net_income_b_irr),
      color: "#10b981",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* P&L Breakdown Chart */}
      <section className="xl:col-span-5 rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-xl shadow-black/25 backdrop-blur">
        <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-400">
              <BarChart2 className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white">
                ساختار جریان سود و زیان (درآمد تا سود خالص)
              </h2>
              <p className="text-[11px] text-slate-400">
                مقایسه ارقام میلیارد ریال در سناریوی شما و پایه
              </p>
            </div>
          </div>
        </div>

        <div className="mb-4 grid grid-cols-2 gap-2.5">
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-[11px] text-slate-400">حاشیه سود ناخالص</div>
            <div className="mt-1 flex items-baseline justify-between">
              <span className="tabular-nums text-base font-bold text-emerald-300">
                {formatPersianNumber(scenario.gross_margin_pct, 1, 1)}٪
              </span>
              <span className="text-[11px] text-slate-500 tabular-nums">
                پایه: {formatPersianNumber(baseline.gross_margin_pct, 1, 1)}٪
              </span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-[11px] text-slate-400">حاشیه سود خالص</div>
            <div className="mt-1 flex items-baseline justify-between">
              <span className="tabular-nums text-base font-bold text-sky-300">
                {formatPersianNumber(scenario.net_margin_pct, 1, 1)}٪
              </span>
              <span className="text-[11px] text-slate-500 tabular-nums">
                پایه: {formatPersianNumber(baseline.net_margin_pct, 1, 1)}٪
              </span>
            </div>
          </div>
        </div>

        <div dir="ltr" className="h-[340px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 10, right: 12, left: 8, bottom: 38 }}
              barGap={4}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis
                dataKey="name"
                tick={{ fill: "#94a3b8", fontSize: 10 }}
                interval={0}
                angle={-25}
                textAnchor="end"
              />
              <YAxis
                tick={{ fill: "#94a3b8", fontSize: 10 }}
                tickFormatter={(v: number) => `${Math.round(v / 1000)}k`}
                width={46}
              />
              <Tooltip
                cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "12px",
                  direction: "rtl",
                  textAlign: "right",
                  fontSize: "12px",
                  color: "#f8fafc",
                }}
                formatter={(value, name) => {
                  const scalar = Array.isArray(value) ? value[0] : value;
                  return [
                    `${formatBillionIrr(scalar ?? 0)} میلیارد ریال`,
                    name === "scenarioVal" ? "سناریوی شما" : "سناریوی پایه",
                  ];
                }}
              />
              <Legend
                verticalAlign="top"
                height={28}
                formatter={(value) =>
                  value === "scenarioVal" ? "سناریوی شما" : "سناریوی پایه"
                }
              />
              <Bar
                dataKey="baselineVal"
                fill="#475569"
                radius={[4, 4, 0, 0]}
                maxBarSize={18}
              />
              <Bar dataKey="scenarioVal" radius={[4, 4, 0, 0]} maxBarSize={22}>
                {chartData.map((entry) => (
                  <Cell key={`bar-${entry.name}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* P&L Comparison Table */}
      <section className="xl:col-span-7 rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-xl shadow-black/25 backdrop-blur">
        <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400">
              <Table2 className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white">
                صورت سود و زیان مقایسه‌ای (سناریوی پایه در برابر سناریوی شما)
              </h2>
              <p className="text-[11px] text-slate-400">
                نرخ مؤثر مالیات در این سناریو:{" "}
                <span className="font-semibold text-slate-200 tabular-nums">
                  {formatPersianNumber(scenario.effective_tax_rate_pct, 2, 1)}٪
                </span>{" "}
                (با لحاظ معافیت نسبی صادراتی)
              </p>
            </div>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-right text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-[11px] text-slate-400">
                <th className="py-2.5 pl-3 font-semibold">ردیف صورت مالی</th>
                <th className="px-3 py-2.5 font-semibold">واحد</th>
                <th className="px-3 py-2.5 font-semibold">سناریوی پایه</th>
                <th className="px-3 py-2.5 font-semibold">سناریوی شما</th>
                <th className="pr-3 py-2.5 font-semibold text-left">تغییر (٪)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {comparisonRows.map((row) => {
                const isHighlight = HIGHLIGHT_KEYS.has(row.key);
                const deltaPctNum = row.delta_pct !== null ? toNum(row.delta_pct) : null;
                const isCostRow =
                  row.key === "royalty_cost_b_irr" ||
                  row.key === "operating_cogs_b_irr" ||
                  row.key === "sga_and_other_b_irr" ||
                  row.key === "tax_b_irr";

                // For costs, increase is amber/rose; for revenues/profits, increase is emerald.
                const deltaColor =
                  deltaPctNum === null || Math.abs(deltaPctNum) < 0.01
                    ? "text-slate-400"
                    : isCostRow
                    ? deltaPctNum > 0
                      ? "text-amber-300"
                      : "text-emerald-400"
                    : deltaPctNum > 0
                    ? "text-emerald-400"
                    : "text-rose-400";

                const decimals =
                  row.key === "forward_eps_irr" || row.key === "target_price_irr" ? 0 : 0;

                return (
                  <tr
                    key={row.key}
                    className={
                      isHighlight
                        ? "bg-slate-800/40 font-bold text-white"
                        : "text-slate-300 hover:bg-slate-800/25"
                    }
                  >
                    <td className="py-2.5 pl-3">{row.label_fa}</td>
                    <td className="px-3 py-2.5 text-[11px] text-slate-400">{row.unit_fa}</td>
                    <td className="px-3 py-2.5 tabular-nums text-slate-300">
                      {formatPersianNumber(row.baseline_value, decimals, decimals)}
                    </td>
                    <td className="px-3 py-2.5 tabular-nums font-semibold text-white">
                      {formatPersianNumber(row.scenario_value, decimals, decimals)}
                    </td>
                    <td
                      dir="ltr"
                      className={`pr-3 py-2.5 text-left tabular-nums font-semibold ${deltaColor}`}
                    >
                      {row.delta_pct !== null ? formatSignedPct(row.delta_pct, 1) : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
