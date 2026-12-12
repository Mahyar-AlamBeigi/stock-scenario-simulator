import { ArrowDownRight, ArrowUpRight, BarChart3, Coins, Gauge, Target } from "lucide-react";
import { PnlBreakdown, ScenarioInputs } from "../types/simulator";
import {
  formatIrr,
  formatPe,
  formatPersianNumber,
  formatSignedPct,
  toNum,
} from "../utils/formatters";

interface KpiCardsProps {
  symbol: string;
  isin: string;
  marketPriceIrr: string | number;
  lastTradePriceIrr?: string | number | null;
  ttmEpsIrr?: string | number | null;
  sectorPe?: string | number | null;
  inputs: ScenarioInputs;
  scenario: PnlBreakdown;
  baseline: PnlBreakdown;
  isSimulating: boolean;
}

export function KpiCards({
  symbol,
  isin,
  marketPriceIrr,
  lastTradePriceIrr,
  ttmEpsIrr,
  sectorPe,
  inputs,
  scenario,
  baseline,
  isSimulating,
}: KpiCardsProps) {
  const upsideNum = toNum(scenario.upside_downside_pct);
  const isPositive = upsideNum > 0;
  const isNegative = upsideNum < 0;

  const epsDelta = toNum(scenario.forward_eps_irr) - toNum(baseline.forward_eps_irr);

  return (
    <section
      aria-label="شاخص‌های کلیدی ارزشیابی"
      className={`grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4 transition-opacity duration-200 ${
        isSimulating ? "opacity-85" : "opacity-100"
      }`}
    >
      {/* 1. Market Price */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-lg shadow-black/25 backdrop-blur">
        <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-l from-sky-400/80 to-transparent" />
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>قیمت پایانی بازار</span>
          <span className="inline-flex items-center gap-1 rounded-md bg-slate-800/90 px-2 py-0.5 text-[11px] font-medium text-sky-300">
            <BarChart3 className="h-3.5 w-3.5" />
            {symbol}
          </span>
        </div>
        <div className="mt-3 flex items-baseline gap-2">
          <span className="tabular-nums text-2xl font-extrabold text-white">
            {formatPersianNumber(marketPriceIrr)}
          </span>
          <span className="text-xs font-medium text-slate-400">ریال</span>
        </div>
        <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
          <span>
            {lastTradePriceIrr ? "آخرین معامله:" : "کد بین‌المللی:"}
          </span>
          {lastTradePriceIrr ? (
            <span className="tabular-nums font-medium text-slate-300">
              {formatIrr(lastTradePriceIrr)}
            </span>
          ) : (
            <span dir="ltr" className="font-mono text-[11px] text-slate-300">
              {isin}
            </span>
          )}
        </div>
      </div>

      {/* 2. Target Price + Upside/Downside */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-lg shadow-black/25 backdrop-blur">
        <div
          className={`absolute inset-x-0 top-0 h-0.5 bg-gradient-to-l ${
            isPositive
              ? "from-emerald-400 to-transparent"
              : isNegative
              ? "from-rose-400 to-transparent"
              : "from-slate-400 to-transparent"
          }`}
        />
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>قیمت هدف سناریوی شما</span>
          <Target className="h-4 w-4 text-emerald-400" />
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-baseline gap-1.5">
            <span className="tabular-nums text-2xl font-extrabold text-white">
              {formatPersianNumber(scenario.target_price_irr)}
            </span>
            <span className="text-xs font-medium text-slate-400">ریال</span>
          </div>
          <span
            dir="ltr"
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-bold tabular-nums ${
              isPositive
                ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
                : isNegative
                ? "bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/30"
                : "bg-slate-700/60 text-slate-200"
            }`}
          >
            {isPositive ? (
              <ArrowUpRight className="h-3.5 w-3.5" />
            ) : isNegative ? (
              <ArrowDownRight className="h-3.5 w-3.5" />
            ) : null}
            {formatSignedPct(scenario.upside_downside_pct, 1)}
          </span>
        </div>
        <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
          <span>هدف سناریوی پایه:</span>
          <span className="tabular-nums font-medium text-slate-300">
            {formatIrr(baseline.target_price_irr)}
          </span>
        </div>
      </div>

      {/* 3. Forward EPS */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-lg shadow-black/25 backdrop-blur">
        <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-l from-indigo-400/80 to-transparent" />
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>EPS تحلیلی هر سهم</span>
          <Coins className="h-4 w-4 text-indigo-400" />
        </div>
        <div className="mt-3 flex items-baseline justify-between gap-2">
          <div className="flex items-baseline gap-1.5">
            <span className="tabular-nums text-2xl font-extrabold text-white">
              {formatPersianNumber(scenario.forward_eps_irr)}
            </span>
            <span className="text-xs font-medium text-slate-400">ریال</span>
          </div>
          <span
            className={`text-xs font-semibold tabular-nums ${
              epsDelta > 0
                ? "text-emerald-400"
                : epsDelta < 0
                ? "text-rose-400"
                : "text-slate-400"
            }`}
          >
            {epsDelta > 0 ? "+" : epsDelta < 0 ? "-" : ""}
            {formatPersianNumber(Math.abs(epsDelta))} ریال
          </span>
        </div>
        <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
          <span>EPS گذشته (TTM TSETMC):</span>
          <span className="tabular-nums font-medium text-slate-300">
            {ttmEpsIrr ? formatIrr(ttmEpsIrr) : formatIrr(baseline.forward_eps_irr)}
          </span>
        </div>
      </div>

      {/* 4. Implied Forward P/E */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-lg shadow-black/25 backdrop-blur">
        <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-l from-amber-400/80 to-transparent" />
        <div className="flex items-center justify-between text-xs text-slate-400">
          <span>نسبت P/E تحلیلی فعلی سهم</span>
          <Gauge className="h-4 w-4 text-amber-400" />
        </div>
        <div className="mt-3 flex items-baseline justify-between gap-2">
          <span dir="ltr" className="tabular-nums text-2xl font-extrabold text-white">
            {formatPe(scenario.implied_forward_pe)}
          </span>
          <span className="rounded-md bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-300 tabular-nums">
            P/E هدف: {formatPersianNumber(inputs.target_pe, 2, 1)}x
          </span>
        </div>
        <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
          <span>{sectorPe ? "P/E گروه فلزات:" : "P/E تحلیلی در پایه:"}</span>
          <span dir="ltr" className="tabular-nums font-medium text-slate-300">
            {sectorPe ? formatPe(sectorPe) : formatPe(baseline.implied_forward_pe)}
          </span>
        </div>
      </div>
    </section>
  );
}
