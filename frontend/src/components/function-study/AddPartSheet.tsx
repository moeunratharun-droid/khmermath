"use client";

import { useEffect, useState } from "react";
import type { Language } from "@/types/solver";
import type {
  BuilderTaskItem,
  CanonicalTaskType,
  FunctionName,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

export type CustomPartType =
  | "domain"
  | "limits"
  | "asymptotes"
  | "derivative_verify"
  | "variation_table"
  | "root_discussion"
  | "symmetry"
  | "relative_position"
  | "inflection_point"
  | "tangent_condition"
  | "parity"
  | "sign_study"
  | "auxiliary_derivative"
  | "area"
  | "rewrite_verify"
  | "tangent_line"
  | "ivt_root"
  | "evaluate_points";

const CUSTOM_PART_TYPES: CustomPartType[] = [
  "domain",
  "limits",
  "asymptotes",
  "derivative_verify",
  "variation_table",
  "root_discussion",
  "symmetry",
  "relative_position",
  "inflection_point",
  "tangent_condition",
  "parity",
  "sign_study",
  "auxiliary_derivative",
  "area",
  "rewrite_verify",
  "tangent_line",
  "ivt_root",
  "evaluate_points",
];

interface AddPartSheetProps {
  isOpen: boolean;
  language: Language;
  primaryFnName?: string;
  auxFnName?: string;
  hasAuxiliary: boolean;
  suggestedLabel: string;
  onClose: () => void;
  onAddPart: (task: BuilderTaskItem) => void;
}

export function AddPartSheet({
  isOpen,
  language,
  primaryFnName = "f",
  auxFnName = "g",
  hasAuxiliary,
  suggestedLabel,
  onClose,
  onAddPart,
}: AddPartSheetProps) {
  const t = UI_STRINGS[language];

  const [shouldKeepMounted, setShouldKeepMounted] = useState(false);
  const [isVisible, setIsVisible] = useState(false);

  const [partType, setPartType] = useState<CustomPartType>("parity");
  const [targetFn, setTargetFn] = useState<FunctionName>(primaryFnName);
  const [label, setLabel] = useState(suggestedLabel);
  const [validationError, setValidationError] = useState<string | null>(null);

  // Per-task parameter states
  const [targetLatex, setTargetLatex] = useState("");
  const [auxDerivName, setAuxDerivName] = useState("h");
  const [auxDerivExpr, setAuxDerivExpr] = useState("");
  const [areaA, setAreaA] = useState("0");
  const [areaB, setAreaB] = useState("1");
  const [areaLine, setAreaLine] = useState("");
  const [compareMode, setCompareMode] = useState<"line" | "fn">("line");
  const [lineLatex, setLineLatex] = useState("");
  const [asymptoteSide, setAsymptoteSide] = useState<"both" | "+oo" | "-oo">(
    "both"
  );
  const [tangentMode, setTangentMode] = useState<"at_x" | "parallel_to">(
    "at_x"
  );
  const [x0, setX0] = useState("0");
  const [slopeOrLine, setSlopeOrLine] = useState("");
  const [symMode, setSymMode] = useState<"center" | "axis">("center");
  const [symA, setSymA] = useState("0");
  const [symB, setSymB] = useState("0");
  const [tanCondRelation, setTanCondRelation] = useState<
    "slope" | "parallel" | "perpendicular"
  >("parallel");
  const [tanCondSlope, setTanCondSlope] = useState("");
  const [tanCondLine, setTanCondLine] = useState("");
  const [ivtA, setIvtA] = useState("0");
  const [ivtB, setIvtB] = useState("1");
  const [requireUnique, setRequireUnique] = useState(true);
  const [pointsRaw, setPointsRaw] = useState("0, 1, 2");
  const [derivMode, setDerivMode] = useState<"compute" | "expr" | "aux">(
    "compute"
  );
  const [rootParam, setRootParam] = useState<"k" | "m">("k");

  const isMounted = isOpen || shouldKeepMounted;

  useEffect(() => {
    let raf1: number | null = null;
    let raf2: number | null = null;
    let closeTimer: number | null = null;

    if (isOpen) {
      raf1 = window.requestAnimationFrame(() => {
        setLabel(suggestedLabel);
        setValidationError(null);
        if (!hasAuxiliary) {
          setTargetFn(primaryFnName);
        }
        raf2 = window.requestAnimationFrame(() => {
          setShouldKeepMounted(true);
          setIsVisible(true);
        });
      });
    } else {
      raf1 = window.requestAnimationFrame(() => {
        setIsVisible(false);
      });
      closeTimer = window.setTimeout(() => {
        setShouldKeepMounted(false);
      }, 240);
    }

    return () => {
      if (raf1 !== null) window.cancelAnimationFrame(raf1);
      if (raf2 !== null) window.cancelAnimationFrame(raf2);
      if (closeTimer !== null) window.clearTimeout(closeTimer);
    };
  }, [isOpen, suggestedLabel, hasAuxiliary, primaryFnName]);

  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen, onClose]);

  if (!isMounted) return null;

  const activeTargetFn: FunctionName = hasAuxiliary ? targetFn : primaryFnName;
  const otherFn: FunctionName =
    activeTargetFn === primaryFnName ? auxFnName : primaryFnName;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setValidationError(null);

    const params: Record<string, unknown> = {};

    if (
      partType === "domain" ||
      partType === "limits" ||
      partType === "variation_table" ||
      partType === "parity" ||
      partType === "sign_study" ||
      partType === "inflection_point"
    ) {
      // No extra parameters required
    } else if (partType === "root_discussion") {
      params.param_name = rootParam;
    } else if (partType === "symmetry") {
      params.mode = symMode;
      params.a = symA.trim() || "0";
      if (symMode === "center") {
        params.b = symB.trim() || "0";
      }
    } else if (partType === "tangent_condition") {
      params.relation = tanCondRelation;
      if (tanCondRelation === "slope") {
        if (!tanCondSlope.trim()) {
          setValidationError(t.fsParamValidationMissing);
          return;
        }
        params.slope = tanCondSlope.trim();
      } else {
        if (!tanCondLine.trim()) {
          setValidationError(t.fsParamValidationMissing);
          return;
        }
        params.line_expr = tanCondLine.trim();
      }
    } else if (partType === "auxiliary_derivative") {
      if (!auxDerivExpr.trim()) {
        setValidationError(t.fsParamValidationMissing);
        return;
      }
      const cleanName = auxDerivName.trim().toLowerCase();
      if (/^[f-z]$/.test(cleanName)) {
        params.aux_name = cleanName;
      }
      params.expr_latex = auxDerivExpr.trim();
      if (targetLatex.trim()) {
        params.target_latex = targetLatex.trim();
      }
    } else if (partType === "area") {
      if (!areaA.trim() || !areaB.trim()) {
        setValidationError(t.fsParamValidationMissing);
        return;
      }
      params.a = areaA.trim();
      params.b = areaB.trim();
      if (areaLine.trim()) {
        params.line_latex = areaLine.trim();
      }
    } else if (partType === "rewrite_verify") {
      if (!targetLatex.trim()) {
        setValidationError(t.fsParamValidationMissing);
        return;
      }
      params.target_latex = targetLatex.trim();
    } else if (partType === "relative_position") {
      if (compareMode === "fn" && hasAuxiliary) {
        params.compare_fn = otherFn;
      } else if (lineLatex.trim()) {
        params.reference_expr = lineLatex.trim();
      }
      // Blank reference_expr is supported: solver auto-uses detected asymptote
    } else if (partType === "tangent_line") {
      params.mode = tangentMode;
      if (tangentMode === "at_x") {
        if (!x0.trim()) {
          setValidationError(t.fsParamValidationMissing);
          return;
        }
        params.x0 = x0.trim();
      } else {
        const raw = slopeOrLine.trim();
        if (!raw) {
          setValidationError(t.fsParamValidationMissing);
          return;
        }
        if (raw.includes("x") || raw.includes("=")) {
          params.line_latex = raw;
        } else {
          params.slope = raw;
        }
      }
    } else if (partType === "ivt_root") {
      if (!ivtA.trim() || !ivtB.trim()) {
        setValidationError(t.fsParamValidationMissing);
        return;
      }
      params.a = ivtA.trim();
      params.b = ivtB.trim();
      params.require_unique = requireUnique;
    } else if (partType === "evaluate_points") {
      const pts = pointsRaw
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .slice(0, 12);
      if (pts.length === 0) {
        setValidationError(t.fsParamValidationMissing);
        return;
      }
      params.points = pts;
    } else if (partType === "derivative_verify") {
      if (derivMode === "aux" && hasAuxiliary) {
        params.target_fn_ref = otherFn;
      } else if (derivMode === "expr") {
        if (!targetLatex.trim()) {
          setValidationError(t.fsParamValidationMissing);
          return;
        }
        params.target_latex = targetLatex.trim();
      }
    } else if (partType === "asymptotes") {
      if (lineLatex.trim()) {
        params.line_latex = lineLatex.trim();
      }
      params.side = asymptoteSide;
    }

    const task: BuilderTaskItem = {
      id: `custom-${partType}-${Date.now()}`,
      label: label.trim() || suggestedLabel,
      target_fn: activeTargetFn,
      type: partType as CanonicalTaskType,
      params,
      enabled: true,
      isCore: false,
    };

    onAddPart(task);
    onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center md:items-center md:p-4"
      role="dialog"
      aria-modal="true"
      aria-label={t.fsSheetTitle}
    >
      {/* Backdrop */}
      <div
        onClick={onClose}
        className={`fh-backdrop fixed inset-0 bg-black/45 ${
          isVisible ? "fh-backdrop-open" : ""
        }`}
      />

      {/* Preset B Spring Bottom Sheet (Mobile) / Modal (Desktop) */}
      <div
        className={`fs-modal-sheet relative z-10 flex max-h-[88vh] w-full max-w-[480px] flex-col overflow-hidden rounded-t-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] md:rounded-2xl ${
          isVisible ? "fs-modal-sheet-open" : ""
        }`}
      >
        {/* Mobile grab indicator */}
        <div className="flex justify-center pt-2.5 pb-1 md:hidden">
          <span className="h-1 w-10 rounded-full bg-[var(--fh-border)]" />
        </div>

        {/* Sheet Header */}
        <div className="flex items-center justify-between border-b border-[var(--fh-border)] px-4 py-3">
          <h3 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
            {t.fsSheetTitle}
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label={t.formulaCloseLabel}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] text-sm font-bold text-[var(--fh-muted)] transition-colors hover:text-[var(--fh-text)]"
          >
            ✕
          </button>
        </div>

        {/* Form Body */}
        <form
          onSubmit={handleSubmit}
          className="flex flex-1 flex-col gap-3.5 overflow-y-auto px-4 py-4 fh-scrollbar"
        >
          {/* Task Type Selector */}
          <div>
            <label
              htmlFor="fs-part-type"
              className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
            >
              {t.fsSheetPartType}
            </label>
            <select
              id="fs-part-type"
              value={partType}
              onChange={(e) => {
                setPartType(e.target.value as CustomPartType);
                setValidationError(null);
              }}
              className="khmer-safe mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-sm font-semibold text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
            >
              {CUSTOM_PART_TYPES.map((typeKey) => (
                <option key={typeKey} value={typeKey}>
                  {t.fsTaskLabels[typeKey]}
                </option>
              ))}
            </select>
          </div>

          {/* Label + Target Function Row */}
          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label
                htmlFor="fs-part-label"
                className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
              >
                {t.fsSheetLabelField}
              </label>
              <input
                id="fs-part-label"
                type="text"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                maxLength={24}
                className="khmer-safe mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-sm font-semibold text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
              />
            </div>

            <div>
              <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                {t.fsSheetTargetFn}
              </span>
              <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                <button
                  type="button"
                  onClick={() => setTargetFn(primaryFnName)}
                  aria-pressed={activeTargetFn === primaryFnName}
                  className={`min-h-[36px] rounded-lg text-xs font-bold transition-colors ${
                    activeTargetFn === primaryFnName
                      ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                      : "text-[var(--fh-muted)]"
                  }`}
                >
                  <MathDisplay latex={`${primaryFnName}(x)`} />
                </button>
                <button
                  type="button"
                  disabled={!hasAuxiliary}
                  onClick={() => setTargetFn(auxFnName)}
                  aria-pressed={activeTargetFn === auxFnName}
                  className={`min-h-[36px] rounded-lg text-xs font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
                    activeTargetFn === auxFnName
                      ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                      : "text-[var(--fh-muted)]"
                  }`}
                >
                  <MathDisplay latex={`${auxFnName}(x)`} />
                </button>
              </div>
            </div>
          </div>

          {/* Dynamic Parameters by Part Type */}
          {partType === "root_discussion" && (
            <div>
              <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                {t.fsParamRootParam}
              </span>
              <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                {(["k", "m"] as const).map((pKey) => (
                  <button
                    key={pKey}
                    type="button"
                    onClick={() => setRootParam(pKey)}
                    aria-pressed={rootParam === pKey}
                    className={`min-h-[40px] rounded-lg text-xs font-bold transition-colors ${
                      rootParam === pKey
                        ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                        : "text-[var(--fh-muted)]"
                    }`}
                  >
                    <MathDisplay latex={`${activeTargetFn}(x) = ${pKey}`} />
                  </button>
                ))}
              </div>
            </div>
          )}

          {partType === "symmetry" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsParamSymMode}
                </span>
                <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                  <button
                    type="button"
                    onClick={() => setSymMode("center")}
                    className={`khmer-safe min-h-[38px] rounded-lg px-2 text-xs font-bold transition-colors ${
                      symMode === "center"
                        ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                        : "text-[var(--fh-muted)]"
                    }`}
                  >
                    {t.fsParamSymCenter}
                  </button>
                  <button
                    type="button"
                    onClick={() => setSymMode("axis")}
                    className={`khmer-safe min-h-[38px] rounded-lg px-2 text-xs font-bold transition-colors ${
                      symMode === "axis"
                        ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                        : "text-[var(--fh-muted)]"
                    }`}
                  >
                    {t.fsParamSymAxis}
                  </button>
                </div>
              </div>

              <div
                className={
                  symMode === "center" ? "grid grid-cols-2 gap-2.5" : ""
                }
              >
                <div>
                  <label
                    htmlFor="fs-param-sym-a"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamSymA}
                  </label>
                  <input
                    id="fs-param-sym-a"
                    type="text"
                    value={symA}
                    onChange={(e) => setSymA(e.target.value)}
                    placeholder="0"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
                {symMode === "center" && (
                  <div>
                    <label
                      htmlFor="fs-param-sym-b"
                      className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                    >
                      {t.fsParamSymB}
                    </label>
                    <input
                      id="fs-param-sym-b"
                      type="text"
                      value={symB}
                      onChange={(e) => setSymB(e.target.value)}
                      placeholder="0"
                      className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                    />
                  </div>
                )}
              </div>
            </div>
          )}

          {partType === "tangent_condition" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsParamTanCondRelation}
                </span>
                <div className="mt-1.5 grid grid-cols-3 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                  {(
                    [
                      { id: "slope", label: t.fsParamTanCondSlope },
                      { id: "parallel", label: t.fsParamTanCondParallel },
                      { id: "perpendicular", label: t.fsParamTanCondPerp },
                    ] as const
                  ).map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setTanCondRelation(opt.id)}
                      className={`khmer-safe min-h-[38px] rounded-lg px-1.5 text-xs font-bold transition-colors ${
                        tanCondRelation === opt.id
                          ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                          : "text-[var(--fh-muted)]"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {tanCondRelation === "slope" ? (
                <div>
                  <label
                    htmlFor="fs-param-tc-slope"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamTanCondSlopeInput}
                  </label>
                  <input
                    id="fs-param-tc-slope"
                    type="text"
                    value={tanCondSlope}
                    onChange={(e) => setTanCondSlope(e.target.value)}
                    placeholder="-5/3"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              ) : (
                <div>
                  <label
                    htmlFor="fs-param-tc-line"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamTanCondLineInput}
                  </label>
                  <input
                    id="fs-param-tc-line"
                    type="text"
                    value={tanCondLine}
                    onChange={(e) => setTanCondLine(e.target.value)}
                    placeholder="y = x"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              )}
            </div>
          )}

          {partType === "auxiliary_derivative" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <label
                  htmlFor="fs-param-aux-name"
                  className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                >
                  {t.fsParamAuxName}
                </label>
                <input
                  id="fs-param-aux-name"
                  type="text"
                  maxLength={1}
                  value={auxDerivName}
                  onChange={(e) => setAuxDerivName(e.target.value)}
                  placeholder="h"
                  className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                />
              </div>
              <div>
                <label
                  htmlFor="fs-param-aux-expr"
                  className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                >
                  {t.fsParamAuxExpr}
                </label>
                <input
                  id="fs-param-aux-expr"
                  type="text"
                  value={auxDerivExpr}
                  onChange={(e) => setAuxDerivExpr(e.target.value)}
                  placeholder={`h(x) = x ${activeTargetFn}(x)`}
                  className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                />
              </div>
            </div>
          )}

          {partType === "area" && (
            <div className="flex flex-col gap-2.5">
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label
                    htmlFor="fs-param-area-a"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamIntervalA}
                  </label>
                  <input
                    id="fs-param-area-a"
                    type="text"
                    value={areaA}
                    onChange={(e) => setAreaA(e.target.value)}
                    placeholder="0"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
                <div>
                  <label
                    htmlFor="fs-param-area-b"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamIntervalB}
                  </label>
                  <input
                    id="fs-param-area-b"
                    type="text"
                    value={areaB}
                    onChange={(e) => setAreaB(e.target.value)}
                    placeholder="1"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label
                  htmlFor="fs-param-area-line"
                  className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                >
                  {t.fsParamAreaLineOptional}
                </label>
                <input
                  id="fs-param-area-line"
                  type="text"
                  value={areaLine}
                  onChange={(e) => setAreaLine(e.target.value)}
                  placeholder="y = 0"
                  className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                />
              </div>
            </div>
          )}

          {partType === "rewrite_verify" && (
            <div>
              <label
                htmlFor="fs-param-rewrite"
                className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
              >
                {t.fsParamTargetExpr}
              </label>
              <input
                id="fs-param-rewrite"
                type="text"
                value={targetLatex}
                onChange={(e) => setTargetLatex(e.target.value)}
                placeholder="x + 1 + \frac{2}{x - 1}"
                className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
              />
              {targetLatex.trim() && (
                <div className="mt-1.5 overflow-x-auto no-scrollbar rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)]/60 px-3 py-2 text-sm text-[var(--fh-text)]">
                  <MathDisplay
                    latex={`${activeTargetFn}(x) = ${targetLatex.trim()}`}
                  />
                </div>
              )}
            </div>
          )}

          {partType === "relative_position" && (
            <div className="flex flex-col gap-2.5">
              {hasAuxiliary && (
                <div>
                  <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                    {t.fsParamCompareMode}
                  </span>
                  <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                    <button
                      type="button"
                      onClick={() => setCompareMode("line")}
                      className={`khmer-safe min-h-[38px] rounded-lg text-xs font-bold transition-colors ${
                        compareMode === "line"
                          ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                          : "text-[var(--fh-muted)]"
                      }`}
                    >
                      {t.fsParamCompareLine}
                    </button>
                    <button
                      type="button"
                      onClick={() => setCompareMode("fn")}
                      className={`khmer-safe min-h-[38px] rounded-lg text-xs font-bold transition-colors ${
                        compareMode === "fn"
                          ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                          : "text-[var(--fh-muted)]"
                      }`}
                    >
                      {t.fsParamCompareFn}{" "}
                      <MathDisplay latex={`${otherFn}(x)`} />
                    </button>
                  </div>
                </div>
              )}

              {(compareMode === "line" || !hasAuxiliary) && (
                <div>
                  <label
                    htmlFor="fs-param-rel-line"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamRefCurveOptional}
                  </label>
                  <input
                    id="fs-param-rel-line"
                    type="text"
                    value={lineLatex}
                    onChange={(e) => setLineLatex(e.target.value)}
                    placeholder="y = x + 2"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              )}
            </div>
          )}

          {partType === "tangent_line" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsParamTangentMode}
                </span>
                <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                  <button
                    type="button"
                    onClick={() => setTangentMode("at_x")}
                    className={`khmer-safe min-h-[38px] rounded-lg px-2 text-xs font-bold transition-colors ${
                      tangentMode === "at_x"
                        ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                        : "text-[var(--fh-muted)]"
                    }`}
                  >
                    {t.fsParamTangentAtX}
                  </button>
                  <button
                    type="button"
                    onClick={() => setTangentMode("parallel_to")}
                    className={`khmer-safe min-h-[38px] rounded-lg px-2 text-xs font-bold transition-colors ${
                      tangentMode === "parallel_to"
                        ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                        : "text-[var(--fh-muted)]"
                    }`}
                  >
                    {t.fsParamTangentParallel}
                  </button>
                </div>
              </div>

              {tangentMode === "at_x" ? (
                <div>
                  <label
                    htmlFor="fs-param-x0"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamAbscissa}
                  </label>
                  <input
                    id="fs-param-x0"
                    type="text"
                    value={x0}
                    onChange={(e) => setX0(e.target.value)}
                    placeholder="0"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              ) : (
                <div>
                  <label
                    htmlFor="fs-param-slope"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamSlope}
                  </label>
                  <input
                    id="fs-param-slope"
                    type="text"
                    value={slopeOrLine}
                    onChange={(e) => setSlopeOrLine(e.target.value)}
                    placeholder="2  or  y = 2x + 1"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              )}
            </div>
          )}

          {partType === "ivt_root" && (
            <div className="flex flex-col gap-2.5">
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label
                    htmlFor="fs-param-a"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamIntervalA}
                  </label>
                  <input
                    id="fs-param-a"
                    type="text"
                    value={ivtA}
                    onChange={(e) => setIvtA(e.target.value)}
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
                <div>
                  <label
                    htmlFor="fs-param-b"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamIntervalB}
                  </label>
                  <input
                    id="fs-param-b"
                    type="text"
                    value={ivtB}
                    onChange={(e) => setIvtB(e.target.value)}
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              </div>
              <label className="khmer-safe flex min-h-[44px] cursor-pointer items-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 text-xs font-semibold text-[var(--fh-text)]">
                <input
                  type="checkbox"
                  checked={requireUnique}
                  onChange={(e) => setRequireUnique(e.target.checked)}
                  className="h-4 w-4 accent-[var(--fh-cta-bg)]"
                />
                <span>{t.fsParamRequireUnique}</span>
              </label>
            </div>
          )}

          {partType === "evaluate_points" && (
            <div>
              <label
                htmlFor="fs-param-points"
                className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
              >
                {t.fsParamPointsList}
              </label>
              <input
                id="fs-param-points"
                type="text"
                value={pointsRaw}
                onChange={(e) => setPointsRaw(e.target.value)}
                placeholder="0, 1, 2, -1"
                className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
              />
            </div>
          )}

          {partType === "derivative_verify" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsParamDerivMode}
                </span>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {(
                    [
                      { id: "compute", label: t.fsParamDerivCompute },
                      { id: "expr", label: t.fsParamDerivMatchExpr },
                      ...(hasAuxiliary
                        ? [{ id: "aux" as const, label: t.fsParamDerivMatchAux }]
                        : []),
                    ] as Array<{ id: "compute" | "expr" | "aux"; label: string }>
                  ).map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setDerivMode(opt.id)}
                      className={`khmer-safe min-h-[40px] rounded-xl border px-3 text-xs font-semibold transition-colors ${
                        derivMode === opt.id
                          ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                          : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              {derivMode === "expr" && (
                <div>
                  <label
                    htmlFor="fs-param-deriv-expr"
                    className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                  >
                    {t.fsParamTargetExpr}
                  </label>
                  <input
                    id="fs-param-deriv-expr"
                    type="text"
                    value={targetLatex}
                    onChange={(e) => setTargetLatex(e.target.value)}
                    placeholder="2x - 2"
                    className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                  />
                </div>
              )}
            </div>
          )}

          {partType === "asymptotes" && (
            <div className="flex flex-col gap-2.5">
              <div>
                <label
                  htmlFor="fs-param-asym-line"
                  className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]"
                >
                  {t.fsParamLineEq}
                </label>
                <input
                  id="fs-param-asym-line"
                  type="text"
                  value={lineLatex}
                  onChange={(e) => setLineLatex(e.target.value)}
                  placeholder="y = x + 1"
                  className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[var(--fh-cta-bg)] focus:outline-none"
                />
              </div>
              <div>
                <span className="khmer-safe block text-xs font-bold text-[var(--fh-muted)]">
                  {t.fsParamAsymptoteSide}
                </span>
                <div className="mt-1.5 grid grid-cols-3 gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1">
                  {(["both", "-oo", "+oo"] as const).map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => setAsymptoteSide(s)}
                      className={`khmer-safe min-h-[38px] rounded-lg text-xs font-bold transition-colors ${
                        asymptoteSide === s
                          ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                          : "text-[var(--fh-muted)]"
                      }`}
                    >
                      {s === "both" ? (
                        t.fsParamSideBoth
                      ) : (
                        <MathDisplay
                          latex={s === "-oo" ? "-\\infty" : "+\\infty"}
                        />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {validationError && (
            <p className="khmer-safe rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs font-semibold text-red-600 dark:text-red-400">
              {validationError}
            </p>
          )}

          {/* Footer Buttons */}
          <div className="mt-1 flex items-center gap-2 border-t border-[var(--fh-border)] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="khmer-safe min-h-[44px] flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-sm font-semibold text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-canvas)]"
            >
              {t.fsSheetCancel}
            </button>
            <button
              type="submit"
              className="khmer-safe min-h-[44px] flex-1 rounded-xl bg-[var(--fh-cta-bg)] px-4 text-sm font-bold text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90"
            >
              {t.fsSheetAddConfirm}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
