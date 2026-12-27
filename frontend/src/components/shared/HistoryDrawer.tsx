"use client";

import { useEffect, useState } from "react";
import type { Language } from "@/types/solver";
import type { AppMode } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import {
  formatHistoryTimestamp,
  groupHistoryByMode,
  type SolveHistoryEntry,
} from "@/lib/solveHistory";
import { MathDisplay } from "@/components/MathDisplay";

interface HistoryDrawerProps {
  isOpen: boolean;
  language: Language;
  entries: SolveHistoryEntry[];
  onClose: () => void;
  onSelectEntry: (entry: SolveHistoryEntry) => void;
  onDeleteEntry: (id: string) => void;
  onClearAll: () => void;
}

/**
 * Slide-over local solve history drawer shared across all 5 Khcalc workspaces.
 * - Grouped cleanly by tab (`គណនា`, `សិក្សាអនុគមន៍`, `វ៉ិចទ័រ`, `កោនិក`, `ចំនួនកុំផ្លិច`)
 * - Compact bilingual timestamps, single-item delete (`×`), and inline confirm Clear All (`សម្អាតប្រវត្តិ`)
 * - Preserves Light (`#ffffff` + `#0075ff`) and Dark (`#000000` monochrome) themes,
 *   40–44px touch targets, Khmer `leading-normal`, and zero horizontal overflow at 375px.
 */
