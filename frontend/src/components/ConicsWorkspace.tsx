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
  constructConic,
  scanConicProblem,
  solveConics,
  type ConicConditionsInput,
  type ConicConstructRequest,
  type ConicInputMode,
  type ConicOrientation,
  type ConicQuestionBlock,
  type ConicQuestionId,
  type ConicScanResponse,
  type ConicSolveRequest,
  type ConicSolveResponse,
  type ConicTangentMode,
  type ConicTangentSpec,
  type ConicType,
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
import { ConicGraphSvg } from "@/components/ConicGraphSvg";

export interface ConicsWorkspaceHandle {
  insertLatex: (latex: string) => void;
  resetSolutionView: () => void;
  restoreHistorySnapshot: (payload: Record<string, unknown>) => void;
}

interface ConicsWorkspaceProps {
  language: Language;
  conicType: ConicType;
  onConicTypeChange: (next: ConicType) => void;
  onSolvedHistory?: (entry: NewHistoryEntryInput) => void;
}

type ConicEntryTab = "manual" | "scan";
type ConicManualSubMode = "analyze" | "construct";

type ParabolaPreset = "focus_directrix" | "vertex_focus" | "vertex_point";
type EllipsePreset =
  | "foci_sum"
  | "foci_vertices"
  | "center_axes"
  | "center_focus_point";
type HyperbolaPreset =
  | "foci_diff"
  | "foci_vertices"
  | "vertices_asymptotes"
  | "foci_asymptotes"
  | "center_vertex_focus";

interface ConicQuestionItem {
  id: string;
  questionId: ConicQuestionId;
}

interface TangentFormState {
  mode: ConicTangentMode;
  x0: string;
  y0: string;
  lineA: string;
  lineB: string;
  lineC: string;
}

