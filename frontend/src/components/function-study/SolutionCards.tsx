"use client";

import type { Language } from "@/types/solver";
import type {
  RootDiscussionCase,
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
  hideHeader?: boolean;
}

/**
 * Split multi-part LaTeX joined by top-level `, \quad` or `,\quad`
 * so each equation sits cleanly on its own vertically stacked line.
 */
function splitEquationLines(rawLatex: string): string[] {
  const trimmed = rawLatex.trim();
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
 * Format plain bold step numbering in authentic MOF/MoEYS textbook style:
 * `1` -> `1.`, `1` (continuation) -> `1. (ត)`, `2.ក` -> `2.ក`, `b` -> `b.`
 */
function formatTextbookNumber(
  rawLabel: string,
  isContinuation: boolean,
  contShort: string
): string {
  const trimmed = rawLabel.trim();
  let formatted = trimmed;
  if (/^\d+$/.test(trimmed) || /^[a-zA-Z]$/.test(trimmed)) {
    formatted = `${trimmed}.`;
  }
  return isContinuation ? `${formatted} (${contShort})` : formatted;
}

/**
 * Find the first top-level `=` (brace depth 0) in a LaTeX line to align equations
 * vertically inside `\begin{aligned}...\end{aligned}`.
 */
function injectAlignmentAmpersand(line: string): { aligned: string; hasAnchor: boolean } {
  if (line.includes("\\begin{") || line.includes("&")) {
    return { aligned: line, hasAnchor: false };
  }

  let depth = 0;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === "{") {
      depth++;
      continue;
    }
    if (ch === "}" && depth > 0) {
      depth--;
      continue;
    }
    if (depth === 0 && ch === "=") {
      return {
        aligned: `${line.slice(0, i)}&=${line.slice(i + 1)}`,
        hasAnchor: true,
      };
    }
  }

  return { aligned: `&${line}`, hasAnchor: false };
}

/**
 * Build a cleanly aligned KaTeX `\begin{aligned}` block when stacking 2+ equations
 * that share top-level `=`. Returns `null` if lines should render individually.
 */
function buildAlignedMathBlock(lines: string[]): string | null {
  if (lines.length < 2) return null;
  if (lines.some((l) => l.includes("\\begin{"))) return null;

  const transformed = lines.map(injectAlignmentAmpersand);
  const anchorCount = transformed.filter((t) => t.hasAnchor).length;
  if (anchorCount === 0) return null;

  return `\\begin{aligned}${transformed
    .map((t) => t.aligned)
    .join(" \\\\[4pt] ")}\\end{aligned}`;
}

/**
 * Split a `បើ ... នោះ ...` implication (`LHS \iff RHS` or `LHS \Rightarrow RHS`)
 * at brace depth 0 so it reads naturally inline in classroom style.
 */
function splitIfThenLatex(latex: string): [string, string] | null {
  let depth = 0;
  for (let i = 0; i < latex.length; i++) {
    const ch = latex[i];
    if (ch === "{") depth++;
    else if (ch === "}" && depth > 0) depth--;

    if (depth === 0 && ch === "\\") {
      for (const op of ["\\iff", "\\Leftrightarrow", "\\Rightarrow"]) {
        if (latex.startsWith(op, i)) {
          const lhs = latex.slice(0, i).trim();
          const rhs = latex.slice(i + op.length).trim();
          if (lhs && rhs) return [lhs, rhs];
        }
      }
    }
  }
  return null;
}

interface GroupedStepBlock {
  kind: "if_then" | "for_clause" | "standard";
  connector: string;
  prose: string;
  lines: string[];
  ifThenParts?: [string, string];
}

function groupStepsForTextbook(
  steps: StudyStep[],
  language: Language
): GroupedStepBlock[] {
  const blocks: GroupedStepBlock[] = [];

  for (const step of steps) {
    const connector = (
      language === "en"
        ? step.connector_en || step.connector_km
        : step.connector_km
    ).trim();
    const prose = (
      language === "en" ? step.text_en || step.text_km : step.text_km
    ).trim();
    const latexLines = step.latex.trim() ? splitEquationLines(step.latex) : [];

    // Pattern 1: `បើ ... នោះ ...` (`If ... then ...`)
    if (
      (step.connector_km === "បើ" || connector === "បើ" || connector === "If") &&
      latexLines.length === 1
    ) {
      const pair = splitIfThenLatex(latexLines[0]);
      if (pair) {
        blocks.push({
          kind: "if_then",
          connector,
          prose: prose || (language === "en" ? "then" : "នោះ"),
          lines: latexLines,
          ifThenParts: pair,
        });
        continue;
      }
    }

    // Pattern 2: `ចំពោះ ... គេបាន ... ។` (`For ... Function ...`)
    if (
      (step.connector_km === "ចំពោះ" || connector === "ចំពោះ" || connector === "For") &&
      prose &&
      latexLines.length === 1
    ) {
      blocks.push({
        kind: "for_clause",
        connector,
        prose,
        lines: latexLines,
      });
      continue;
    }

    // Merge consecutive continuation math-only lines into the previous standard block
    // so stacked equations share one aligned `=` column.
    if (
      step.is_continuation &&
      !prose &&
      latexLines.length > 0 &&
      blocks.length > 0 &&
      blocks[blocks.length - 1].kind === "standard"
    ) {
      blocks[blocks.length - 1].lines.push(...latexLines);
      continue;
    }

    blocks.push({
      kind: "standard",
      connector,
      prose,
      lines: latexLines,
    });
  }

  return blocks;
}

