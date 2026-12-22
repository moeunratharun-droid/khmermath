"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import {
  scanConicProblem,
  solveConics,
  type ConicConditionsInput,
  type ConicInputMode,
  type ConicQuestionBlock,
  type ConicQuestionId,
  type ConicScanResponse,
  type ConicSolveRequest,
  type ConicSolveResponse,
  type ConicType,
  type VectorSolutionStep,
} from "@/lib/api";
import { MathDisplay } from "@/components/MathDisplay";
import {
  VisualMathField,
  type MathEditCommand,
  type VisualMathFieldHandle,
} from "@/components/function-study/VisualMathField";
import { SmartDockedKeypad } from "@/components/function-study/SmartDockedKeypad";
import { ConicGraphSvg } from "@/components/ConicGraphSvg";

export interface ConicsWorkspaceHandle {
  insertLatex: (latex: string) => void;
  resetSolutionView: () => void;
}

interface ConicsWorkspaceProps {
  language: Language;
  conicType: ConicType;
  onConicTypeChange: (next: ConicType) => void;
}

type ConicEntryTab = "manual" | "scan";

interface ConicQuestionItem {
  id: string;
  questionId: ConicQuestionId;
}

function getDefaultQuestionsForType(conicType: ConicType): ConicQuestionId[] {
  if (conicType === "parabola") {
    return ["standard_equation", "elements", "directrix_or_asymptotes", "graph"];
  }
  if (conicType === "ellipse") {
    return ["standard_equation", "elements", "eccentricity", "graph"];
  }
  return ["standard_equation", "elements", "directrix_or_asymptotes", "graph"];
}

function createDefaultQuestionItems(conicType: ConicType): ConicQuestionItem[] {
  return getDefaultQuestionsForType(conicType).map((questionId, idx) => ({
    id: `${conicType}-init-${idx}-${questionId}`,
    questionId,
  }));
}

function getSupportedQuestionsForType(
  conicType: ConicType,
  hasUnknownQueries: boolean
): ConicQuestionId[] {
  const base: ConicQuestionId[] =
    conicType === "parabola"
      ? ["standard_equation", "elements", "directrix_or_asymptotes", "graph"]
      : conicType === "ellipse"
        ? ["standard_equation", "elements", "eccentricity", "graph"]
        : [
            "standard_equation",
            "elements",
            "directrix_or_asymptotes",
            "eccentricity",
            "graph",
          ];
  return hasUnknownQueries ? [...base, "unknown_points"] : base;
}

function stripOuterBoxed(latex: string): string {
  const s = latex.trim();
  const match = s.match(/^\\boxed\{([\s\S]*)\}$/);
  return match ? match[1].trim() : s;
}

function formatConnectorLine(step: VectorSolutionStep, language: Language): string {
  if (step.is_continuation) return "";
  const conn = (
    language === "en"
      ? step.connector_en || step.connector_km || step.formal_khmer_prefix
      : step.connector_km || step.formal_khmer_prefix
  ).trim();
  if (!conn) return "";
  return conn.endsWith(":") ? conn : `${conn}:`;
}

export const ConicsWorkspace = forwardRef<
  ConicsWorkspaceHandle,
  ConicsWorkspaceProps
