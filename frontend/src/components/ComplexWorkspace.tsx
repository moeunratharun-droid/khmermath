"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import type { Language } from "@/types/solver";
import type {
  ComplexInputMode,
  ComplexPowerQuery,
  ComplexQuestionBlock,
  ComplexQuestionId,
  ComplexRootQuery,
  ComplexScanResponse,
  ComplexSolveRequest,
  ComplexSolveResponse,
  ComplexUiQuestionId,
  ComplexVariableDef,
} from "@/types/complex";
import { UI_STRINGS } from "@/lib/i18n";
import {
  scanComplexProblem,
  solveComplex,
  type VectorSolutionStep,
} from "@/lib/api";
import { MathDisplay } from "@/components/MathDisplay";
import { OcrScanPreviewCard } from "@/components/OcrScanPreviewCard";
import { UnderlineTabBar } from "@/components/UnderlineTabBar";
import { useSwipeTabs } from "@/lib/useSwipeNavigation";
import type { NewHistoryEntryInput } from "@/lib/solveHistory";
import {
  VisualMathField,
  type MathEditCommand,
  type VisualMathFieldHandle,
} from "@/components/function-study/VisualMathField";
import { SmartDockedKeypad } from "@/components/function-study/SmartDockedKeypad";

export interface ComplexWorkspaceHandle {
  insertLatex: (latex: string) => void;
  resetSolutionView: () => void;
  restoreHistorySnapshot: (payload: Record<string, unknown>) => void;
}

interface ComplexWorkspaceProps {
  language: Language;
  onSolvedHistory?: (entry: NewHistoryEntryInput) => void;
}

type ComplexEntryTab = "manual" | "scan";

interface ComplexQuestionItem {
  id: string;
  questionId: ComplexUiQuestionId;
  /** Used when `questionId === "power"` */
  powerTarget?: string;
  powerExponent?: number;
  /** Used when `questionId === "nth_roots"` */
  rootDegree?: number;
  rootTarget?: string;
}

const ALL_PICKER_QUESTION_IDS: readonly ComplexUiQuestionId[] = [
  "algebraic_form",
  "conjugate",
  "reciprocal",
  "real_imag",
  "modulus_arg",
  "trig_form",
  "exp_form",
  "power",
  "nth_roots",
  "solve_equation",
  "chained_eval",
];

