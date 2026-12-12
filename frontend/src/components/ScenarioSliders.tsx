import { RotateCcw, SlidersHorizontal } from "lucide-react";
import { ScenarioInputs, SliderBoundsConfig } from "../types/simulator";
import { formatPersianNumber, toNum } from "../utils/formatters";

interface SliderMeta {
  key: keyof ScenarioInputs;
  labelFa: string;
  unitFa: string;
  helperFa: string;
  decimals: number;
}

const SLIDER_DEFINITIONS: SliderMeta[] = [
  {
    key: "fx_rate_irr",
    labelFa: "نرخ ارز تسعیر / دلار",
    unitFa: "ریال",
    helperFa: "نرخ تسعیر فروش صادراتی و مبنای نرخ پایه بورس کالا",
    decimals: 0,
  },
  {
    key: "lme_copper_usd",
    labelFa: "قیمت جهانی مس LME",
    unitFa: "دلار/تن",
    helperFa: "نرخ مرجع بورس فلزات لندن برای کاتد مس",
    decimals: 0,
  },
  {
    key: "total_sales_ton",
    labelFa: "حجم فروش سالانه معادل کاتد",
    unitFa: "تن",
    helperFa: "مجموع فروش داخلی و صادراتی معادل کاتد مس",
    decimals: 0,
  },
  {
    key: "export_share_pct",
    labelFa: "سهم فروش صادراتی",
    unitFa: "٪",
    helperFa: "مابقی حجم فروش در بازار داخلی عرضه می‌شود",
    decimals: 1,
  },
  {
    key: "cogs_inflation_pct",
    labelFa: "رشد هزینه انرژی، دستمزد و COGS",
    unitFa: "٪ سالانه",
    helperFa: "تورم مؤثر نهاده‌های تولید و هزینه‌های استخراج",
    decimals: 1,
  },
  {
    key: "royalty_rate_pct",
    labelFa: "نرخ مؤثر حقوق دولتی معادن",
    unitFa: "٪ از فروش",
    helperFa: "سهم حقوق دولتی معادن از درآمد عملیاتی کل",
    decimals: 1,
  },
  {
    key: "target_pe",
    labelFa: "نسبت P/E تحلیلی هدف",
    unitFa: "واحد",
    helperFa: "ضریب ارزشیابی مورد انتظار بازار روی سود آتی",
    decimals: 2,
  },
];

interface ScenarioSlidersProps {
  inputs: ScenarioInputs;
  defaultInputs: ScenarioInputs;
  bounds: SliderBoundsConfig;
  onChangeField: (key: keyof ScenarioInputs, value: number) => void;
}

export function ScenarioSliders({
  inputs,
  defaultInputs,
  bounds,
  onChangeField,
}: ScenarioSlidersProps) {
  return (
    <aside className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-xl shadow-black/25 backdrop-blur">
      <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-400">
            <SlidersHorizontal className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">متغیرهای کلیدی سناریو</h2>
            <p className="text-[11px] text-slate-400">
              تغییر لحظه‌ای مفروضات و بازمحاسبه صورت سود و زیان
            </p>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {SLIDER_DEFINITIONS.map((meta) => {
          const bound = bounds[meta.key];
          const min = toNum(bound.min);
          const max = toNum(bound.max);
          const step = toNum(bound.step);
          const current = toNum(inputs[meta.key]);
          const sliderMin = Math.min(min, current);
          const sliderMax = Math.max(max, current);
          const baseline = toNum(defaultInputs[meta.key]);
          const isModified = Math.abs(current - baseline) > 1e-6;
          const pctFromBase = baseline !== 0 ? ((current - baseline) / baseline) * 100 : 0;

          return (
            <div
              key={meta.key}
              className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-3.5 transition hover:border-slate-700/80"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <label
                    htmlFor={`input-${meta.key}`}
                    className="block text-xs font-semibold text-slate-100"
                  >
                    {meta.labelFa}
                  </label>
                  <span className="text-[11px] text-slate-400">{meta.helperFa}</span>
                </div>

                <div className="flex items-center gap-1.5">
                  {isModified && (
                    <button
                      type="button"
                      title="بازگردانی این متغیر به مقدار پایه"
                      onClick={() => onChangeField(meta.key, baseline)}
                      className="rounded-md p-1 text-slate-400 transition hover:bg-slate-800 hover:text-sky-300"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                    </button>
                  )}
                  <span
                    dir="ltr"
                    className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold tabular-nums ${
                      !isModified
                        ? "bg-slate-800/70 text-slate-400"
                        : pctFromBase > 0
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-rose-500/15 text-rose-300"
                    }`}
                  >
                    {!isModified
                      ? "پایه"
                      : `${pctFromBase > 0 ? "+" : ""}${pctFromBase.toFixed(1)}%`}
                  </span>
                </div>
              </div>

              <div className="mt-3 flex items-center gap-3">
                <input
                  id={`slider-${meta.key}`}
                  type="range"
                  min={sliderMin}
                  max={sliderMax}
                  step={step}
                  value={current}
                  aria-label={meta.labelFa}
                  onChange={(e) => onChangeField(meta.key, Number(e.target.value))}
                  className="fin-slider w-full"
                />
                <div className="flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1.5">
                  <input
                    id={`input-${meta.key}`}
                    type="number"
                    dir="ltr"
                    min={sliderMin}
                    max={sliderMax}
                    step={step}
                    value={current}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      if (Number.isFinite(val)) {
                        onChangeField(meta.key, Math.min(sliderMax, Math.max(sliderMin, val)));
                      }
                    }}
                    className="tabular-nums w-20 bg-transparent text-left text-xs font-bold text-white outline-none"
                  />
                  <span className="text-[10px] text-slate-400">{meta.unitFa}</span>
                </div>
              </div>

              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                <span className="tabular-nums">
                  کف: {formatPersianNumber(min, meta.decimals)}
                </span>
                <span className="tabular-nums font-medium text-slate-300">
                  مقدار فعلی: {formatPersianNumber(current, meta.decimals)} {meta.unitFa}
                </span>
                <span className="tabular-nums">
                  سقف: {formatPersianNumber(max, meta.decimals)}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </aside>
  );
}
