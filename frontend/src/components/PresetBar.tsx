import { Check, Download, Link2, RotateCcw, TrendingDown, TrendingUp, Scale } from "lucide-react";
import { PresetScenario, ScenarioInputs } from "../types/simulator";
import { inputsEqual } from "../utils/formatters";

interface PresetBarProps {
  presets: Record<string, PresetScenario>;
  currentInputs: ScenarioInputs;
  defaultInputs: ScenarioInputs;
  onSelectPreset: (inputs: ScenarioInputs) => void;
  onReset: () => void;
  onCopyLink: () => void;
  onExportCsv: () => void;
  copiedLink: boolean;
}

export function PresetBar({
  presets,
  currentInputs,
  defaultInputs,
  onSelectPreset,
  onReset,
  onCopyLink,
  onExportCsv,
  copiedLink,
}: PresetBarProps) {
  const orderedKeys = ["bear", "base", "bull"].filter((k) => Boolean(presets[k]));

  const getPresetIcon = (key: string) => {
    if (key === "bear") return <TrendingDown className="h-4 w-4" />;
    if (key === "bull") return <TrendingUp className="h-4 w-4" />;
    return <Scale className="h-4 w-4" />;
  };

  const getPresetStyle = (key: string, isActive: boolean) => {
    if (!isActive) {
      return "border-slate-700/80 bg-slate-900/70 text-slate-300 hover:border-slate-600 hover:bg-slate-800/90 hover:text-white";
    }
    if (key === "bear") {
      return "border-rose-500/60 bg-rose-500/15 text-rose-200 ring-1 ring-rose-500/30";
    }
    if (key === "bull") {
      return "border-emerald-500/60 bg-emerald-500/15 text-emerald-200 ring-1 ring-emerald-500/30";
    }
    return "border-sky-500/60 bg-sky-500/15 text-sky-200 ring-1 ring-sky-500/30";
  };

  const isAtBase = inputsEqual(currentInputs, defaultInputs);

  return (
    <div className="flex flex-col gap-3 rounded-2xl border border-slate-800/90 bg-slate-900/65 p-4 backdrop-blur lg:flex-row lg:items-center lg:justify-between">
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="ml-1 text-xs font-semibold text-slate-400">
          سناریوهای آماده کلان:
        </span>
        {orderedKeys.map((key) => {
          const preset = presets[key];
          const isActive = inputsEqual(currentInputs, preset.inputs);
          const englishTag = key === "bear" ? "Bear" : key === "bull" ? "Bull" : "Base";
          return (
            <button
              key={key}
              type="button"
              title={preset.description_fa}
              onClick={() => onSelectPreset(preset.inputs)}
              className={`inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all ${getPresetStyle(
                key,
                isActive
              )}`}
            >
              {getPresetIcon(key)}
              <span>
                {preset.label_fa}{" "}
                <span className="text-[11px] opacity-75">({englishTag})</span>
              </span>
            </button>
          );
        })}

        <button
          type="button"
          onClick={onReset}
          disabled={isAtBase}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700/70 bg-slate-800/60 px-3 py-2 text-xs font-medium text-slate-300 transition hover:bg-slate-700/70 hover:text-white disabled:cursor-not-allowed disabled:opacity-45"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>بازنشانی به پایه</span>
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          onClick={onCopyLink}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-800/80 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-sky-500/50 hover:bg-slate-800 hover:text-sky-200"
        >
          {copiedLink ? (
            <>
              <Check className="h-4 w-4 text-emerald-400" />
              <span className="text-emerald-300">لینک کپی شد</span>
            </>
          ) : (
            <>
              <Link2 className="h-4 w-4 text-sky-400" />
              <span>کپی لینک سناریو</span>
            </>
          )}
        </button>

        <button
          type="button"
          onClick={onExportCsv}
          className="inline-flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/25"
        >
          <Download className="h-4 w-4" />
          <span>خروجی اکسل / CSV</span>
        </button>
      </div>
    </div>
  );
}