export function HistoryDrawer({
  isOpen,
  language,
  entries,
  onClose,
  onSelectEntry,
  onDeleteEntry,
  onClearAll,
}: HistoryDrawerProps) {
  const t = UI_STRINGS[language];
  const isKm = language === "km";
  const [confirmClear, setConfirmClear] = useState(false);
  const [nowTs, setNowTs] = useState<number>(() => 0);

  // Sync reference clock & reset confirm state when drawer opens
  useEffect(() => {
    if (!isOpen) return;
    const raf = window.requestAnimationFrame(() => {
      setNowTs(Date.now());
      setConfirmClear(false);
    });
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.cancelAnimationFrame(raf);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const modeLabels: Record<AppMode, string> = {
    solve: t.modeSolve,
    "function-study": t.modeFunctionStudy,
    vectors: t.modeVectors,
    conics: t.modeConics,
    complex: t.modeComplex,
  };

  const grouped = groupHistoryByMode(entries);
  const refNow = nowTs || entries[0]?.timestamp || 0;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/45 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label={isKm ? "ប្រវត្តិដោះស្រាយ" : "Solve History"}
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-[360px] flex-col border-l border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-text)] shadow-xl dark:shadow-none"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] px-4 py-3">
          <div className="flex min-w-0 items-baseline gap-2">
            <h2 className="khmer-safe truncate text-base font-bold leading-normal text-[var(--fh-text)]">
              {isKm ? "ប្រវត្តិដោះស្រាយ" : "Solve History"}
            </h2>
            {entries.length > 0 && (
              <span className="shrink-0 text-xs font-semibold tabular-nums text-[var(--fh-muted)]">
                ({entries.length})
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={isKm ? "បិទ" : "Close"}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-xl text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)] active:scale-95"
          >
            ×
          </button>
        </div>

        {/* Scrollable History List */}
        <div className="flex-1 overflow-y-auto px-4 py-3">
          {grouped.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-14 text-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] text-[var(--fh-muted)]">
                <svg
                  className="h-5 w-5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.9"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="12" r="9" />
                  <polyline points="12 7 12 12 15 14" />
                </svg>
              </div>
              <p className="khmer-safe mt-3 text-sm font-bold leading-normal text-[var(--fh-text)]">
                {isKm ? "មិនទាន់មានប្រវត្តិទេ" : "No history yet"}
              </p>
              <p className="khmer-safe mt-1 text-xs leading-normal text-[var(--fh-muted)]">
                {isKm
                  ? "លំហាត់ដែលបានដោះស្រាយនឹងរក្សាទុកនៅទីនេះដោយស្វ័យប្រវត្តិ។"
                  : "Solved problems are saved here automatically."}
              </p>
            </div>
          ) : (
            <div className="flex flex-col gap-4">
              {grouped.map(({ mode, items }) => (
                <section key={mode} className="flex flex-col">
                  <h3 className="khmer-safe border-b border-[var(--fh-border)] pb-1.5 text-xs font-bold leading-normal text-[#0075ff] dark:text-[#ffffff]">
                    {modeLabels[mode]}
                  </h3>

                  <ul className="flex flex-col divide-y divide-[var(--fh-border)]">
                    {items.map((item) => {
                      const subtitle = isKm ? item.subtitleKm : item.subtitleEn;
                      const relTime =
                        refNow > 0
                          ? formatHistoryTimestamp(item.timestamp, refNow, language)
                          : "";
                      return (
                        <li
                          key={item.id}
                          className="flex min-w-0 items-center gap-1 py-1.5"
                        >
                          <button
                            type="button"
                            onClick={() => {
                              onSelectEntry(item);
                              onClose();
                            }}
                            className="flex min-h-[44px] min-w-0 flex-1 flex-col justify-center rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-[var(--fh-elevated)] active:scale-[0.99]"
                          >
                            <div className="w-full overflow-x-auto overflow-y-hidden no-scrollbar">
                              {item.titleLatex ? (
                                <MathDisplay
                                  latex={item.titleLatex}
                                  className="inline-block whitespace-nowrap text-xs font-semibold text-[var(--fh-text)] sm:text-sm"
                                />
                              ) : (
                                <span className="khmer-safe block truncate text-xs font-semibold leading-normal text-[var(--fh-text)] sm:text-sm">
                                  {item.titleText}
                                </span>
                              )}
                            </div>
                            <div className="mt-0.5 flex items-center justify-between gap-2 text-[11px] text-[var(--fh-muted)]">
                              <span className="khmer-safe min-w-0 truncate leading-normal">
                                {subtitle}
                              </span>
                              {relTime && (
                                <span className="khmer-safe shrink-0 whitespace-nowrap leading-normal">
                                  {relTime}
                                </span>
                              )}
                            </div>
                          </button>

                          <button
                            type="button"
                            onClick={() => onDeleteEntry(item.id)}
                            aria-label={isKm ? "លុបប្រវត្តិនេះ" : "Delete item"}
                            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-base text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 active:scale-95 dark:hover:text-red-400"
                          >
                            ×
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </section>
              ))}
            </div>
          )}
        </div>

        {/* Footer: Clear All (`សម្អាតប្រវត្តិ`) with Quick Inline Confirm */}
        {entries.length > 0 && (
          <div className="border-t border-[var(--fh-border)] px-4 py-3">
            {confirmClear ? (
              <div className="flex items-center justify-between gap-2">
                <span className="khmer-safe min-w-0 truncate text-xs font-semibold leading-normal text-[var(--fh-text)]">
                  {isKm ? "សម្អាតប្រវត្តិទាំងអស់?" : "Clear all history?"}
                </span>
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setConfirmClear(false)}
                    className="khmer-safe inline-flex min-h-[40px] items-center rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-3 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)]"
                  >
                    {isKm ? "បោះបង់" : "Cancel"}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      onClearAll();
                      setConfirmClear(false);
                    }}
                    className="khmer-safe inline-flex min-h-[40px] items-center rounded-lg bg-red-600 px-3 text-xs font-bold leading-normal text-white transition-opacity hover:opacity-90"
                  >
                    {isKm ? "សម្អាត" : "Clear"}
                  </button>
                </div>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmClear(true)}
                className="khmer-safe flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-xs font-bold leading-normal text-red-600 transition-colors hover:border-red-500/50 active:scale-[0.99] dark:text-red-400"
              >
                <span>{isKm ? "សម្អាតប្រវត្តិ" : "Clear History"}</span>
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
