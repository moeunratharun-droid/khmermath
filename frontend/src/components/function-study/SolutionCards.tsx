"use client";

import type { Language } from "@/types/solver";
import type { StudyTaskResult } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import { VariationTable } from "@/components/function-study/VariationTable";

interface SolutionCardsProps {
  results: StudyTaskResult[];
  language: Language;
}

/**
 * Split multi-part conclusion LaTeX joined by top-level `, \quad` or `,\quad`
 * so each equation sits cleanly on its own horizontal-scroll line without
 * breaking awkwardly after `=`.
 */
function splitConclusionLines(finalLatex: string): string[] {
  const trimmed = finalLatex.trim();
  if (!trimmed) return [];

  const parts: string[] = [];
  let depth = 0;
  let start = 0;
  const sepRegex = /^,\s*\\quad\s*/;

  for (let i = 0; i < trimmed.length; i++) {
    const ch = trimmed[i];
    if (ch === "{") depth++;
    else if (ch === "}" && depth > 0) depth--;

    if (depth === 0 && ch === ",") {
      const slice = trimmed.slice(i);
      const match = slice.match(sepRegex);
      if (match) {
        const piece = trimmed.slice(start, i).trim();
        if (piece) parts.push(piece);
        i += match[0].length - 1;
        start = i + 1;
      }
    }
  }

  const tail = trimmed.slice(start).trim();
  if (tail) parts.push(tail);
  return parts.length > 0 ? parts : [trimmed];
}

export function SolutionCards({ results, language }: SolutionCardsProps) {
  const t = UI_STRINGS[language];

  return (
    <section className="flex flex-col gap-3.5">
      {/* Strict Section Heading: `អត្រាកំណែ` (KM) / `Solution` (EN) */}
      <div className="flex items-center justify-between gap-2 px-0.5">
        <h2 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
          {t.fsSolutionHeading}
        </h2>
        <span className="khmer-safe inline-flex items-center gap-1 rounded-full border border-[#059669]/25 bg-[#059669]/10 px-2.5 py-0.5 text-[11px] font-semibold text-[#059669] dark:border-[#10B981]/25 dark:bg-[#10B981]/10 dark:text-[#10B981]">
          <svg
            className="h-3 w-3 shrink-0"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20 6 9 17l-5-5" />
          </svg>
          <span>{t.sympyVerified}</span>
        </span>
      </div>

      {/* Ordered StudyTaskResult Cards */}
      <ol className="flex flex-col gap-3">
        {results.map((res, idx) => {
          const badgeLabel = res.label.trim() || `${idx + 1}`;
          const summaryTitle =
            language === "km"
              ? res.summary_km || res.summary_en
              : res.summary_en || res.summary_km;
          const conclusionLines = splitConclusionLines(res.final_latex);

          // Avoid repeating an identical bare `ដូចនេះ` step right above the conclusion box
          const displaySteps = res.steps.filter((step, sIdx) => {
            const isLast = sIdx === res.steps.length - 1;
            const isBareTherefore =
              step.connector_km === "ដូចនេះ" &&
              !step.text_km.trim() &&
              !step.text_en.trim() &&
              step.latex.trim() === res.final_latex.trim();
            return !(isLast && isBareTherefore && conclusionLines.length > 0);
          });

          return (
            <li
              key={`${res.id}-${idx}`}
              className="rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-4"
            >
              {/* Card Header */}
              <div className="flex items-start justify-between gap-2 border-b border-[var(--fh-border)] pb-2.5">
                <div className="flex min-w-0 items-center gap-2">
                  <span className="khmer-safe inline-flex min-h-[26px] shrink-0 items-center justify-center rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 text-xs font-bold text-[var(--fh-text)]">
                    {badgeLabel}
                  </span>
                  <h3 className="khmer-safe min-w-0 text-sm font-bold text-[var(--fh-text)]">
                    {summaryTitle || res.type}
                  </h3>
                </div>

                <span className="inline-flex shrink-0 items-center rounded-md border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 py-0.5 text-xs font-semibold text-[var(--fh-muted)]">
                  <MathDisplay latex={`${res.target_fn}(x)`} />
                </span>
              </div>

              {/* Quiet Per-Card Notice for `unsupported` or `needs_manual` */}
              {res.status !== "solved" ? (
                <div className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/60 p-3">
                  <p className="khmer-safe text-xs font-semibold text-[var(--fh-text)]">
                    {res.status === "needs_manual"
                      ? t.fsNeedsManualNotice
                      : t.fsUnsupportedTaskNotice}
                  </p>
                  {(res.reason_km || res.reason_en) && (
                    <p className="khmer-safe mt-1 text-xs text-[var(--fh-muted)]">
                      {language === "km"
                        ? res.reason_km || res.reason_en
                        : res.reason_en || res.reason_km}
                    </p>
                  )}
                </div>
              ) : (
                <>
                  {/* Concise Khmer Steps */}
                  {displaySteps.length > 0 && (
                    <div className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2.5">
                      <div className="flex flex-col gap-2">
                        {displaySteps.map((step, sIdx) => {
                          const connector =
                            language === "en"
                              ? step.connector_en || step.connector_km
                              : step.connector_km;
                          const prose =
                            language === "en"
                              ? step.text_en || step.text_km
                              : step.text_km;
                          const showDivider = sIdx > 0 && !step.is_continuation;

                          return (
                            <div
                              key={sIdx}
                              className={
                                showDivider
                                  ? "border-t border-[var(--fh-border)]/70 pt-2"
                                  : ""
                              }
                            >
                              <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:gap-3">
                                {!step.is_continuation && connector ? (
                                  <span className="khmer-safe shrink-0 text-xs font-bold text-[var(--fh-cta-bg)] sm:w-[5.25rem]">
                                    {connector}
                                  </span>
                                ) : (
                                  <span
                                    aria-hidden="true"
                                    className="hidden sm:inline-block sm:w-[5.25rem] sm:shrink-0"
                                  />
                                )}

                                <div className="min-w-0 flex-1">
                                  {prose && (
                                    <p className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
                                      {prose}
                                    </p>
                                  )}
                                  {step.latex && (
                                    <div className="mt-0.5 overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 text-sm text-[var(--fh-text)]">
                                      <MathDisplay
                                        latex={step.latex}
                                        className="whitespace-nowrap"
                                      />
                                    </div>
                                  )}
                                </div>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Embedded Variation Table (when present) */}
                  {res.variation_table && (
                    <VariationTable
                      data={res.variation_table}
                      language={language}
                    />
                  )}

                  {/* Flat 1px Bordered `ដូចនេះ` Conclusion Box (NO thick left accent border) */}
                  {conclusionLines.length > 0 && (
                    <div className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/50 p-3">
                      <div className="mb-2 flex items-center">
                        <span className="khmer-safe inline-flex items-center rounded-md border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 py-0.5 text-[11px] font-bold text-[var(--fh-text)]">
                          {t.fsThereforeLabel}
                        </span>
                      </div>
                      <div className="flex flex-col gap-1.5">
                        {conclusionLines.map((lineLatex, lIdx) => (
                          <div
                            key={lIdx}
                            className="overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 text-sm font-bold text-[var(--fh-text)] sm:text-[15px]"
                          >
                            <MathDisplay
                              latex={lineLatex}
                              className="inline-block whitespace-nowrap"
                            />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
