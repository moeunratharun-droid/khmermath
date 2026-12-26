"use client";

import {
  forwardRef,
  useCallback,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
} from "react";
import type { Language } from "@/types/solver";
import type {
  BuilderHintItem,
  BuilderTaskItem,
  CanonicalTaskType,
  FunctionStudyOcrConfidence,
  FunctionStudyRequest,
  FunctionStudyResponse,
  StudyHint,
  StudyHintKind,
  StudyTaskInput,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { scanFunctionStudyExercise, solveFunctionStudy } from "@/lib/api";
import { prepareFunctionStudyImage } from "@/lib/imagePrep";
import { MathDisplay } from "@/components/MathDisplay";
import { OcrScanPreviewCard } from "@/components/OcrScanPreviewCard";
import { PreSolveCard } from "@/components/function-study/PreSolveCard";
import { AddPartSheet } from "@/components/function-study/AddPartSheet";
import { SolutionCards } from "@/components/function-study/SolutionCards";
import { FunctionGraph } from "@/components/function-study/FunctionGraph";
import {
  VisualMathField,
  type MathEditCommand,
  type VisualMathFieldHandle,
} from "@/components/function-study/VisualMathField";
import {
  SmartDockedKeypad,
  type DockKeypadMode,
} from "@/components/function-study/SmartDockedKeypad";

export interface FunctionStudyWorkspaceHandle {
  insertLatex: (latex: string) => void;
}

interface FunctionStudyWorkspaceProps {
  language: Language;
}

type EntryTab = "manual" | "scan";

type ActiveFieldTarget =
  | "manual-primary"
  | "manual-aux"
  | "presolve-primary"
  | "presolve-aux"
  | "manual-primary-domain"
  | "manual-aux-domain"
  | "presolve-domain"
  | null;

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

function mapScannedTasksToBuilder(
  scanned: StudyTaskInput[],
  primaryFnName: string = "f"
): BuilderTaskItem[] {
  if (scanned.length === 0) return createDefaultTasks();
  const claimedCoreIds = new Set<string>();
  return scanned.map((task, idx) => {
    const isSimplePrimary =
      (task.target_fn === primaryFnName || task.target_fn === "f") &&
      (!task.params || Object.keys(task.params).length === 0);
    const matchingCore = isSimplePrimary
      ? CORE_TASK_DEFS.find(
          (def) => def.type === task.type && !claimedCoreIds.has(def.id)
        )
      : undefined;

    if (matchingCore) {
      claimedCoreIds.add(matchingCore.id);
      return {
        ...task,
        id: matchingCore.id,
        enabled: true,
        isCore: true,
      };
    }

    return {
      ...task,
      id: task.id || `ocr-task-${idx + 1}`,
      enabled: true,
      isCore: false,
    };
  });
}

export const FunctionStudyWorkspace = forwardRef<
  FunctionStudyWorkspaceHandle,
  FunctionStudyWorkspaceProps
>(function FunctionStudyWorkspace({ language }, ref) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<EntryTab>("manual");

  // Smart Docked Keypad / Quick Domain Strip active target
  const [activeField, setActiveField] = useState<ActiveFieldTarget>(null);
  const [lastDockMode, setLastDockMode] = useState<"math" | "domain">("math");

  // Interactive visual math field refs & domain input refs
  const manualPrimaryRef = useRef<VisualMathFieldHandle | null>(null);
  const manualAuxRef = useRef<VisualMathFieldHandle | null>(null);
  const presolvePrimaryRef = useRef<VisualMathFieldHandle | null>(null);
  const presolveAuxRef = useRef<VisualMathFieldHandle | null>(null);
  const manualPrimaryDomainRef = useRef<HTMLInputElement | null>(null);
  const manualAuxDomainRef = useRef<HTMLInputElement | null>(null);
  const presolveDomainRef = useRef<HTMLInputElement | null>(null);

  // Live exam photo scan state (Batch 6C)
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const preSolveContainerRef = useRef<HTMLDivElement | null>(null);
  const [isScanningPhoto, setIsScanningPhoto] = useState(false);
  const [scanPreviewUrl, setScanPreviewUrl] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [hasScannedDraft, setHasScannedDraft] = useState(false);
  const [ocrConfidence, setOcrConfidence] =
    useState<FunctionStudyOcrConfidence | null>(null);
  const [ocrWarningsKm, setOcrWarningsKm] = useState<string[]>([]);
  const [ocrWarningsEn, setOcrWarningsEn] = useState<string[]>([]);

  // Function definitions (preserves scanned/chosen function letter `f`, `g`, `h`, ...)
  const [primaryFnName, setPrimaryFnName] = useState<string>("f");
  const [primaryLatex, setPrimaryLatex] = useState("");
  const [primaryDomain, setPrimaryDomain] = useState("");
  const [hasAuxiliary, setHasAuxiliary] = useState(false);
  const [auxLatex, setAuxLatex] = useState("");
  const [auxDomain, setAuxDomain] = useState("");

  const auxFnName = primaryFnName === "g" ? "h" : "g";
  const activeOcrWarnings = language === "km" ? ocrWarningsKm : ocrWarningsEn;

  // Optional hints editor
  const [hintsOpen, setHintsOpen] = useState(false);
  const [hints, setHints] = useState<BuilderHintItem[]>([]);
  const [draftHintKind, setDraftHintKind] =
    useState<StudyHintKind>("positive_expr");
  const [draftHintExpr, setDraftHintExpr] = useState("");
  const [draftHintTarget, setDraftHintTarget] = useState("");
  const [draftHintValue, setDraftHintValue] = useState("");
  const [draftHintNote, setDraftHintNote] = useState("");

  // Tasks + Review card expansion + Add Part modal
  const [tasks, setTasks] = useState<BuilderTaskItem[]>(createDefaultTasks);
  const [isPreSolveExpanded, setIsPreSolveExpanded] = useState(false);
  const [isAddPartOpen, setIsAddPartOpen] = useState(false);

  // API state
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [response, setResponse] = useState<FunctionStudyResponse | null>(null);
  const [solvedHints, setSolvedHints] = useState<StudyHint[]>([]);

  const dockMode: DockKeypadMode = useMemo(() => {
    if (!activeField) return null;
    return activeField.endsWith("-domain") ? "domain" : "math";
  }, [activeField]);

  const activateField = useCallback(
    (target: Exclude<ActiveFieldTarget, null>) => {
      setActiveField(target);
      setLastDockMode(target.endsWith("-domain") ? "domain" : "math");
    },
    []
  );

  const closeDock = useCallback(() => {
    manualPrimaryRef.current?.blur();
    manualAuxRef.current?.blur();
    presolvePrimaryRef.current?.blur();
    presolveAuxRef.current?.blur();
    manualPrimaryDomainRef.current?.blur();
    manualAuxDomainRef.current?.blur();
    presolveDomainRef.current?.blur();
    setActiveField(null);
  }, []);

  const getActiveMathHandle = useCallback((): VisualMathFieldHandle | null => {
    switch (activeField) {
      case "manual-primary":
        return manualPrimaryRef.current;
      case "manual-aux":
        return manualAuxRef.current;
      case "presolve-primary":
        return presolvePrimaryRef.current;
      case "presolve-aux":
        return presolveAuxRef.current;
      default:
        return null;
    }
  }, [activeField]);

  const handleDockInsertMath = useCallback(
    (template: string) => {
      const handle = getActiveMathHandle();
      if (handle) {
        handle.insert(template);
        setErrorMessage(null);
      }
    },
    [getActiveMathHandle]
  );

  const handleDockMathCommand = useCallback(
    (cmd: MathEditCommand) => {
      const handle = getActiveMathHandle();
      handle?.executeCommand(cmd);
    },
    [getActiveMathHandle]
  );

  const handleDockClearMath = useCallback(() => {
    const handle = getActiveMathHandle();
    handle?.clear();
  }, [getActiveMathHandle]);

  const handleDockInsertDomainToken = useCallback(
    (token: string) => {
      const isAuxDomain = activeField === "manual-aux-domain";
      const inputEl =
        activeField === "manual-primary-domain"
          ? manualPrimaryDomainRef.current
          : activeField === "manual-aux-domain"
            ? manualAuxDomainRef.current
            : activeField === "presolve-domain"
              ? presolveDomainRef.current
              : null;

      const currentVal = isAuxDomain ? auxDomain : primaryDomain;
      const setter = isAuxDomain ? setAuxDomain : setPrimaryDomain;

      if (inputEl) {
        const start = inputEl.selectionStart ?? currentVal.length;
        const end = inputEl.selectionEnd ?? currentVal.length;
        const nextVal =
          currentVal.slice(0, start) + token + currentVal.slice(end);
        setter(nextVal);
        const nextPos = start + token.length;
        window.requestAnimationFrame(() => {
          inputEl.focus();
          inputEl.setSelectionRange(nextPos, nextPos);
        });
      } else {
        setter(currentVal + token);
      }
    },
    [activeField, auxDomain, primaryDomain]
  );

  // Support inserting formulas from the Formula Hub while in Function Study mode
  useImperativeHandle(
    ref,
    () => ({
      insertLatex(latex: string) {
        const activeHandle = getActiveMathHandle();
        if (activeHandle) {
          activeHandle.insert(latex);
        } else {
          setPrimaryLatex((prev) => (prev.trim() ? `${prev} ${latex}` : latex));
          setEntryTab("manual");
        }
        setErrorMessage(null);
      },
    }),
    [getActiveMathHandle]
  );

  const nextSuggestedLabel = useMemo(() => {
    const used = new Set(tasks.map((item) => item.label));
    for (const candidate of KHMER_SUB_LABELS) {
      if (!used.has(candidate)) return candidate;
    }
    return `1.${tasks.length + 1}`;
  }, [tasks]);

  function handleToggleCoreTask(coreDef: (typeof CORE_TASK_DEFS)[number]) {
    closeDock();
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

  function handleResetScan() {
    setScanPreviewUrl(null);
    setScanError(null);
    setHasScannedDraft(false);
    setOcrConfidence(null);
    setOcrWarningsKm([]);
    setOcrWarningsEn([]);
    closeDock();
    if (cameraInputRef.current) cameraInputRef.current.value = "";
    if (uploadInputRef.current) uploadInputRef.current.value = "";
  }

  async function handleScanFileSelected(
    event: ChangeEvent<HTMLInputElement>
  ) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || isScanningPhoto) return;

    closeDock();
    setIsScanningPhoto(true);
    setScanError(null);
    setErrorMessage(null);
    setHasScannedDraft(false);
    setOcrConfidence(null);
    setOcrWarningsKm([]);
    setOcrWarningsEn([]);

    try {
      const prepared = await prepareFunctionStudyImage(file);
      setScanPreviewUrl(prepared.dataUrl);

      const res = await scanFunctionStudyExercise(
        prepared.base64,
        prepared.mimeType
      );

      if (res.status === "ok") {
        const scannedFnName =
          res.function_name || res.primary_function.name || "f";
        setPrimaryFnName(scannedFnName);
        setPrimaryLatex(res.primary_function.latex);
        setPrimaryDomain(res.primary_function.domain_override ?? "");

        if (
          res.auxiliary_function &&
          res.auxiliary_function.latex.trim().length > 0
        ) {
          setHasAuxiliary(true);
          setAuxLatex(res.auxiliary_function.latex);
          setAuxDomain(res.auxiliary_function.domain_override ?? "");
        } else {
          setHasAuxiliary(false);
          setAuxLatex("");
          setAuxDomain("");
        }

        const stamp = Date.now();
        setHints(
          res.hints.map((h, idx) => ({
            ...h,
            id: `ocr-hint-${stamp}-${idx}`,
          }))
        );
        setTasks(mapScannedTasksToBuilder(res.tasks, scannedFnName));
        setOcrConfidence(res.confidence);
        setOcrWarningsKm(res.warningsKm ?? res.warnings);
        setOcrWarningsEn(res.warningsEn ?? res.warnings);
        setIsPreSolveExpanded(false);
        setResponse(null);
        setHasScannedDraft(true);

        window.requestAnimationFrame(() => {
          preSolveContainerRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "nearest",
          });
        });
        return;
      }

      setScanError(language === "km" ? res.messageKm : res.messageEn);
    } catch {
      setScanError(t.fsScanPrepareError);
    } finally {
      setIsScanningPhoto(false);
    }
  }

  async function handleSolve() {
    closeDock();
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
      function_name: primaryFnName,
      primary_function: {
        name: primaryFnName,
        latex: cleanPrimary,
        domain_override: primaryDomain.trim() || null,
      },
      auxiliary_function:
        hasAuxiliary && auxLatex.trim()
          ? {
              name: auxFnName,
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
          hasAuxiliary && auxLatex.trim() && item.target_fn === auxFnName
            ? auxFnName
            : primaryFnName,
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
    setSolvedHints(payload.hints);
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  const bottomDockSpacer =
    dockMode === "math"
      ? "pb-[340px]"
      : dockMode === "domain"
        ? "pb-[84px]"
        : "";

  // -------------------------------------------------------------------------
  // DEDICATED FULL-SCREEN SOLUTIONS VIEW (Opened ONLY when solve succeeds)
  // -------------------------------------------------------------------------
  if (response !== null) {
    return (
      <div className="mx-auto flex w-full max-w-[760px] flex-col gap-5">
        {/* Top Bar: ← ត្រឡប់ក្រោយ + subtle ✓ ផ្ទៀងផ្ទាត់ SymPy badge */}
        <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] pb-3">
          <button
            type="button"
            onClick={() => setResponse(null)}
            className="khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-2 text-sm font-bold text-[var(--fh-text)] transition-colors hover:text-[#0075ff] active:scale-95 dark:hover:text-[#ffffff]"
          >
            <span aria-hidden="true">←</span>
            <span>{t.conicBackButton}</span>
          </button>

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

        <SolutionCards
          results={response.results}
          language={language}
          hints={solvedHints}
          hideHeader
        />
        {response.plot_data && response.plot_data.curves.length > 0 && (
          <FunctionGraph plotData={response.plot_data} language={language} />
        )}
      </div>
    );
  }

  return (
    <>
      <div
        className={`mx-auto flex w-full max-w-[460px] flex-col gap-3 ${bottomDockSpacer}`}
      >
        {/* Clean Segmented Method Switcher: Manual Input | Scan Problem */}
          <div
            role="tablist"
            aria-label="Function study input method"
            className="grid grid-cols-2 gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-1"
          >
            <button
              type="button"
              role="tab"
              aria-selected={entryTab === "manual"}
              onClick={() => {
                closeDock();
                setEntryTab("manual");
                setScanError(null);
                setErrorMessage(null);
                setIsPreSolveExpanded(false);
              }}
              className={`khmer-safe flex min-h-[42px] items-center justify-center rounded-lg px-2.5 py-1.5 text-xs font-bold leading-normal transition-colors sm:text-sm ${
                entryTab === "manual"
                  ? "bg-[#0075ff] text-[#ffffff] shadow-xs dark:bg-[#ffffff] dark:text-[#000000] dark:shadow-none"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              <span className="truncate">{t.fsManualTab}</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={entryTab === "scan"}
              onClick={() => {
                closeDock();
                setEntryTab("scan");
                setErrorMessage(null);
                setIsPreSolveExpanded(false);
              }}
              className={`khmer-safe flex min-h-[42px] items-center justify-center rounded-lg px-2.5 py-1.5 text-xs font-bold leading-normal transition-colors sm:text-sm ${
                entryTab === "scan"
                  ? "bg-[#0075ff] text-[#ffffff] shadow-xs dark:bg-[#ffffff] dark:text-[#000000] dark:shadow-none"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              <span className="truncate">{t.fsScanTab}</span>
            </button>
          </div>

          {/* SCAN TAB — Clean: Heading + Camera/Upload Controls ONLY */}
          {entryTab === "scan" ? (
            <>
              <section className="rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-5">
                <h2 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
                  {t.fsScanHeading}
                </h2>

                {/* Hidden Native File Inputs (Camera Capture + Gallery Upload) */}
                <input
                  ref={cameraInputRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                  onChange={(e) => void handleScanFileSelected(e)}
                />
                <input
                  ref={uploadInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => void handleScanFileSelected(e)}
                />

                {/* Compact Image Thumbnail Preview with Retake / Replace / Remove */}
                {scanPreviewUrl && (
                  <div className="mt-3">
                    <OcrScanPreviewCard
                      language={language}
                      previewUrl={scanPreviewUrl}
                      altText={t.fsScanHeading}
                      isScanning={isScanningPhoto}
                      onRetake={() => cameraInputRef.current?.click()}
                      onReplace={() => uploadInputRef.current?.click()}
                      onRemove={handleResetScan}
                    />
                  </div>
                )}

                {/* Loading State */}
                {isScanningPhoto ? (
                  <div
                    role="status"
                    className="khmer-safe mt-3.5 flex min-h-[46px] w-full items-center justify-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 py-2 text-sm font-bold leading-normal text-[var(--fh-text)]"
                  >
                    <span
                      aria-hidden="true"
                      className="h-4 w-4 animate-spin rounded-full border-2 border-[var(--fh-cta-bg)] border-t-transparent"
                    />
                    <span>{t.fsScanReadingStatus}</span>
                  </div>
                ) : !scanPreviewUrl ? (
                  <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <button
                      type="button"
                      onClick={() => cameraInputRef.current?.click()}
                      className="khmer-safe flex min-h-[46px] w-full items-center justify-center gap-2 rounded-xl bg-[var(--fh-cta-bg)] px-4 py-2 text-sm font-bold leading-normal text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90"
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
                      <span>{t.fsScanTakePhotoButton}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => uploadInputRef.current?.click()}
                      className="khmer-safe flex min-h-[46px] w-full items-center justify-center gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 py-2 text-sm font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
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
                        <rect width="18" height="18" x="3" y="3" rx="2" ry="2" />
                        <circle cx="9" cy="9" r="2" />
                        <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />
                      </svg>
                      <span>{t.fsScanUploadPhotoButton}</span>
                    </button>
                  </div>
                ) : null}

                {/* Clean Error / No-Function-Study Recovery Card */}
                {!isScanningPhoto && scanError && (
                  <div
                    role="alert"
                    className="mt-3.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-3.5"
                  >
                    <p className="khmer-safe text-xs font-medium text-[var(--fh-text)]">
                      {scanError}
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          handleResetScan();
                          uploadInputRef.current?.click();
                        }}
                        className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl bg-[var(--fh-cta-bg)] px-3.5 text-xs font-bold text-[var(--fh-cta-fg)] transition-opacity hover:opacity-90"
                      >
                        {t.fsScanRetryButton}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setScanError(null);
                          setEntryTab("manual");
                        }}
                        className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] px-3.5 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#FAFAFA]"
                      >
                        {t.fsSwitchToManualButton}
                      </button>
                    </div>
                  </div>
                )}
              </section>

              {/* Populated Review Card After Successful Photo Scan (uses unified visual math editor when expanded) */}
              {hasScannedDraft && !isScanningPhoto && (
                <div ref={preSolveContainerRef}>
                  <PreSolveCard
                    language={language}
                    primaryFnName={primaryFnName}
                    auxFnName={auxFnName}
                    isExpanded={isPreSolveExpanded}
                    onToggleExpand={() => {
                      if (isPreSolveExpanded) closeDock();
                      setIsPreSolveExpanded((v) => !v);
                    }}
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
                    onOpenAddPart={() => {
                      closeDock();
                      setIsAddPartOpen(true);
                    }}
                    onSolve={() => void handleSolve()}
                    isSolving={isSolving}
                    ocrReviewNotice={
                      ocrConfidence === "low" || activeOcrWarnings.length > 0
                    }
                    ocrWarnings={activeOcrWarnings}
                    primaryFieldRef={presolvePrimaryRef}
                    auxFieldRef={presolveAuxRef}
                    domainInputRef={presolveDomainRef}
                    isPrimaryActive={activeField === "presolve-primary"}
                    isAuxActive={activeField === "presolve-aux"}
                    isDomainActive={activeField === "presolve-domain"}
                    onActivatePrimaryFn={() =>
                      activateField("presolve-primary")
                    }
                    onActivateAuxFn={() => activateField("presolve-aux")}
                    onActivateDomain={() => activateField("presolve-domain")}
                    onCloseDock={closeDock}
                  />
                </div>
              )}
            </>
          ) : (
            <>
              {/* MANUAL TAB: Unified Visual Math Inputs + Auxiliary g(x) + Hints + Core Chips */}
              <section className="flex flex-col gap-3 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
                {/* Primary Function f(x) */}
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <label
                        htmlFor="fs-primary-fn"
                        className="khmer-safe text-xs font-bold leading-normal text-[var(--fh-text)]"
                      >
                        {t.fsPrimaryFnTitle}
                      </label>
                      <div
                        role="group"
                        aria-label="Function letter"
                        className="inline-flex min-h-[40px] items-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-0.5"
                      >
                        {(["f", "g", "h"] as const).map((letter) => (
                          <button
                            key={letter}
                            type="button"
                            aria-pressed={primaryFnName === letter}
                            onClick={() => setPrimaryFnName(letter)}
                            className={`min-h-[34px] min-w-[32px] rounded-lg px-2 font-serif text-xs font-bold italic transition-colors ${
                              primaryFnName === letter
                                ? "bg-[#0075ff] text-[#ffffff] dark:bg-[#ffffff] dark:text-[#000000]"
                                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                            }`}
                          >
                            {letter}
                          </button>
                        ))}
                      </div>
                    </div>
                    {!hasAuxiliary && (
                      <button
                        type="button"
                        onClick={() => setHasAuxiliary(true)}
                        className="khmer-safe inline-flex min-h-[40px] items-center gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-1.5 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                      >
                        <span>
                          {language === "km"
                            ? t.fsAuxFnAddButton
                            : "+ Auxiliary"}
                        </span>
                        <MathDisplay latex={`${auxFnName}(x)`} />
                      </button>
                    )}
                  </div>

                  {/* Single Unified Interactive Visual Math Box (no separate preview, no keyboard icon) */}
                  <div className="mt-1.5">
                    <VisualMathField
                      id="fs-primary-fn"
                      ref={manualPrimaryRef}
                      prefixLatex={`${primaryFnName}(x) =`}
                      value={primaryLatex}
                      placeholder={t.fsPrimaryFnPlaceholder}
                      ariaLabel={t.fsPrimaryFnTitle}
                      isActive={activeField === "manual-primary"}
                      onChange={(val) => {
                        setPrimaryLatex(val);
                        setErrorMessage(null);
                      }}
                      onActivate={() => activateField("manual-primary")}
                      onSubmit={closeDock}
                    />
                  </div>

                  {/* Optional Domain Input (triggers compact 1-row Quick Domain strip on tap/focus) */}
                  <div className="mt-2">
                    <input
                      ref={manualPrimaryDomainRef}
                      type="text"
                      value={primaryDomain}
                      onChange={(e) => setPrimaryDomain(e.target.value)}
                      onFocus={() => activateField("manual-primary-domain")}
                      onClick={() => activateField("manual-primary-domain")}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          closeDock();
                        }
                      }}
                      placeholder={t.fsDomainPlaceholder}
                      aria-label={t.fsDomainOptionalLabel}
                      className={`khmer-safe min-h-[44px] w-full rounded-xl border bg-[var(--fh-canvas)] px-3 text-xs text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:outline-none ${
                        activeField === "manual-primary-domain"
                          ? "border-[#0075ff] dark:border-[#FAFAFA]"
                          : "border-[var(--fh-border)] focus:border-[#0075ff] dark:focus:border-[#FAFAFA]"
                      }`}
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
                        <MathDisplay latex={`${auxFnName}(x)`} />
                      </label>
                      <button
                        type="button"
                        onClick={() => {
                          if (
                            activeField === "manual-aux" ||
                            activeField === "manual-aux-domain"
                          ) {
                            closeDock();
                          }
                          setHasAuxiliary(false);
                          setAuxLatex("");
                          setAuxDomain("");
                        }}
                        className="khmer-safe min-h-[34px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-[11px] font-semibold text-[var(--fh-muted)] hover:text-red-600 dark:hover:text-red-400"
                      >
                        {t.fsAuxFnRemoveButton}
                      </button>
                    </div>

                    <div className="mt-1.5">
                      <VisualMathField
                        id="fs-aux-fn"
                        ref={manualAuxRef}
                        prefixLatex={`${auxFnName}(x) =`}
                        value={auxLatex}
                        placeholder={t.fsAuxFnPlaceholder}
                        ariaLabel={t.fsAuxFnTitle}
                        isActive={activeField === "manual-aux"}
                        onChange={setAuxLatex}
                        onActivate={() => activateField("manual-aux")}
                        onSubmit={closeDock}
                      />
                    </div>

                    <input
                      ref={manualAuxDomainRef}
                      type="text"
                      value={auxDomain}
                      onChange={(e) => setAuxDomain(e.target.value)}
                      onFocus={() => activateField("manual-aux-domain")}
                      onClick={() => activateField("manual-aux-domain")}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          closeDock();
                        }
                      }}
                      placeholder={t.fsDomainPlaceholder}
                      aria-label={t.fsDomainOptionalLabel}
                      className={`khmer-safe mt-2 min-h-[44px] w-full rounded-xl border bg-[var(--fh-canvas)] px-3 text-xs text-[var(--fh-text)] placeholder:text-[var(--fh-muted)]/75 focus:outline-none ${
                        activeField === "manual-aux-domain"
                          ? "border-[#0075ff] dark:border-[#FAFAFA]"
                          : "border-[var(--fh-border)] focus:border-[#0075ff] dark:focus:border-[#FAFAFA]"
                      }`}
                    />
                  </div>
                )}

                {/* Quick-Toggle Chips for Core Study Tasks + Add Part */}
                <div className="border-t border-[var(--fh-border)] pt-2.5">
                  <span className="khmer-safe block text-xs font-bold leading-normal text-[var(--fh-muted)]">
                    {t.fsCoreTasksLabel}
                  </span>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {CORE_TASK_DEFS.map((coreDef) => {
                      const found = tasks.find(
                        (item) => item.id === coreDef.id
                      );
                      const active = Boolean(found?.enabled);
                      return (
                        <button
                          key={coreDef.id}
                          type="button"
                          onClick={() => handleToggleCoreTask(coreDef)}
                          aria-pressed={active}
                          className={`khmer-safe min-h-[40px] rounded-xl border px-3 py-1.5 text-xs font-semibold leading-normal transition-colors ${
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
                      onClick={() => {
                        closeDock();
                        setIsAddPartOpen(true);
                      }}
                      className="khmer-safe min-h-[40px] rounded-xl border border-dashed border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-1.5 text-xs font-bold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                    >
                      {t.fsAddPartButton}
                    </button>
                  </div>
                </div>

                {/* Flat Collapsible Given / Hints Section (no nested double borders) */}
                <div className="border-t border-[var(--fh-border)] pt-2">
                  <button
                    type="button"
                    onClick={() => {
                      closeDock();
                      setHintsOpen((v) => !v);
                    }}
                    aria-expanded={hintsOpen}
                    className="khmer-safe flex min-h-[40px] w-full items-center justify-between gap-2 rounded-lg px-1 py-1 text-left text-xs font-bold leading-normal text-[var(--fh-text)] transition-colors hover:text-[#0075ff] dark:hover:text-[#ffffff]"
                  >
                    <span className="min-w-0 truncate">{t.fsHintsTitle}</span>
                    <span className="flex shrink-0 items-center gap-2">
                      {hints.length > 0 && (
                        <span className="text-xs font-semibold text-[var(--fh-muted)]">
                          {hints.length}
                        </span>
                      )}
                      <span className="text-[var(--fh-muted)]" aria-hidden="true">
                        {hintsOpen ? "▴" : "▾"}
                      </span>
                    </span>
                  </button>

                  {/* Always show active Given items right below the row so students see what is given */}
                  {hints.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {hints.map((h) => (
                        <span
                          key={h.id}
                          className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-xs text-[var(--fh-text)]"
                        >
                          <span className="max-w-[180px] truncate font-mono text-[11px]">
                            {h.expr_latex || h.text_km}
                            {h.value !== undefined && h.value !== null
                              ? ` = ${h.value}`
                              : ""}
                          </span>
                          <button
                            type="button"
                            onClick={() => handleRemoveHint(h.id)}
                            aria-label="Remove hint"
                            className="flex h-6 w-6 items-center justify-center rounded-md text-[var(--fh-muted)] hover:bg-[var(--fh-surface)] hover:text-red-600 dark:hover:text-red-400"
                          >
                            ✕
                          </button>
                        </span>
                      ))}
                    </div>
                  )}

                  {hintsOpen && (
                    <div className="mt-2 flex flex-col gap-2">
                      <select
                        value={draftHintKind}
                        onChange={(e) => {
                          setDraftHintKind(e.target.value as StudyHintKind);
                          setDraftHintTarget("");
                          setDraftHintValue("");
                          setDraftHintNote("");
                        }}
                        aria-label={t.fsHintKindLabel}
                        className="khmer-safe min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-xs font-semibold leading-normal text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                      >
                        <option value="positive_expr">
                          {t.fsHintPositiveExpr}
                        </option>
                        <option value="limit_given">
                          {t.fsHintLimitGiven}
                        </option>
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
                          className="min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      ) : (
                        <input
                          type="text"
                          value={draftHintNote}
                          onChange={(e) => setDraftHintNote(e.target.value)}
                          placeholder={t.fsHintNotePlaceholder}
                          className="khmer-safe min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 text-xs leading-normal text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      )}

                      {draftHintKind === "limit_given" && (
                        <div className="grid grid-cols-2 gap-2">
                          <input
                            type="text"
                            value={draftHintTarget}
                            onChange={(e) => setDraftHintTarget(e.target.value)}
                            placeholder={t.fsHintTargetPlaceholder}
                            className="min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                          />
                          <input
                            type="number"
                            step="any"
                            value={draftHintValue}
                            onChange={(e) => setDraftHintValue(e.target.value)}
                            placeholder={t.fsHintValuePlaceholder}
                            className="min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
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
                          className="min-h-[42px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2 font-mono text-xs text-[var(--fh-text)] placeholder:font-sans focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      )}

                      <button
                        type="button"
                        onClick={handleAddHint}
                        className="khmer-safe min-h-[42px] rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-2 text-xs font-bold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                      >
                        {t.fsHintsAddButton}
                      </button>
                    </div>
                  )}
                </div>
              </section>

              {/* Review Card (Focused Question Checklist + Solve CTA; avoids duplicating Manual inputs) */}
              <PreSolveCard
                language={language}
                primaryFnName={primaryFnName}
                auxFnName={auxFnName}
                hideFunctionEditor
                isExpanded={isPreSolveExpanded}
                onToggleExpand={() => {
                  if (isPreSolveExpanded) closeDock();
                  setIsPreSolveExpanded((v) => !v);
                }}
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
                onOpenAddPart={() => {
                  closeDock();
                  setIsAddPartOpen(true);
                }}
                onSolve={() => void handleSolve()}
                isSolving={isSolving}
                ocrReviewNotice={
                  ocrConfidence === "low" || activeOcrWarnings.length > 0
                }
                ocrWarnings={activeOcrWarnings}
                primaryFieldRef={presolvePrimaryRef}
                auxFieldRef={presolveAuxRef}
                domainInputRef={presolveDomainRef}
                isPrimaryActive={activeField === "presolve-primary"}
                isAuxActive={activeField === "presolve-aux"}
                isDomainActive={activeField === "presolve-domain"}
                onActivatePrimaryFn={() => activateField("presolve-primary")}
                onActivateAuxFn={() => activateField("presolve-aux")}
                onActivateDomain={() => activateField("presolve-domain")}
                onCloseDock={closeDock}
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

        {/* Preset B Spring Bottom Sheet / Desktop Modal for Adding Parameterized Sub-questions */}
        <AddPartSheet
          isOpen={isAddPartOpen}
          language={language}
          primaryFnName={primaryFnName}
          auxFnName={auxFnName}
          hasAuxiliary={hasAuxiliary && Boolean(auxLatex.trim())}
          suggestedLabel={nextSuggestedLabel}
          onClose={() => setIsAddPartOpen(false)}
          onAddPart={handleAddPart}
        />
      </div>

      {/* Smart Docked Visual Math Keypad & 1-Row Quick Domain Strip */}
      <SmartDockedKeypad
        mode={dockMode}
        lastMode={lastDockMode}
        language={language}
        onInsertMath={handleDockInsertMath}
        onMathCommand={handleDockMathCommand}
        onClearMath={handleDockClearMath}
        onInsertDomainToken={handleDockInsertDomainToken}
        onDone={closeDock}
      />
    </>
  );
});