const VAR_NAME_RE = /^[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?$/;
const KHMER_CHAR_RE = /[\u1780-\u17FF]/;

function canonicalVarName(raw: string): string {
  const s = raw.trim().replace(/^\$|\$$/g, "").replace(/\s+/g, "");
  const m1 = s.match(/^([A-Za-z])_\{(\d+)\}$/);
  if (m1) return `${m1[1]}_${m1[2]}`;
  const m2 = s.match(/^([A-Za-z])(\d+)$/);
  if (m2) return `${m2[1]}_${m2[2]}`;
  return s;
}

function stripOuterBoxed(latex: string): string {
  const s = latex.trim();
  const match = s.match(/^\\boxed\{([\s\S]*)\}$/);
  return match ? match[1].trim() : s;
}

function formatConnectorLine(
  step: VectorSolutionStep,
  language: Language
): string {
  if (step.is_continuation) return "";
  const conn = (
    language === "en"
      ? step.connector_en || step.connector_km || step.formal_khmer_prefix
      : step.connector_km || step.formal_khmer_prefix
  ).trim();
  if (!conn) return "";
  return conn.endsWith(":") ? conn : `${conn}:`;
}

/**
 * Clean MathLive spacing tokens around separators (`;`, `,`) so chained definitions
 * like `z_1 = \sqrt{3}-i;\; z_2 = 2(1-i);\; Z = \frac{z_1^7}{z_2^6}` parse cleanly.
 */
function parseManualInput(rawLatex: string): {
  inputMode: ComplexInputMode;
  expression?: string;
  equation?: string;
  definitions?: ComplexVariableDef[];
  inferredTargetVar?: string;
  definedVarNames: string[];
} {
  const cleaned = rawLatex
    .replace(/\\(?:qquad|quad|;|,|:|!)/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  // 1. Check semicolon / newline separated chained assignments
  const semiParts = cleaned
    .split(/[;\n]+/)
    .map((p) => p.trim())
    .filter(Boolean);

  if (semiParts.length >= 2) {
    const defs: ComplexVariableDef[] = [];
    let allValid = true;
    for (const part of semiParts) {
      const eqIdx = part.indexOf("=");
      if (eqIdx <= 0) {
        allValid = false;
        break;
      }
      const lhs = canonicalVarName(part.slice(0, eqIdx));
      const rhs = part.slice(eqIdx + 1).trim();
      if (!VAR_NAME_RE.test(lhs) || !rhs) {
        allValid = false;
        break;
      }
      defs.push({ name: lhs, expression: rhs });
    }
    if (allValid && defs.length >= 2) {
      const names = defs.map((d) => d.name);
      return {
        inputMode: "chained",
        definitions: defs,
        inferredTargetVar: names[names.length - 1],
        definedVarNames: names,
      };
    }
  }

  // 2. Check comma-separated chained assignments ONLY if every segment is `var = expr`
  if (cleaned.includes(",") && cleaned.includes("=")) {
    const commaParts = cleaned
      .split(",")
      .map((p) => p.trim())
      .filter(Boolean);
    if (commaParts.length >= 2) {
      const defs: ComplexVariableDef[] = [];
      let allValid = true;
      for (const part of commaParts) {
        const eqIdx = part.indexOf("=");
        if (eqIdx <= 0) {
          allValid = false;
          break;
        }
        const lhs = canonicalVarName(part.slice(0, eqIdx));
        const rhs = part.slice(eqIdx + 1).trim();
        if (!VAR_NAME_RE.test(lhs) || !rhs) {
          allValid = false;
          break;
        }
        defs.push({ name: lhs, expression: rhs });
      }
      if (allValid && defs.length >= 2) {
        const names = defs.map((d) => d.name);
        return {
          inputMode: "chained",
          definitions: defs,
          inferredTargetVar: names[names.length - 1],
          definedVarNames: names,
        };
      }
    }
  }

  // 3. Single `=` -> distinguish assignment `z_1 = ...` vs equation in `z` / `\overline{z}`
  if (cleaned.includes("=")) {
    const eqIdx = cleaned.indexOf("=");
    const lhsRaw = cleaned.slice(0, eqIdx).trim();
    const rhsRaw = cleaned.slice(eqIdx + 1).trim();
    const lhsVar = canonicalVarName(lhsRaw);
    const rhsHasZ = /(?<![A-Za-z])z(?![A-Za-z])|\\(?:overline|bar)\s*\{?\s*z/i.test(
      rhsRaw
    );
    const hasSecondEq = rhsRaw.includes("=");

    if (
      !hasSecondEq &&
      VAR_NAME_RE.test(lhsVar) &&
      lhsVar.toLowerCase() !== "i" &&
      lhsVar.toLowerCase() !== "e" &&
      rhsRaw.length > 0 &&
      !rhsHasZ
    ) {
      return {
        inputMode: "expression",
        expression: rhsRaw,
        inferredTargetVar: lhsVar,
        definedVarNames: [lhsVar],
      };
    }

    return {
      inputMode: "equation",
      equation: cleaned,
      definedVarNames: ["z"],
    };
  }

  // 4. Plain expression mode
  return {
    inputMode: "expression",
    expression: cleaned,
    inferredTargetVar: "z",
    definedVarNames: ["z"],
  };
}

function createInitialQuestionItems(): ComplexQuestionItem[] {
  return [
    { id: "init-1", questionId: "algebraic_form" },
    { id: "init-2", questionId: "conjugate" },
    { id: "init-3", questionId: "modulus_arg" },
    { id: "init-4", questionId: "trig_form" },
  ];
}

export const ComplexWorkspace = forwardRef<
  ComplexWorkspaceHandle,
  ComplexWorkspaceProps
>(function ComplexWorkspace({ language, onSolvedHistory }, ref) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<ComplexEntryTab>("manual");
  const entrySwipeHandlers = useSwipeTabs({
    currentIndex: entryTab === "manual" ? 0 : 1,
    totalTabs: 2,
    onSelectIndex: (idx) => {
      setScanError(null);
      if (idx === 1) {
        setIsKeypadOpen(false);
        setEntryTab("scan");
      } else {
        setEntryTab("manual");
      }
    },
  });
  const [rawInput, setRawInput] = useState<string>("");
  const [scannedTargetVar, setScannedTargetVar] = useState<string | null>(null);
  const [questionItems, setQuestionItems] = useState<ComplexQuestionItem[]>(
    createInitialQuestionItems
  );
  const itemCounterRef = useRef(10);

  // Picker state (`+ បន្ថែមសំណួរ` — NEVER capped/disabled)
  const [isPickerOpen, setIsPickerOpen] = useState(false);
  const [activeParamType, setActiveParamType] = useState<
    "power" | "nth_roots" | null
  >(null);
  const [draftPowerTarget, setDraftPowerTarget] = useState("z");
  const [draftPowerExponent, setDraftPowerExponent] = useState("4");
  const [draftRootDegree, setDraftRootDegree] = useState("3");
  const [pickerError, setPickerError] = useState<string | null>(null);

  // Existing Khcalc visual math field & smart docked keypad state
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
  const [solution, setSolution] = useState<ComplexSolveResponse | null>(null);
  const [expandedSteps, setExpandedSteps] = useState<Record<string, boolean>>(
    {}
  );

  const nextItemId = useCallback(() => {
    itemCounterRef.current += 1;
    return `cx-q-${itemCounterRef.current}`;
  }, []);

  useImperativeHandle(ref, () => ({
    insertLatex(latex: string) {
      setSolution(null);
      setEntryTab("manual");
      setErrorMessage(null);
      if (mathFieldRef.current) {
        mathFieldRef.current.insert(latex);
      } else {
        setRawInput((prev) => prev + latex);
      }
    },
    resetSolutionView() {
      setSolution(null);
      setErrorMessage(null);
      setEntryTab("manual");
      setIsPickerOpen(false);
      setActiveParamType(null);
    },
    restoreHistorySnapshot(payload: Record<string, unknown>) {
      if (typeof payload.rawInput === "string") {
        setRawInput(payload.rawInput);
      }
      if (Array.isArray(payload.questionItems)) {
        setQuestionItems(payload.questionItems as ComplexQuestionItem[]);
      }
      if (payload.solution && typeof payload.solution === "object") {
        setSolution(payload.solution as ComplexSolveResponse);
      } else {
        setSolution(null);
      }
      setExpandedSteps({});
      setEntryTab("manual");
      setErrorMessage(null);
      setIsPickerOpen(false);
      setActiveParamType(null);
    },
  }));

  const closeKeypad = useCallback(() => {
    setIsKeypadOpen(false);
    mathFieldRef.current?.blur();
  }, []);

  // Close docked keypad cleanly when leaving manual entry or opening solution
  useEffect(() => {
    if (entryTab !== "manual" || solution !== null) {
      const raf = window.requestAnimationFrame(() => {
        setIsKeypadOpen(false);
      });
      return () => window.cancelAnimationFrame(raf);
    }
    return undefined;
  }, [entryTab, solution]);

  const applyScannedComplex = useCallback(
    (data: ComplexScanResponse) => {
      // Populate single VisualMathField input box cleanly
      if (data.input_mode === "chained" && data.definitions.length > 0) {
        const joined = data.definitions
          .map((d) => `${d.name} = ${d.expression}`)
          .join(";\\; ");
        setRawInput(joined);
        const lastDef = data.definitions[data.definitions.length - 1]?.name;
        setScannedTargetVar(data.target_variable ?? lastDef ?? null);
        if (lastDef) {
          setDraftPowerTarget(lastDef);
        }
      } else if (data.input_mode === "equation" && data.equation) {
        setRawInput(data.equation);
        setScannedTargetVar(null);
        setDraftPowerTarget("z");
      } else {
        setRawInput(data.expression ?? "");
        setScannedTargetVar(data.target_variable ?? null);
        setDraftPowerTarget(data.target_variable ?? "z");
      }

      // Build editable question items (ignoring `argand_graph`)
      const nextItems: ComplexQuestionItem[] = [];
      const scannedQs = (data.requested_questions ?? []).filter(
        (q): q is ComplexUiQuestionId => q !== "argand_graph"
      );

      for (const qid of scannedQs) {
        if (qid === "power") {
          continue; // handled below from `power_queries`
        }
        if (qid === "nth_roots") {
          continue; // handled below from `root_query`
        }
        if (!nextItems.some((item) => item.questionId === qid)) {
          nextItems.push({ id: nextItemId(), questionId: qid });
        }
      }

      if (data.power_queries && data.power_queries.length > 0) {
        for (const pq of data.power_queries.slice(0, 8)) {
          nextItems.push({
            id: nextItemId(),
            questionId: "power",
            powerTarget: canonicalVarName(pq.target || "z") || "z",
            powerExponent: pq.exponent,
          });
        }
      }

      if (data.root_query) {
        nextItems.push({
          id: nextItemId(),
          questionId: "nth_roots",
          rootDegree: Math.min(12, Math.max(2, data.root_query.degree)),
          rootTarget: data.root_query.target ?? undefined,
        });
      }

      if (nextItems.length === 0) {
        if (data.input_mode === "equation") {
          nextItems.push({ id: nextItemId(), questionId: "solve_equation" });
        } else if (data.input_mode === "chained") {
          nextItems.push(
            { id: nextItemId(), questionId: "chained_eval" },
            { id: nextItemId(), questionId: "modulus_arg" },
            { id: nextItemId(), questionId: "trig_form" }
          );
        } else {
          nextItems.push(...createInitialQuestionItems());
        }
      }

      setQuestionItems(nextItems);
      setScanNotes(data.notes ?? null);
      setShowScanBanner(true);
      setScanError(null);
      setErrorMessage(null);
      setSolution(null);
      setIsPickerOpen(false);
      setActiveParamType(null);
      setEntryTab("manual");
    },
    [nextItemId]
  );

  const handleScanFile = useCallback(
    async (file: File) => {
      if (isScanning) return;
      setIsScanning(true);
      setScanError(null);
      setErrorMessage(null);

      const res = await scanComplexProblem(file);
      setIsScanning(false);

      if (res.ok) {
        setScanPreviewUrl(res.previewUrl);
        applyScannedComplex(res.data);
        return;
      }

      if (res.previewUrl) {
        setScanPreviewUrl(res.previewUrl);
      }
      setScanError(language === "km" ? res.messageKm : res.messageEn);
    },
    [applyScannedComplex, isScanning, language]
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
    setQuestionItems((prev) => prev.filter((item) => item.id !== itemId));
  }

  function handleSelectPickerQuestion(qid: ComplexUiQuestionId) {
    setPickerError(null);
    setErrorMessage(null);

    if (qid === "power") {
      const parsed = parseManualInput(rawInput);
      const defaultTarget =
        parsed.definedVarNames[parsed.definedVarNames.length - 1] ?? "z";
      setDraftPowerTarget(defaultTarget);
      setActiveParamType("power");
      return;
    }

    if (qid === "nth_roots") {
      setActiveParamType("nth_roots");
      return;
    }

    setActiveParamType(null);
    setQuestionItems((prev) => [
      ...prev,
      { id: nextItemId(), questionId: qid },
    ]);
    setIsPickerOpen(false);
  }

  function handleConfirmAddPower() {
    setPickerError(null);
    const existingPowers = questionItems.filter(
      (i) => i.questionId === "power"
    ).length;
    if (existingPowers >= 8) {
      setPickerError(t.complexMaxPowersError);
      return;
    }
    const expNum = Number.parseInt(draftPowerExponent.trim(), 10);
    if (
      !Number.isFinite(expNum) ||
      String(expNum) !== draftPowerExponent.trim().replace(/^\+/, "") ||
      expNum < -100000 ||
      expNum > 100000
    ) {
      setPickerError(t.complexInvalidExponentError);
      return;
    }
    const cleanTarget = canonicalVarName(draftPowerTarget || "z");
    const safeTarget = VAR_NAME_RE.test(cleanTarget) ? cleanTarget : "z";

    setQuestionItems((prev) => [
      ...prev,
      {
        id: nextItemId(),
        questionId: "power",
        powerTarget: safeTarget,
        powerExponent: expNum,
      },
    ]);
    setActiveParamType(null);
    setIsPickerOpen(false);
  }

  function handleConfirmAddNthRoots() {
    setPickerError(null);
    const degNum = Number.parseInt(draftRootDegree.trim(), 10);
    if (
      !Number.isFinite(degNum) ||
      String(degNum) !== draftRootDegree.trim() ||
      degNum < 2 ||
      degNum > 12
    ) {
      setPickerError(t.complexInvalidDegreeError);
      return;
    }
    setQuestionItems((prev) => [
      ...prev.filter((item) => item.questionId !== "nth_roots"),
      {
        id: nextItemId(),
        questionId: "nth_roots",
        rootDegree: degNum,
      },
    ]);
    setActiveParamType(null);
    setIsPickerOpen(false);
  }

  function formatQuestionRowLabel(item: ComplexQuestionItem): string {
    const base = t.complexQuestionTitles[item.questionId];
    if (item.questionId === "power" && item.powerExponent !== undefined) {
      const target = item.powerTarget || "z";
      return `${base}: ${target}^${item.powerExponent}`;
    }
    if (item.questionId === "nth_roots" && item.rootDegree !== undefined) {
      return `${base} (n = ${item.rootDegree})`;
    }
    return base;
  }

  function toggleStepExplanation(stepKey: string) {
    setExpandedSteps((prev) => ({
      ...prev,
      [stepKey]: !prev[stepKey],
    }));
  }

  async function handleSolve() {
    closeKeypad();

    const trimmed = rawInput.trim();
    if (!trimmed) {
      setErrorMessage(t.complexEmptyInputError);
      return;
    }
    if (questionItems.length === 0) {
      setErrorMessage(t.complexNoQuestionsError);
      return;
    }

    const parsed = parseManualInput(trimmed);

    // Build deduplicated `requested_questions` strictly valid against schemas.py (NEVER includes argand_graph)
    const reqQs: ComplexQuestionId[] = [];
    const powerQueries: ComplexPowerQuery[] = [];
    let rootQuery: ComplexRootQuery | null = null;

    if (
      parsed.inputMode === "equation" &&
      !questionItems.some((item) => item.questionId === "solve_equation")
    ) {
      reqQs.push("solve_equation");
    }
    if (
      parsed.inputMode === "chained" &&
      !questionItems.some((item) => item.questionId === "chained_eval")
    ) {
      reqQs.push("chained_eval");
    }

    for (const item of questionItems) {
      if (item.questionId === "power") {
        const exp = item.powerExponent ?? 2;
        if (exp >= -100000 && exp <= 100000 && powerQueries.length < 8) {
          const tgt = item.powerTarget || parsed.inferredTargetVar || "z";
          powerQueries.push({
            target: VAR_NAME_RE.test(tgt) ? tgt : "z",
            exponent: exp,
          });
          if (!reqQs.includes("power")) {
            reqQs.push("power");
          }
        }
      } else if (item.questionId === "nth_roots") {
        const deg = Math.min(12, Math.max(2, item.rootDegree ?? 3));
        rootQuery = {
          degree: deg,
          target: item.rootTarget ?? parsed.inferredTargetVar ?? null,
        };
        if (!reqQs.includes("nth_roots")) {
          reqQs.push("nth_roots");
        }
      } else if (!reqQs.includes(item.questionId)) {
        // Avoid sending `chained_eval` when not in chained mode or `solve_equation` when not in equation mode
        if (
          item.questionId === "chained_eval" &&
          parsed.inputMode !== "chained"
        ) {
          if (!reqQs.includes("algebraic_form")) {
            reqQs.push("algebraic_form");
          }
        } else if (
          item.questionId === "solve_equation" &&
          parsed.inputMode !== "equation"
        ) {
          if (!reqQs.includes("algebraic_form")) {
            reqQs.push("algebraic_form");
          }
        } else {
          reqQs.push(item.questionId);
        }
      }
    }

    const validTargetVar =
      scannedTargetVar && parsed.definedVarNames.includes(scannedTargetVar)
        ? scannedTargetVar
        : parsed.inferredTargetVar ?? null;

    const payload: ComplexSolveRequest = {
      input_mode: parsed.inputMode,
      expression: parsed.inputMode === "expression" ? parsed.expression : null,
      equation: parsed.inputMode === "equation" ? parsed.equation : null,
      definitions:
        parsed.inputMode === "chained" ? parsed.definitions ?? [] : [],
      power_queries: powerQueries,
      root_query: rootQuery,
      target_variable:
        validTargetVar && VAR_NAME_RE.test(validTargetVar)
          ? validTargetVar
          : null,
      requested_questions: reqQs,
    };

    setErrorMessage(null);
    setIsSolving(true);
    const apiRes = await solveComplex(payload);
    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(language === "km" ? apiRes.messageKm : apiRes.messageEn);
      return;
    }

    setExpandedSteps({});
    setSolution(apiRes.data);
    onSolvedHistory?.({
      mode: "complex",
      titleLatex: rawInput.trim(),
      titleText: rawInput.trim(),
      subtitleKm: `ចំនួនកុំផ្លិច · ${questionItems.length} សំណួរ`,
      subtitleEn: `Complex · ${questionItems.length} parts`,
      payload: {
        rawInput,
        questionItems,
        solution: apiRes.data,
      },
    });
  }

  // Localize OCR notes strictly (never leak raw English text in Khmer mode)
  const localizedScanNote = (() => {
    if (!scanNotes || !scanNotes.trim()) return null;
    if (language === "km" && !KHMER_CHAR_RE.test(scanNotes)) {
      return t.complexScanReviewNoteFallback;
    }
    return scanNotes;
  })();

  // -------------------------------------------------------------------------
  // DEDICATED SOLUTIONS VIEW (Text & KaTeX Only — ZERO Argand Graph / SVG)
  // -------------------------------------------------------------------------
  if (solution !== null) {
    const visibleBlocks = solution.blocks.filter(
      (b: ComplexQuestionBlock) => b.question_id !== "argand_graph"
    );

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

        {/* Active MoEYS Textbook Solution Blocks (Text & KaTeX Only) */}
        <ol className="flex min-w-0 flex-col divide-y divide-[var(--fh-border)]">
          {visibleBlocks.map((block: ComplexQuestionBlock, bIdx: number) => {
            const blockHeading =
              language === "km" ? block.title_km : block.title_en;

            // Separate non-conclusion steps from final `ដូចនេះ` step so ONLY final answer sits in 1px box
            const stepsWithoutFinalBox = block.steps.filter(
              (s, sIdx) =>
                !(
                  sIdx === block.steps.length - 1 &&
                  (s.connector_km === "ដូចនេះ" || s.connector_km === "ដូច្នេះ")
                )
            );
            const boxedLatex = stripOuterBoxed(block.final_answer_latex);

            return (
              <li
                key={`${block.question_id}-${bIdx}`}
                className="min-w-0 py-5 first:pt-1"
              >
                {/* Clean Numbering (`1.`, `2.`) + Heading — NO double dots */}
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

                {/* MoEYS Textbook Steps + Collapsible Tap-to-Reveal Explanations */}
                {stepsWithoutFinalBox.length > 0 && (
                  <div className="mt-3 flex min-w-0 flex-col gap-2">
                    {stepsWithoutFinalBox.map((step) => {
                      const conn = formatConnectorLine(step, language);
                      const stepKey = `${block.question_id}-${bIdx}-${step.step_number}`;
                      const explanationText =
                        language === "km"
                          ? step.explanation_km
                          : step.explanation_en;
                      const isExpanded = Boolean(expandedSteps[stepKey]);

                      return (
                        <div
                          key={stepKey}
                          className="flex min-w-0 flex-col gap-0.5"
                        >
                          <div className="flex items-baseline justify-between gap-2">
                            {conn ? (
                              <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                                {conn}
                              </p>
                            ) : (
                              <span />
                            )}
                            {explanationText && (
                              <button
                                type="button"
                                onClick={() => toggleStepExplanation(stepKey)}
                                aria-expanded={isExpanded}
                                className="khmer-safe shrink-0 rounded-md px-1.5 py-0.5 text-[11px] font-medium text-[var(--fh-muted)] transition-colors hover:text-[#0075ff] dark:hover:text-[#ffffff]"
                              >
                                {isExpanded
                                  ? t.complexHideExplainToggle
                                  : t.complexExplainToggle}
                              </button>
                            )}
                          </div>

                          <div
                            onClick={() => {
                              if (explanationText) {
                                toggleStepExplanation(stepKey);
                              }
                            }}
                            className="max-w-full cursor-pointer overflow-x-auto overflow-y-hidden py-0.5 pl-4 text-sm text-[var(--fh-text)] no-scrollbar"
                          >
                            <MathDisplay
                              latex={step.formal_latex}
                              className="inline-block whitespace-nowrap"
                            />
                          </div>

                          {isExpanded && explanationText && (
                            <p className="khmer-safe ml-4 border-l-2 border-[#0075ff]/50 py-0.5 pl-2.5 text-xs leading-relaxed text-[var(--fh-muted)] dark:border-[#ffffff]/40">
                              {explanationText}
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Plain-Text `ដូចនេះ:` + Crisp 1px Rectangular Border Framing Final Answer */}
                {boxedLatex && (
                  <div className="mt-3 flex flex-wrap items-center gap-x-2.5 gap-y-2">
                    <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                      {language === "km" ? "ដូចនេះ:" : "Therefore:"}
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
        </ol>
      </div>
    );
  }

  // -------------------------------------------------------------------------
  // INPUT & SCAN VIEWS (Matches Updated `កោនិក` / `វ៉ិចទ័រ` Layout 1:1)
  // -------------------------------------------------------------------------
  return (
    <>
      <div
        {...entrySwipeHandlers}
        className={`mx-auto flex w-full max-w-[460px] flex-col gap-3.5 ${
          isKeypadOpen ? "pb-[340px]" : ""
        }`}
      >
        {/* Underline Method Tabs (shared across all 5 workspaces) */}
        <UnderlineTabBar
          ariaLabel="Complex numbers input method"
          activeId={entryTab}
          onSelect={(tab) => {
            if (tab === "scan") closeKeypad();
            setScanError(null);
            setEntryTab(tab);
          }}
          tabs={[
            { id: "manual", label: t.vecManualTab },
            { id: "scan", label: t.vecScanTab },
          ]}
        />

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
              {t.complexScanHeading}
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
              <div className="mt-3">
                <OcrScanPreviewCard
                  language={language}
                  previewUrl={scanPreviewUrl}
                  altText={t.complexScanHeading}
                  isScanning={isScanning}
                  onRetake={() => cameraInputRef.current?.click()}
                  onReplace={() => uploadInputRef.current?.click()}
                  onRemove={() => {
                    setScanPreviewUrl(null);
                    setScanError(null);
                  }}
                />
              </div>
            )}

            {isScanning ? (
              <div
                role="status"
                className="khmer-safe mt-3.5 flex min-h-[46px] w-full items-center justify-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 py-2 text-sm font-bold leading-normal text-[var(--fh-text)]"
              >
                <span
                  aria-hidden="true"
                  className="h-4 w-4 animate-spin rounded-full border-2 border-[#0075ff] border-t-transparent dark:border-[#ffffff] dark:border-t-transparent"
                />
                <span>{t.complexScanReadingStatus}</span>
              </div>
            ) : !scanPreviewUrl ? (
              <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => cameraInputRef.current?.click()}
                  className="khmer-safe flex min-h-[46px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 py-2 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 dark:bg-[#F4F4F5] dark:text-[#09090B]"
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
            {/* Compact Scanned Image Reference above Editable Complex Fields */}
            {scanPreviewUrl && (
              <OcrScanPreviewCard
                language={language}
                previewUrl={scanPreviewUrl}
                altText={t.complexScanHeading}
                compact
                onReplace={() => {
                  setScanError(null);
                  setEntryTab("scan");
                }}
                onRemove={() => setScanPreviewUrl(null)}
              />
            )}

            {/* Dismissible Verification Banner (shown ONLY after returning from OCR scan) */}
            {showScanBanner && (
              <div
                role="status"
                className="flex items-start justify-between gap-2 rounded-xl border border-[#DBEAFE] bg-[#EFF6FF]/80 px-3 py-2.5 text-xs text-[#0F172A] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <p className="khmer-safe font-semibold text-[#0075ff] dark:text-[#ffffff]">
                    {t.complexScanSuccessBanner}
                  </p>
                  {localizedScanNote && (
                    <p className="khmer-safe text-[11px] text-[var(--fh-muted)]">
                      {t.vecScanNotesPrefix}: {localizedScanNote}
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

            {/* Single Formatted Math Input Box (Placeholder ONLY `វាយបញ្ចូល`, right-aligned `×`) */}
            <VisualMathField
              ref={mathFieldRef}
              value={rawInput}
              placeholder={t.complexInputPlaceholder}
              ariaLabel={t.modeComplex}
              isActive={isKeypadOpen}
              showClearButton
              clearAriaLabel={t.clearButton}
              onChange={(nextLatex) => {
                setRawInput(nextLatex);
                setErrorMessage(null);
              }}
              onActivate={() => setIsKeypadOpen(true)}
              onSubmit={() => void handleSolve()}
            />

            {/* Hairline-Separated `សំណួរ` List + Unlimited Dashed `+ បន្ថែមសំណួរ` + Bottom `ដោះស្រាយ` */}
            <section className="flex flex-col gap-2.5 pt-1">
              <div className="flex items-baseline justify-between gap-2 px-0.5">
                <h2 className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                  {t.vecQuestionsHeading}
                </h2>
                <span className="khmer-safe text-xs text-[var(--fh-muted)]">
                  {questionItems.length} {t.fsActivePartsUnit}
                </span>
              </div>

              {questionItems.length > 0 ? (
                <ol className="flex flex-col divide-y divide-[var(--fh-border)] border-y border-[var(--fh-border)]">
                  {questionItems.map((item, idx) => (
                    <li
                      key={item.id}
                      className="flex min-h-[44px] min-w-0 items-center justify-between gap-2 py-1"
                    >
                      <div className="khmer-safe flex min-w-0 flex-1 items-baseline gap-2 text-sm text-[var(--fh-text)]">
                        <span className="shrink-0 font-bold text-[var(--fh-text)]">
                          {idx + 1}.
                        </span>
                        <span className="min-w-0 flex-1 truncate font-medium">
                          {formatQuestionRowLabel(item)}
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

              {/* Full-Width Dashed `+ បន្ថែមសំណួរ` Button (NEVER disabled or capped) */}
              <button
                type="button"
                aria-expanded={isPickerOpen}
                onClick={() => {
                  closeKeypad();
                  setPickerError(null);
                  setActiveParamType(null);
                  setIsPickerOpen((prev) => !prev);
                }}
                className="khmer-safe inline-flex min-h-[44px] w-full items-center justify-center rounded-xl border border-dashed border-[var(--fh-border)] bg-transparent px-4 text-xs font-bold text-[#0075ff] transition-colors hover:border-[#0075ff] hover:bg-[#0075ff]/5 active:scale-[0.99] dark:text-[#ffffff] dark:hover:border-[#ffffff] dark:hover:bg-[#ffffff]/5"
              >
                {t.vecAddQuestionButton}
              </button>

              {/* Inline Hairline Picker for ALL Supported Complex Operations + Parameter Forms */}
              {isPickerOpen && (
                <div className="flex flex-col overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
                  {activeParamType === "power" ? (
                    <div className="flex flex-col gap-3 p-3.5">
                      <p className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                        {t.complexQuestionTitles.power}
                      </p>
                      <div className="grid grid-cols-2 gap-2">
                        <label className="flex flex-col gap-1">
                          <span className="khmer-safe text-[11px] font-medium text-[var(--fh-muted)]">
                            {t.complexPowerTargetLabel}
                          </span>
                          <input
                            type="text"
                            value={draftPowerTarget}
                            onChange={(e) =>
                              setDraftPowerTarget(e.target.value)
                            }
                            placeholder="z"
                            className="min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                          />
                        </label>
                        <label className="flex flex-col gap-1">
                          <span className="khmer-safe text-[11px] font-medium text-[var(--fh-muted)]">
                            {t.complexPowerExponentLabel}
                          </span>
                          <input
                            type="number"
                            inputMode="numeric"
                            value={draftPowerExponent}
                            onChange={(e) =>
                              setDraftPowerExponent(e.target.value)
                            }
                            placeholder="4"
                            className="min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                          />
                        </label>
                      </div>
                      {pickerError && (
                        <p className="khmer-safe text-xs font-medium text-red-600 dark:text-red-400">
                          {pickerError}
                        </p>
                      )}
                      <div className="flex items-center justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            setActiveParamType(null);
                            setPickerError(null);
                          }}
                          className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl border border-[var(--fh-border)] px-3.5 text-xs font-semibold text-[var(--fh-text)]"
                        >
                          {t.vecSheetCancelButton}
                        </button>
                        <button
                          type="button"
                          onClick={handleConfirmAddPower}
                          className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl bg-[#0075ff] px-4 text-xs font-bold text-[#ffffff] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                        >
                          {t.complexAddParamConfirmButton}
                        </button>
                      </div>
                    </div>
                  ) : activeParamType === "nth_roots" ? (
                    <div className="flex flex-col gap-3 p-3.5">
                      <p className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                        {t.complexQuestionTitles.nth_roots}
                      </p>
                      <label className="flex flex-col gap-1">
                        <span className="khmer-safe text-[11px] font-medium text-[var(--fh-muted)]">
                          {t.complexRootDegreeLabel} (2–12)
                        </span>
                        <input
                          type="number"
                          inputMode="numeric"
                          min={2}
                          max={12}
                          value={draftRootDegree}
                          onChange={(e) => setDraftRootDegree(e.target.value)}
                          placeholder="3"
                          className="min-h-[44px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      </label>
                      {pickerError && (
                        <p className="khmer-safe text-xs font-medium text-red-600 dark:text-red-400">
                          {pickerError}
                        </p>
                      )}
                      <div className="flex items-center justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            setActiveParamType(null);
                            setPickerError(null);
                          }}
                          className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl border border-[var(--fh-border)] px-3.5 text-xs font-semibold text-[var(--fh-text)]"
                        >
                          {t.vecSheetCancelButton}
                        </button>
                        <button
                          type="button"
                          onClick={handleConfirmAddNthRoots}
                          className="khmer-safe inline-flex min-h-[44px] items-center justify-center rounded-xl bg-[#0075ff] px-4 text-xs font-bold text-[#ffffff] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                        >
                          {t.complexAddParamConfirmButton}
                        </button>
                      </div>
                    </div>
                  ) : (
                    <ul className="flex max-h-[280px] flex-col divide-y divide-[var(--fh-border)] overflow-y-auto fh-scrollbar">
                      {ALL_PICKER_QUESTION_IDS.map((qid) => (
                        <li key={qid}>
                          <button
                            type="button"
                            onClick={() => handleSelectPickerQuestion(qid)}
                            className="khmer-safe flex min-h-[44px] w-full items-center gap-2 px-3.5 text-left text-sm font-medium text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[#0075ff] active:scale-[0.99] dark:hover:text-[#ffffff]"
                          >
                            <span
                              aria-hidden="true"
                              className="shrink-0 font-bold text-[#0075ff] dark:text-[#ffffff]"
                            >
                              +
                            </span>
                            <span className="min-w-0 flex-1 truncate">
                              {t.complexQuestionTitles[qid]}
                            </span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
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

              {/* Full-Width Solid `ដោះស្រាយលំហាត់` Button at Bottom */}
              <button
                type="button"
                disabled={
                  isSolving ||
                  questionItems.length === 0 ||
                  rawInput.trim().length === 0
                }
                onClick={() => void handleSolve()}
                className="khmer-safe mt-1 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 dark:bg-[#ffffff] dark:text-[#000000]"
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

      {/* Existing Khcalc Smart Docked Math Keypad (123 tab untouched; Complex keys on non-123 tabs) */}
      <SmartDockedKeypad
        mode={isKeypadOpen && entryTab === "manual" ? "math" : null}
        lastMode="math"
        variant="complex"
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