interface ConstructFormState {
  parabolaPreset: ParabolaPreset;
  ellipsePreset: EllipsePreset;
  hyperbolaPreset: HyperbolaPreset;
  orientation: ConicOrientation;
  directrixAxis: "x" | "y";
  directrixValue: string;
  ellipseAxesMode: "semi_axes" | "intercepts";
  // Reusable exact coordinate / parameter strings
  p1x: string;
  p1y: string;
  p2x: string;
  p2y: string;
  p3x: string;
  p3y: string;
  p4x: string;
  p4y: string;
  scalar1: string;
  scalar2: string;
  xInt1: string;
  xInt2: string;
  yInt1: string;
  yInt2: string;
  asymptoteExpr: string;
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
  hasUnknownQueries: boolean
): ConicQuestionId[] {
  const base: ConicQuestionId[] = [
    "standard_equation",
    "elements",
    "directrix_or_asymptotes",
    "axis_intersections",
    "eccentricity",
    "tangent",
    "graph",
  ];
  return hasUnknownQueries ? [...base, "unknown_points"] : base;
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

function createDefaultConstructForm(): ConstructFormState {
  return {
    parabolaPreset: "focus_directrix",
    ellipsePreset: "foci_sum",
    hyperbolaPreset: "foci_diff",
    orientation: "vertical",
    directrixAxis: "x",
    directrixValue: "",
    ellipseAxesMode: "semi_axes",
    p1x: "",
    p1y: "",
    p2x: "",
    p2y: "",
    p3x: "",
    p3y: "",
    p4x: "",
    p4y: "",
    scalar1: "",
    scalar2: "",
    xInt1: "",
    xInt2: "",
    yInt1: "",
    yInt2: "",
    asymptoteExpr: "",
  };
}

const FIELD_WRAPPER_CLASS = "min-w-0 flex-1";
const CONIC_PRESET_SELECT_CLASS =
  "khmer-safe min-h-[48px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2.5 text-xs font-semibold leading-[1.6] text-[var(--fh-text)] [color-scheme:light] transition-colors hover:border-[#0075ff]/60 focus:border-[#0075ff] focus:outline-none sm:text-sm dark:[color-scheme:dark] dark:hover:border-[#ffffff]/60 dark:focus:border-[#ffffff]";
const CONIC_OPTION_CLASS = "bg-[var(--fh-surface)] text-[var(--fh-text)]";

export const ConicsWorkspace = forwardRef<
  ConicsWorkspaceHandle,
  ConicsWorkspaceProps
>(function ConicsWorkspace(
  { language, conicType, onConicTypeChange, onSolvedHistory },
  ref
) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<ConicEntryTab>("manual");
  const [manualSubMode, setManualSubMode] =
    useState<ConicManualSubMode>("analyze");
  const [inputMode, setInputMode] = useState<ConicInputMode>("equation");
  const [equation, setEquation] = useState<string>("");
  const [conditions, setConditions] = useState<ConicConditionsInput | null>(
    null
  );
  const [constructForm, setConstructForm] = useState<ConstructFormState>(
    createDefaultConstructForm
  );
  const [tangentForm, setTangentForm] = useState<TangentFormState>({
    mode: "at_point",
    x0: "",
    y0: "",
    lineA: "",
    lineB: "",
    lineC: "",
  });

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

  // Single shared SmartDockedKeypad target binding across equation, construct, scanned conditions & tangent fields
  const fieldHandlesRef = useRef<Map<string, VisualMathFieldHandle>>(new Map());
  const fieldContainersRef = useRef<Map<string, HTMLDivElement>>(new Map());
  const activeFieldIdRef = useRef<string | null>(null);
  const [activeFieldId, setActiveFieldId] = useState<string | null>(null);

  const registerFieldHandle = useCallback(
    (fieldId: string) => (handle: VisualMathFieldHandle | null) => {
      if (handle) {
        fieldHandlesRef.current.set(fieldId, handle);
      } else {
        fieldHandlesRef.current.delete(fieldId);
      }
    },
    []
  );

  const registerFieldContainer = useCallback(
    (fieldId: string) => (el: HTMLDivElement | null) => {
      if (el) {
        fieldContainersRef.current.set(fieldId, el);
      } else {
        fieldContainersRef.current.delete(fieldId);
      }
    },
    []
  );

  const activateField = useCallback((fieldId: string) => {
    activeFieldIdRef.current = fieldId;
    setActiveFieldId(fieldId);
    if (typeof window !== "undefined") {
      window.requestAnimationFrame(() => {
        const container = fieldContainersRef.current.get(fieldId);
        container?.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    }
  }, []);

  const closeKeypad = useCallback(() => {
    const currentId = activeFieldIdRef.current;
    if (currentId) {
      fieldHandlesRef.current.get(currentId)?.blur();
    }
    activeFieldIdRef.current = null;
    setActiveFieldId(null);
  }, []);

  const entrySwipeHandlers = useSwipeTabs({
    currentIndex: entryTab === "manual" ? 0 : 1,
    totalTabs: 2,
    onSelectIndex: (idx) => {
      setScanError(null);
      if (idx === 1) {
        closeKeypad();
        setEntryTab("scan");
      } else {
        setEntryTab("manual");
      }
    },
  });

  const handleKeypadInsert = useCallback((tpl: string) => {
    const currentId = activeFieldIdRef.current;
    if (!currentId) return;
    fieldHandlesRef.current.get(currentId)?.insert(tpl);
  }, []);

  const handleKeypadCommand = useCallback((cmd: MathEditCommand) => {
    const currentId = activeFieldIdRef.current;
    if (!currentId) return;
    fieldHandlesRef.current.get(currentId)?.executeCommand(cmd);
  }, []);

  const handleKeypadClear = useCallback(() => {
    const currentId = activeFieldIdRef.current;
    if (!currentId) return;
    fieldHandlesRef.current.get(currentId)?.clear();
  }, []);

  // Scan-to-Fill OCR state (strictly localized warnings)
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);
  const [scanPreviewUrl, setScanPreviewUrl] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [showScanBanner, setShowScanBanner] = useState(false);
  const [scanWarningsKm, setScanWarningsKm] = useState<string[]>([]);
  const [scanWarningsEn, setScanWarningsEn] = useState<string[]>([]);

  // Dedicated Solutions view state (opened ONLY by clicking `ដោះស្រាយ`)
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [solution, setSolution] = useState<ConicSolveResponse | null>(null);
  const [isQuestionPickerOpen, setIsQuestionPickerOpen] = useState(false);

  const activeQuestions = questionsByType[conicType];
  const hasUnknownQueries = Boolean(conditions?.unknown_point_queries?.length);
  const supportedQuestionsForPicker = useMemo(
    () => getSupportedQuestionsForType(hasUnknownQueries),
    [hasUnknownQueries]
  );

  const isKeypadOpen =
    activeFieldId !== null && entryTab === "manual" && solution === null;

  useImperativeHandle(ref, () => ({
    insertLatex(latex: string) {
      setSolution(null);
      setEntryTab("manual");
      setErrorMessage(null);
      const currentId = activeFieldIdRef.current;
      const activeHandle = currentId
        ? fieldHandlesRef.current.get(currentId)
        : null;
      if (activeHandle) {
        activeHandle.insert(latex);
        return;
      }
      setManualSubMode("analyze");
      setInputMode("equation");
      const eqHandle = fieldHandlesRef.current.get("equation");
      if (eqHandle) {
        eqHandle.insert(latex);
      } else {
        setEquation((prev) => prev + latex);
      }
    },
    resetSolutionView() {
      closeKeypad();
      setSolution(null);
      setErrorMessage(null);
      setEntryTab("manual");
      setIsQuestionPickerOpen(false);
    },
    restoreHistorySnapshot(payload: Record<string, unknown>) {
      closeKeypad();
      if (
        payload.conicType === "parabola" ||
        payload.conicType === "ellipse" ||
        payload.conicType === "hyperbola"
      ) {
        onConicTypeChange(payload.conicType);
      }
      if (typeof payload.equation === "string") {
        setEquation(payload.equation);
      }
      if (payload.inputMode === "equation" || payload.inputMode === "conditions") {
        setInputMode(payload.inputMode);
      }
      if (
        payload.manualSubMode === "analyze" ||
        payload.manualSubMode === "construct"
      ) {
        setManualSubMode(payload.manualSubMode);
      }
      if (payload.solution && typeof payload.solution === "object") {
        setSolution(payload.solution as ConicSolveResponse);
      } else {
        setSolution(null);
      }
      setEntryTab("manual");
      setErrorMessage(null);
      setIsQuestionPickerOpen(false);
    },
  }));

  // Close docked keypad cleanly if the user switches to scan tab or solutions view
  useEffect(() => {
    if (entryTab !== "manual" || solution !== null) {
      const raf = window.requestAnimationFrame(() => {
        activeFieldIdRef.current = null;
        setActiveFieldId(null);
      });
      return () => window.cancelAnimationFrame(raf);
    }
    return undefined;
  }, [entryTab, solution]);

  // Close docked keypad and clear stale errors when conicType changes from Header dropdown
  const prevConicTypeRef = useRef<ConicType>(conicType);
  useEffect(() => {
    if (prevConicTypeRef.current === conicType) return undefined;
    prevConicTypeRef.current = conicType;
    const raf = window.requestAnimationFrame(() => {
      activeFieldIdRef.current = null;
      setActiveFieldId(null);
      setErrorMessage(null);
    });
    return () => window.cancelAnimationFrame(raf);
  }, [conicType]);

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

      if (data.tangent_spec) {
        setTangentForm({
          mode: data.tangent_spec.mode,
          x0:
            data.tangent_spec.point?.x !== undefined
              ? String(data.tangent_spec.point.x)
              : "",
          y0:
            data.tangent_spec.point?.y !== undefined
              ? String(data.tangent_spec.point.y)
              : "",
          lineA:
            data.tangent_spec.line_a !== undefined &&
            data.tangent_spec.line_a !== null
              ? String(data.tangent_spec.line_a)
              : "",
          lineB:
            data.tangent_spec.line_b !== undefined &&
            data.tangent_spec.line_b !== null
              ? String(data.tangent_spec.line_b)
              : "",
          lineC:
            data.tangent_spec.line_c !== undefined &&
            data.tangent_spec.line_c !== null
              ? String(data.tangent_spec.line_c)
              : "",
        });
      }

      if (
        (data.input_mode === "conditions" || data.input_mode === "construct") &&
        data.conditions
      ) {
        setInputMode("conditions");
        setManualSubMode("construct");
        setConditions(data.conditions);
        setEquation("");
      } else {
        setInputMode("equation");
        setManualSubMode("analyze");
        setConditions(null);
        setEquation(data.equation ?? "");
      }

      const wKm = Array.isArray(data.warnings_km)
        ? data.warnings_km.filter((s) => s.trim().length > 0)
        : data.notes_km
          ? [data.notes_km]
          : [];
      const wEn = Array.isArray(data.warnings_en)
        ? data.warnings_en.filter((s) => s.trim().length > 0)
        : data.notes_en
          ? [data.notes_en]
          : data.notes
            ? [data.notes]
            : [];
      setScanWarningsKm(wKm);
      setScanWarningsEn(wEn);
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
    if (activeFieldIdRef.current?.startsWith("tan:")) {
      closeKeypad();
    }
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
    setManualSubMode("analyze");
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

  function buildTangentSpecIfNeeded(
    questionIds: ConicQuestionId[]
  ): { spec: ConicTangentSpec | null; error: string | null } {
    if (!questionIds.includes("tangent")) {
      return { spec: null, error: null };
    }
    if (tangentForm.mode === "at_point" || tangentForm.mode === "from_point") {
      if (!tangentForm.x0.trim() || !tangentForm.y0.trim()) {
        return { spec: null, error: t.conicTangentMissingError };
      }
      return {
        spec: {
          mode: tangentForm.mode,
          point: {
            label: "M",
            x: tangentForm.x0.trim(),
            y: tangentForm.y0.trim(),
          },
        },
        error: null,
      };
    }
    if (!tangentForm.lineA.trim() && !tangentForm.lineB.trim()) {
      return { spec: null, error: t.conicTangentMissingError };
    }
    return {
      spec: {
        mode: tangentForm.mode,
        line_a: tangentForm.lineA.trim() || "0",
        line_b: tangentForm.lineB.trim() || "0",
        line_c: tangentForm.lineC.trim() || "0",
      },
      error: null,
    };
  }

  function buildConstructConditions(): {
    cond: ConicConditionsInput | null;
    error: string | null;
  } {
    const f = constructForm;
    const req = (v: string) => v.trim().length > 0;

    if (conicType === "parabola") {
      if (f.parabolaPreset === "focus_directrix") {
        if (!req(f.p1x) || !req(f.p1y) || !req(f.directrixValue)) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        return {
          cond: {
            focus: { label: "F", x: f.p1x.trim(), y: f.p1y.trim() },
            directrix: {
              axis: f.directrixAxis,
              value: f.directrixValue.trim(),
            },
          },
          error: null,
        };
      }
      if (f.parabolaPreset === "vertex_focus") {
        if (!req(f.p1x) || !req(f.p1y) || !req(f.p2x) || !req(f.p2y)) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        return {
          cond: {
            vertex: { label: "S", x: f.p1x.trim(), y: f.p1y.trim() },
            focus: { label: "F", x: f.p2x.trim(), y: f.p2y.trim() },
          },
          error: null,
        };
      }
      // vertex_point
      if (!req(f.p1x) || !req(f.p1y) || !req(f.p2x) || !req(f.p2y)) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      return {
        cond: {
          orientation: f.orientation,
          vertex: { label: "S", x: f.p1x.trim(), y: f.p1y.trim() },
          passing_point: { label: "A", x: f.p2x.trim(), y: f.p2y.trim() },
        },
        error: null,
      };
    }

    if (conicType === "ellipse") {
      if (f.ellipsePreset === "foci_sum") {
        if (
          !req(f.p1x) ||
          !req(f.p1y) ||
          !req(f.p2x) ||
          !req(f.p2y) ||
          !req(f.scalar1)
        ) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        return {
          cond: {
            foci: [
              { label: "F_1", x: f.p1x.trim(), y: f.p1y.trim() },
              { label: "F_2", x: f.p2x.trim(), y: f.p2y.trim() },
            ],
            distance_sum: f.scalar1.trim(),
          },
          error: null,
        };
      }
      if (f.ellipsePreset === "foci_vertices") {
        if (
          !req(f.p1x) ||
          !req(f.p1y) ||
          !req(f.p2x) ||
          !req(f.p2y) ||
          !req(f.p3x) ||
          !req(f.p3y)
        ) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        const hasV2 = req(f.p4x) && req(f.p4y);
        return {
          cond: {
            foci: [
              { label: "F_1", x: f.p1x.trim(), y: f.p1y.trim() },
              { label: "F_2", x: f.p2x.trim(), y: f.p2y.trim() },
            ],
            ...(hasV2
              ? {
                  vertices: [
                    { label: "A_1", x: f.p3x.trim(), y: f.p3y.trim() },
                    { label: "A_2", x: f.p4x.trim(), y: f.p4y.trim() },
                  ],
                }
              : {
                  vertex: { label: "A", x: f.p3x.trim(), y: f.p3y.trim() },
                }),
          },
          error: null,
        };
      }
      if (f.ellipsePreset === "center_axes") {
        if (!req(f.p1x) || !req(f.p1y)) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        if (f.ellipseAxesMode === "intercepts") {
          if (!req(f.xInt1) || !req(f.yInt1)) {
            return { cond: null, error: t.conicConstructMissingError };
          }
          const xInts = req(f.xInt2)
            ? [f.xInt1.trim(), f.xInt2.trim()]
            : [f.xInt1.trim()];
          const yInts = req(f.yInt2)
            ? [f.yInt1.trim(), f.yInt2.trim()]
            : [f.yInt1.trim()];
          return {
            cond: {
              center: { label: "I", x: f.p1x.trim(), y: f.p1y.trim() },
              x_intercepts: xInts,
              y_intercepts: yInts,
            },
            error: null,
          };
        }
        if (!req(f.scalar1) || !req(f.scalar2)) {
          return { cond: null, error: t.conicConstructMissingError };
        }
        return {
          cond: {
            orientation: f.orientation,
            center: { label: "I", x: f.p1x.trim(), y: f.p1y.trim() },
            a: f.scalar1.trim(),
            b: f.scalar2.trim(),
          },
          error: null,
        };
      }
      // center_focus_point
      if (
        !req(f.p1x) ||
        !req(f.p1y) ||
        !req(f.p2x) ||
        !req(f.p2y) ||
        !req(f.p3x) ||
        !req(f.p3y)
      ) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      return {
        cond: {
          center: { label: "I", x: f.p1x.trim(), y: f.p1y.trim() },
          focus: { label: "F", x: f.p2x.trim(), y: f.p2y.trim() },
          passing_point: { label: "P", x: f.p3x.trim(), y: f.p3y.trim() },
        },
        error: null,
      };
    }

    // Hyperbola presets
    if (f.hyperbolaPreset === "foci_diff") {
      if (
        !req(f.p1x) ||
        !req(f.p1y) ||
        !req(f.p2x) ||
        !req(f.p2y) ||
        !req(f.scalar1)
      ) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      return {
        cond: {
          foci: [
            { label: "F_1", x: f.p1x.trim(), y: f.p1y.trim() },
            { label: "F_2", x: f.p2x.trim(), y: f.p2y.trim() },
          ],
          distance_diff: f.scalar1.trim(),
        },
        error: null,
      };
    }
    if (f.hyperbolaPreset === "foci_vertices") {
      if (
        !req(f.p1x) ||
        !req(f.p1y) ||
        !req(f.p2x) ||
        !req(f.p2y) ||
        !req(f.p3x) ||
        !req(f.p3y)
      ) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      const hasV2 = req(f.p4x) && req(f.p4y);
      return {
        cond: {
          foci: [
            { label: "F_1", x: f.p1x.trim(), y: f.p1y.trim() },
            { label: "F_2", x: f.p2x.trim(), y: f.p2y.trim() },
          ],
          ...(hasV2
            ? {
                vertices: [
                  { label: "A_1", x: f.p3x.trim(), y: f.p3y.trim() },
                  { label: "A_2", x: f.p4x.trim(), y: f.p4y.trim() },
                ],
              }
            : {
                vertex: { label: "A", x: f.p3x.trim(), y: f.p3y.trim() },
              }),
        },
        error: null,
      };
    }
    if (f.hyperbolaPreset === "vertices_asymptotes") {
      if (
        !req(f.p1x) ||
        !req(f.p1y) ||
        !req(f.p2x) ||
        !req(f.p2y) ||
        !req(f.asymptoteExpr)
      ) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      return {
        cond: {
          vertices: [
            { label: "A_1", x: f.p1x.trim(), y: f.p1y.trim() },
            { label: "A_2", x: f.p2x.trim(), y: f.p2y.trim() },
          ],
          asymptote_equation: f.asymptoteExpr.trim(),
        },
        error: null,
      };
    }
    if (f.hyperbolaPreset === "foci_asymptotes") {
      if (
        !req(f.p1x) ||
        !req(f.p1y) ||
        !req(f.p2x) ||
        !req(f.p2y) ||
        !req(f.asymptoteExpr)
      ) {
        return { cond: null, error: t.conicConstructMissingError };
      }
      return {
        cond: {
          foci: [
            { label: "F_1", x: f.p1x.trim(), y: f.p1y.trim() },
            { label: "F_2", x: f.p2x.trim(), y: f.p2y.trim() },
          ],
          asymptote_equation: f.asymptoteExpr.trim(),
        },
        error: null,
      };
    }
    // center_vertex_focus
    if (
      !req(f.p1x) ||
      !req(f.p1y) ||
      !req(f.p2x) ||
      !req(f.p2y) ||
      !req(f.p3x) ||
      !req(f.p3y)
    ) {
      return { cond: null, error: t.conicConstructMissingError };
    }
    return {
      cond: {
        center: { label: "I", x: f.p1x.trim(), y: f.p1y.trim() },
        vertex: { label: "A", x: f.p2x.trim(), y: f.p2y.trim() },
        focus: { label: "F", x: f.p3x.trim(), y: f.p3y.trim() },
      },
      error: null,
    };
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

    const { spec: tangentSpec, error: tangentErr } = buildTangentSpecIfNeeded(
      deduplicatedQuestionIds
    );
    if (tangentErr) {
      setErrorMessage(tangentErr);
      return;
    }

    setErrorMessage(null);
    setIsSolving(true);

    let apiRes;
    if (manualSubMode === "construct") {
      if (inputMode === "conditions" && conditions) {
        const payload: ConicConstructRequest = {
          conic_type: conicType,
          conditions,
          tangent_spec: tangentSpec,
          requested_questions: deduplicatedQuestionIds,
        };
        apiRes = await constructConic(payload);
      } else {
        const { cond, error: condErr } = buildConstructConditions();
        if (condErr || !cond) {
          setIsSolving(false);
          setErrorMessage(condErr ?? t.conicConstructMissingError);
          return;
        }
        const payload: ConicConstructRequest = {
          conic_type: conicType,
          conditions: cond,
          tangent_spec: tangentSpec,
          requested_questions: deduplicatedQuestionIds,
        };
        apiRes = await constructConic(payload);
      }
    } else if (inputMode === "conditions" && conditions) {
      const payload: ConicSolveRequest = {
        conic_type: conicType,
        input_mode: "conditions",
        conditions,
        tangent_spec: tangentSpec,
        requested_questions: deduplicatedQuestionIds,
      };
      apiRes = await solveConics(payload);
    } else {
      const trimmed = equation.trim();
      if (!trimmed) {
        setIsSolving(false);
        setErrorMessage(t.conicEmptyEquationError);
        return;
      }
      const payload: ConicSolveRequest = {
        conic_type: conicType,
        input_mode: "equation",
        equation: trimmed,
        tangent_spec: tangentSpec,
        requested_questions: deduplicatedQuestionIds,
      };
      apiRes = await solveConics(payload);
    }

    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(language === "km" ? apiRes.messageKm : apiRes.messageEn);
      return;
    }

    setSolution(apiRes.data);
    const conicTitle =
      equation.trim() ||
      apiRes.data.standard_equation_latex ||
      conicType;
    onSolvedHistory?.({
      mode: "conics",
      titleLatex: conicTitle,
      titleText: conicTitle,
      subtitleKm:
        conicType === "parabola"
          ? "ប៉ារ៉ាបូល"
          : conicType === "ellipse"
            ? "អេលីប"
            : "អ៊ីពែបូល",
      subtitleEn:
        conicType === "parabola"
          ? "Parabola"
          : conicType === "ellipse"
            ? "Ellipse"
            : "Hyperbola",
      payload: {
        conicType,
        equation,
        inputMode,
        manualSubMode,
        solution: apiRes.data,
      },
    });
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  const questionTitlesMap = t.conicQuestionTitles[conicType];
  const activeScanWarnings =
    language === "km" ? scanWarningsKm : scanWarningsEn;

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
      {
        key: "passing_point",
        km: "កាត់តាម",
        en: "Passes through",
        fallbackLbl: "A",
      },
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

  const updateConstructField = <K extends keyof ConstructFormState>(
    field: K,
    value: ConstructFormState[K]
  ) => {
    setConstructForm((prev) => ({ ...prev, [field]: value }));
    setErrorMessage(null);
  };

  function renderMathInputBox(
    fieldId: string,
    value: string,
    onChangeValue: (nextLatex: string) => void,
    placeholder: string,
    ariaLabel: string
  ) {
    return (
      <div
        ref={registerFieldContainer(fieldId)}
        className={`${FIELD_WRAPPER_CLASS} [&>div]:h-12`}
      >
        <VisualMathField
          ref={registerFieldHandle(fieldId)}
          value={value}
          placeholder={placeholder}
          ariaLabel={ariaLabel}
          isActive={activeFieldId === fieldId}
          onChange={onChangeValue}
          onActivate={() => activateField(fieldId)}
          onSubmit={() => void handleSolve()}
        />
      </div>
    );
  }

  function renderPointPairRow(
    label: string,
    xField: "p1x" | "p2x" | "p3x" | "p4x",
    yField: "p1y" | "p2y" | "p3y" | "p4y",
    xPlaceholder: string,
    yPlaceholder: string
  ) {
    return (
      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
        <span className="khmer-safe w-[72px] shrink-0 truncate text-xs font-semibold text-[var(--fh-muted)]">
          {label}
        </span>
        <div className="grid min-w-0 grid-cols-2 gap-2">
          {renderMathInputBox(
            `c:${xField}`,
            constructForm[xField],
            (val) => updateConstructField(xField, val),
            xPlaceholder,
            `${label} x`
          )}
          {renderMathInputBox(
            `c:${yField}`,
            constructForm[yField],
            (val) => updateConstructField(yField, val),
            yPlaceholder,
            `${label} y`
          )}
        </div>
      </div>
    );
  }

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
          {solution.graph &&
            activeQuestions.some((item) => item.questionId === "graph") && (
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
  const isSolveDisabled =
    isSolving ||
    activeQuestions.length === 0 ||
    (manualSubMode === "analyze" &&
      inputMode === "equation" &&
      equation.trim().length === 0);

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
          ariaLabel="Conics input method"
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
              <div className="mt-3">
                <OcrScanPreviewCard
                  language={language}
                  previewUrl={scanPreviewUrl}
                  altText={t.conicScanHeading}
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
                <span>{t.conicScanReadingStatus}</span>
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
            {/* Compact Scanned Image Reference above Editable Conic Fields */}
            {scanPreviewUrl && (
              <OcrScanPreviewCard
                language={language}
                previewUrl={scanPreviewUrl}
                altText={t.conicScanHeading}
                compact
                onReplace={() => {
                  setScanError(null);
                  setEntryTab("scan");
                }}
                onRemove={() => setScanPreviewUrl(null)}
              />
            )}

            {/* Compact 2-Option Segmented Switch: សិក្សាសមីការ | រកសមីការ */}
            <div
              role="group"
              aria-label="Conics mode"
              className="grid grid-cols-2 gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-1"
            >
              <button
                type="button"
                aria-pressed={manualSubMode === "analyze"}
                onClick={() => {
                  closeKeypad();
                  setManualSubMode("analyze");
                  setInputMode("equation");
                  setErrorMessage(null);
                }}
                className={`khmer-safe min-h-[44px] rounded-lg px-2 text-xs font-bold transition-colors sm:text-sm ${
                  manualSubMode === "analyze"
                    ? "bg-[#0075ff] text-[#ffffff] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                    : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                }`}
              >
                {t.conicModeAnalyze}
              </button>
              <button
                type="button"
                aria-pressed={manualSubMode === "construct"}
                onClick={() => {
                  closeKeypad();
                  setManualSubMode("construct");
                  setErrorMessage(null);
                }}
                className={`khmer-safe min-h-[44px] rounded-lg px-2 text-xs font-bold transition-colors sm:text-sm ${
                  manualSubMode === "construct"
                    ? "bg-[#0075ff] text-[#ffffff] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                    : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                }`}
              >
                {t.conicModeConstruct}
              </button>
            </div>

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
                  {activeScanWarnings.map((w, idx) => (
                    <p
                      key={idx}
                      className="khmer-safe text-[11px] text-[var(--fh-muted)]"
                    >
                      {t.vecScanNotesPrefix}: {w}
                    </p>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => setShowScanBanner(false)}
                  aria-label={t.vecScanDismissLabel}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-sm text-[var(--fh-muted)] hover:bg-black/5 hover:text-[var(--fh-text)] dark:hover:bg-white/10"
                >
                  ×
                </button>
              </div>
            )}

            {/* ANALYZE MODE (`សិក្សាសមីការ`) — Clean single `វាយបញ្ចូល` box */}
            {manualSubMode === "analyze" ? (
              <div ref={registerFieldContainer("equation")} className="min-w-0">
                <VisualMathField
                  ref={registerFieldHandle("equation")}
                  value={equation}
                  placeholder={t.conicEquationPlaceholder}
                  ariaLabel={`${t.conicTypeLabels[conicType]} equation`}
                  isActive={activeFieldId === "equation"}
                  showClearButton
                  clearAriaLabel={t.clearButton}
                  onChange={(nextLatex) => {
                    setEquation(nextLatex);
                    setErrorMessage(null);
                  }}
                  onActivate={() => activateField("equation")}
                  onSubmit={() => void handleSolve()}
                />
              </div>
            ) : inputMode === "conditions" && conditions ? (
              /* Scanned Inverse / Conditions Editor */
              <section className="flex flex-col gap-2.5 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.conicConditionsHeading} ({t.conicTypeLabels[conicType]})
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      closeKeypad();
                      setConditions(null);
                      setInputMode("construct");
                      setErrorMessage(null);
                    }}
                    className="khmer-safe min-h-[44px] rounded-lg px-2 text-xs font-semibold text-[#0075ff] hover:bg-[#0075ff]/10 dark:text-[#ffffff] dark:hover:bg-[#ffffff]/10"
                  >
                    {t.conicSwitchToEquationButton}
                  </button>
                </div>

                {conditionPointRows.map((row) => (
                  <div key={row.key} className="flex min-w-0 items-center gap-1.5">
                    <span className="khmer-safe w-16 shrink-0 truncate text-xs font-semibold text-[var(--fh-muted)]">
                      {language === "km" ? row.titleKm : row.titleEn} {row.label}
                    </span>
                    {renderMathInputBox(
                      `scan:${row.key}:x`,
                      row.x,
                      (val) => updateConditionPoint(row.key, "x", val),
                      "x",
                      `${row.label} x`
                    )}
                    {renderMathInputBox(
                      `scan:${row.key}:y`,
                      row.y,
                      (val) => updateConditionPoint(row.key, "y", val),
                      "y",
                      `${row.label} y`
                    )}
                  </div>
                ))}

                {conditions.directrix && (
                  <div className="flex min-w-0 items-center gap-1.5">
                    <span className="khmer-safe w-16 shrink-0 text-xs font-semibold text-[var(--fh-muted)]">
                      D: {conditions.directrix.axis} =
                    </span>
                    {renderMathInputBox(
                      "scan:directrix",
                      String(conditions.directrix.value),
                      (val) =>
                        updateConditionDirectrix(
                          conditions.directrix?.axis ?? "x",
                          val
                        ),
                      "d",
                      "Directrix value"
                    )}
                  </div>
                )}

                {conditions.unknown_point_queries &&
                  conditions.unknown_point_queries.map((q, qIdx) => (
                    <div key={qIdx} className="flex min-w-0 items-center gap-1.5">
                      <span className="khmer-safe w-16 shrink-0 truncate text-xs font-semibold text-[var(--fh-muted)]">
                        {q.label}
                      </span>
                      {renderMathInputBox(
                        `scan:unk:${qIdx}:x`,
                        String(q.x),
                        (val) => updateUnknownQuery(qIdx, "x", val),
                        "x",
                        `${q.label} x`
                      )}
                      {renderMathInputBox(
                        `scan:unk:${qIdx}:y`,
                        String(q.y),
                        (val) => updateUnknownQuery(qIdx, "y", val),
                        "y",
                        `${q.label} y`
                      )}
                    </div>
                  ))}

                <button
                  type="button"
                  onClick={handleSwitchBackToEquation}
                  className="khmer-safe self-end text-xs font-medium text-[var(--fh-muted)] underline hover:text-[var(--fh-text)]"
                >
                  {t.conicModeAnalyze}
                </button>
              </section>
            ) : (
              /* CONSTRUCT MODE (`រកសមីការ`) — Clean Compact Condition Form */
              <section className="flex min-w-0 flex-col gap-2.5 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
                {/* Preset Selector */}
                <label className="flex min-w-0 flex-col gap-1.5">
                  <span className="khmer-safe text-xs font-semibold leading-relaxed text-[var(--fh-muted)]">
                    {t.conicConstructPresetLabel}
                  </span>
                  {conicType === "parabola" ? (
                    <select
                      value={constructForm.parabolaPreset}
                      onChange={(e) => {
                        closeKeypad();
                        updateConstructField(
                          "parabolaPreset",
                          e.target.value as ParabolaPreset
                        );
                      }}
                      className={CONIC_PRESET_SELECT_CLASS}
                    >
                      <option value="focus_directrix" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.parabola.focus_directrix}
                      </option>
                      <option value="vertex_focus" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.parabola.vertex_focus}
                      </option>
                      <option value="vertex_point" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.parabola.vertex_point}
                      </option>
                    </select>
                  ) : conicType === "ellipse" ? (
                    <select
                      value={constructForm.ellipsePreset}
                      onChange={(e) => {
                        closeKeypad();
                        updateConstructField(
                          "ellipsePreset",
                          e.target.value as EllipsePreset
                        );
                      }}
                      className={CONIC_PRESET_SELECT_CLASS}
                    >
                      <option value="foci_sum" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.ellipse.foci_sum}
                      </option>
                      <option value="foci_vertices" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.ellipse.foci_vertices}
                      </option>
                      <option value="center_axes" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.ellipse.center_axes}
                      </option>
                      <option value="center_focus_point" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.ellipse.center_focus_point}
                      </option>
                    </select>
                  ) : (
                    <select
                      value={constructForm.hyperbolaPreset}
                      onChange={(e) => {
                        closeKeypad();
                        updateConstructField(
                          "hyperbolaPreset",
                          e.target.value as HyperbolaPreset
                        );
                      }}
                      className={CONIC_PRESET_SELECT_CLASS}
                    >
                      <option value="foci_diff" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.hyperbola.foci_diff}
                      </option>
                      <option value="foci_vertices" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.hyperbola.foci_vertices}
                      </option>
                      <option value="vertices_asymptotes" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.hyperbola.vertices_asymptotes}
                      </option>
                      <option value="foci_asymptotes" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.hyperbola.foci_asymptotes}
                      </option>
                      <option value="center_vertex_focus" className={CONIC_OPTION_CLASS}>
                        {t.conicConstructPresets.hyperbola.center_vertex_focus}
                      </option>
                    </select>
                  )}
                </label>

                {/* Dynamic Compact Exact Coordinate & Parameter Fields */}
                {conicType === "parabola" &&
                  constructForm.parabolaPreset === "focus_directrix" && (
                    <>
                      {renderPointPairRow("F(x, y)", "p1x", "p1y", "3", "0")}
                      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                        <span className="khmer-safe w-[72px] shrink-0 text-xs font-semibold text-[var(--fh-muted)]">
                          D:
                        </span>
                        <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] gap-2">
                        <select
                          aria-label="Directrix axis"
                          value={constructForm.directrixAxis}
                          onChange={(e) =>
                            updateConstructField(
                              "directrixAxis",
                              e.target.value as "x" | "y"
                            )
                          }
                          className="min-h-[48px] w-full rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2.5 py-2 font-mono text-sm leading-normal text-[var(--fh-text)] [color-scheme:light] transition-colors hover:border-[#0075ff]/60 focus:border-[#0075ff] focus:outline-none dark:[color-scheme:dark] dark:hover:border-[#ffffff]/60 dark:focus:border-[#ffffff]"
                        >
                          <option value="x" className={CONIC_OPTION_CLASS}>x =</option>
                          <option value="y" className={CONIC_OPTION_CLASS}>y =</option>
                        </select>
                        {renderMathInputBox(
                          "c:directrixValue",
                          constructForm.directrixValue,
                          (val) => updateConstructField("directrixValue", val),
                          "-3",
                          "Directrix value"
                        )}
                        </div>
                      </div>
                    </>
                  )}

                {conicType === "parabola" &&
                  constructForm.parabolaPreset === "vertex_focus" && (
                    <>
                      {renderPointPairRow("S(h, k)", "p1x", "p1y", "0", "0")}
                      {renderPointPairRow("F(x, y)", "p2x", "p2y", "3", "0")}
                    </>
                  )}

                {conicType === "parabola" &&
                  constructForm.parabolaPreset === "vertex_point" && (
                    <>
                      {renderPointPairRow("S(h, k)", "p1x", "p1y", "3", "-5")}
                      {renderPointPairRow("A(x, y)", "p2x", "p2y", "5", "3")}
                      <div className="flex min-w-0 items-center gap-1.5">
                        <span className="khmer-safe w-16 shrink-0 text-xs font-semibold text-[var(--fh-muted)]">
                          {t.conicConstructAxisLabel}
                        </span>
                        <div className="grid min-w-0 flex-1 grid-cols-2 gap-1">
                          {(["horizontal", "vertical"] as ConicOrientation[]).map(
                            (ori) => (
                              <button
                                key={ori}
                                type="button"
                                onClick={() =>
                                  updateConstructField("orientation", ori)
                                }
                                className={`khmer-safe min-h-[44px] rounded-xl border px-2 text-xs font-bold transition-colors ${
                                  constructForm.orientation === ori
                                    ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                                    : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                                }`}
                              >
                                {ori === "horizontal"
                                  ? t.conicAxisHorizontal
                                  : t.conicAxisVertical}
                              </button>
                            )
                          )}
                        </div>
                      </div>
                    </>
                  )}

                {conicType === "ellipse" &&
                  constructForm.ellipsePreset === "foci_sum" && (
                    <>
                      {renderPointPairRow("F₁(x, y)", "p1x", "p1y", "0", "0")}
                      {renderPointPairRow("F₂(x, y)", "p2x", "p2y", "4", "0")}
                      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                        <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                          2a =
                        </span>
                        {renderMathInputBox(
                          "c:scalar1",
                          constructForm.scalar1,
                          (val) => updateConstructField("scalar1", val),
                          "10",
                          "Distance sum 2a"
                        )}
                      </div>
                    </>
                  )}

                {conicType === "ellipse" &&
                  constructForm.ellipsePreset === "foci_vertices" && (
                    <>
                      {renderPointPairRow("F₁(x, y)", "p1x", "p1y", "-3", "0")}
                      {renderPointPairRow("F₂(x, y)", "p2x", "p2y", "3", "0")}
                      {renderPointPairRow("V₁(x, y)", "p3x", "p3y", "5", "0")}
                      {renderPointPairRow("V₂ (opt)", "p4x", "p4y", "-5", "0")}
                    </>
                  )}

                {conicType === "ellipse" &&
                  constructForm.ellipsePreset === "center_axes" && (
                    <>
                      {renderPointPairRow("I(h, k)", "p1x", "p1y", "0", "0")}
                      <div className="grid grid-cols-2 gap-1">
                        <button
                          type="button"
                          onClick={() => {
                            closeKeypad();
                            updateConstructField("ellipseAxesMode", "semi_axes");
                          }}
                          className={`khmer-safe min-h-[44px] rounded-xl border px-2 text-xs font-bold transition-colors ${
                            constructForm.ellipseAxesMode === "semi_axes"
                              ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                              : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                          }`}
                        >
                          {t.conicConstructUseSemiAxes}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            closeKeypad();
                            updateConstructField(
                              "ellipseAxesMode",
                              "intercepts"
                            );
                          }}
                          className={`khmer-safe min-h-[44px] rounded-xl border px-2 text-xs font-bold transition-colors ${
                            constructForm.ellipseAxesMode === "intercepts"
                              ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                              : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                          }`}
                        >
                          {t.conicConstructUseIntercepts}
                        </button>
                      </div>
                      {constructForm.ellipseAxesMode === "semi_axes" ? (
                        <>
                          <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                            <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                              a, b
                            </span>
                            <div className="grid min-w-0 grid-cols-2 gap-2">
                            {renderMathInputBox(
                              "c:scalar1",
                              constructForm.scalar1,
                              (val) => updateConstructField("scalar1", val),
                              "5",
                              "Semi-major axis a"
                            )}
                            {renderMathInputBox(
                              "c:scalar2",
                              constructForm.scalar2,
                              (val) => updateConstructField("scalar2", val),
                              "3",
                              "Semi-minor axis b"
                            )}
                            </div>
                          </div>
                          <div className="grid grid-cols-2 gap-1">
                            {(
                              ["horizontal", "vertical"] as ConicOrientation[]
                            ).map((ori) => (
                              <button
                                key={ori}
                                type="button"
                                onClick={() =>
                                  updateConstructField("orientation", ori)
                                }
                                className={`khmer-safe min-h-[44px] rounded-xl border px-2 text-xs font-bold transition-colors ${
                                  constructForm.orientation === ori
                                    ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                                    : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                                }`}
                              >
                                {ori === "horizontal"
                                  ? t.conicAxisHorizontal
                                  : t.conicAxisVertical}
                              </button>
                            ))}
                          </div>
                        </>
                      ) : (
                        <>
                          <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                            <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                              Ox: x₁, x₂
                            </span>
                            <div className="grid min-w-0 grid-cols-2 gap-2">
                            {renderMathInputBox(
                              "c:xInt1",
                              constructForm.xInt1,
                              (val) => updateConstructField("xInt1", val),
                              "-5",
                              "x-intercept 1"
                            )}
                            {renderMathInputBox(
                              "c:xInt2",
                              constructForm.xInt2,
                              (val) => updateConstructField("xInt2", val),
                              "5",
                              "x-intercept 2"
                            )}
                            </div>
                          </div>
                          <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                            <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                              Oy: y₁, y₂
                            </span>
                            <div className="grid min-w-0 grid-cols-2 gap-2">
                            {renderMathInputBox(
                              "c:yInt1",
                              constructForm.yInt1,
                              (val) => updateConstructField("yInt1", val),
                              "-3",
                              "y-intercept 1"
                            )}
                            {renderMathInputBox(
                              "c:yInt2",
                              constructForm.yInt2,
                              (val) => updateConstructField("yInt2", val),
                              "3",
                              "y-intercept 2"
                            )}
                            </div>
                          </div>
                        </>
                      )}
                    </>
                  )}

                {conicType === "ellipse" &&
                  constructForm.ellipsePreset === "center_focus_point" && (
                    <>
                      {renderPointPairRow("I(h, k)", "p1x", "p1y", "0", "0")}
                      {renderPointPairRow("F(x, y)", "p2x", "p2y", "3", "0")}
                      {renderPointPairRow("P(x, y)", "p3x", "p3y", "0", "4")}
                    </>
                  )}

                {conicType === "hyperbola" &&
                  constructForm.hyperbolaPreset === "foci_diff" && (
                    <>
                      {renderPointPairRow("F₁(x, y)", "p1x", "p1y", "-5", "0")}
                      {renderPointPairRow("F₂(x, y)", "p2x", "p2y", "5", "0")}
                      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                        <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                          2a =
                        </span>
                        {renderMathInputBox(
                          "c:scalar1",
                          constructForm.scalar1,
                          (val) => updateConstructField("scalar1", val),
                          "6",
                          "Distance difference 2a"
                        )}
                      </div>
                    </>
                  )}

                {conicType === "hyperbola" &&
                  constructForm.hyperbolaPreset === "foci_vertices" && (
                    <>
                      {renderPointPairRow("F₁(x, y)", "p1x", "p1y", "-5", "0")}
                      {renderPointPairRow("F₂(x, y)", "p2x", "p2y", "5", "0")}
                      {renderPointPairRow("V₁(x, y)", "p3x", "p3y", "3", "0")}
                      {renderPointPairRow("V₂ (opt)", "p4x", "p4y", "-3", "0")}
                    </>
                  )}

                {conicType === "hyperbola" &&
                  constructForm.hyperbolaPreset === "vertices_asymptotes" && (
                    <>
                      {renderPointPairRow("V₁(x, y)", "p1x", "p1y", "-3", "0")}
                      {renderPointPairRow("V₂(x, y)", "p2x", "p2y", "3", "0")}
                      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                        <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                          m / eq
                        </span>
                        {renderMathInputBox(
                          "c:asymptoteExpr",
                          constructForm.asymptoteExpr,
                          (val) => updateConstructField("asymptoteExpr", val),
                          "y = ±2(x - 4)",
                          "Asymptote slope or equation"
                        )}
                      </div>
                    </>
                  )}

                {conicType === "hyperbola" &&
                  constructForm.hyperbolaPreset === "foci_asymptotes" && (
                    <>
                      {renderPointPairRow("F₁(x, y)", "p1x", "p1y", "0", "0")}
                      {renderPointPairRow("F₂(x, y)", "p2x", "p2y", "8", "0")}
                      <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                        <span className="w-[72px] shrink-0 font-mono text-xs font-semibold text-[var(--fh-muted)]">
                          m / eq
                        </span>
                        {renderMathInputBox(
                          "c:asymptoteExpr",
                          constructForm.asymptoteExpr,
                          (val) => updateConstructField("asymptoteExpr", val),
                          "y = ±2(x - 4)",
                          "Asymptote slope or equation"
                        )}
                      </div>
                    </>
                  )}

                {conicType === "hyperbola" &&
                  constructForm.hyperbolaPreset === "center_vertex_focus" && (
                    <>
                      {renderPointPairRow("I(h, k)", "p1x", "p1y", "0", "0")}
                      {renderPointPairRow("V(x, y)", "p2x", "p2y", "3", "0")}
                      {renderPointPairRow("F(x, y)", "p3x", "p3y", "5", "0")}
                    </>
                  )}
              </section>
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
                    <li key={item.id} className="min-w-0 py-1">
                      <div className="flex min-h-[44px] min-w-0 items-center justify-between gap-2">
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
                      </div>

                      {/* Compact Inline Tangent Controls (only when `បន្ទាត់ប៉ះ` is active) */}
                      {item.questionId === "tangent" && (
                        <div className="mb-2 flex min-w-0 flex-col gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-2.5">
                          <div className="grid grid-cols-2 gap-1 sm:grid-cols-4">
                            {(
                              [
                                ["at_point", t.conicTangentAtPoint],
                                ["from_point", t.conicTangentFromPoint],
                                ["parallel", t.conicTangentParallel],
                                ["perpendicular", t.conicTangentPerp],
                              ] as Array<[ConicTangentMode, string]>
                            ).map(([modeVal, lbl]) => (
                              <button
                                key={modeVal}
                                type="button"
                                onClick={() => {
                                  if (activeFieldIdRef.current?.startsWith("tan:")) {
                                    closeKeypad();
                                  }
                                  setTangentForm((prev) => ({
                                    ...prev,
                                    mode: modeVal,
                                  }));
                                  setErrorMessage(null);
                                }}
                                className={`khmer-safe min-h-[44px] rounded-lg border px-1.5 text-xs font-bold transition-colors ${
                                  tangentForm.mode === modeVal
                                    ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                                    : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                                }`}
                              >
                                {lbl}
                              </button>
                            ))}
                          </div>

                          {tangentForm.mode === "at_point" ||
                          tangentForm.mode === "from_point" ? (
                            <div className="grid min-w-0 grid-cols-[72px_minmax(0,1fr)] items-center gap-2">
                              <span className="khmer-safe w-[72px] shrink-0 text-xs font-semibold text-[var(--fh-muted)]">
                                {t.conicTangentPointLabel}
                              </span>
                              <div className="grid min-w-0 grid-cols-2 gap-2">
                              {renderMathInputBox(
                                "tan:x0",
                                tangentForm.x0,
                                (val) => {
                                  setTangentForm((prev) => ({
                                    ...prev,
                                    x0: val,
                                  }));
                                  setErrorMessage(null);
                                },
                                "x₀",
                                "Tangent point x0"
                              )}
                              {renderMathInputBox(
                                "tan:y0",
                                tangentForm.y0,
                                (val) => {
                                  setTangentForm((prev) => ({
                                    ...prev,
                                    y0: val,
                                  }));
                                  setErrorMessage(null);
                                },
                                "y₀",
                                "Tangent point y0"
                              )}
                              </div>
                            </div>
                          ) : (
                            <div className="flex min-w-0 flex-col gap-1.5">
                              <span className="khmer-safe text-[11px] font-semibold text-[var(--fh-muted)]">
                                {t.conicTangentLineLabel}
                              </span>
                              <div className="grid grid-cols-3 gap-1.5">
                                {renderMathInputBox(
                                  "tan:lineA",
                                  tangentForm.lineA,
                                  (val) => {
                                    setTangentForm((prev) => ({
                                      ...prev,
                                      lineA: val,
                                    }));
                                    setErrorMessage(null);
                                  },
                                  "a",
                                  "Line coefficient a"
                                )}
                                {renderMathInputBox(
                                  "tan:lineB",
                                  tangentForm.lineB,
                                  (val) => {
                                    setTangentForm((prev) => ({
                                      ...prev,
                                      lineB: val,
                                    }));
                                    setErrorMessage(null);
                                  },
                                  "b",
                                  "Line coefficient b"
                                )}
                                {renderMathInputBox(
                                  "tan:lineC",
                                  tangentForm.lineC,
                                  (val) => {
                                    setTangentForm((prev) => ({
                                      ...prev,
                                      lineC: val,
                                    }));
                                    setErrorMessage(null);
                                  },
                                  "c",
                                  "Line constant c"
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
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
                <ul className="fh-scrollbar flex max-h-[264px] flex-col divide-y divide-[var(--fh-border)] overflow-y-auto overscroll-contain rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
                  {supportedQuestionsForPicker.map((qid) => (
                    <li key={qid}>
                      <button
                        type="button"
                        onClick={() => handleAddQuestion(qid)}
                        className="khmer-safe flex min-h-[44px] w-full items-center gap-2 px-3.5 py-2.5 text-left text-sm font-medium leading-relaxed text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[#0075ff] active:bg-[var(--fh-elevated)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#0075ff] dark:hover:text-[#ffffff] dark:focus-visible:ring-[#ffffff]"
                      >
                        <span
                          aria-hidden="true"
                          className="shrink-0 font-bold text-[#0075ff] dark:text-[#ffffff]"
                        >
                          +
                        </span>
                        <span className="min-w-0 flex-1 break-words leading-relaxed">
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

              {/* Full-Width Solid `ដោះស្រាយលំហាត់` Button at Bottom */}
              <button
                type="button"
                disabled={isSolveDisabled}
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

      {/* Existing Khcalc Smart Docked Math Keyboard shared across all Conics inputs */}
      <SmartDockedKeypad
        mode={isKeypadOpen ? "math" : null}
        lastMode="math"
        language={language}
        onInsertMath={handleKeypadInsert}
        onMathCommand={handleKeypadCommand}
        onClearMath={handleKeypadClear}
        onInsertDomainToken={() => {}}
        onDone={closeKeypad}
      />
    </>
  );
});
