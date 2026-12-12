import { Grid3X3 } from "lucide-react";
import { SensitivityCell, SensitivityResponse } from "../types/simulator";
import {
  formatPersianNumber,
  formatSignedPct,
  toNum,
} from "../utils/formatters";

interface SensitivityHeatmapProps {
  sensitivity: SensitivityResponse | null;
  isLoading: boolean;
  onSelectCell: (cell: SensitivityCell) => void;
}

function getCellTone(upsidePct: number): string {
  if (upsidePct >= 40) {
    return "bg-emerald-500/30 border-emerald-400/50 text-emerald-100 hover:bg-emerald-500/40";
  }
  if (upsidePct >= 18) {
    return "bg-emerald-500/20 border-emerald-500/35 text-emerald-200 hover:bg-emerald-500/30";
  }
  if (upsidePct >= 0) {
    return "bg-emerald-500/10 border-emerald-500/25 text-emerald-200 hover:bg-emerald-500/20";
  }
  if (upsidePct > -15) {
    return "bg-rose-500/12 border-rose-500/25 text-rose-200 hover:bg-rose-500/22";
  }
  if (upsidePct > -30) {
    return "bg-rose-500/22 border-rose-500/40 text-rose-100 hover:bg-rose-500/32";
  }
  return "bg-rose-500/32 border-rose-400/50 text-rose-50 hover:bg-rose-500/42";
}

export function SensitivityHeatmap({
  sensitivity,
  isLoading,
  onSelectCell,
}: SensitivityHeatmapProps) {
  return (
    <section className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5 shadow-xl shadow-black/25 backdrop-blur">
      <div className="mb-4 flex flex-col gap-2 border-b border-slate-800 pb-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-500/15 text-sky-400">
            <Grid3X3 className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">
              ماتریس تحلیل حساسیت دو‌بعدی (نرخ دلار × قیمت جهانی مس)
            </h2>
            <p className="text-[11px] text-slate-400">
              با کلیک روی هر خانه، مفروضات نرخ دلار و مس LME دقیقاً روی همان سناریو تنظیم می‌شود.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-[11px] text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500/50 ring-1 ring-emerald-400/60" />
            پتانسیل رشد
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-rose-500/50 ring-1 ring-rose-400/60" />
            ریسک افت
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm border-2 border-sky-400 bg-sky-500/20" />
            سناریوی فعال
          </span>
        </div>
      </div>

      {!sensitivity ? (
        <div className="flex h-56 items-center justify-center text-xs text-slate-400">
          در حال بارگذاری ماتریس حساسیت...
        </div>
      ) : (
        <div
          className={`overflow-x-auto transition-opacity duration-200 ${
            isLoading ? "opacity-75" : "opacity-100"
          }`}
        >
          <table className="w-full min-w-[660px] border-separate border-spacing-1.5 text-center">
            <thead>
              <tr>
                <th className="rounded-xl bg-slate-950/80 px-3 py-2.5 text-[11px] font-semibold text-slate-300">
                  <div>مس LME (دلار/تن) ↓</div>
                  <div className="mt-0.5 text-[10px] font-normal text-slate-400">
                    نرخ دلار (ریال) ←
                  </div>
                </th>
                {sensitivity.fx_values.map((fxVal, colIdx) => {
                  const isCenterCol = colIdx === sensitivity.active_col_index;
                  return (
                    <th
                      key={`fx-col-${colIdx}`}
                      className={`rounded-xl px-2.5 py-2 text-xs font-bold tabular-nums ${
                        isCenterCol
                          ? "bg-sky-500/15 text-sky-200 ring-1 ring-sky-400/40"
                          : "bg-slate-950/70 text-slate-300"
                      }`}
                    >
                      <div>{formatPersianNumber(fxVal)}</div>
                      <div className="text-[10px] font-normal text-slate-400">ریال</div>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {sensitivity.cells.map((rowCells, rowIdx) => {
                const lmeVal = sensitivity.lme_values[rowIdx];
                const isCenterRow = rowIdx === sensitivity.active_row_index;
                return (
                  <tr key={`lme-row-${rowIdx}`}>
                    <th
                      className={`rounded-xl px-3 py-2.5 text-xs font-bold tabular-nums ${
                        isCenterRow
                          ? "bg-sky-500/15 text-sky-200 ring-1 ring-sky-400/40"
                          : "bg-slate-950/70 text-slate-300"
                      }`}
                    >
                      <div dir="ltr">${formatPersianNumber(lmeVal)}</div>
                      <div className="text-[10px] font-normal text-slate-400">بر تن</div>
                    </th>
                    {rowCells.map((cell) => {
                      const upside = toNum(cell.upside_downside_pct);
                      return (
                        <td key={`cell-${cell.row_index}-${cell.col_index}`}>
                          <button
                            type="button"
                            onClick={() => onSelectCell(cell)}
                            title={`دلار: ${formatPersianNumber(cell.fx_rate_irr)} ریال | مس: ${formatPersianNumber(cell.lme_copper_usd)} دلار | EPS: ${formatPersianNumber(cell.forward_eps_irr)} ریال`}
                            className={`group w-full rounded-xl border px-2 py-2.5 text-center transition-all cursor-pointer ${getCellTone(
                              upside
                            )} ${
                              cell.is_center
                                ? "ring-2 ring-sky-400 shadow-lg shadow-sky-500/20 scale-[1.02]"
                                : ""
                            }`}
                          >
                            <div className="tabular-nums text-xs font-extrabold">
                              {formatPersianNumber(cell.target_price_irr)}
                              <span className="mr-1 text-[10px] font-normal opacity-80">
                                ریال
                              </span>
                            </div>
                            <div
                              dir="ltr"
                              className="mt-1 tabular-nums text-[11px] font-bold opacity-95"
                            >
                              {formatSignedPct(cell.upside_downside_pct, 1)}
                            </div>
                            {cell.is_center && (
                              <div className="mt-1 text-[9px] font-semibold tracking-tight text-sky-200">
                                ● سناریوی فعلی
                              </div>
                            )}
                          </button>
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