function formatConnectorHeading(connector: string, prose: string): string {
  if (!connector && !prose) return "";
  if (!connector) return prose;

  const noColonWithProse =
    connector === "ដោយ" ||
    connector === "Since" ||
    connector === "តាម" ||
    connector === "From";

  if (!prose) {
    return connector.endsWith(":") ? connector : `${connector}:`;
  }

  if (noColonWithProse) {
    return `${connector} ${prose}`;
  }

  const withColon = connector.endsWith(":") ? connector : `${connector}:`;
  return `${withColon} ${prose}`;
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
  return combinedLatex.includes("\\approx") ? approxHints : [];
}

function extractRootDiscussionCases(
  res: StudyTaskResult
): { paramName: string; cases: RootDiscussionCase[] } | null {
  if (res.type !== "root_discussion" || !res.data) return null;
  const rawCases = res.data.cases;
  if (!Array.isArray(rawCases) || rawCases.length === 0) return null;

  const cases: RootDiscussionCase[] = [];
  for (const item of rawCases) {
    if (
      item &&
      typeof item === "object" &&
      typeof (item as Record<string, unknown>).condition_latex === "string" &&
      typeof (item as Record<string, unknown>).description_km === "string"
    ) {
      const rec = item as Record<string, unknown>;
      cases.push({
        condition_latex: String(rec.condition_latex),
        condition_latex_en:
          typeof rec.condition_latex_en === "string"
            ? rec.condition_latex_en
            : undefined,
        root_count:
          rec.root_count === "inf" ? "inf" : Number(rec.root_count ?? 0),
        description_km: String(rec.description_km),
        description_en:
          typeof rec.description_en === "string"
            ? rec.description_en
            : String(rec.description_km),
      });
    }
  }
  if (cases.length === 0) return null;
  const paramName =
    typeof res.data.param_name === "string" && res.data.param_name.trim()
      ? res.data.param_name.trim()
      : "k";
  return { paramName, cases };
}

