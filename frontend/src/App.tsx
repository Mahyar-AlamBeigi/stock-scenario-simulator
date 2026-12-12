import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  Database,
  RefreshCw,
  Sliders,
  Sparkles,
  X,
} from "lucide-react";
import {
  fetchBaseline,
  fetchSensitivity,
  refreshBaseline,
  runSimulation,
} from "./api/client";
import { GuardrailBanner } from "./components/GuardrailBanner";
import { KpiCards } from "./components/KpiCards";
import { PnlTableAndChart } from "./components/PnlTableAndChart";
import { PresetBar } from "./components/PresetBar";
import { ScenarioSliders } from "./components/ScenarioSliders";
import { SensitivityHeatmap } from "./components/SensitivityHeatmap";
import {
  BaselineResponse,
  ScenarioInputs,
  SensitivityCell,
  SensitivityResponse,
  SimulationResponse,
} from "./types/simulator";
import {
  downloadPnlCsv,
  formatTimestampFa,
  parseInputsFromSearch,
  serializeInputsToQuery,
  toNum,
} from "./utils/formatters";

export function App() {
  const [baseline, setBaseline] = useState<BaselineResponse | null>(null);
  const [inputs, setInputs] = useState<ScenarioInputs | null>(null);
  const [simulation, setSimulation] = useState<SimulationResponse | null>(null);
  const [sensitivity, setSensitivity] = useState<SensitivityResponse | null>(null);

  const [initialLoading, setInitialLoading] = useState(true);
  const [isSimulating, setIsSimulating] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [copiedToast, setCopiedToast] = useState(false);

  const [showDemoModal, setShowDemoModal] = useState(false);
  const [overridePriceInput, setOverridePriceInput] = useState("");

  const debounceRef = useRef<number | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadInitialBaseline = useCallback(async () => {
    setInitialLoading(true);
    setErrorMsg(null);
    try {
      const baseData = await fetchBaseline();
      setBaseline(baseData);
      setOverridePriceInput(String(baseData.market_price_irr));
      const initialInputs = parseInputsFromSearch(
        window.location.search,
        baseData.default_inputs,
        baseData.slider_bounds
      );
      setInputs(initialInputs);
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "خطا در برقراری ارتباط با سرویس تحلیل مالی"
      );
    } finally {
      setInitialLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadInitialBaseline();
  }, [loadInitialBaseline]);

  // Trigger simulation + sensitivity whenever inputs or baseline change.
  useEffect(() => {
    if (!baseline || !inputs) return;

    const queryString = serializeInputsToQuery(inputs);
    const nextUrl = `${window.location.pathname}?${queryString}`;
    window.history.replaceState(null, "", nextUrl);

    if (debounceRef.current !== null) {
      window.clearTimeout(debounceRef.current);
    }

    debounceRef.current = window.setTimeout(async () => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setIsSimulating(true);
      try {
        const [simResult, sensResult] = await Promise.all([
          runSimulation(inputs, controller.signal),
          fetchSensitivity(inputs, 100000, 500, controller.signal),
        ]);
        if (!controller.signal.aborted) {
          setSimulation(simResult);
          setSensitivity(sensResult);
          setErrorMsg(null);
        }
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setErrorMsg(
            err instanceof Error ? err.message : "خطا در محاسبه سناریو"
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setIsSimulating(false);
        }
      }
    }, 90);

    return () => {
      if (debounceRef.current !== null) {
        window.clearTimeout(debounceRef.current);
      }
    };
  }, [baseline, inputs]);

  const handleFieldChange = useCallback(
    (key: keyof ScenarioInputs, value: number) => {
      setInputs((prev) => (prev ? { ...prev, [key]: value } : prev));
    },
    []
  );

  const handleSelectPreset = useCallback((presetInputs: ScenarioInputs) => {
    setInputs({ ...presetInputs });
  }, []);

  const handleReset = useCallback(() => {
    if (!baseline) return;
    setInputs({ ...baseline.default_inputs });
  }, [baseline]);

  const handleSelectHeatmapCell = useCallback((cell: SensitivityCell) => {
    setInputs((prev) =>
      prev
        ? {
            ...prev,
            fx_rate_irr: toNum(cell.fx_rate_irr),
            lme_copper_usd: toNum(cell.lme_copper_usd),
          }
        : prev
    );
  }, []);

  const handleCopyLink = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopiedToast(true);
      window.setTimeout(() => setCopiedToast(false), 2600);
    } catch {
      setCopiedToast(false);
    }
  }, []);

  const handleExportCsv = useCallback(() => {
    if (simulation) {
      downloadPnlCsv(simulation);
    }
  }, [simulation]);

  const handleRefreshAction = useCallback(
    async (mode: "live" | "override" | "reset") => {
      setIsRefreshing(true);
      setErrorMsg(null);
      try {
        let payload = {};
        if (mode === "live") {
          payload = { use_live: true };
        } else if (mode === "reset") {
          payload = { reset_to_snapshot: true };
        } else {
          const parsed = Number(overridePriceInput);
          if (!Number.isFinite(parsed) || parsed <= 0) {
            setErrorMsg("قیمت بازار سفارشی باید یک عدد مثبت معتبر باشد.");
            setIsRefreshing(false);
            return;
          }
          payload = { override_market_price_irr: parsed };
        }
        const updated = await refreshBaseline(payload);
        setBaseline(updated);
        setOverridePriceInput(String(updated.market_price_irr));
        setShowDemoModal(false);
      } catch (err) {
        setErrorMsg(
          err instanceof Error ? err.message : "خطا در به‌روزرسانی داده‌های پایه"
        );
      } finally {
        setIsRefreshing(false);
      }
    },
    [overridePriceInput]
  );

  const renderDataSourceBadge = () => {
    const source = simulation?.data_source ?? baseline?.data_source ?? "baseline_snapshot";
    if (source === "live") {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-200">
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
          داده زنده بازار (TSETMC)
        </span>
      );
    }
    if (source === "custom_override") {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-500/40 bg-indigo-500/15 px-3 py-1 text-xs font-semibold text-indigo-200">
          <Sparkles className="h-3.5 w-3.5 text-indigo-300" />
          حالت نمایش سفارشی (Override)
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-500/35 bg-sky-500/10 px-3 py-1 text-xs font-semibold text-sky-200">
        <Database className="h-3.5 w-3.5 text-sky-400" />
        اسنپ‌شات تأییدشده پایه
      </span>
    );
  };

  if (initialLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#060b16] text-slate-200">
        <div className="flex flex-col items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900/70 px-8 py-6">
          <RefreshCw className="h-6 w-6 animate-spin text-emerald-400" />
          <p className="text-sm font-medium">در حال بارگذاری مدل بنیادی فملی...</p>
        </div>
      </div>
    );
  }

  if (!baseline || !inputs) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#060b16] p-4 text-slate-200">
        <div className="max-w-md rounded-2xl border border-rose-500/40 bg-slate-900 p-6 text-center">
          <p className="text-sm font-bold text-rose-300">
            امکان دریافت اطلاعات اولیه از سرور وجود ندارد
          </p>
          <p className="mt-2 text-xs text-slate-400">{errorMsg}</p>
          <button
            type="button"
            onClick={() => void loadInitialBaseline()}
            className="mt-4 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
          >
            تلاش مجدد
          </button>
        </div>
      </div>
    );
  }

  const activeDataWarnings = simulation?.warnings ?? baseline.warnings;

  return (
    <div className="min-h-screen pb-10 text-slate-100">
      {/* Toast notification for Shareable Link */}
      {copiedToast && (
        <div className="fixed bottom-5 left-5 z-50 rounded-xl border border-emerald-500/50 bg-slate-900/95 px-4 py-3 text-xs font-semibold text-emerald-200 shadow-2xl">
          لینک سناریوی فعلی با موفقیت در حافظه کپی شد.
        </div>
      )}

      {/* Top Navigation / Institutional Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#060b16]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1440px] flex-col gap-3 px-4 py-3.5 sm:px-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500/25 to-sky-500/20 text-emerald-300 ring-1 ring-emerald-500/30">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-base font-extrabold tracking-tight text-white sm:text-lg">
                  شبیه‌ساز سناریوی سهام
                </h1>
                <span className="rounded-lg bg-emerald-500/15 px-2.5 py-0.5 text-xs font-bold text-emerald-300 ring-1 ring-emerald-500/30">
                  {baseline.symbol} • {baseline.company_name_fa}
                </span>
              </div>
              <p className="mt-0.5 text-[11px] text-slate-400">
                مدل آبشاری سود و زیان (P&amp;L Cascade) و ارزشیابی حساسیت کلان • آخرین مرجع:{" "}
                <span className="text-slate-300">
                  {formatTimestampFa(simulation?.as_of_timestamp ?? baseline.as_of_timestamp)}
                </span>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {renderDataSourceBadge()}
            <button
              type="button"
              onClick={() => setShowDemoModal((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-900/90 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:border-sky-500/50 hover:text-sky-200"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin text-sky-400" : ""}`}
              />
              <span>به‌روزرسانی / تنظیم قیمت روز</span>
            </button>
          </div>
        </div>

        {/* Inline Presenter Control Panel */}
        {showDemoModal && (
          <div className="border-t border-slate-800 bg-slate-900/95 px-4 py-3 sm:px-6">
            <div className="mx-auto flex max-w-[1440px] flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex items-center gap-2 text-xs text-slate-300">
                <Sliders className="h-4 w-4 text-sky-400" />
                <span>
                  کنترل منبع داده (اتصال زنده TSETMC با Fail-Closed یا قیمت دلخواه برای دمو):
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={isRefreshing}
                  onClick={() => void handleRefreshAction("live")}
                  className="rounded-lg bg-sky-500/20 px-3 py-1.5 text-xs font-semibold text-sky-200 ring-1 ring-sky-500/40 hover:bg-sky-500/30 disabled:opacity-50"
                >
                  تلاش دریافت زنده TSETMC
                </button>

                <div className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1">
                  <span className="text-[11px] text-slate-400">قیمت بازار (ریال):</span>
                  <input
                    type="number"
                    dir="ltr"
                    value={overridePriceInput}
                    onChange={(e) => setOverridePriceInput(e.target.value)}
                    className="w-24 bg-transparent text-xs font-bold text-white outline-none tabular-nums"
                  />
                  <button
                    type="button"
                    disabled={isRefreshing}
                    onClick={() => void handleRefreshAction("override")}
                    className="rounded-md bg-indigo-500/25 px-2.5 py-1 text-[11px] font-semibold text-indigo-200 hover:bg-indigo-500/35"
                  >
                    اعمال قیمت
                  </button>
                </div>

                <button
                  type="button"
                  disabled={isRefreshing}
                  onClick={() => void handleRefreshAction("reset")}
                  className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-700"
                >
                  بازگشت به اسنپ‌شات پایه
                </button>

                <button
                  type="button"
                  onClick={() => setShowDemoModal(false)}
                  aria-label="بستن پنل"
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="mx-auto mt-5 max-w-[1440px] space-y-5 px-4 sm:px-6">
        {errorMsg && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-3 text-xs font-medium text-rose-200">
            {errorMsg}
          </div>
        )}

        {activeDataWarnings.length > 0 && (
          <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-200">
            {activeDataWarnings.map((w, i) => (
              <p key={i}>{w}</p>
            ))}
          </div>
        )}

        {/* Executive KPI Strip */}
        {simulation && (
          <KpiCards
            symbol={baseline.symbol}
            isin={baseline.isin}
            marketPriceIrr={simulation.market_price_irr}
            lastTradePriceIrr={simulation.last_trade_price_irr}
            ttmEpsIrr={simulation.ttm_eps_irr}
            sectorPe={simulation.sector_pe}
            inputs={inputs}
            scenario={simulation.scenario}
            baseline={simulation.baseline}
            isSimulating={isSimulating}
          />
        )}

        {/* Presets & Action Bar */}
        <PresetBar
          presets={baseline.presets}
          currentInputs={inputs}
          defaultInputs={baseline.default_inputs}
          onSelectPreset={handleSelectPreset}
          onReset={handleReset}
          onCopyLink={() => void handleCopyLink()}
          onExportCsv={handleExportCsv}
          copiedLink={copiedToast}
        />

        {/* Historical Statistical Guardrails */}
        {simulation && <GuardrailBanner warnings={simulation.guardrail_warnings} />}

        {/* Interactive Workspace Grid: Sliders + Heatmap */}
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          <div className="xl:col-span-4">
            <ScenarioSliders
              inputs={inputs}
              defaultInputs={baseline.default_inputs}
              bounds={baseline.slider_bounds}
              onChangeField={handleFieldChange}
            />
          </div>

          <div className="space-y-5 xl:col-span-8">
            <SensitivityHeatmap
              sensitivity={sensitivity}
              isLoading={isSimulating}
              onSelectCell={handleSelectHeatmapCell}
            />
          </div>
        </div>

        {/* Full P&L Comparison Table & Breakdown Chart */}
        {simulation && (
          <PnlTableAndChart
            scenario={simulation.scenario}
            baseline={simulation.baseline}
            comparisonRows={simulation.comparison_rows}
          />
        )}

        {/* Regulatory Transparency Footer */}
        <footer className="rounded-2xl border border-slate-800/80 bg-slate-900/50 px-5 py-4 text-center text-xs leading-relaxed text-slate-400">
          <p className="font-medium text-slate-300">
            این ابزار صرفاً شبیه‌ساز ریاضی مفروضات کاربر است و به‌هیچ‌وجه توصیه خرید، فروش یا پیش‌بینی قطعی قیمت محسوب نمی‌شود.
          </p>
          <p className="mt-1 text-[11px] text-slate-500">
            محاسبات مالی با دقت اعشاری دقیق (Decimal) در هسته بک‌اند انجام شده و داده‌های مرجع بر اساس ساختار گزارش‌های کدال و اطلاعات بازار سرمایه کالیبره شده‌اند.
          </p>
        </footer>
      </main>
    </div>
  );
}

export default App;