>(function ConicsWorkspace({ language, conicType, onConicTypeChange }, ref) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<ConicEntryTab>("manual");
  const [inputMode, setInputMode] = useState<ConicInputMode>("equation");
  const [equation, setEquation] = useState<string>("");
  const [conditions, setConditions] = useState<ConicConditionsInput | null>(null);
  const [questionsByType, setQuestionsByType] = useState<
    Record<ConicType, ConicQuestionItem[]>
  >({
    parabola: createDefaultQuestionItems("parabola"),
    ellipse: createDefaultQuestionItems("ellipse"),
    hyperbola: createDefaultQuestionItems("hyperbola"),
  });
  const questionItemIdRef = useRef(1);
  const nextQuestionItemId = useCallback((qid: ConicQuestionId) => {
    questionItemIdRef.current += 1;
    return `conic-q-${questionItemIdRef.current}-${qid}`;
  }, []);

  // Existing Khcalc visual math field & smart docked keyboard state
  const mathFieldRef = useRef<VisualMathFieldHandle | null>(null);
  const [isKeypadOpen, setIsKeypadOpen] = useState(false);

  // Scan-to-Fill OCR state
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);
  const [scanPreviewUrl, setScanPreviewUrl] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [showScanBanner, setShowScanBanner] = useState(false);
  const [scanNotes, setScanNotes] = useState<string | null>(null);

  // Dedicated Solutions view state (opened ONLY by clicking `ដោះស្រាយ`)
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [solution, setSolution] = useState<ConicSolveResponse | null>(null);
  const [isQuestionPickerOpen, setIsQuestionPickerOpen] = useState(false);

  const activeQuestions = questionsByType[conicType];
  const hasUnknownQueries = Boolean(conditions?.unknown_point_queries?.length);
  const supportedQuestionsForPicker = useMemo(
    () => getSupportedQuestionsForType(conicType, hasUnknownQueries),
    [conicType, hasUnknownQueries]
  );

  useImperativeHandle(ref, () => ({
    insertLatex(latex: string) {
      setSolution(null);
      setEntryTab("manual");
      setInputMode("equation");
      setErrorMessage(null);
      if (mathFieldRef.current) {
        mathFieldRef.current.insert(latex);
      } else {
        setEquation((prev) => prev + latex);
      }
    },
    resetSolutionView() {
      setSolution(null);
      setErrorMessage(null);
      setEntryTab("manual");
      setIsQuestionPickerOpen(false);
    },
  }));

  const closeKeypad = useCallback(() => {
    setIsKeypadOpen(false);
    mathFieldRef.current?.blur();
  }, []);

  // Close docked keypad cleanly if the user switches away from manual equation entry
  useEffect(() => {
    if (entryTab !== "manual" || inputMode !== "equation" || solution !== null) {
      const raf = window.requestAnimationFrame(() => {
        setIsKeypadOpen(false);
      });
      return () => window.cancelAnimationFrame(raf);
    }
    return undefined;
  }, [entryTab, inputMode, solution]);

  const applyScannedConic = useCallback(
    (data: ConicScanResponse) => {
      const nextType: ConicType = data.conic_type ?? conicType;
      if (data.conic_type && data.conic_type !== conicType) {
        onConicTypeChange(data.conic_type);
      }

      const defaultList = getDefaultQuestionsForType(nextType);
      const scannedQs = Array.isArray(data.requested_questions)
        ? data.requested_questions
        : [];
      // Start with default rows (or scanned subset + append extra scanned sub-questions like unknown_points)
      const mergedQuestions: ConicQuestionId[] =
        scannedQs.length > 0
          ? Array.from(new Set([...defaultList, ...scannedQs]))
          : defaultList;

      setQuestionsByType((prev) => ({
        ...prev,
        [nextType]: mergedQuestions.map((qid) => ({
          id: nextQuestionItemId(qid),
          questionId: qid,
        })),
      }));

      if (data.input_mode === "conditions" && data.conditions) {
        setInputMode("conditions");
        setConditions(data.conditions);
        setEquation("");
      } else {
        setInputMode("equation");
        setConditions(null);
        setEquation(data.equation ?? "");
      }

      setScanNotes(data.notes ?? null);
      setShowScanBanner(true);
      setScanError(null);
      setErrorMessage(null);
      setSolution(null);
      setEntryTab("manual");
    },
    [conicType, nextQuestionItemId, onConicTypeChange]
  );

  const handleScanFile = useCallback(
    async (file: File) => {
      if (isScanning) return;
      setIsScanning(true);
      setScanError(null);
      setErrorMessage(null);

      const res = await scanConicProblem(file);
      setIsScanning(false);

      if (res.ok) {
        setScanPreviewUrl(res.previewUrl);
        applyScannedConic(res.data);
        return;
      }

      if (res.previewUrl) {
        setScanPreviewUrl(res.previewUrl);
      }
      setScanError(language === "km" ? res.messageKm : res.messageEn);
    },
    [applyScannedConic, isScanning, language]
  );

  function handleFileInputChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    void handleScanFile(file);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragOver(false);
    const file = event.dataTransfer.files?.[0];
    if (file) {
      void handleScanFile(file);
    }
  }

  // Silent desktop Ctrl+V clipboard image paste listener while Scan tab is active
  useEffect(() => {
    if (entryTab !== "scan") return;
    const onPaste = (event: ClipboardEvent) => {
      const items = event.clipboardData?.items;
      if (!items) return;
      for (let i = 0; i < items.length; i++) {
        const item = items[i];
        if (item.type.startsWith("image/")) {
          const blob = item.getAsFile();
          if (blob) {
            event.preventDefault();
            void handleScanFile(blob);
            return;
          }
        }
      }
    };
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  }, [entryTab, handleScanFile]);

  function handleRemoveQuestion(itemId: string) {
    setErrorMessage(null);
    setQuestionsByType((prev) => ({
      ...prev,
      [conicType]: prev[conicType].filter((item) => item.id !== itemId),
    }));
  }

  function handleAddQuestion(qid: ConicQuestionId) {
    setErrorMessage(null);
    setQuestionsByType((prev) => ({
      ...prev,
      [conicType]: [
        ...prev[conicType],
        { id: nextQuestionItemId(qid), questionId: qid },
      ],
    }));
  }

  function handleSwitchBackToEquation() {
    setInputMode("equation");
    setConditions(null);
    setErrorMessage(null);
  }

  function updateConditionPoint(
    key: "vertex" | "center" | "focus" | "co_vertex" | "passing_point",
    axis: "x" | "y",
    value: string
  ) {
    setConditions((prev) => {
      if (!prev || !prev[key]) return prev;
      return {
        ...prev,
        [key]: { ...prev[key], [axis]: value },
      };
    });
    setErrorMessage(null);
  }

  function updateConditionDirectrix(axis: "x" | "y", value: string) {
    setConditions((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        directrix: { axis, value },
      };
    });
    setErrorMessage(null);
  }

  function updateUnknownQuery(idx: number, field: "x" | "y", value: string) {
    setConditions((prev) => {
      if (!prev || !prev.unknown_point_queries) return prev;
      return {
        ...prev,
        unknown_point_queries: prev.unknown_point_queries.map((q, i) =>
          i === idx ? { ...q, [field]: value } : q
        ),
      };
    });
    setErrorMessage(null);
  }

  async function handleSolve() {
    closeKeypad();

    if (activeQuestions.length === 0) {
      setErrorMessage(t.conicNoQuestionsError);
      return;
    }

    const deduplicatedQuestionIds = Array.from(
      new Set(activeQuestions.map((item) => item.questionId))
    );

    let payload: ConicSolveRequest;
    if (inputMode === "conditions" && conditions) {
      payload = {
        conic_type: conicType,
        input_mode: "conditions",
        conditions,
        requested_questions: deduplicatedQuestionIds,
      };
    } else {
      const trimmed = equation.trim();
      if (!trimmed) {
        setErrorMessage(t.conicEmptyEquationError);
        return;
      }
      payload = {
        conic_type: conicType,
        input_mode: "equation",
        equation: trimmed,
        requested_questions: deduplicatedQuestionIds,
      };
    }

    setErrorMessage(null);
    setIsSolving(true);
    const apiRes = await solveConics(payload);
    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(language === "km" ? apiRes.messageKm : apiRes.messageEn);
      return;
    }

    setSolution(apiRes.data);
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  const questionTitlesMap = t.conicQuestionTitles[conicType];

  const conditionPointRows = useMemo(() => {
    if (!conditions) return [];
    const rows: Array<{
      key: "vertex" | "center" | "focus" | "co_vertex" | "passing_point";
      titleKm: string;
      titleEn: string;
      label: string;
      x: string;
      y: string;
    }> = [];
    const defs: Array<{
      key: "vertex" | "center" | "focus" | "co_vertex" | "passing_point";
      km: string;
      en: string;
      fallbackLbl: string;
    }> = [
      { key: "vertex", km: "កំពូល", en: "Vertex", fallbackLbl: "S" },
      { key: "center", km: "ផ្ចិត", en: "Center", fallbackLbl: "I" },
      { key: "focus", km: "កំណុំ", en: "Focus", fallbackLbl: "F" },
      { key: "co_vertex", km: "កំពូលរង", en: "Co-vertex", fallbackLbl: "B" },
      { key: "passing_point", km: "កាត់តាម", en: "Passes through", fallbackLbl: "A" },
    ];
    for (const def of defs) {
      const pt = conditions[def.key];
      if (pt) {
        rows.push({
          key: def.key,
          titleKm: def.km,
          titleEn: def.en,
          label: pt.label || def.fallbackLbl,
          x: String(pt.x),
          y: String(pt.y),
        });
      }
    }
    return rows;
  }, [conditions]);

  // -------------------------------------------------------------------------
  // DEDICATED SOLUTIONS VIEW (Opened ONLY by clicking `ដោះស្រាយ`)
  // -------------------------------------------------------------------------
  if (solution !== null) {
    const resolvedType: ConicType = solution.conic_type ?? conicType;
    const solTitleMap = t.conicQuestionTitles[resolvedType];

    return (
      <div className="mx-auto flex w-full max-w-[760px] flex-col gap-4">
        {/* Top Bar: ← ត្រឡប់ក្រោយ + subtle ✓ ផ្ទៀងផ្ទាត់ SymPy badge */}
        <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] pb-3">
          <button
            type="button"
            onClick={() => setSolution(null)}
            className="khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-2 text-sm font-bold text-[var(--fh-text)] transition-colors hover:text-[#0075ff] active:scale-95 dark:hover:text-[#ffffff]"
          >
            <span aria-hidden="true">←</span>
            <span>{t.conicBackButton}</span>
          </button>

          {solution.verified && (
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
          )}
        </div>

        {/* Active MoEYS Textbook Solution Blocks */}
        <ol className="flex min-w-0 flex-col divide-y divide-[var(--fh-border)]">
          {solution.blocks.map((block: ConicQuestionBlock, bIdx: number) => {
            const blockHeading =
              solTitleMap[block.question_id] ||
              (language === "km" ? block.title_km : block.title_en);
            // Separate non-conclusion steps from final `ដូច្នេះ` step so we frame ONLY the final answer in a 1px textbook box
            const stepsWithoutFinalBox = block.steps.filter(
              (s, sIdx) =>
                !(
                  sIdx === block.steps.length - 1 &&
                  (s.connector_km === "ដូច្នេះ" || s.connector_km === "ដូចនេះ")
                )
            );
            const boxedLatex = stripOuterBoxed(block.final_answer_latex);

            return (
              <li key={block.question_id} className="min-w-0 py-5 first:pt-1">
                {/* Plain Bold Step Number + Crisp Accent Triangle Bullet `▸` */}
                <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                  <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                    {bIdx + 1}.
                  </span>
                  <h2 className="khmer-safe flex min-w-0 items-baseline gap-1.5 text-sm font-bold text-[var(--fh-text)]">
                    <span
                      aria-hidden="true"
                      className="shrink-0 text-xs text-[#0075ff] dark:text-[#ffffff]"
                    >
                      ▸
                    </span>
                    <span className="min-w-0 break-words">{blockHeading}</span>
                  </h2>
                </div>

                {/* MoEYS Textbook Steps */}
                {stepsWithoutFinalBox.length > 0 && (
                  <div className="mt-3 flex min-w-0 flex-col gap-2">
                    {stepsWithoutFinalBox.map((step) => {
                      const conn = formatConnectorLine(step, language);
                      return (
                        <div
                          key={step.step_number}
                          className="flex min-w-0 flex-col gap-0.5"
                        >
                          {conn && (
                            <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                              {conn}
                            </p>
                          )}
                          <div className="max-w-full overflow-x-auto overflow-y-hidden py-0.5 pl-4 text-sm text-[var(--fh-text)] no-scrollbar">
                            <MathDisplay
                              latex={step.formal_latex}
                              className="inline-block whitespace-nowrap"
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Plain-Text `ដូច្នេះ:` + Crisp 1px Rectangular Border Framing Final Answer */}
                {boxedLatex && (
                  <div className="mt-3 flex flex-wrap items-center gap-x-2.5 gap-y-2">
                    <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                      {language === "km" ? "ដូច្នេះ:" : "Therefore:"}
                    </span>
                    <div className="max-w-full overflow-x-auto overflow-y-hidden rounded-[2px] border border-[var(--fh-text)] px-3 py-1.5 text-sm font-bold text-[var(--fh-text)] no-scrollbar">
                      <MathDisplay
                        latex={boxedLatex}
                        className="inline-block whitespace-nowrap"
                      />
                    </div>
                  </div>
                )}
              </li>
            );
          })}

          {/* Responsive Theme-Aware SVG Graph Block (shown ONLY if graph was active) */}
          {solution.graph && activeQuestions.some((item) => item.questionId === "graph") && (
            <li className="min-w-0 py-5">
              <div className="mb-3 flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                  {solution.blocks.length + 1}.
                </span>
                <h2 className="khmer-safe flex min-w-0 items-baseline gap-1.5 text-sm font-bold text-[var(--fh-text)]">
                  <span
                    aria-hidden="true"
                    className="shrink-0 text-xs text-[#0075ff] dark:text-[#ffffff]"
                  >
                    ▸
                  </span>
                  <span className="min-w-0 break-words">
                    {solTitleMap.graph}
                  </span>
                </h2>
              </div>
              <ConicGraphSvg
                graph={solution.graph}
                ariaLabel={solTitleMap.graph}
              />
            </li>
          )}
        </ol>
      </div>
    );
  }

  // -------------------------------------------------------------------------
  // INPUT & SCAN VIEWS
  // -------------------------------------------------------------------------
  return (
    <>
      <div
        className={`mx-auto flex w-full max-w-[460px] flex-col gap-3.5 ${
          isKeypadOpen ? "pb-[340px]" : ""
        }`}
      >
        {/* Secondary Mode Tabs (exact same 2-column underline tabs as `វ៉ិចទ័រ`) */}
        <div
          role="tablist"
          aria-label="Conics input method"
          className="grid grid-cols-2 border-b border-[var(--fh-border)]"
        >
          <button
            type="button"
            role="tab"
            aria-selected={entryTab === "manual"}
            onClick={() => {
              setEntryTab("manual");
              setScanError(null);
            }}
            className={`khmer-safe relative min-h-[44px] px-2 text-xs font-bold transition-colors sm:text-sm ${
              entryTab === "manual"
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            <span>{t.vecManualTab}</span>
            {entryTab === "manual" && (
              <span
                aria-hidden="true"
                className="absolute right-0 bottom-0 left-0 h-[2px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
              />
            )}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={entryTab === "scan"}
            onClick={() => {
              closeKeypad();
              setEntryTab("scan");
            }}
            className={`khmer-safe relative min-h-[44px] px-2 text-xs font-bold transition-colors sm:text-sm ${
              entryTab === "scan"
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            <span>{t.vecScanTab}</span>
            {entryTab === "scan" && (
              <span
                aria-hidden="true"
                className="absolute right-0 bottom-0 left-0 h-[2px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
              />
            )}
          </button>
        </div>

        {/* SCAN EXERCISE VIEW (`ស្កេនលំហាត់`) */}
        {entryTab === "scan" ? (
          <section
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragOver(true);
            }}
            onDragLeave={() => setIsDragOver(false)}
            onDrop={handleDrop}
            className={`rounded-2xl border bg-[var(--fh-surface)] p-4 transition-colors ${
              isDragOver
                ? "border-[#0075ff] dark:border-[#ffffff]"
                : "border-[var(--fh-border)]"
            }`}
          >
            <h2 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
              {t.conicScanHeading}
            </h2>

            {/* Hidden Native Inputs */}
            <input
              ref={cameraInputRef}
              type="file"
              accept="image/*"
              capture="environment"
              className="hidden"
              onChange={handleFileInputChange}
            />
            <input
              ref={uploadInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleFileInputChange}
            />

            {scanPreviewUrl && (
              <div className="mt-3 overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1.5">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={scanPreviewUrl}
                  alt={t.conicScanHeading}
                  className="mx-auto max-h-[180px] w-full rounded-lg object-contain"
                />
              </div>
            )}

            {isScanning ? (
              <div
                role="status"
                className="khmer-safe mt-4 flex min-h-[48px] w-full items-center justify-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-sm font-bold text-[var(--fh-text)]"
              >
                <span
                  aria-hidden="true"
                  className="h-4 w-4 animate-spin rounded-full border-2 border-[#0075ff] border-t-transparent dark:border-[#ffffff] dark:border-t-transparent"
                />
                <span>{t.conicScanReadingStatus}</span>
              </div>
            ) : (
              <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => cameraInputRef.current?.click()}
                  className="khmer-safe flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold text-[#ffffff] transition-opacity hover:opacity-90 dark:bg-[#F4F4F5] dark:text-[#09090B]"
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
                  className="khmer-safe flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-sm font-semibold text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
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
            )}

            {!isScanning && scanError && (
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
                      setScanError(null);
                      uploadInputRef.current?.click();
                    }}
                    className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl bg-[#0075ff] px-3.5 text-xs font-bold text-[#ffffff] transition-opacity hover:opacity-90 dark:bg-[#F4F4F5] dark:text-[#09090B]"
                  >
                    {t.fsScanRetryButton}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setScanError(null);
                      setEntryTab("manual");
                    }}
                    className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] px-3.5 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                  >
                    {t.fsSwitchToManualButton}
                  </button>
                </div>
              </div>
            )}
          </section>
        ) : (
          /* MANUAL INPUT VIEW (`វាយបញ្ចូលផ្ទាល់`) */
          <>
            {/* Dismissible Verification Banner (shown ONLY after returning from a scan) */}
            {showScanBanner && (
              <div
                role="status"
                className="flex items-start justify-between gap-2 rounded-xl border border-[#DBEAFE] bg-[#EFF6FF]/80 px-3 py-2.5 text-xs text-[#0F172A] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <p className="khmer-safe font-semibold text-[#0075ff] dark:text-[#ffffff]">
                    {t.conicScanSuccessBanner}
                  </p>
                  {scanNotes && (
                    <p className="khmer-safe text-[11px] text-[var(--fh-muted)]">
                      {t.vecScanNotesPrefix}: {scanNotes}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setShowScanBanner(false)}
                  aria-label={t.vecScanDismissLabel}
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm text-[var(--fh-muted)] hover:bg-black/5 hover:text-[var(--fh-text)] dark:hover:bg-white/10"
                >
                  ×
                </button>
              </div>
            )}

            {/* Single Formatted Math Input Box OR Extracted Editable Condition-Scan Givens */}
            {inputMode === "conditions" && conditions ? (
              <section className="flex flex-col gap-2.5 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.conicConditionsHeading} ({t.conicTypeLabels[conicType]})
                  </span>
                  <button
                    type="button"
                    onClick={handleSwitchBackToEquation}
                    className="khmer-safe min-h-[34px] rounded-lg px-2 text-xs font-semibold text-[#0075ff] hover:bg-[#0075ff]/10 dark:text-[#ffffff] dark:hover:bg-[#ffffff]/10"
                  >
                    {t.conicSwitchToEquationButton}
                  </button>
                </div>

                {/* Extracted Editable Points */}
                {conditionPointRows.map((row) => (
                  <div key={row.key} className="flex items-center gap-1.5">
                    <span className="khmer-safe w-20 shrink-0 truncate text-xs font-semibold text-[var(--fh-muted)]">
                      {language === "km" ? row.titleKm : row.titleEn} {row.label}
                    </span>
                    <input
                      type="text"
                      value={row.x}
                      onChange={(e) =>
                        updateConditionPoint(row.key, "x", e.target.value)
                      }
                      aria-label={`${row.label} x`}
                      className="min-h-[42px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                    />
                    <input
                      type="text"
                      value={row.y}
                      onChange={(e) =>
                        updateConditionPoint(row.key, "y", e.target.value)
                      }
                      aria-label={`${row.label} y`}
                      className="min-h-[42px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                    />
                  </div>
                ))}

                {/* Extracted Directrix */}
                {conditions.directrix && (
                  <div className="flex items-center gap-1.5">
                    <span className="khmer-safe w-20 shrink-0 text-xs font-semibold text-[var(--fh-muted)]">
                      D: {conditions.directrix.axis} =
                    </span>
                    <input
                      type="text"
                      value={String(conditions.directrix.value)}
                      onChange={(e) =>
                        updateConditionDirectrix(
                          conditions.directrix?.axis ?? "x",
                          e.target.value
                        )
                      }
                      aria-label="Directrix value"
                      className="min-h-[42px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                    />
                  </div>
                )}

                {/* Extracted Unknown Point Queries (e.g. B(x_1, -8)) */}
                {conditions.unknown_point_queries &&
                  conditions.unknown_point_queries.map((q, qIdx) => (
                    <div key={qIdx} className="flex items-center gap-1.5">
                      <span className="khmer-safe w-20 shrink-0 truncate text-xs font-semibold text-[var(--fh-muted)]">
                        {q.label}
                      </span>
                      <input
                        type="text"
                        value={String(q.x)}
                        onChange={(e) =>
                          updateUnknownQuery(qIdx, "x", e.target.value)
                        }
                        aria-label={`${q.label} x`}
                        className="min-h-[42px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                      />
                      <input
                        type="text"
                        value={String(q.y)}
                        onChange={(e) =>
                          updateUnknownQuery(qIdx, "y", e.target.value)
                        }
                        aria-label={`${q.label} y`}
                        className="min-h-[42px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                      />
                    </div>
                  ))}
              </section>
            ) : (
              <VisualMathField
                ref={mathFieldRef}
                value={equation}
                placeholder={t.conicEquationPlaceholder}
                ariaLabel={`${t.conicTypeLabels[conicType]} equation`}
                isActive={isKeypadOpen}
                showClearButton
                clearAriaLabel={t.clearButton}
                onChange={(nextLatex) => {
                  setEquation(nextLatex);
                  setErrorMessage(null);
                }}
                onActivate={() => setIsKeypadOpen(true)}
                onSubmit={() => void handleSolve()}
              />
            )}

            {/* Non-Expanding Hairline-Separated `សំណួរ` List + Dashed `+ បន្ថែមសំណួរ` + Bottom `ដោះស្រាយ` */}
            <section className="flex flex-col gap-2.5 pt-1">
              <div className="flex items-baseline justify-between gap-2 px-0.5">
                <h2 className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                  {t.vecQuestionsHeading}
                </h2>
                <span className="khmer-safe text-xs text-[var(--fh-muted)]">
                  {activeQuestions.length} {t.fsActivePartsUnit}
                </span>
              </div>

              {activeQuestions.length > 0 ? (
                <ol className="flex flex-col divide-y divide-[var(--fh-border)] border-y border-[var(--fh-border)]">
                  {activeQuestions.map((item, idx) => (
                    <li
                      key={item.id}
                      className="flex min-h-[44px] min-w-0 items-center justify-between gap-2 py-1"
                    >
                      <div className="khmer-safe flex min-w-0 flex-1 items-baseline gap-2 text-sm text-[var(--fh-text)]">
                        <span className="shrink-0 font-bold text-[var(--fh-text)]">
                          {idx + 1}.
                        </span>
                        <span className="min-w-0 flex-1 truncate font-medium">
                          {questionTitlesMap[item.questionId]}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleRemoveQuestion(item.id)}
                        aria-label={`${t.vecRemoveQuestionLabel} ${idx + 1}`}
                        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-base text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 active:scale-95 dark:hover:text-red-400"
                      >
                        ×
                      </button>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="khmer-safe border-y border-[var(--fh-border)] py-3 text-xs text-[var(--fh-muted)]">
                  {t.vecEmptyQuestionsHint}
                </p>
              )}

              {/* Full-Width Dashed `+ បន្ថែមសំណួរ` Button (always unlocked, matching Vector & Complex) */}
              <button
                type="button"
                aria-expanded={isQuestionPickerOpen}
                onClick={() => {
                  closeKeypad();
                  setIsQuestionPickerOpen((prev) => !prev);
                }}
                className="khmer-safe inline-flex min-h-[44px] w-full items-center justify-center rounded-xl border border-dashed border-[var(--fh-border)] bg-transparent px-4 text-xs font-bold text-[#0075ff] transition-colors hover:border-[#0075ff] hover:bg-[#0075ff]/5 active:scale-[0.99] dark:text-[#ffffff] dark:hover:border-[#ffffff] dark:hover:bg-[#ffffff]/5"
              >
                {t.vecAddQuestionButton}
              </button>

              {/* Inline Hairline Picker for Supported Conic Questions */}
              {isQuestionPickerOpen && (
                <ul className="flex flex-col divide-y divide-[var(--fh-border)] rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
                  {supportedQuestionsForPicker.map((qid) => (
                    <li key={qid}>
                      <button
                        type="button"
                        onClick={() => handleAddQuestion(qid)}
                        className="khmer-safe flex min-h-[44px] w-full items-center gap-2 px-3.5 text-left text-sm font-medium text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[#0075ff] active:scale-[0.99] dark:hover:text-[#ffffff]"
                      >
                        <span
                          aria-hidden="true"
                          className="shrink-0 font-bold text-[#0075ff] dark:text-[#ffffff]"
                        >
                          +
                        </span>
                        <span className="min-w-0 flex-1 truncate">
                          {questionTitlesMap[qid]}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              {/* Inline Bilingual Error Banner */}
              {errorMessage && (
                <div
                  role="alert"
                  className="khmer-safe rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs font-semibold text-red-600 dark:text-red-400"
                >
                  {errorMessage}
                </div>
              )}

              {/* Full-Width Solid `ដោះស្រាយ` Button at Bottom (matching VectorWorkspace.tsx) */}
              <button
                type="button"
                disabled={
                  isSolving ||
                  activeQuestions.length === 0 ||
                  (inputMode === "equation" && equation.trim().length === 0)
                }
                onClick={() => void handleSolve()}
                className="khmer-safe mt-1 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 dark:bg-[#F4F4F5] dark:text-[#09090B]"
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
          </>
        )}
      </div>

      {/* Existing Khcalc Smart Docked Math Keyboard (NO custom keyboard built) */}
      <SmartDockedKeypad
        mode={isKeypadOpen && entryTab === "manual" && inputMode === "equation" ? "math" : null}
        lastMode="math"
        language={language}
        onInsertMath={(tpl: string) => mathFieldRef.current?.insert(tpl)}
        onMathCommand={(cmd: MathEditCommand) =>
          mathFieldRef.current?.executeCommand(cmd)
        }
        onClearMath={() => mathFieldRef.current?.clear()}
        onInsertDomainToken={() => {}}
        onDone={closeKeypad}
      />
    </>
  );
});
