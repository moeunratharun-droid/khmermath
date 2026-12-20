"use client";

import type { Language } from "@/types/solver";
import type {
  StudyHint,
  StudyStep,
  StudyTaskResult,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import { VariationTable } from "@/components/function-study/VariationTable";

interface SolutionCardsProps {
  results: StudyTaskResult[];
  language: Language;
  hints?: StudyHint[];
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

function normalizeLatexForCompare(latex: string): string {
  return latex
    .replace(/\\(?:displaystyle|left|right|limits|quad|qquad|,|;|:)/g, "")
    .replace(/\s+/g, "")
    .replace(/[.,;]+$/g, "")
    .trim();
}

/**
 * Check whether every line in `conclusionLines` is already shown verbatim (or
 * as the start-to-end equation of an equality chain) in the step rows above.
 */
function areConclusionLinesRepeated(
  conclusionLines: string[],
  steps: StudyStep[]
): boolean {
  if (conclusionLines.length === 0 || steps.length === 0) return false;

  const stepNorms: string[] = [];
  for (const step of steps) {
    if (!step.latex.trim()) continue;
    const rawPieces = splitConclusionLines(step.latex);
    for (const piece of rawPieces) {
      const norm = normalizeLatexForCompare(piece);
      if (norm) stepNorms.push(norm);
    }
  }

  if (stepNorms.length === 0) return false;

  return conclusionLines.every((line) => {
    const normLine = normalizeLatexForCompare(line);
    if (!normLine) return true;

    for (const sNorm of stepNorms) {
      if (sNorm === normLine || sNorm.includes(normLine)) {
        return true;
      }
      // Match `LHS = RHS` or `LHS \approx RHS` against a chain `LHS = mid = RHS`
      const eqParts = normLine.split(/=|\\approx/);
      if (eqParts.length === 2) {
        const [lhs, rhs] = eqParts;
        const stepChain = sNorm.split(/=|\\approx/);
        if (
          stepChain.length >= 2 &&
          lhs &&
          rhs &&
          stepChain[0] === lhs &&
          stepChain[stepChain.length - 1] === rhs
        ) {
          return true;
        }
      }
    }
    return false;
  });
}

function getRelevantApproxHints(
  res: StudyTaskResult,
  hints: StudyHint[]
): Array<{ exprLatex: string; value: number }> {
  const approxHints = hints
    .filter(
      (h): h is StudyHint & { expr_latex: string; value: number } =>
        h.kind === "approx_value" &&
        typeof h.expr_latex === "string" &&
        h.expr_latex.trim().length > 0 &&
        typeof h.value === "number" &&
        Number.isFinite(h.value)
    )
    .map((h) => ({ exprLatex: h.expr_latex.trim(), value: h.value }));

  if (approxHints.length === 0) return [];

  const combinedLatex = [
    res.final_latex,
    ...res.steps.map((s) => s.latex),
    ...(res.variation_table?.x_nodes.map(
      (n) => `${n.x_latex} ${n.f_value_latex ?? ""}`
    ) ?? []),
    ...(res.variation_table?.extrema.map((e) => `${e.x_latex} ${e.y_latex}`) ??
      []),
  ].join(" ");

  const hasApproxNumeric =
    combinedLatex.includes("\\approx") ||
    res.type === "evaluate_points" ||
    res.type === "ivt_root" ||
    Boolean(
      res.variation_table?.extrema.some(
        (ex) => ex.y_approx !== null && ex.y_approx !== undefined
      )
    );

  if (!hasApproxNumeric) return [];

  const normCombined = normalizeLatexForCompare(combinedLatex);
  const directlyMatched = approxHints.filter((h) => {
    const normExpr = normalizeLatexForCompare(h.exprLatex);
    if (normExpr && normCombined.includes(normExpr)) return true;
    const valStr = String(h.value);
    if (normCombined.includes(valStr)) return true;
    return false;
  });

  if (directlyMatched.length > 0) return directlyMatched;
  // When a card prints `\approx` numeric values (e.g. `f(1) \approx 0.3` using `e \approx 2.7`),
  // surface the exam's given approximation hint(s) so the rounding basis is transparent.
  return combinedLatex.includes("\\approx") ? approxHints : [];
}

export function SolutionCards({
  results,
  language,
  hints = [],
}: SolutionCardsProps) {
  const t = UI_STRINGS[language];

  return (
    <section className="flex flex-col gap-3.5">
      {/* Section Heading: `ដំណោះស្រាយ` (KM) / `Solution` (EN) */}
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
          const rawLabel = res.label.trim() || `${idx + 1}`;
          const prevRawLabel =
            idx > 0 ? results[idx - 1].label.trim() || `${idx}` : "";
          const isContinuationLabel =
            idx > 0 && rawLabel.length > 0 && rawLabel === prevRawLabel;
          const badgeLabel = isContinuationLabel
            ? `${rawLabel} (${t.fsContinuationShort})`
            : rawLabel;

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
              normalizeLatexForCompare(step.latex) ===
                normalizeLatexForCompare(res.final_latex);
            return !(isLast && isBareTherefore && conclusionLines.length > 0);
          });

          const isRawListTask =
            res.type === "limits" || res.type === "evaluate_points";
          const isRedundantConclusion =
            displaySteps.length > 0 &&
            (areConclusionLinesRepeated(conclusionLines, displaySteps) ||
              (isRawListTask &&
                displaySteps.filter((s) => s.latex.trim().length > 0).length >=
                  conclusionLines.length));

          const showConclusionBox =
            conclusionLines.length > 0 && !isRedundantConclusion;

          const relevantApproxHints = getRelevantApproxHints(res, hints);
          const approxNoteLatex =
            relevantApproxHints.length > 0
              ? relevantApproxHints
                  .map((h) => `${h.exprLatex} \\approx ${h.value}`)
                  .join(",\\; ")
              : "";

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
                                  <span className="khmer-safe shrink-0 text-xs font-medium text-[var(--fh-muted)] sm:w-[5.25rem]">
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
                                    <p className="khmer-safe text-sm font-medium leading-relaxed text-[var(--fh-text)]">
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

                      {approxNoteLatex && !showConclusionBox && !res.variation_table && (
                        <p className="khmer-safe mt-2 border-t border-[var(--fh-border)]/60 pt-1.5 text-xs font-normal text-[var(--fh-muted)]">
                          ({t.fsApproxNotePrefix}{" "}
                          <MathDisplay latex={approxNoteLatex} />)
                        </p>
                      )}
                    </div>
                  )}

                  {/* Embedded Variation Table (when present) */}
                  {res.variation_table && (
                    <VariationTable
                      data={res.variation_table}
                      language={language}
                    />
                  )}

                  {approxNoteLatex && !showConclusionBox && res.variation_table && (
                    <p className="khmer-safe mt-2 px-0.5 text-xs font-normal text-[var(--fh-muted)]">
                      ({t.fsApproxNotePrefix}{" "}
                      <MathDisplay latex={approxNoteLatex} />)
                    </p>
                  )}

                  {/* Flat 1px Bordered `ដូចនេះ` Conclusion Box (rendered only when adding real synthesis) */}
                  {showConclusionBox && (
                    <div className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/50 p-3">
                      <div className="mb-2 flex flex-wrap items-center gap-2">
                        <span className="khmer-safe inline-flex items-center rounded-md border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 py-0.5 text-xs font-medium text-[var(--fh-muted)]">
                          {t.fsThereforeLabel}
                        </span>
                        {approxNoteLatex && (
                          <span className="khmer-safe text-xs font-normal text-[var(--fh-muted)]">
                            ({t.fsApproxNotePrefix}{" "}
                            <MathDisplay latex={approxNoteLatex} />)
                          </span>
                        )}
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