export function SolutionCards({
  results,
  language,
  hints = [],
  hideHeader = false,
}: SolutionCardsProps) {
  const t = UI_STRINGS[language];

  return (
    <section className="flex flex-col">
      {/* Clean Textbook Section Heading (no pill badges) */}
      {!hideHeader && (
        <div className="flex items-baseline justify-between gap-2 border-b border-[var(--fh-border)] pb-2.5">
          <h2 className="khmer-safe text-base font-bold tracking-tight text-[var(--fh-text)]">
            {t.fsSolutionHeading}
          </h2>
          <span className="khmer-safe inline-flex items-center gap-1 text-xs font-medium text-[#059669] dark:text-[#10B981]">
            <svg
              className="h-3.5 w-3.5 shrink-0"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M20 6 9 17l-5-5" />
            </svg>
            <span>{t.sympyVerified}</span>
          </span>
        </div>
      )}

      {/* Boxless MOF 2026 Textbook Solution Steps separated by subtle 1px dividers */}
      <ol className="flex flex-col divide-y divide-[var(--fh-border)]">
        {results.map((res, idx) => {
          const rawLabel = res.label.trim() || `${idx + 1}`;
          const prevRawLabel =
            idx > 0 ? results[idx - 1].label.trim() || `${idx}` : "";
          const isContinuationLabel =
            idx > 0 && rawLabel.length > 0 && rawLabel === prevRawLabel;
          const stepNumberLabel = formatTextbookNumber(
            rawLabel,
            isContinuationLabel,
            t.fsContinuationShort
          );

          const rawSummary =
            language === "km"
              ? res.summary_km || res.summary_en
              : res.summary_en || res.summary_km;
          const summaryTitle = rawSummary.replace(/^[•·▸▪\-]\s*/, "").trim();

          const conclusionLines = splitEquationLines(res.final_latex);
          const hasNonEmptyConclusion =
            conclusionLines.length > 0 && res.final_latex.trim() !== "\\emptyset";

          // Lift trailing `ដូចនេះ` step prose so it joins the boxed `ដូចនេះ:` line without duplication
          let conclusionProse = "";
          const filteredSteps = res.steps.filter((step, sIdx) => {
            const isLast = sIdx === res.steps.length - 1;
            const isThereforeStep = step.connector_km === "ដូចនេះ";

            if (isLast && isThereforeStep && hasNonEmptyConclusion) {
              conclusionProse =
                language === "en"
                  ? step.text_en || step.text_km
                  : step.text_km;
              return false;
            }

            // Also deduplicate intermediate bare `ដូចនេះ` steps (e.g. multiple tangent lines)
            if (
              isThereforeStep &&
              !step.text_km.trim() &&
              !step.text_en.trim() &&
              hasNonEmptyConclusion &&
              conclusionLines.some(
                (cl) =>
                  normalizeLatexForCompare(cl) ===
                  normalizeLatexForCompare(step.latex)
              )
            ) {
              return false;
            }

            return true;
          });

          const groupedBlocks = groupStepsForTextbook(filteredSteps, language);
          const alignedConclusionLatex = buildAlignedMathBlock(conclusionLines);
          const rootDiscussion = extractRootDiscussionCases(res);

          const relevantApproxHints = getRelevantApproxHints(res, hints);
          const approxNoteLatex =
            relevantApproxHints.length > 0
              ? relevantApproxHints
                  .map((h) => `${h.exprLatex} \\approx ${h.value}`)
                  .join(",\\; ")
              : "";

          return (
            <li key={`${res.id}-${idx}`} className="py-5 first:pt-4">
              {/* Plain Bold Step Number + Clean Sub-part Heading (no duplicate bullet dot) */}
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                  {stepNumberLabel}
                </span>
                <h3 className="khmer-safe min-w-0 flex-1 break-words text-sm font-bold text-[var(--fh-text)]">
                  {summaryTitle || res.type}
                </h3>
              </div>

              {/* Quiet Inline Notice for `unsupported` or `needs_manual` */}
              {res.status !== "solved" ? (
                <div className="mt-2.5 pl-4">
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
                <div className="mt-3 flex flex-col gap-3">
                  {/* Classroom Connectors & Aligned Vertically Stacked KaTeX Equations */}
                  {groupedBlocks.length > 0 && (
                    <div className="flex flex-col gap-2.5">
                      {groupedBlocks.map((block, bIdx) => {
                        if (block.kind === "if_then" && block.ifThenParts) {
                          const [lhs, rhs] = block.ifThenParts;
                          return (
                            <div
                              key={bIdx}
                              className="khmer-safe flex flex-wrap items-baseline gap-x-2 gap-y-1 text-sm text-[var(--fh-text)]"
                            >
                              <span className="font-medium text-[var(--fh-text)]">
                                {block.connector}
                              </span>
                              <span className="overflow-x-auto no-scrollbar">
                                <MathDisplay
                                  latex={lhs}
                                  className="whitespace-nowrap"
                                />
                              </span>
                              <span className="font-medium text-[var(--fh-text)]">
                                {block.prose}
                              </span>
                              <span className="overflow-x-auto no-scrollbar">
                                <MathDisplay
                                  latex={rhs}
                                  className="whitespace-nowrap"
                                />
                              </span>
                            </div>
                          );
                        }

                        if (block.kind === "for_clause" && block.lines[0]) {
                          return (
                            <div
                              key={bIdx}
                              className="khmer-safe flex flex-wrap items-baseline gap-x-2 gap-y-1 text-sm text-[var(--fh-text)]"
                            >
                              <span className="font-medium text-[var(--fh-text)]">
                                {block.connector}
                              </span>
                              <span className="overflow-x-auto no-scrollbar">
                                <MathDisplay
                                  latex={block.lines[0]}
                                  className="whitespace-nowrap"
                                />
                              </span>
                              <span className="text-[var(--fh-text)]">
                                {block.prose}
                              </span>
                            </div>
                          );
                        }

                        const headingText = formatConnectorHeading(
                          block.connector,
                          block.prose
                        );
                        const alignedBlockLatex = buildAlignedMathBlock(
                          block.lines
                        );

                        return (
                          <div key={bIdx} className="flex flex-col gap-1">
                            {headingText && (
                              <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                                {headingText}
                              </p>
                            )}

                            {alignedBlockLatex ? (
                              <div className="overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 pl-4 text-sm text-[var(--fh-text)]">
                                <MathDisplay
                                  latex={alignedBlockLatex}
                                  className="inline-block whitespace-nowrap"
                                />
                              </div>
                            ) : (
                              block.lines.length > 0 && (
                                <div className="flex flex-col gap-1 pl-4">
                                  {block.lines.map((lineLatex, lIdx) => (
                                    <div
                                      key={lIdx}
                                      className="overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 text-sm text-[var(--fh-text)]"
                                    >
                                      <MathDisplay
                                        latex={lineLatex}
                                        className="inline-block whitespace-nowrap"
                                      />
                                    </div>
                                  ))}
                                </div>
                              )
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Classic Single-Line Textbook Variation Table */}
                  {res.variation_table && (
                    <VariationTable
                      data={res.variation_table}
                      language={language}
                    />
                  )}

                  {/* Structured MoEYS f(x) = k Root Discussion Table (zero overflow at 375px) */}
                  {rootDiscussion && (
                    <div className="mt-1 flex flex-col gap-2">
                      <span className="khmer-safe text-sm font-bold text-[var(--fh-text)]">
                        {t.fsThereforeLabel}:
                      </span>
                      <div className="w-full overflow-x-auto no-scrollbar rounded-[2px] border border-[var(--fh-border)] bg-[var(--fh-surface)]">
                        <table className="w-full border-collapse text-left text-sm text-[var(--fh-text)]">
                          <thead>
                            <tr className="border-b border-[var(--fh-border)] bg-[var(--fh-elevated)]">
                              <th className="khmer-safe border-r border-[var(--fh-border)] px-3 py-2 text-xs font-bold text-[var(--fh-text)]">
                                {t.fsRootTableParamCol}{" "}
                                <MathDisplay latex={rootDiscussion.paramName} />
                              </th>
                              <th className="khmer-safe px-3 py-2 text-xs font-bold text-[var(--fh-text)]">
                                {t.fsRootTableCountCol}
                              </th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[var(--fh-border)]">
                            {rootDiscussion.cases.map((c, cIdx) => {
                              const condLatex =
                                language === "en" && c.condition_latex_en
                                  ? c.condition_latex_en
                                  : c.condition_latex;
                              const descText =
                                language === "en"
                                  ? c.description_en
                                  : c.description_km;
                              return (
                                <tr key={cIdx}>
                                  <td className="border-r border-[var(--fh-border)] px-3 py-2 align-middle">
                                    <div className="max-w-[165px] overflow-x-auto overflow-y-hidden no-scrollbar sm:max-w-none">
                                      <MathDisplay
                                        latex={condLatex}
                                        className="inline-block whitespace-nowrap"
                                      />
                                    </div>
                                  </td>
                                  <td className="khmer-safe break-words px-3 py-2 align-middle text-xs font-medium text-[var(--fh-text)] sm:text-sm">
                                    {descText}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* Conclusion: Plain-Text `ដូចនេះ:` + Sharp 1px Rectangular Box Framing ONLY the Final Answer */}
                  {!rootDiscussion && hasNonEmptyConclusion && (
                    <div className="mt-1 flex flex-col gap-1.5">
                      <div className="flex flex-wrap items-center gap-x-2.5 gap-y-2">
                        <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                          {t.fsThereforeLabel}:
                        </span>

                        {conclusionProse && (
                          <span className="khmer-safe text-sm text-[var(--fh-text)]">
                            {conclusionProse}
                          </span>
                        )}

                        <div className="max-w-full overflow-x-auto overflow-y-hidden no-scrollbar rounded-[2px] border border-[var(--fh-text)] px-3 py-1.5 text-sm font-bold text-[var(--fh-text)]">
                          {alignedConclusionLatex ? (
                            <MathDisplay
                              latex={alignedConclusionLatex}
                              className="inline-block whitespace-nowrap"
                            />
                          ) : (
                            <div className="flex flex-col gap-1">
                              {conclusionLines.map((lineLatex, lIdx) => (
                                <MathDisplay
                                  key={lIdx}
                                  latex={lineLatex}
                                  className="inline-block whitespace-nowrap"
                                />
                              ))}
                            </div>
                          )}
                        </div>
                      </div>

                      {approxNoteLatex && (
                        <p className="khmer-safe text-xs font-normal text-[var(--fh-muted)]">
                          ({t.fsApproxNotePrefix}{" "}
                          <MathDisplay latex={approxNoteLatex} />)
                        </p>
                      )}
                    </div>
                  )}

                  {!hasNonEmptyConclusion && approxNoteLatex && (
                    <p className="khmer-safe text-xs font-normal text-[var(--fh-muted)]">
                      ({t.fsApproxNotePrefix}{" "}
                      <MathDisplay latex={approxNoteLatex} />)
                    </p>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
