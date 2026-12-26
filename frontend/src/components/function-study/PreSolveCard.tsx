"use client";

import type { RefObject } from "react";
import type { Language } from "@/types/solver";
import type {
  BuilderHintItem,
  BuilderTaskItem,
  CanonicalTaskType,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import {
  VisualMathField,
  type VisualMathFieldHandle,
} from "@/components/function-study/VisualMathField";

interface PreSolveCardProps {
  language: Language;
  primaryFnName?: string;
  auxFnName?: string;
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
  /** When true (Manual tab), omit duplicate f(x)/g(x)/domain/hints inputs already shown above. */
  hideFunctionEditor?: boolean;
  ocrReviewNotice?: boolean;
  ocrWarnings?: string[];
  primaryFieldRef?: RefObject<VisualMathFieldHandle | null>;
  auxFieldRef?: RefObject<VisualMathFieldHandle | null>;
  domainInputRef?: RefObject<HTMLInputElement | null>;
  isPrimaryActive?: boolean;
  isAuxActive?: boolean;
  isDomainActive?: boolean;
  onActivatePrimaryFn?: () => void;
  onActivateAuxFn?: () => void;
  onActivateDomain?: () => void;
  onCloseDock?: () => void;
}

function summarizeTaskParams(task: BuilderTaskItem): string {
  const p = task.params;
  if (task.type === "root_discussion") {
    const param =
      typeof p.param_name === "string" && p.param_name.trim()
        ? p.param_name.trim()
        : "k";
    return `${task.target_fn}(x) = ${param}`;
  }
  if (task.type === "symmetry") {
    const aStr = p.a !== undefined ? String(p.a) : "0";
    if (p.mode === "axis") {
      return `x = ${aStr}`;
    }
    const bStr = p.b !== undefined ? String(p.b) : "0";
    return aStr === "0" && bStr === "0" ? "O(0, 0)" : `I(${aStr}, ${bStr})`;
  }
  if (task.type === "tangent_condition") {
    if (p.relation === "parallel" && typeof p.line_expr === "string" && p.line_expr) {
      return `∥ ${p.line_expr}`;
    }
    if (p.relation === "perpendicular" && typeof p.line_expr === "string" && p.line_expr) {
      return `⊥ ${p.line_expr}`;
    }
    if (p.slope !== undefined && String(p.slope).trim()) {
      return `m = ${String(p.slope)}`;
    }
  }
  if (typeof p.reference_expr === "string" && p.reference_expr) {
    return p.reference_expr;
  }
  if (typeof p.expr_latex === "string" && p.expr_latex) {
    return p.expr_latex;
  }
  if (typeof p.target_latex === "string" && p.target_latex) {
    return p.target_latex;
  }
  if (typeof p.target_fn_ref === "string" && p.target_fn_ref) {
    return `= ${p.target_fn_ref}(x)`;
  }
  if (typeof p.compare_fn === "string" && p.compare_fn) {
    return `vs ${p.compare_fn}(x)`;
  }
  if (p.a !== undefined && p.b !== undefined) {
    const linePart =
      typeof p.line_latex === "string" && p.line_latex
        ? `, ${p.line_latex}`
        : "";
    return `[${String(p.a)}, ${String(p.b)}]${linePart}`;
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
  if (Array.isArray(p.points) && p.points.length > 0) {
    return p.points.map(String).join(", ");
  }
  return "";
}

const KHMER_CHAR_RE = /[\u1780-\u17FF]/;

export function PreSolveCard({
  language,
  primaryFnName = "f",
  auxFnName = "g",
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
  hideFunctionEditor = false,
  ocrReviewNotice = false,
  ocrWarnings = [],
  primaryFieldRef,
  auxFieldRef,
  domainInputRef,
  isPrimaryActive = false,
  isAuxActive = false,
  isDomainActive = false,
  onActivatePrimaryFn,
  onActivateAuxFn,
  onActivateDomain,
  onCloseDock,
}: PreSolveCardProps) {
  const t = UI_STRINGS[language];
  const activeTaskCount = tasks.filter((item) => item.enabled).length;
  const customEnabledTasks = tasks.filter((item) => item.enabled && !item.isCore);
  const trimmedPrimary = primaryLatex.trim();
  const trimmedAux = auxLatex.trim();
  const hasPrimary = trimmedPrimary.length > 0;
  const hasAuxValue = hasAuxiliary && trimmedAux.length > 0;
  const isSolveDisabled = isSolving || !hasPrimary;

  // Never leak raw English OCR warnings into Khmer mode
  const localizedWarnings = Array.from(
    new Set(
      ocrWarnings.map((w) =>
        language === "km" && !KHMER_CHAR_RE.test(w)
          ? t.fsScanWarningFallback
          : w
      )
    )
  );

  function getTaskName(type: string): string {
    const key = type as CanonicalTaskType;
    return t.fsTaskLabels[key] ?? type;
  }

  return (
    <section className="rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
      {/* Header Row: Review Title + Clean Inline Plain-Text Counts + Edit Button */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 flex-wrap items-baseline gap-x-2 gap-y-0.5">
          <h2 className="khmer-safe text-sm font-bold leading-normal tracking-tight text-[var(--fh-text)]">
            {t.fsPreSolveTitle}
          </h2>
          <span className="khmer-safe text-xs font-normal leading-normal text-[var(--fh-muted)]">
            {activeTaskCount} {t.fsActivePartsUnit}
            {hints.length > 0 && ` · ${hints.length} ${t.fsActiveHintsUnit}`}
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleExpand}
          aria-expanded={isExpanded}
          className="khmer-safe inline-flex min-h-[40px] shrink-0 items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3.5 py-1.5 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
        >
          <span>{isExpanded ? t.fsDoneButton : t.fsEditButton}</span>
        </button>
      </div>

      {/* Collapsed Summary: Extracted Functions, Domain & Detected Questions (Scan mode) */}
      {!isExpanded && !hideFunctionEditor && (hasPrimary || hasAuxValue) && (
        <div className="mt-2.5 flex flex-col gap-2">
          {hasPrimary && (
            <div className="overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-sm text-[var(--fh-text)]">
              <MathDisplay
                latex={`${primaryFnName}(x) = ${trimmedPrimary}`}
                className="whitespace-nowrap"
              />
            </div>
          )}

          {primaryDomain.trim().length > 0 && (
            <div className="flex items-baseline gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-1.5 text-xs text-[var(--fh-text)]">
              <span className="khmer-safe shrink-0 font-semibold leading-normal text-[var(--fh-muted)]">
                {language === "km" ? "ដែនកំណត់:" : "Domain:"}
              </span>
              <span className="min-w-0 truncate font-mono text-xs text-[var(--fh-text)]">
                {primaryDomain.trim()}
              </span>
            </div>
          )}

          {hasAuxValue && (
            <div className="overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-sm text-[var(--fh-text)]">
              <MathDisplay
                latex={`${auxFnName}(x) = ${trimmedAux}`}
                className="whitespace-nowrap"
              />
            </div>
          )}

          {activeTaskCount > 0 && (
            <ul className="flex flex-col gap-1 border-t border-[var(--fh-border)] pt-2">
              {tasks
                .filter((item) => item.enabled)
                .map((task) => {
                  const paramSummary = summarizeTaskParams(task);
                  return (
                    <li
                      key={task.id}
                      className="flex items-baseline justify-between gap-2 text-xs text-[var(--fh-text)]"
                    >
                      <span className="khmer-safe min-w-0 truncate leading-normal">
                        <strong className="mr-1.5 font-bold">{task.label}</strong>
                        <span>{getTaskName(task.type)}</span>
                      </span>
                      {paramSummary && (
                        <span className="max-w-[140px] shrink-0 truncate font-mono text-[11px] text-[var(--fh-muted)]">
                          {paramSummary}
                        </span>
                      )}
                    </li>
                  );
                })}
            </ul>
          )}
        </div>
      )}

      {/* Collapsed Custom Parts Summary (Manual mode — shows added non-core questions at a glance) */}
      {!isExpanded && hideFunctionEditor && customEnabledTasks.length > 0 && (
        <ul className="mt-2.5 flex flex-col gap-1 border-t border-[var(--fh-border)] pt-2">
          {customEnabledTasks.map((task) => {
            const paramSummary = summarizeTaskParams(task);
            return (
              <li
                key={task.id}
                className="flex items-baseline justify-between gap-2 text-xs text-[var(--fh-text)]"
              >
                <span className="khmer-safe min-w-0 truncate leading-normal">
                  <strong className="mr-1.5 font-bold">{task.label}</strong>
                  <span>{getTaskName(task.type)}</span>
                </span>
                {paramSummary && (
                  <span className="max-w-[140px] shrink-0 truncate font-mono text-[11px] text-[var(--fh-muted)]">
                    {paramSummary}
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {/* Subtle Flat OCR Review Notice (shown when confidence is low or warnings exist) */}
      {(ocrReviewNotice || localizedWarnings.length > 0) && (
        <div
          role="status"
          className="mt-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-2.5"
        >
          <p className="khmer-safe text-xs font-medium leading-normal text-[var(--fh-text)]">
            {t.fsScanLowConfidenceNotice}
          </p>
          {localizedWarnings.length > 0 && (
            <ul className="mt-1.5 flex flex-col gap-1 border-t border-[var(--fh-border)]/70 pt-1.5">
              {localizedWarnings.map((warning, idx) => (
                <li
                  key={idx}
                  className="khmer-safe break-words text-[11px] leading-normal text-[var(--fh-muted)]"
                >
                  • {warning}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Expanded Inline Visual Editor (Scan mode: full editor; Manual mode: focused task checklist) */}
      {isExpanded && (
        <div className="mt-2.5 flex flex-col gap-2.5 border-t border-[var(--fh-border)] pt-2.5">
          {!hideFunctionEditor && (
            <>
              {/* Unified Visual Math Inputs + Quick-Domain Input */}
              <div className="flex flex-col gap-2">
                <VisualMathField
                  ref={primaryFieldRef}
                  prefixLatex={`${primaryFnName}(x) =`}
                  value={primaryLatex}
                  placeholder={t.fsPrimaryFnPlaceholder}
                  ariaLabel={`${primaryFnName}(x)`}
                  isActive={isPrimaryActive}
                  onChange={onPrimaryLatexChange}
                  onActivate={onActivatePrimaryFn}
                  onSubmit={onCloseDock}
                />

                <input
                  ref={domainInputRef}
                  type="text"
                  value={primaryDomain}
                  onChange={(e) => onPrimaryDomainChange(e.target.value)}
                  onFocus={() => onActivateDomain?.()}
                  onClick={() => onActivateDomain?.()}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      onCloseDock?.();
                    }
                  }}
                  placeholder={t.fsDomainPlaceholder}
                  aria-label={t.fsDomainOptionalLabel}
                  className={`khmer-safe min-h-[42px] w-full rounded-xl border bg-[var(--fh-canvas)] px-3 py-2 text-xs leading-normal text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:outline-none ${
                    isDomainActive
                      ? "border-[#0075ff] dark:border-[#ffffff]"
                      : "border-[var(--fh-border)] focus:border-[#0075ff] dark:focus:border-[#ffffff]"
                  }`}
                />

                {hasAuxiliary && (
                  <VisualMathField
                    ref={auxFieldRef}
                    prefixLatex={`${auxFnName}(x) =`}
                    value={auxLatex}
                    placeholder={t.fsAuxFnPlaceholder}
                    ariaLabel={`${auxFnName}(x)`}
                    isActive={isAuxActive}
                    onChange={onAuxLatexChange}
                    onActivate={onActivateAuxFn}
                    onSubmit={onCloseDock}
                  />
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
            </>
          )}

          {/* Ordered Sub-question Checklist */}
          <ul className="flex flex-col divide-y divide-[var(--fh-border)]/70 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)]">
            {tasks.map((task) => {
              const paramSummary = summarizeTaskParams(task);
              return (
                <li
                  key={task.id}
                  className="flex items-center justify-between gap-2 px-2.5 py-1.5"
                >
                  <label className="flex min-h-[40px] min-w-0 flex-1 cursor-pointer items-center gap-2">
                    <input
                      type="checkbox"
                      checked={task.enabled}
                      onChange={() => onToggleTask(task.id)}
                      className="h-4 w-4 shrink-0 accent-[#0075ff] dark:accent-[#ffffff]"
                    />
                    <span className="khmer-safe shrink-0 text-xs font-bold leading-normal text-[var(--fh-text)]">
                      {task.label}
                    </span>
                    <div className="min-w-0 flex-1">
                      <span className="khmer-safe block truncate text-xs font-semibold leading-normal text-[var(--fh-text)]">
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
                    <span className="text-[11px] font-semibold text-[var(--fh-muted)]">
                      {task.target_fn}(x)
                    </span>
                    <button
                      type="button"
                      onClick={() => onDeleteTask(task.id)}
                      aria-label={`Delete ${task.label}`}
                      className="flex h-9 w-9 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 dark:hover:text-red-400"
                    >
                      ✕
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>

          {/* Add Part Button inside Expanded Review Card */}
          <button
            type="button"
            onClick={onOpenAddPart}
            className="khmer-safe min-h-[42px] w-full rounded-xl border border-dashed border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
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
        className="khmer-safe mt-3 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-[var(--fh-cta-bg)] px-4 py-2 text-sm font-bold leading-normal text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:opacity-50"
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
