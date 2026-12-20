"use client";

import { forwardRef, useImperativeHandle, useMemo, useState } from "react";
import type { Language } from "@/types/solver";
import type {
  BuilderHintItem,
  BuilderTaskItem,
  CanonicalTaskType,
  FunctionStudyRequest,
  FunctionStudyResponse,
  StudyHintKind,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { solveFunctionStudy } from "@/lib/api";
import { MathDisplay } from "@/components/MathDisplay";
import { PreSolveCard } from "@/components/function-study/PreSolveCard";
import { AddPartSheet } from "@/components/function-study/AddPartSheet";
import { SolutionCards } from "@/components/function-study/SolutionCards";
import { FunctionGraph } from "@/components/function-study/FunctionGraph";

export interface FunctionStudyWorkspaceHandle {
  insertLatex: (latex: string) => void;
}

interface FunctionStudyWorkspaceProps {
  language: Language;
}

type EntryTab = "manual" | "scan";

const KHMER_SUB_LABELS = [
  "1.ក",
  "1.ខ",
  "1.គ",
  "1.ឃ",
  "1.ង",
  "1.ច",
  "1.ឆ",
  "1.ជ",
  "1.ឈ",
  "1.ញ",
  "1.ដ",
  "1.ឋ",
  "1.ឌ",
  "1.ឍ",
  "1.ណ",
  "1.ត",
];

const CORE_TASK_DEFS: Array<{
  id: string;
  type: CanonicalTaskType;
  defaultLabel: string;
}> = [
  { id: "core-domain", type: "domain", defaultLabel: "1.ក" },
  { id: "core-limits", type: "limits", defaultLabel: "1.ខ" },
  { id: "core-asymptotes", type: "asymptotes", defaultLabel: "1.គ" },
  { id: "core-derivative", type: "derivative_verify", defaultLabel: "1.ឃ" },
  { id: "core-variation", type: "variation_table", defaultLabel: "1.ង" },
];

function createDefaultTasks(): BuilderTaskItem[] {
  return CORE_TASK_DEFS.map((def) => ({
    id: def.id,
    label: def.defaultLabel,
    target_fn: "f",
    type: def.type,
    params: {},
    enabled: true,
    isCore: true,
  }));
}

export const FunctionStudyWorkspace = forwardRef<
  FunctionStudyWorkspaceHandle,
  FunctionStudyWorkspaceProps
>(function FunctionStudyWorkspace({ language }, ref) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<EntryTab>("manual");
  const [showScanNotice, setShowScanNotice] = useState(false);

  // Function definitions
  const [primaryLatex, setPrimaryLatex] = useState("x^3 - 3x + 2");
  const [primaryDomain, setPrimaryDomain] = useState("");
  const [hasAuxiliary, setHasAuxiliary] = useState(false);
  const [auxLatex, setAuxLatex] = useState("");
  const [auxDomain, setAuxDomain] = useState("");

  // Optional hints editor
  const [hintsOpen, setHintsOpen] = useState(false);
  const [hints, setHints] = useState<BuilderHintItem[]>([]);
  const [draftHintKind, setDraftHintKind] =
    useState<StudyHintKind>("positive_expr");
  const [draftHintExpr, setDraftHintExpr] = useState("");
  const [draftHintTarget, setDraftHintTarget] = useState("");
  const [draftHintValue, setDraftHintValue] = useState("");
  const [draftHintNote, setDraftHintNote] = useState("");

  // Tasks + Pre-solve expansion + Add Part modal
  const [tasks, setTasks] = useState<BuilderTaskItem[]>(createDefaultTasks);
  const [isPreSolveExpanded, setIsPreSolveExpanded] = useState(false);
  const [isAddPartOpen, setIsAddPartOpen] = useState(false);

  // API state
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [response, setResponse] = useState<FunctionStudyResponse | null>(null);

  // Support inserting formulas from the Formula Hub while in Function Study mode
  useImperativeHandle(
    ref,
    () => ({
      insertLatex(latex: string) {
        setPrimaryLatex((prev) =>
          prev.trim() ? `${prev} ${latex}` : latex
        );
        setEntryTab("manual");
        setErrorMessage(null);
      },
    }),
    []
  );

  const nextSuggestedLabel = useMemo(() => {
    const used = new Set(tasks.map((item) => item.label));
    for (const candidate of KHMER_SUB_LABELS) {
      if (!used.has(candidate)) return candidate;
    }
    return `1.${tasks.length + 1}`;
  }, [tasks]);

  function handleToggleCoreTask(coreDef: (typeof CORE_TASK_DEFS)[number]) {
    setTasks((prev) => {
      const existing = prev.find((item) => item.id === coreDef.id);
      if (existing) {
        return prev.map((item) =>
          item.id === coreDef.id ? { ...item, enabled: !item.enabled } : item
        );
      }
      return [
        ...prev,
        {
          id: coreDef.id,
          label: coreDef.defaultLabel,
          target_fn: "f",
          type: coreDef.type,
          params: {},
          enabled: true,
          isCore: true,
        },
      ];
    });
  }

  function handleToggleTaskById(id: string) {
    setTasks((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, enabled: !item.enabled } : item
      )
    );
  }

  function handleDeleteTask(id: string) {
    setTasks((prev) => prev.filter((item) => item.id !== id));
  }

  function handleAddPart(newTask: BuilderTaskItem) {
    setTasks((prev) => [...prev, newTask]);
    setErrorMessage(null);
  }

  function handleAddHint() {
    const expr = draftHintExpr.trim();
    const target = draftHintTarget.trim();
    const note = draftHintNote.trim();
    const numVal =
      draftHintValue.trim() !== "" ? Number(draftHintValue.trim()) : null;

    if (draftHintKind === "raw_note" && !note) return;
    if (draftHintKind !== "raw_note" && !expr) return;
    if (
      (draftHintKind === "limit_given" || draftHintKind === "approx_value") &&
      (numVal === null || !Number.isFinite(numVal))
    ) {
      return;
    }

    const item: BuilderHintItem = {
      id: `hint-${Date.now()}`,
      kind: draftHintKind,
      expr_latex: expr || undefined,
      target_latex: target || undefined,
      value: numVal !== null && Number.isFinite(numVal) ? numVal : undefined,
      text_km: note || undefined,
    };

    setHints((prev) => [...prev.slice(0, 11), item]);
    setDraftHintExpr("");
    setDraftHintTarget("");
    setDraftHintValue("");
    setDraftHintNote("");
  }

  function handleRemoveHint(id: string) {
    setHints((prev) => prev.filter((h) => h.id !== id));
  }

  async function handleSolve() {
    const cleanPrimary = primaryLatex.trim();
    if (!cleanPrimary) {
      setErrorMessage(t.fsEmptyFunctionError);
      return;
    }

    const enabledTasks = tasks.filter((item) => item.enabled);
    if (enabledTasks.length === 0) {
      setErrorMessage(t.fsNoTasksSelected);
      return;
    }

    setErrorMessage(null);
    setIsSolving(true);

    const payload: FunctionStudyRequest = {
      primary_function: {
        name: "f",
        latex: cleanPrimary,
        domain_override: primaryDomain.trim() || null,
      },
      auxiliary_function:
        hasAuxiliary && auxLatex.trim()
          ? {
              name: "g",
              latex: auxLatex.trim(),
              domain_override: auxDomain.trim() || null,
            }
          : null,
      hints: hints.map((h) => ({
        kind: h.kind,
        expr_latex: h.expr_latex ?? null,
        target_latex: h.target_latex ?? null,
        value: h.value ?? null,
        text_km: h.text_km ?? null,
      })),
      tasks: enabledTasks.slice(0, 16).map((item) => ({
        id: item.id,
        label: item.label,
        target_fn:
          hasAuxiliary && auxLatex.trim() ? item.target_fn : "f",
        type: item.type,
        params: item.params,
      })),
    };

    const apiRes = await solveFunctionStudy(payload);
    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(
        language === "km" ? apiRes.messageKm : apiRes.messageEn
      );
      return;
    }

    setResponse(apiRes.data);
  }

  return (
    <div className="mx-auto grid w-full max-w-[440px] grid-cols-1 gap-4 lg:max-w-none lg:grid-cols-12 lg:items-start lg:gap-6">
      {/* Left Column: Entry Switcher + Manual Builder / Scan + Pre-solve */}
      <div className="flex flex-col gap-3.5 lg:col-span-5">
        {/* Clean 2-Tab Entry Switcher: Manual vs Scan Function Exercise */}
        <div
          role="tablist"
          aria-label="Function study input method"
          className="grid grid-cols-2 gap-1 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={entryTab === "manual"}
            onClick={() => {
              setEntryTab("manual");
              setShowScanNotice(false);
            }}
            className={`khmer-safe min-h-[44px] rounded-xl px-2.5 text-xs font-bold transition-colors sm:text-sm ${
              entryTab === "manual"
                ? "bg-[var(--fh-surface)] text-[var(--fh-text)] border border-[var(--fh-border)]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.fsManualTab}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={entryTab === "scan"}
            onClick={() => setEntryTab("scan")}
            className={`khmer-safe min-h-[44px] rounded-xl px-2.5 text-xs font-bold transition-colors sm:text-sm ${
              entryTab === "scan"
                ? "bg-[var(--fh-surface)] text-[var(--fh-text)] border border-[var(--fh-border)]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.fsScanTab}
          </button>
        </div>

        {/* SCAN TAB — Ultra-clean: Header Title + Primary Camera/Upload Button ONLY */}
        {entryTab === "scan" ? (
          <section className="rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-5">
            <h2 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
              {t.fsScanHeading}
            </h2>

            <button
              type="button"
              onClick={() => setShowScanNotice(true)}
              className="khmer-safe mt-4 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[var(--fh-cta-bg)] px-4 text-sm font-bold text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90"
            >
              <svg
                className="h-4 w-4 shrink-0"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
                <circle cx="12" cy="13" r="3" />
              </svg>
              <span>{t.fsScanPrimaryButton}</span>
            </button>

            {showScanNotice && (
              <div
                role="status"
                className="mt-3.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-3.5"
              >
                <p className="khmer-safe text-xs font-medium text-[var(--fh-text)]">
                  {t.fsScanPendingNotice}
                </p>
                <button
                  type="button"
                  onClick={() => {
                    setShowScanNotice(false);
                    setEntryTab("manual");
                  }}
                  className="khmer-safe mt-2.5 inline-flex min-h-[44px] items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] px-3.5 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)]"
                >
                  {t.fsSwitchToManualButton}
                </button>
              </div>
            )}
          </section>
        ) : (
          <>
            {/* MANUAL TAB: Function Inputs + Auxiliary g(x) + Hints + Core Chips */}
            <section className="flex flex-col gap-3.5 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-4">
              {/* Primary Function f(x) */}
              <div>
                <div className="flex items-center justify-between gap-2">
                  <label
                    htmlFor="fs-primary-fn"
                    className="khmer-safe flex items-center gap-1.5 text-xs font-bold text-[var(--fh-text)]"
                  >
                    <span>{t.fsPrimaryFnTitle}</span>
                    <MathDisplay latex="f(x)" />
                  </label>
                  {!hasAuxiliary && (
                    <button
                      type="button"
                      onClick={() => setHasAuxiliary(true)}
                      className="khmer-safe inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-[11px] font-semibold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)]"
                    >
                      <span>
                        {language === "km"
                          ? t.fsAuxFnAddButton
                          : "+ Auxiliary"}
                      </span>
                      <MathDisplay latex="g(x)" />
                    </button>
                  )}
                </div>

                <div className="mt-1.5 flex items-center gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 focus-within:border-[var(--fh-cta-bg)]">
                  <span className="shrink-0 text-sm font-semibold text-[var(--fh-muted)]">
                    <MathDisplay latex="f(x) =" />
                  </span>
                  <input
                    id="fs-primary-fn"
                    type="text"
                    value={primaryLatex}
                    onChange={(e) => {
                      setPrimaryLatex(e.target.value);
                      setErrorMessage(null);
                    }}
                    placeholder={t.fsPrimaryFnPlaceholder}
                    className="min-h-[44px] min-w-0 flex-1 bg-transparent font-mono text-sm text-[var(--fh-text)] placeholder:font-sans placeholder:text-xs placeholder:text-[var(--fh-muted)]/70 focus:outline-none"
                  />
                </div>

                {/* Live KaTeX Preview */}
                {primaryLatex.trim() && (
                  <div className="mt-2 overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/50 px-3 py-2 text-sm text-[var(--fh-text)]">
                    <MathDisplay
                      latex={`f(x) = ${primaryLatex.trim()}`}
                      className="whitespace-nowrap"
                    />
                  </div>
                )}

                {/* Optional Domain Input */}
                <div className="mt-2">
                  <input
                    type="text"
                    value={primaryDomain}
                    onChange={(e) => setPrimaryDomain(e.target.value)}
                    placeholder={`${t.fsDomainOptionalLabel} — ${t.fsDomainPlaceholder}`}
                    aria-label={t.fsDomainOptionalLabel}
                    className="khmer-safe min-h-[40px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              </div>

              {/* Optional Auxiliary Function g(x) */}
              {hasAuxiliary && (
                <div className="border-t border-[var(--fh-border)] pt-3">
                  <div className="flex items-center justify-between gap-2">
                    <label
                      htmlFor="fs-aux-fn"
                      className="khmer-safe flex items-center gap-1.5 text-xs font-bold text-[var(--fh-text)]"
                    >
                      <span>{t.fsAuxFnTitle}</span>
                      <MathDisplay latex="g(x)" />
                    </label>
                    <button
                      type="button"
                      onClick={() => {
                        setHasAuxiliary(false);
                        setAuxLatex("");
                        setAuxDomain("");
                      }}
                      className="khmer-safe min-h-[34px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-[11px] font-semibold text-[var(--fh-muted)] hover:text-red-600 dark:hover:text-red-400"
                    >
                      {t.fsAuxFnRemoveButton}
                    </button>
                  </div>

                  <div className="mt-1.5 flex items-center gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 focus-within:border-[var(--fh-cta-bg)]">
                    <span className="shrink-0 text-sm font-semibold text-[var(--fh-muted)]">
                      <MathDisplay latex="g(x) =" />
                    </span>
                    <input
                      id="fs-aux-fn"
                      type="text"
                      value={auxLatex}
                      onChange={(e) => setAuxLatex(e.target.value)}
                      placeholder={t.fsAuxFnPlaceholder}
                      className="min-h-[44px] min-w-0 flex-1 bg-transparent font-mono text-sm text-[var(--fh-text)] placeholder:font-sans placeholder:text-xs placeholder:text-[var(--fh-muted)]/70 focus:outline-none"
                    />
                  </div>

                  {auxLatex.trim() && (
                    <div className="mt-2 overflow-x-auto no-scrollbar rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/50 px-3 py-2 text-sm text-[var(--fh-text)]">
                      <MathDisplay
                        latex={`g(x) = ${auxLatex.trim()}`}
                        className="whitespace-nowrap"
                      />
                    </div>
                  )}

                  <input
                    type="text"
                    value={auxDomain}
                    onChange={(e) => setAuxDomain(e.target.value)}
                    placeholder={`${t.fsDomainOptionalLabel} — ${t.fsDomainPlaceholder}`}
                    aria-label={t.fsDomainOptionalLabel}
                    className="khmer-safe mt-2 min-h-[40px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              )}

              {/* Collapsible Hints Editor */}
              <div className="border-t border-[var(--fh-border)] pt-3">
                <button
                  type="button"
                  onClick={() => setHintsOpen((v) => !v)}
                  aria-expanded={hintsOpen}
                  className="khmer-safe flex min-h-[40px] w-full items-center justify-between rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs font-bold text-[var(--fh-text)]"
                >
                  <span>
                    {t.fsHintsTitle}
                    {hints.length > 0 ? ` (${hints.length})` : ""}
                  </span>
                  <span className="text-[var(--fh-muted)]">
                    {hintsOpen ? "▴" : "▾"}
                  </span>
                </button>

                {hintsOpen && (
                  <div className="mt-2.5 flex flex-col gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-3">
                    <select
                      value={draftHintKind}
                      onChange={(e) =>
                        setDraftHintKind(e.target.value as StudyHintKind)
                      }
                      aria-label={t.fsHintKindLabel}
                      className="khmer-safe min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 text-xs font-semibold text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                    >
                      <option value="positive_expr">
                        {t.fsHintPositiveExpr}
                      </option>
                      <option value="limit_given">{t.fsHintLimitGiven}</option>
                      <option value="approx_value">
                        {t.fsHintApproxValue}
                      </option>
                      <option value="raw_note">{t.fsHintRawNote}</option>
                    </select>

                    {draftHintKind !== "raw_note" ? (
                      <input
                        type="text"
                        value={draftHintExpr}
                        onChange={(e) => setDraftHintExpr(e.target.value)}
                        placeholder={t.fsHintExprPlaceholder}
                        className="min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[var(--fh-cta-bg)] focus:outline-none"
                      />
                    ) : (
                      <input
                        type="text"
                        value={draftHintNote}
                        onChange={(e) => setDraftHintNote(e.target.value)}
                        placeholder={t.fsHintNotePlaceholder}
                        className="khmer-safe min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 text-xs text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                      />
                    )}

                    {draftHintKind === "limit_given" && (
                      <div className="grid grid-cols-2 gap-2">
                        <input
                          type="text"
                          value={draftHintTarget}
                          onChange={(e) => setDraftHintTarget(e.target.value)}
                          placeholder={t.fsHintTargetPlaceholder}
                          className="min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[var(--fh-cta-bg)] focus:outline-none"
                        />
                        <input
                          type="number"
                          step="any"
                          value={draftHintValue}
                          onChange={(e) => setDraftHintValue(e.target.value)}
                          placeholder={t.fsHintValuePlaceholder}
                          className="min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[var(--fh-cta-bg)] focus:outline-none"
                        />
                      </div>
                    )}

                    {draftHintKind === "approx_value" && (
                      <input
                        type="number"
                        step="any"
                        value={draftHintValue}
                        onChange={(e) => setDraftHintValue(e.target.value)}
                        placeholder={t.fsHintValuePlaceholder}
                        className="min-h-[42px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[var(--fh-cta-bg)] focus:outline-none"
                      />
                    )}

                    <button
                      type="button"
                      onClick={handleAddHint}
                      className="khmer-safe min-h-[40px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)]"
                    >
                      {t.fsHintsAddButton}
                    </button>

                    {hints.length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        {hints.map((h) => (
                          <span
                            key={h.id}
                            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 text-[11px] text-[var(--fh-text)]"
                          >
                            <span className="max-w-[160px] truncate font-mono">
                              {h.expr_latex || h.text_km}
                              {h.value !== undefined && h.value !== null
                                ? ` = ${h.value}`
                                : ""}
                            </span>
                            <button
                              type="button"
                              onClick={() => handleRemoveHint(h.id)}
                              aria-label="Remove hint"
                              className="text-[var(--fh-muted)] hover:text-red-600"
                            >
                              ✕
                            </button>
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Quick-Toggle Chips for Core Study Tasks + Add Part */}
              <div className="border-t border-[var(--fh-border)] pt-3">
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsCoreTasksLabel}
                </span>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {CORE_TASK_DEFS.map((coreDef) => {
                    const found = tasks.find((item) => item.id === coreDef.id);
                    const active = Boolean(found?.enabled);
                    return (
                      <button
                        key={coreDef.id}
                        type="button"
                        onClick={() => handleToggleCoreTask(coreDef)}
                        aria-pressed={active}
                        className={`khmer-safe min-h-[44px] rounded-xl border px-3 text-xs font-semibold transition-colors sm:min-h-[38px] ${
                          active
                            ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                            : "border-[var(--fh-border)] bg-[var(--fh-elevated)] text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                        }`}
                      >
                        {t.fsTaskLabels[coreDef.type]}
                      </button>
                    );
                  })}

                  <button
                    type="button"
                    onClick={() => setIsAddPartOpen(true)}
                    className="khmer-safe min-h-[44px] rounded-xl border border-dashed border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)] sm:min-h-[38px]"
                  >
                    {t.fsAddPartButton}
                  </button>
                </div>
              </div>
            </section>

            {/* Pre-solve Card (Collapsed Summary + Expandable Inline Editor + Solve CTA) */}
            <PreSolveCard
              language={language}
              isExpanded={isPreSolveExpanded}
              onToggleExpand={() => setIsPreSolveExpanded((v) => !v)}
              primaryLatex={primaryLatex}
              onPrimaryLatexChange={(val) => {
                setPrimaryLatex(val);
                setErrorMessage(null);
              }}
              primaryDomain={primaryDomain}
              onPrimaryDomainChange={setPrimaryDomain}
              hasAuxiliary={hasAuxiliary}
              auxLatex={auxLatex}
              onAuxLatexChange={setAuxLatex}
              hints={hints}
              onRemoveHint={handleRemoveHint}
              tasks={tasks}
              onToggleTask={handleToggleTaskById}
              onDeleteTask={handleDeleteTask}
              onOpenAddPart={() => setIsAddPartOpen(true)}
              onSolve={() => void handleSolve()}
              isSolving={isSolving}
            />
          </>
        )}

        {/* Bilingual Error Banner */}
        {errorMessage && (
          <div
            role="alert"
            className="khmer-safe rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs font-semibold text-red-600 dark:text-red-400"
          >
            {errorMessage}
          </div>
        )}
      </div>

      {/* Right Column: Loading Skeleton / Solution Cards / Interactive SVG Graph */}
      <div className="flex flex-col gap-4 lg:col-span-7">
        {isSolving ? (
          <div className="flex flex-col gap-3">
            {[0, 1, 2].map((idx) => (
              <div
                key={idx}
                className="animate-pulse rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-4"
              >
                <div className="flex items-center gap-2">
                  <div className="h-6 w-10 rounded-lg bg-[var(--fh-elevated)]" />
                  <div className="h-4 w-44 rounded-md bg-[var(--fh-elevated)]" />
                </div>
                <div className="mt-3 h-16 w-full rounded-xl bg-[var(--fh-elevated)]/70" />
                <div className="mt-3 h-10 w-2/3 rounded-xl bg-[var(--fh-elevated)]/50" />
              </div>
            ))}
          </div>
        ) : response ? (
          <>
            <SolutionCards results={response.results} language={language} />
            {response.plot_data && response.plot_data.curves.length > 0 && (
              <FunctionGraph
                plotData={response.plot_data}
                language={language}
              />
            )}
          </>
        ) : (
          <div className="hidden min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-8 text-center lg:flex">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] text-base font-bold text-[var(--fh-cta-bg)]">
              <MathDisplay latex="f(x)" />
            </div>
            <p className="khmer-safe mt-4 text-base font-bold text-[var(--fh-text)]">
              {t.fsEmptyResultTitle}
            </p>
          </div>
        )}
      </div>

      {/* Preset B Spring Bottom Sheet / Desktop Modal for Adding Parameterized Sub-questions */}
      <AddPartSheet
        isOpen={isAddPartOpen}
        language={language}
        hasAuxiliary={hasAuxiliary && Boolean(auxLatex.trim())}
        suggestedLabel={nextSuggestedLabel}
        onClose={() => setIsAddPartOpen(false)}
        onAddPart={handleAddPart}
      />
    </div>
  );
});
