"use client";

import type { Language } from "@/types/solver";
import type {
  BuilderHintItem,
  BuilderTaskItem,
  CanonicalTaskType,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

interface PreSolveCardProps {
  language: Language;
  isExpanded: boolean;
  onToggleExpand: () => void;
  primaryLatex: string;
  onPrimaryLatexChange: (val: string) => void;
  primaryDomain: string;
  onPrimaryDomainChange: (val: string) => void;
  hasAuxiliary: boolean;
  auxLatex: string;
  onAuxLatexChange: (val: string) => void;
  hints: BuilderHintItem[];
  onRemoveHint: (id: string) => void;
  tasks: BuilderTaskItem[];
  onToggleTask: (id: string) => void;
  onDeleteTask: (id: string) => void;
  onOpenAddPart: () => void;
  onSolve: () => void;
  isSolving: boolean;
  ocrReviewNotice?: boolean;
  ocrWarnings?: string[];
}

function summarizeTaskParams(task: BuilderTaskItem): string {
  const p = task.params;
  if (typeof p.target_latex === "string" && p.target_latex) {
    return p.target_latex;
  }
  if (typeof p.target_fn_ref === "string" && p.target_fn_ref) {
    return `= ${p.target_fn_ref}(x)`;
  }
  if (typeof p.compare_fn === "string" && p.compare_fn) {
    return `vs ${p.compare_fn}(x)`;
  }
  if (typeof p.line_latex === "string" && p.line_latex) {
    return p.line_latex;
  }
  if (p.mode === "at_x" && p.x0 !== undefined) {
    return `x₀ = ${String(p.x0)}`;
  }
  if (p.mode === "parallel_to" && p.slope !== undefined) {
    return `m = ${String(p.slope)}`;
  }
  if (p.a !== undefined && p.b !== undefined) {
    return `[${String(p.a)}, ${String(p.b)}]`;
  }
  if (Array.isArray(p.points) && p.points.length > 0) {
    return p.points.map(String).join(", ");
  }
  return "";
}

export function PreSolveCard({
  language,
  isExpanded,
  onToggleExpand,
  primaryLatex,
  onPrimaryLatexChange,
  primaryDomain,
  onPrimaryDomainChange,
  hasAuxiliary,
  auxLatex,
  onAuxLatexChange,
  hints,
  onRemoveHint,
  tasks,
  onToggleTask,
  onDeleteTask,
  onOpenAddPart,
  onSolve,
  isSolving,
  ocrReviewNotice = false,
  ocrWarnings = [],
}: PreSolveCardProps) {
  const t = UI_STRINGS[language];
  const activeTaskCount = tasks.filter((item) => item.enabled).length;
  const trimmedPrimary = primaryLatex.trim();
  const trimmedAux = auxLatex.trim();
  const hasPrimary = trimmedPrimary.length > 0;
  const hasAuxValue = hasAuxiliary && trimmedAux.length > 0;
  const isSolveDisabled = isSolving || !hasPrimary;

  function getTaskName(type: string): string {
    const key = type as CanonicalTaskType;
    return t.fsTaskLabels[key] ?? type;
  }

  return (
    <section className="rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-4">
      {/* Header Row: Strict Title `Pre-solve` + Compact `Edit` / `កែសម្រួល` Button */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <h2 className="text-sm font-bold tracking-tight text-[var(--fh-text)]">
            {t.fsPreSolveTitle}
          </h2>
          <span className="khmer-safe inline-flex items-center rounded-md border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 py-0.5 text-[11px] font-semibold text-[var(--fh-muted)]">
            {activeTaskCount} {t.fsActivePartsUnit}
          </span>
          {hints.length > 0 && (
            <span className="khmer-safe inline-flex items-center rounded-md border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 py-0.5 text-[11px] font-semibold text-[var(--fh-muted)]">
              {hints.length} {t.fsActiveHintsUnit}
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={onToggleExpand}
          aria-expanded={isExpanded}
          className="khmer-safe inline-flex min-h-[44px] shrink-0 items-center gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3.5 text-xs font-semibold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)] sm:min-h-[38px]"
        >
          <span>{isExpanded ? t.fsDoneButton : t.fsEditButton}</span>
        </button>
      </div>

      {/* Collapsed Summary: Active KaTeX Functions (only shown when non-empty) */}
      {!isExpanded && (hasPrimary || hasAuxValue) && (
        <div className="mt-3 flex flex-col gap-2">
          {hasPrimary && (
            <div className="overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2.5 text-sm text-[var(--fh-text)]">
              <MathDisplay
                latex={`f(x) = ${trimmedPrimary}`}
                className="whitespace-nowrap"
              />
            </div>
          )}

          {hasAuxValue && (
            <div className="overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-sm text-[var(--fh-text)]">
              <MathDisplay
                latex={`g(x) = ${trimmedAux}`}
                className="whitespace-nowrap"
              />
            </div>
          )}
        </div>
      )}

      {/* Subtle Flat OCR Review Notice (shown when confidence is low or warnings exist) */}
      {(ocrReviewNotice || ocrWarnings.length > 0) && (
        <div
          role="status"
          className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-2.5"
        >
          <p className="khmer-safe text-xs font-medium text-[var(--fh-text)]">
            {t.fsScanLowConfidenceNotice}
          </p>
          {ocrWarnings.length > 0 && (
            <ul className="mt-1.5 flex flex-col gap-1 border-t border-[var(--fh-border)]/70 pt-1.5">
              {ocrWarnings.map((warning, idx) => (
                <li
                  key={idx}
                  className="break-words text-[11px] text-[var(--fh-muted)]"
                >
                  • {warning}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Expanded Inline Editor */}
      {isExpanded && (
        <div className="mt-3 flex flex-col gap-3 border-t border-[var(--fh-border)] pt-3">
          {/* Inline Function LaTeX Inputs */}
          <div className="flex flex-col gap-2">
            <label className="flex items-center gap-2 text-xs font-bold text-[var(--fh-muted)]">
              <MathDisplay latex="f(x) =" />
              <input
                type="text"
                value={primaryLatex}
                onChange={(e) => onPrimaryLatexChange(e.target.value)}
                placeholder={t.fsPrimaryFnPlaceholder}
                aria-label="f(x)"
                className="min-h-[44px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] placeholder:font-sans placeholder:text-xs placeholder:text-[var(--fh-muted)]/70 focus:border-[var(--fh-cta-bg)] focus:outline-none"
              />
            </label>

            <input
              type="text"
              value={primaryDomain}
              onChange={(e) => onPrimaryDomainChange(e.target.value)}
              placeholder={t.fsDomainPlaceholder}
              aria-label={t.fsDomainOptionalLabel}
              className="khmer-safe min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:border-[var(--fh-cta-bg)] focus:outline-none"
            />

            {hasAuxiliary && (
              <label className="flex items-center gap-2 text-xs font-bold text-[var(--fh-muted)]">
                <MathDisplay latex="g(x) =" />
                <input
                  type="text"
                  value={auxLatex}
                  onChange={(e) => onAuxLatexChange(e.target.value)}
                  placeholder={t.fsAuxFnPlaceholder}
                  aria-label="g(x)"
                  className="min-h-[44px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] placeholder:font-sans placeholder:text-xs placeholder:text-[var(--fh-muted)]/70 focus:border-[var(--fh-cta-bg)] focus:outline-none"
                />
              </label>
            )}
          </div>

          {/* Active Hints List (removable) */}
          {hints.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {hints.map((hint) => (
                <span
                  key={hint.id}
                  className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-xs text-[var(--fh-text)]"
                >
                  <span className="max-w-[180px] truncate font-mono text-[11px]">
                    {hint.expr_latex || hint.text_km || hint.kind}
                  </span>
                  <button
                    type="button"
                    onClick={() => onRemoveHint(hint.id)}
                    aria-label="Remove hint"
                    className="flex h-6 w-6 items-center justify-center rounded-md text-[var(--fh-muted)] hover:bg-[var(--fh-surface)] hover:text-[var(--fh-text)]"
                  >
                    ✕
                  </button>
                </span>
              ))}
            </div>
          )}

          {/* Ordered Sub-question Checklist */}
          <ul className="flex flex-col gap-1.5">
            {tasks.map((task) => {
              const paramSummary = summarizeTaskParams(task);
              return (
                <li
                  key={task.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2.5 py-1.5"
                >
                  <label className="flex min-h-[38px] min-w-0 flex-1 cursor-pointer items-center gap-2">
                    <input
                      type="checkbox"
                      checked={task.enabled}
                      onChange={() => onToggleTask(task.id)}
                      className="h-4 w-4 shrink-0 accent-[var(--fh-cta-bg)]"
                    />
                    <span className="khmer-safe shrink-0 rounded-md border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-1.5 py-0.5 text-[11px] font-bold text-[var(--fh-text)]">
                      {task.label}
                    </span>
                    <div className="min-w-0 flex-1">
                      <span className="khmer-safe block truncate text-xs font-semibold text-[var(--fh-text)]">
                        {getTaskName(task.type)}
                      </span>
                      {paramSummary && (
                        <span className="block truncate font-mono text-[11px] text-[var(--fh-muted)]">
                          {paramSummary}
                        </span>
                      )}
                    </div>
                  </label>

                  <div className="flex shrink-0 items-center gap-1">
                    <span className="rounded-md border border-[var(--fh-border)] bg-[var(--fh-surface)] px-1.5 py-0.5 text-[11px] font-semibold text-[var(--fh-muted)]">
                      {task.target_fn}
                    </span>
                    <button
                      type="button"
                      onClick={() => onDeleteTask(task.id)}
                      aria-label={`Delete ${task.label}`}
                      className="flex h-8 w-8 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 dark:hover:text-red-400"
                    >
                      ✕
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>

          {/* Add Part Button inside Expanded Pre-solve */}
          <button
            type="button"
            onClick={onOpenAddPart}
            className="khmer-safe min-h-[44px] w-full rounded-xl border border-dashed border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs font-semibold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)]"
          >
            {t.fsAddPartButton}
          </button>
        </div>
      )}

      {/* Primary Solid Solve CTA */}
      <button
        type="button"
        disabled={isSolveDisabled}
        onClick={onSolve}
        className="khmer-safe mt-3.5 flex min-h-[46px] w-full items-center justify-center gap-2 rounded-xl bg-[var(--fh-cta-bg)] px-4 text-sm font-bold text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:opacity-50"
      >
        {isSolving ? (
          <>
            <span
              aria-hidden="true"
              className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"
            />
            <span>{t.fsSolvingButton}</span>
          </>
        ) : (
          <span>{t.fsSolveButton}</span>
        )}
      </button>
    </section>
  );
}
