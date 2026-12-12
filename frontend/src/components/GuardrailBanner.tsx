import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { GuardrailWarning } from "../types/simulator";

interface GuardrailBannerProps {
  warnings: GuardrailWarning[];
}

export function GuardrailBanner({ warnings }: GuardrailBannerProps) {
  if (warnings.length === 0) {
    return (
      <div className="flex items-center gap-2.5 rounded-xl border border-emerald-500/25 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
        <span>
          تمامی مفروضات کلان، حاشیه سود و ضریب P/E این سناریو در محدوده متعارف تاریخی نماد فملی قرار دارند.
        </span>
      </div>
    );
  }

  return (
    <div
      role="status"
      aria-label="هشدارهای آماری و تاریخی مفروضات"
      className="rounded-2xl border border-amber-500/35 bg-amber-500/10 p-3.5"
    >
      <div className="mb-2 flex items-center gap-2 text-xs font-bold text-amber-300">
        <AlertTriangle className="h-4 w-4 shrink-0" />
        <span>
          کنترل سلامت آماری و تاریخی ({warnings.length} هشدار غیرمسدودکننده):
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        {warnings.map((warn) => {
          const isCritical = warn.severity === "critical";
          return (
            <div
              key={warn.code}
              title={warn.threshold_description_fa}
              className={`inline-flex items-start gap-2 rounded-xl border px-3 py-2 text-xs leading-relaxed ${
                isCritical
                  ? "border-rose-500/50 bg-rose-500/15 text-rose-200"
                  : "border-amber-500/35 bg-slate-900/80 text-amber-100"
              }`}
            >
              {isCritical ? (
                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
              ) : (
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
              )}
              <div>
                <p>{warn.message_fa}</p>
                <p className="mt-0.5 text-[11px] text-slate-400">
                  {warn.threshold_description_fa}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
