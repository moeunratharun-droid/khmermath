"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import {
  scanVectorProblem,
  solveVectors,
  type VectorOCRResponse,
  type VectorOperationInput,
  type VectorOperationKind,
  type VectorSolutionStep,
  type VectorSolveRequest,
  type VectorSolveResponse,
} from "@/lib/api";
import { MathDisplay } from "@/components/MathDisplay";

type VectorEntryTab = "manual" | "scan";

function splitPairRef(
  ref: string | null | undefined,
  fallback: [string, string]
): [string, string] {
  if (!ref) return fallback;
  const m = ref.trim().match(/^([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)$/);
  if (!m) return fallback;
  return [m[1], m[2]];
}

interface VectorWorkspaceProps {
  language: Language;
}

type Dimension = 3 | 2;

interface PointRow {
  label: string;
  x: string;
  y: string;
  z: string;
}

interface TermDraft {
  coeff: string;
  from: string;
  to: string;
}

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

const ALL_OPERATION_KINDS: VectorOperationKind[] = [
  "point_vector",
  "magnitude",
  "dot",
  "orthogonal",
  "right_triangle",
  "angle",
  "cross",
  "collinear",
  "triangle_area",
  "parallelogram_area",
  "linear_combination",
  "midpoint",
  "parallelogram_vertex",
];

function createDefaultPoints(): PointRow[] {
  return [
    { label: "A", x: "1", y: "-2", z: "0" },
    { label: "B", x: "-2", y: "0", z: "-1" },
    { label: "C", x: "-2", y: "-1", z: "2" },
  ];
}

function createMof2026Points(): PointRow[] {
  return [
    { label: "A", x: "1", y: "-2", z: "0" },
    { label: "B", x: "-2", y: "0", z: "-1" },
    { label: "C", x: "-2", y: "-1", z: "2" },
    { label: "D", x: "-2", y: "1", z: "-2" },
    { label: "E", x: "2", y: "5", z: "-2" },
    { label: "F", x: "-1", y: "0", z: "-2" },
  ];
}

function pickPoint(candidate: string, available: string[], fallbackIdx: number): string {
  if (available.includes(candidate)) return candidate;
  if (available.length === 0) return candidate;
  return available[Math.min(fallbackIdx, available.length - 1)];
}

function nextUnusedLetter(used: string[]): string {
  const usedSet = new Set(used);
  for (const ch of ALPHABET) {
    if (!usedSet.has(ch)) return ch;
  }
  return `P${used.length + 1}`;
}

/**
 * Split top-level `, \quad ` conclusions from `final_answer_latex` cleanly.
 */
function splitConclusionParts(rawLatex: string): string[] {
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
      const match = trimmed.slice(i).match(sepRegex);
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

/**
 * Inject `&=` at the first top-level `=` (brace depth 0) for vertical alignment.
 */
function alignFirstEquals(line: string): { aligned: string; hasAnchor: boolean } {
  if (line.includes("\\begin{") || line.includes("&")) {
    return { aligned: line, hasAnchor: false };
  }
  let depth = 0;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === "{") depth++;
    else if (ch === "}" && depth > 0) depth--;
    else if (depth === 0 && ch === "=") {
      return {
        aligned: `${line.slice(0, i)}&=${line.slice(i + 1)}`,
        hasAnchor: true,
      };
    }
  }
  return { aligned: `&${line}`, hasAnchor: false };
}

function buildAlignedLatex(lines: string[]): string | null {
  if (lines.length < 2) return null;
  if (lines.some((l) => l.includes("\\begin{"))) return null;
  const mapped = lines.map(alignFirstEquals);
  if (!mapped.some((m) => m.hasAnchor)) return null;
  return `\\begin{aligned}${mapped.map((m) => m.aligned).join(" \\\\[4pt] ")}\\end{aligned}`;
}

interface SolvedTaskSection {
  title: string;
  steps: VectorSolutionStep[];
  conclusionLatex: string;
}

function formatOperationHeading(
  op: VectorOperationInput,
  language: Language
): string {
  const t = UI_STRINGS[language];
  const base = t.vecOpLabels[op.kind];

  if (op.kind === "right_triangle" && op.points && op.points.length === 3) {
    const tri = op.points.join("");
    const at = op.at_vertex || op.points[0];
    return language === "km"
      ? `បង្ហាញថាត្រីកោណ ${tri} កែងត្រង់ ${at}`
      : `Prove right triangle ${tri} at ${at}`;
  }
  if (op.kind === "collinear" && op.points && op.points.length === 3) {
    const pts = op.points.join(", ");
    return language === "km"
      ? `ពិនិត្យភាពរត់ត្រង់ជួរនៃ ${pts}`
      : `Check collinearity of ${pts}`;
  }
  if (op.kind === "triangle_area" && op.points && op.points.length === 3) {
    const tri = op.points.join("");
    return language === "km"
      ? `គណនាផ្ទៃក្រឡាត្រីកោណ ${tri}`
      : `Triangle area ${tri}`;
  }
  if (op.kind === "parallelogram_vertex" && op.points && op.points.length === 3) {
    const label = op.label || "D";
    return language === "km"
      ? `រកកំពូល ${label} នៃប្រលេឡូក្រាម ${op.points.join("")}${label}`
      : `Find vertex ${label} of parallelogram ${op.points.join("")}${label}`;
  }
  if (op.kind === "midpoint" && op.from_pt && op.to_pt) {
    return language === "km"
      ? `រកចំណុចកណ្តាលនៃអង្កត់ ${op.from_pt}${op.to_pt}`
      : `Find midpoint of segment ${op.from_pt}${op.to_pt}`;
  }
  return base;
}

/**
 * Deterministically partition backend `steps` + `final_answer_latex` into clean
 * per-operation MOF 2026 sections (`1.`, `2.`, ...) without dropping any step.
 */
function partitionVectorSolution(
  response: VectorSolveResponse,
  submittedOps: VectorOperationInput[],
  language: Language
): {
  givenStep: VectorSolutionStep | null;
  sections: SolvedTaskSection[];
} {
  const allSteps = response.steps;
  if (allSteps.length === 0) {
    return { givenStep: null, sections: [] };
  }

  let cursor = 0;
  let givenStep: VectorSolutionStep | null = null;
  if (allSteps[0]?.connector_km === "គេមាន") {
    givenStep = allSteps[0];
    cursor = 1;
  }

  let endIdx = allSteps.length;
  if (
    endIdx > cursor &&
    allSteps[endIdx - 1]?.connector_km === "ដូចនេះ"
  ) {
    endIdx -= 1;
  }

  const bodySteps = allSteps.slice(cursor, endIdx);
  const conclusions = splitConclusionParts(response.final_answer_latex ?? "");
  const dim = response.dimension ?? 3;

  if (submittedOps.length <= 1) {
    const singleOp = submittedOps[0];
    return {
      givenStep,
      sections: [
        {
          title: singleOp
            ? formatOperationHeading(singleOp, language)
            : UI_STRINGS[language].modeVectors,
          steps: bodySteps,
          conclusionLatex: response.final_answer_latex ?? "",
        },
      ],
    };
  }

  const shownPairs = new Set<string>();
  const sections: SolvedTaskSection[] = [];
  let idx = 0;

  const consumeImplicitPair = (pairKey: string | null | undefined): number => {
    if (!pairKey || shownPairs.has(pairKey)) return 0;
    shownPairs.add(pairKey);
    return 1;
  };

  for (let opIdx = 0; opIdx < submittedOps.length; opIdx++) {
    const op = submittedOps[opIdx];
    let expected = 0;

    if (op.kind === "point_vector") {
      const pairs = op.pairs ?? (op.from_pt && op.to_pt ? [[op.from_pt, op.to_pt]] : []);
      expected = pairs.length;
      for (const [a, b] of pairs) {
        shownPairs.add(`${a}${b}`);
      }
    } else if (op.kind === "magnitude") {
      const key = op.vec || (op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : "");
      expected = consumeImplicitPair(key) + 1;
    } else if (op.kind === "linear_combination") {
      for (const term of op.terms ?? []) {
        expected += consumeImplicitPair(term.vec);
      }
      expected += 1;
    } else if (op.kind === "midpoint") {
      expected = 1;
    } else if (op.kind === "parallelogram_vertex") {
      expected = 3;
    } else if (op.kind === "dot" || op.kind === "orthogonal") {
      expected = consumeImplicitPair(op.u) + consumeImplicitPair(op.v) + 1;
      const maybeArrow = bodySteps[idx + expected];
      if (maybeArrow && maybeArrow.formal_latex.trim().startsWith("\\Rightarrow")) {
        expected += 1;
      }
    } else if (op.kind === "right_triangle") {
      const verts = op.points ?? [];
      const at = op.at_vertex || verts[0] || "";
      const others = verts.filter((v) => v !== at);
      if (others.length >= 2) {
        expected += consumeImplicitPair(`${at}${others[0]}`);
        expected += consumeImplicitPair(`${at}${others[1]}`);
      }
      expected += 2;
    } else if (op.kind === "angle") {
      expected = consumeImplicitPair(op.u) + consumeImplicitPair(op.v) + 3;
    } else if (op.kind === "cross") {
      expected = consumeImplicitPair(op.u) + consumeImplicitPair(op.v) + 2;
    } else if (op.kind === "collinear" || op.kind === "triangle_area") {
      const pts = op.points ?? [];
      if (pts.length === 3) {
        expected += consumeImplicitPair(`${pts[0]}${pts[1]}`);
        expected += consumeImplicitPair(`${pts[0]}${pts[2]}`);
      }
      expected += dim === 3 ? 2 : 1;
    } else if (op.kind === "parallelogram_area") {
      if (op.u && op.v) {
        expected += consumeImplicitPair(op.u) + consumeImplicitPair(op.v);
      } else if (op.points && op.points.length >= 3) {
        const a = op.points[0];
        const b = op.points[1];
        const d = op.points.length === 4 ? op.points[3] : op.points[2];
        expected += consumeImplicitPair(`${a}${b}`) + consumeImplicitPair(`${a}${d}`);
      }
      expected += dim === 3 ? 2 : 1;
    }

    const isLast = opIdx === submittedOps.length - 1;
    const sliceEnd = isLast ? bodySteps.length : Math.min(bodySteps.length, idx + expected);
    const slice = bodySteps.slice(idx, sliceEnd);
    idx = sliceEnd;

    sections.push({
      title: formatOperationHeading(op, language),
      steps: slice,
      conclusionLatex: conclusions[opIdx] ?? "",
    });
  }

  return { givenStep, sections };
}

interface GroupedConnectorBlock {
  connector: string;
  inlineNote: string;
  lines: string[];
}

function groupStepsByConnector(
  steps: VectorSolutionStep[],
  language: Language
): GroupedConnectorBlock[] {
  const blocks: GroupedConnectorBlock[] = [];

  for (const step of steps) {
    const connector = (
      language === "en"
        ? step.connector_en || step.connector_km || step.formal_khmer_prefix
        : step.connector_km || step.formal_khmer_prefix
    ).trim();
    const inlineNote = (
      language === "en"
        ? step.inline_note_en || step.inline_note_km || ""
        : step.inline_note_km || ""
    ).trim();
    const latex = step.formal_latex.trim();

    if (
      step.is_continuation &&
      !connector &&
      !inlineNote &&
      !latex.startsWith("\\Rightarrow") &&
      blocks.length > 0
    ) {
      blocks[blocks.length - 1].lines.push(latex);
      continue;
    }

    blocks.push({
      connector,
      inlineNote,
      lines: latex ? [latex] : [],
    });
  }

  return blocks;
}

function formatConnectorLine(connector: string, inlineNote: string): string {
  if (!connector && !inlineNote) return "";
  if (!connector) return inlineNote;
  const noColonWithNote = connector === "ដោយ" || connector === "Since";
  if (!inlineNote) {
    return connector.endsWith(":") ? connector : `${connector}:`;
  }
  if (noColonWithNote) {
    return `${connector} ${inlineNote}`;
  }
  const withColon = connector.endsWith(":") ? connector : `${connector}:`;
  return `${withColon} ${inlineNote}`;
}

export function VectorWorkspace({ language }: VectorWorkspaceProps) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<VectorEntryTab>("manual");
  const [dimension, setDimension] = useState<Dimension>(3);
  const [points, setPoints] = useState<PointRow[]>(createDefaultPoints);

  // Scan-to-Fill OCR state
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);
  const [scanPreviewUrl, setScanPreviewUrl] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [showScanBanner, setShowScanBanner] = useState(false);
  const [scanUnsupportedQuestions, setScanUnsupportedQuestions] = useState<
    string[]
  >([]);
  const [scanNotes, setScanNotes] = useState<string | null>(null);

  // Selected operation kinds (ordered)
  const [selectedOps, setSelectedOps] = useState<VectorOperationKind[]>([
    "point_vector",
  ]);

  // Per-operation compact parameter state
  const [vecPairs, setVecPairs] = useState<Array<[string, string]>>([
    ["A", "C"],
  ]);
  const [magPair, setMagPair] = useState<[string, string]>(["A", "C"]);
  const [dotPair1, setDotPair1] = useState<[string, string]>(["A", "B"]);
  const [dotPair2, setDotPair2] = useState<[string, string]>(["A", "C"]);
  const [orthPair1, setOrthPair1] = useState<[string, string]>(["A", "B"]);
  const [orthPair2, setOrthPair2] = useState<[string, string]>(["A", "C"]);
  const [rtVerts, setRtVerts] = useState<[string, string, string]>([
    "A",
    "B",
    "C",
  ]);
  const [rtAtVertex, setRtAtVertex] = useState<string>("A");
  const [angPair1, setAngPair1] = useState<[string, string]>(["A", "B"]);
  const [angPair2, setAngPair2] = useState<[string, string]>(["A", "C"]);
  const [crossPair1, setCrossPair1] = useState<[string, string]>(["A", "B"]);
  const [crossPair2, setCrossPair2] = useState<[string, string]>(["A", "C"]);
  const [colPts, setColPts] = useState<[string, string, string]>([
    "A",
    "B",
    "C",
  ]);
  const [triPts, setTriPts] = useState<[string, string, string]>([
    "A",
    "B",
    "C",
  ]);
  const [paraAreaPts, setParaAreaPts] = useState<[string, string, string]>([
    "A",
    "B",
    "C",
  ]);
  const [lcTerms, setLcTerms] = useState<TermDraft[]>([
    { coeff: "2", from: "A", to: "B" },
    { coeff: "-1", from: "A", to: "C" },
  ]);
  const [midPair, setMidPair] = useState<[string, string]>(["A", "B"]);
  const [paraVertPts, setParaVertPts] = useState<[string, string, string]>([
    "A",
    "B",
    "C",
  ]);

  // Solve state
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [response, setResponse] = useState<VectorSolveResponse | null>(null);
  const [solvedOps, setSolvedOps] = useState<VectorOperationInput[]>([]);

  const pointLabels = useMemo(() => points.map((p) => p.label), [points]);

  const visibleOpKinds = useMemo(
    () =>
      ALL_OPERATION_KINDS.filter((kind) => !(dimension === 2 && kind === "cross")),
    [dimension]
  );

  function handleDimensionChange(nextDim: Dimension) {
    setDimension(nextDim);
    setErrorMessage(null);
    if (nextDim === 2) {
      setSelectedOps((prev) => prev.filter((k) => k !== "cross"));
    }
  }

  function handleLoadMof2026Example() {
    setEntryTab("manual");
    setDimension(3);
    setPoints(createMof2026Points());
    setSelectedOps(["point_vector", "right_triangle"]);
    setVecPairs([
      ["A", "C"],
      ["A", "E"],
      ["B", "D"],
      ["B", "F"],
      ["D", "F"],
    ]);
    setRtVerts(["A", "C", "E"]);
    setRtAtVertex("A");
    setShowScanBanner(false);
    setScanUnsupportedQuestions([]);
    setScanNotes(null);
    setErrorMessage(null);
    setResponse(null);
  }

  function handleClear() {
    setDimension(3);
    setPoints(createDefaultPoints());
    setSelectedOps(["point_vector"]);
    setVecPairs([["A", "B"]]);
    setMagPair(["A", "B"]);
    setDotPair1(["A", "B"]);
    setDotPair2(["A", "C"]);
    setOrthPair1(["A", "B"]);
    setOrthPair2(["A", "C"]);
    setRtVerts(["A", "B", "C"]);
    setRtAtVertex("A");
    setAngPair1(["A", "B"]);
    setAngPair2(["A", "C"]);
    setCrossPair1(["A", "B"]);
    setCrossPair2(["A", "C"]);
    setColPts(["A", "B", "C"]);
    setTriPts(["A", "B", "C"]);
    setParaAreaPts(["A", "B", "C"]);
    setLcTerms([
      { coeff: "2", from: "A", to: "B" },
      { coeff: "-1", from: "A", to: "C" },
    ]);
    setMidPair(["A", "B"]);
    setParaVertPts(["A", "B", "C"]);
    setShowScanBanner(false);
    setScanUnsupportedQuestions([]);
    setScanNotes(null);
    setScanPreviewUrl(null);
    setScanError(null);
    setErrorMessage(null);
    setResponse(null);
    setSolvedOps([]);
  }

  const applyScannedVectorData = useCallback((data: VectorOCRResponse) => {
    const dim: Dimension = data.dimension === 2 ? 2 : 3;
    const mappedPoints: PointRow[] = data.points.map((pt) => ({
      label: pt.label,
      x: pt.x,
      y: pt.y,
      z: pt.z ?? "0",
    }));
    const labels = mappedPoints.map((p) => p.label);
    const p0 = labels[0] ?? "A";
    const p1 = labels[1] ?? p0;
    const p2 = labels[2] ?? p1;
    const defaultPair: [string, string] = [p0, p1];
    const defaultPair2: [string, string] = [p0, p2];

    setDimension(dim);
    setPoints(mappedPoints);

    const nextOps: VectorOperationKind[] = [];
    for (const task of data.tasks) {
      if (dim === 2 && task.kind === "cross") continue;
      if (!nextOps.includes(task.kind)) {
        nextOps.push(task.kind);
      }

      if (task.kind === "point_vector") {
        if (task.pairs && task.pairs.length > 0) {
          setVecPairs(task.pairs.map(([a, b]) => [a, b]));
        } else if (task.from_pt && task.to_pt) {
          setVecPairs([[task.from_pt, task.to_pt]]);
        } else {
          setVecPairs([defaultPair]);
        }
      } else if (task.kind === "magnitude") {
        if (task.from_pt && task.to_pt) {
          setMagPair([task.from_pt, task.to_pt]);
        } else {
          setMagPair(splitPairRef(task.vec, defaultPair));
        }
      } else if (task.kind === "dot") {
        setDotPair1(splitPairRef(task.u, defaultPair));
        setDotPair2(splitPairRef(task.v, defaultPair2));
      } else if (task.kind === "orthogonal") {
        setOrthPair1(splitPairRef(task.u, defaultPair));
        setOrthPair2(splitPairRef(task.v, defaultPair2));
      } else if (task.kind === "right_triangle" && task.points && task.points.length === 3) {
        setRtVerts([task.points[0], task.points[1], task.points[2]]);
        setRtAtVertex(task.at_vertex || task.points[0]);
      } else if (task.kind === "angle") {
        setAngPair1(splitPairRef(task.u, defaultPair));
        setAngPair2(splitPairRef(task.v, defaultPair2));
      } else if (task.kind === "cross") {
        setCrossPair1(splitPairRef(task.u, defaultPair));
        setCrossPair2(splitPairRef(task.v, defaultPair2));
      } else if (task.kind === "collinear" && task.points && task.points.length === 3) {
        setColPts([task.points[0], task.points[1], task.points[2]]);
      } else if (task.kind === "triangle_area" && task.points && task.points.length === 3) {
        setTriPts([task.points[0], task.points[1], task.points[2]]);
      } else if (task.kind === "parallelogram_area" && task.points && task.points.length >= 3) {
        const a = task.points[0];
        const b = task.points[1];
        const d = task.points.length === 4 ? task.points[3] : task.points[2];
        setParaAreaPts([a, b, d]);
      } else if (task.kind === "linear_combination" && task.terms && task.terms.length > 0) {
        setLcTerms(
          task.terms.map((term) => {
            const [from, to] = splitPairRef(term.vec, defaultPair);
            return { coeff: String(term.coeff), from, to };
          })
        );
      } else if (task.kind === "midpoint" && task.from_pt && task.to_pt) {
        setMidPair([task.from_pt, task.to_pt]);
      } else if (task.kind === "parallelogram_vertex" && task.points && task.points.length === 3) {
        setParaVertPts([task.points[0], task.points[1], task.points[2]]);
      }
    }

    setSelectedOps(nextOps.length > 0 ? nextOps : ["point_vector"]);
    if (nextOps.length === 0) {
      setVecPairs([defaultPair]);
    }
    setScanUnsupportedQuestions(data.unsupported_questions ?? []);
    setScanNotes(data.notes ?? null);
    setShowScanBanner(true);
    setScanError(null);
    setErrorMessage(null);
    setResponse(null);
    setSolvedOps([]);
    setEntryTab("manual");
  }, []);

  const handleScanFile = useCallback(
    async (file: File) => {
      if (isScanning) return;
      setIsScanning(true);
      setScanError(null);
      setErrorMessage(null);

      const res = await scanVectorProblem(file);
      setIsScanning(false);

      if (res.ok) {
        setScanPreviewUrl(res.previewUrl);
        applyScannedVectorData(res.data);
        return;
      }

      if (res.previewUrl) {
        setScanPreviewUrl(res.previewUrl);
      }
      setScanError(language === "km" ? res.messageKm : res.messageEn);
    },
    [applyScannedVectorData, isScanning, language]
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

  // Support Ctrl+V clipboard image paste while Scan tab is active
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

  function handleAddPoint() {
    if (points.length >= 16) return;
    const nextLabel = nextUnusedLetter(pointLabels);
    setPoints((prev) => [...prev, { label: nextLabel, x: "0", y: "0", z: "0" }]);
    setErrorMessage(null);
  }

  function handleRemovePoint(label: string) {
    if (points.length <= 2) return;
    setPoints((prev) => prev.filter((p) => p.label !== label));
    setErrorMessage(null);
  }

  function handlePointCoordChange(
    label: string,
    axis: "x" | "y" | "z",
    value: string
  ) {
    setPoints((prev) =>
      prev.map((p) => (p.label === label ? { ...p, [axis]: value } : p))
    );
    setErrorMessage(null);
  }

  function handleToggleOp(kind: VectorOperationKind) {
    setErrorMessage(null);
    setSelectedOps((prev) =>
      prev.includes(kind) ? prev.filter((k) => k !== kind) : [...prev, kind]
    );
  }

  function buildOperationsPayload(): VectorOperationInput[] {
    const avail = pointLabels;
    const safePair = (pair: [string, string]): [string, string] => [
      pickPoint(pair[0], avail, 0),
      pickPoint(pair[1], avail, Math.min(1, avail.length - 1)),
    ];
    const safeTriple = (
      triple: [string, string, string]
    ): [string, string, string] => [
      pickPoint(triple[0], avail, 0),
      pickPoint(triple[1], avail, Math.min(1, avail.length - 1)),
      pickPoint(triple[2], avail, Math.min(2, avail.length - 1)),
    ];

    const ops: VectorOperationInput[] = [];
    for (const kind of selectedOps) {
      if (dimension === 2 && kind === "cross") continue;

      if (kind === "point_vector") {
        const cleanedPairs = (vecPairs.length > 0 ? vecPairs : [["A", "B"] as [string, string]]).map(
          safePair
        );
        ops.push({ kind: "point_vector", pairs: cleanedPairs });
      } else if (kind === "magnitude") {
        const [a, b] = safePair(magPair);
        ops.push({ kind: "magnitude", from_pt: a, to_pt: b });
      } else if (kind === "dot") {
        const [u1, u2] = safePair(dotPair1);
        const [v1, v2] = safePair(dotPair2);
        ops.push({ kind: "dot", u: `${u1}${u2}`, v: `${v1}${v2}` });
      } else if (kind === "orthogonal") {
        const [u1, u2] = safePair(orthPair1);
        const [v1, v2] = safePair(orthPair2);
        ops.push({ kind: "orthogonal", u: `${u1}${u2}`, v: `${v1}${v2}` });
      } else if (kind === "right_triangle") {
        const verts = safeTriple(rtVerts);
        const atV = verts.includes(rtAtVertex) ? rtAtVertex : verts[0];
        ops.push({ kind: "right_triangle", points: verts, at_vertex: atV });
      } else if (kind === "angle") {
        const [u1, u2] = safePair(angPair1);
        const [v1, v2] = safePair(angPair2);
        ops.push({ kind: "angle", u: `${u1}${u2}`, v: `${v1}${v2}` });
      } else if (kind === "cross") {
        const [u1, u2] = safePair(crossPair1);
        const [v1, v2] = safePair(crossPair2);
        ops.push({ kind: "cross", u: `${u1}${u2}`, v: `${v1}${v2}` });
      } else if (kind === "collinear") {
        ops.push({ kind: "collinear", points: safeTriple(colPts) });
      } else if (kind === "triangle_area") {
        ops.push({ kind: "triangle_area", points: safeTriple(triPts) });
      } else if (kind === "parallelogram_area") {
        ops.push({ kind: "parallelogram_area", points: safeTriple(paraAreaPts) });
      } else if (kind === "linear_combination") {
        const validTerms = lcTerms.map((term) => {
          const [a, b] = safePair([term.from, term.to]);
          return {
            coeff: term.coeff.trim() || "1",
            vec: `${a}${b}`,
          };
        });
        ops.push({ kind: "linear_combination", terms: validTerms });
      } else if (kind === "midpoint") {
        const [a, b] = safePair(midPair);
        ops.push({ kind: "midpoint", from_pt: a, to_pt: b, label: "I" });
      } else if (kind === "parallelogram_vertex") {
        const triple = safeTriple(paraVertPts);
        const fourthLabel = nextUnusedLetter(avail);
        ops.push({
          kind: "parallelogram_vertex",
          points: triple,
          label: fourthLabel,
        });
      }
    }
    return ops;
  }

  async function handleSolve() {
    const opsPayload = buildOperationsPayload();
    if (opsPayload.length === 0) {
      setErrorMessage(t.vecNoOpsError);
      return;
    }

    const pointsPayload: Record<string, string[]> = {};
    for (const pt of points) {
      const xs = pt.x.trim();
      const ys = pt.y.trim();
      const zs = pt.z.trim();
      if (!xs || !ys || (dimension === 3 && !zs)) {
        setErrorMessage(t.vecInvalidCoordError);
        return;
      }
      pointsPayload[pt.label] = dimension === 3 ? [xs, ys, zs] : [xs, ys];
    }

    const payload: VectorSolveRequest = {
      points: pointsPayload,
      operations: opsPayload,
    };

    setErrorMessage(null);
    setIsSolving(true);
    const apiRes = await solveVectors(payload);
    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(
        language === "km" ? apiRes.messageKm : apiRes.messageEn
      );
      return;
    }

    setSolvedOps(opsPayload);
    setResponse(apiRes.data);
  }

  const parsedSolution = useMemo(() => {
    if (!response) return null;
    return partitionVectorSolution(response, solvedOps, language);
  }, [response, solvedOps, language]);

  function renderPointSelect(
    value: string,
    onChange: (next: string) => void,
    ariaLabel: string,
    optionsList: string[] = pointLabels
  ) {
    const safeVal = pickPoint(value, optionsList, 0);
    return (
      <select
        value={safeVal}
        onChange={(e) => onChange(e.target.value)}
        aria-label={ariaLabel}
        className="min-h-[38px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-xs font-bold text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
      >
        {optionsList.map((lbl) => (
          <option key={lbl} value={lbl}>
            {lbl}
          </option>
        ))}
      </select>
    );
  }

  function renderVectorPairPicker(
    pair: [string, string],
    onChange: (next: [string, string]) => void,
    labelPrefix: string
  ) {
    const p1 = pickPoint(pair[0], pointLabels, 0);
    const p2 = pickPoint(pair[1], pointLabels, Math.min(1, pointLabels.length - 1));
    return (
      <div className="inline-flex items-center gap-1">
        {renderPointSelect(p1, (v) => onChange([v, p2]), `${labelPrefix} start`)}
        <span aria-hidden="true" className="text-xs font-bold text-[var(--fh-muted)]">
          →
        </span>
        {renderPointSelect(p2, (v) => onChange([p1, v]), `${labelPrefix} end`)}
      </div>
    );
  }

  const activeRtVerts: [string, string, string] = [
    pickPoint(rtVerts[0], pointLabels, 0),
    pickPoint(rtVerts[1], pointLabels, Math.min(1, pointLabels.length - 1)),
    pickPoint(rtVerts[2], pointLabels, Math.min(2, pointLabels.length - 1)),
  ];

  return (
    <div className="mx-auto grid w-full max-w-[440px] grid-cols-1 gap-4 lg:max-w-none lg:grid-cols-12 lg:items-start lg:gap-6">
      {/* Left Column: Inline Entry Toggle + Manual Builder / Scan Panel */}
      <div className="flex flex-col gap-3.5 lg:sticky lg:top-20 lg:col-span-5 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto lg:pr-1 fh-scrollbar">
        {/* Clean Boxless Inline Entry Mode Toggle: Manual Input | Scan Problem */}
        <div
          role="tablist"
          aria-label="Vector input method"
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
            onClick={() => setEntryTab("scan")}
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

        {/* SCAN PANEL: Camera, Upload, Drag-and-Drop & Ctrl+V Paste */}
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
              {t.vecScanHeading}
            </h2>
            <p className="khmer-safe mt-1 text-xs text-[var(--fh-muted)]">
              {t.vecScanDropHint}
            </p>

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

            {/* Crisp Preview Thumbnail */}
            {scanPreviewUrl && (
              <div className="mt-3 overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-1.5">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={scanPreviewUrl}
                  alt={t.vecScanHeading}
                  className="mx-auto max-h-[180px] w-full rounded-lg object-contain"
                />
              </div>
            )}

            {/* Loading State or Camera + Upload Buttons */}
            {isScanning ? (
              <div
                role="status"
                className="khmer-safe mt-4 flex min-h-[48px] w-full items-center justify-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-sm font-bold text-[var(--fh-text)]"
              >
                <span
                  aria-hidden="true"
                  className="h-4 w-4 animate-spin rounded-full border-2 border-[#0075ff] border-t-transparent dark:border-[#ffffff] dark:border-t-transparent"
                />
                <span>{t.vecScanReadingStatus}</span>
              </div>
            ) : (
              <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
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

            {/* Clean Scan Error Recovery */}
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
          <>
            {/* Top Controls Row: 3D/2D Toggle + MOF 2026 Example Preset + Clear */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div
                role="group"
                aria-label="Vector dimension"
                className="inline-flex rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-0.5"
              >
                {([3, 2] as Dimension[]).map((dim) => {
                  const active = dimension === dim;
                  return (
                    <button
                      key={dim}
                      type="button"
                      aria-pressed={active}
                      onClick={() => handleDimensionChange(dim)}
                      className={`min-h-[44px] min-w-[46px] rounded-lg px-3 text-xs font-bold transition-colors sm:min-h-[36px] ${
                        active
                          ? "bg-[#0075ff] text-[#ffffff] dark:bg-[#ffffff] dark:text-[#000000]"
                          : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                      }`}
                    >
                      {dim}D
                    </button>
                  );
                })}
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={handleLoadMof2026Example}
                  className="khmer-safe inline-flex min-h-[44px] items-center rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] px-3 text-xs font-bold text-[#0075ff] transition-colors hover:bg-[#DBEAFE] active:scale-95 sm:min-h-[38px] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA] dark:hover:bg-[#27272A]"
                >
                  {t.vecExampleMofButton}
                </button>
                <button
                  type="button"
                  onClick={handleClear}
                  className="khmer-safe inline-flex min-h-[44px] items-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] px-3 text-xs font-semibold text-[var(--fh-muted)] transition-colors hover:text-[var(--fh-text)] active:scale-95 sm:min-h-[38px]"
                >
                  {t.vecClearButton}
                </button>
              </div>
            </div>

            {/* Compact Dismissible Scan-to-Fill Verification Banner */}
            {showScanBanner && (
              <div
                role="status"
                className="flex items-start justify-between gap-2 rounded-xl border border-[#DBEAFE] bg-[#EFF6FF]/80 px-3 py-2.5 text-xs text-[#0F172A] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <p className="khmer-safe font-semibold text-[#0075ff] dark:text-[#ffffff]">
                    {t.vecScanSuccessBanner}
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

            {/* Quiet Inline Notice for Skipped / Unsupported Sub-Questions */}
            {scanUnsupportedQuestions.length > 0 && (
              <div className="border-l-2 border-[var(--fh-border)] pl-3 py-0.5 text-xs text-[var(--fh-muted)]">
                <p className="khmer-safe font-semibold text-[var(--fh-text)]">
                  {t.vecScanUnsupportedHeading}:
                </p>
                <ul className="mt-1 space-y-0.5">
                  {scanUnsupportedQuestions.map((qText, qIdx) => (
                    <li key={qIdx} className="khmer-safe break-words">
                      • {qText}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Points Input Section (`ចំណុច`) */}
        <section className="flex flex-col gap-2.5 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
              {t.vecPointsHeading} ({dimension}D)
            </h2>
            <button
              type="button"
              onClick={handleAddPoint}
              disabled={points.length >= 16}
              className="khmer-safe inline-flex min-h-[44px] items-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[#0075ff] disabled:opacity-40 sm:min-h-[34px] dark:hover:border-[#ffffff]"
            >
              {t.vecAddPointButton}
            </button>
          </div>

          {/* Column Axis Labels */}
          <div className="flex items-center gap-1.5 px-0.5 text-[11px] font-semibold text-[var(--fh-muted)]">
            <span className="w-6 shrink-0" />
            <span className="min-w-0 flex-1 text-center">x</span>
            <span className="min-w-0 flex-1 text-center">y</span>
            {dimension === 3 && (
              <span className="min-w-0 flex-1 text-center">z</span>
            )}
            <span className="w-9 shrink-0" />
          </div>

          {/* Editable Point Rows */}
          <div className="flex flex-col gap-2">
            {points.map((pt) => (
              <div key={pt.label} className="flex items-center gap-1.5">
                <span className="w-6 shrink-0 text-center text-sm font-bold text-[var(--fh-text)]">
                  {pt.label}
                </span>
                <input
                  type="text"
                  inputMode="text"
                  value={pt.x}
                  onChange={(e) =>
                    handlePointCoordChange(pt.label, "x", e.target.value)
                  }
                  aria-label={`${pt.label} x`}
                  placeholder="0"
                  className="min-h-[44px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                />
                <input
                  type="text"
                  inputMode="text"
                  value={pt.y}
                  onChange={(e) =>
                    handlePointCoordChange(pt.label, "y", e.target.value)
                  }
                  aria-label={`${pt.label} y`}
                  placeholder="0"
                  className="min-h-[44px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                />
                {dimension === 3 && (
                  <input
                    type="text"
                    inputMode="text"
                    value={pt.z}
                    onChange={(e) =>
                      handlePointCoordChange(pt.label, "z", e.target.value)
                    }
                    aria-label={`${pt.label} z`}
                    placeholder="0"
                    className="min-h-[44px] min-w-0 flex-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                  />
                )}
                <button
                  type="button"
                  onClick={() => handleRemovePoint(pt.label)}
                  disabled={points.length <= 2}
                  aria-label={`${t.vecRemovePointLabel} ${pt.label}`}
                  className="flex h-11 w-9 shrink-0 items-center justify-center rounded-xl text-xs text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 disabled:opacity-25 dark:hover:text-red-400"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
        </section>

        {/* Operations / Tasks Builder (`សំណួរ / ប្រមាណវិធីវ៉ិចទ័រ`) */}
        <section className="flex flex-col gap-3 rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-3.5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
              {t.vecOpsHeading}
            </h2>
            {dimension === 2 && (
              <span className="khmer-safe text-[11px] text-[var(--fh-muted)]">
                {t.vecCross3dOnlyHint}
              </span>
            )}
          </div>

          {/* Selectable Task Chips */}
          <div className="flex flex-wrap gap-1.5">
            {visibleOpKinds.map((kind) => {
              const active = selectedOps.includes(kind);
              return (
                <button
                  key={kind}
                  type="button"
                  aria-pressed={active}
                  onClick={() => handleToggleOp(kind)}
                  className={`khmer-safe min-h-[44px] rounded-xl border px-3 text-xs font-semibold transition-colors sm:min-h-[38px] ${
                    active
                      ? "border-[#0075ff] bg-[#0075ff] text-[#ffffff] dark:border-[#ffffff] dark:bg-[#ffffff] dark:text-[#000000]"
                      : "border-[var(--fh-border)] bg-[var(--fh-elevated)] text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                  }`}
                >
                  {t.vecOpLabels[kind]}
                </button>
              );
            })}
          </div>

          {/* Compact Point-Letter Selectors for Each Active Operation */}
          {selectedOps.length > 0 && (
            <div className="flex flex-col divide-y divide-[var(--fh-border)] border-t border-[var(--fh-border)] pt-2">
              {/* 1. Vector Components (supports multiple pairs) */}
              {selectedOps.includes("point_vector") && (
                <div className="flex flex-col gap-2 py-2.5 first:pt-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                      {t.vecOpLabels.point_vector}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        setVecPairs((prev) => [
                          ...prev.slice(0, 11),
                          [
                            pointLabels[0] ?? "A",
                            pointLabels[Math.min(1, pointLabels.length - 1)] ?? "B",
                          ],
                        ])
                      }
                      className="khmer-safe min-h-[34px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-[11px] font-bold text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                    >
                      {t.vecAddPairButton}
                    </button>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {vecPairs.map((pair, pIdx) => (
                      <div
                        key={pIdx}
                        className="inline-flex items-center gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)]/50 p-1"
                      >
                        {renderVectorPairPicker(
                          pair,
                          (next) =>
                            setVecPairs((prev) =>
                              prev.map((item, i) => (i === pIdx ? next : item))
                            ),
                          `Vector ${pIdx + 1}`
                        )}
                        {vecPairs.length > 1 && (
                          <button
                            type="button"
                            onClick={() =>
                              setVecPairs((prev) =>
                                prev.filter((_, i) => i !== pIdx)
                              )
                            }
                            aria-label="Remove vector pair"
                            className="flex h-8 w-7 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] hover:text-red-600"
                          >
                            ✕
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 2. Magnitude */}
              {selectedOps.includes("magnitude") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.magnitude}
                  </span>
                  {renderVectorPairPicker(magPair, setMagPair, "Magnitude vector")}
                </div>
              )}

              {/* 3. Dot Product */}
              {selectedOps.includes("dot") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.dot}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {renderVectorPairPicker(dotPair1, setDotPair1, t.vecVector1Label)}
                    <span className="text-sm font-bold text-[var(--fh-muted)]">·</span>
                    {renderVectorPairPicker(dotPair2, setDotPair2, t.vecVector2Label)}
                  </div>
                </div>
              )}

              {/* 4. Orthogonality */}
              {selectedOps.includes("orthogonal") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.orthogonal}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {renderVectorPairPicker(orthPair1, setOrthPair1, t.vecVector1Label)}
                    <span className="text-sm font-bold text-[var(--fh-muted)]">⊥</span>
                    {renderVectorPairPicker(orthPair2, setOrthPair2, t.vecVector2Label)}
                  </div>
                </div>
              )}

              {/* 5. Right-Triangle Proof */}
              {selectedOps.includes("right_triangle") && (
                <div className="flex flex-col gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.right_triangle}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs font-semibold text-[var(--fh-muted)]">
                      △
                    </span>
                    {renderPointSelect(
                      activeRtVerts[0],
                      (v) => setRtVerts([v, activeRtVerts[1], activeRtVerts[2]]),
                      "Triangle vertex 1"
                    )}
                    {renderPointSelect(
                      activeRtVerts[1],
                      (v) => setRtVerts([activeRtVerts[0], v, activeRtVerts[2]]),
                      "Triangle vertex 2"
                    )}
                    {renderPointSelect(
                      activeRtVerts[2],
                      (v) => setRtVerts([activeRtVerts[0], activeRtVerts[1], v]),
                      "Triangle vertex 3"
                    )}
                    <span className="khmer-safe ml-1 text-xs font-medium text-[var(--fh-muted)]">
                      {t.vecAtVertexLabel}
                    </span>
                    {renderPointSelect(
                      activeRtVerts.includes(rtAtVertex)
                        ? rtAtVertex
                        : activeRtVerts[0],
                      setRtAtVertex,
                      t.vecAtVertexLabel,
                      Array.from(new Set(activeRtVerts))
                    )}
                  </div>
                </div>
              )}

              {/* 6. Angle */}
              {selectedOps.includes("angle") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.angle}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {renderVectorPairPicker(angPair1, setAngPair1, t.vecVector1Label)}
                    <span className="text-xs font-bold text-[var(--fh-muted)]">,</span>
                    {renderVectorPairPicker(angPair2, setAngPair2, t.vecVector2Label)}
                  </div>
                </div>
              )}

              {/* 7. 3D Cross Product */}
              {dimension === 3 && selectedOps.includes("cross") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.cross}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {renderVectorPairPicker(crossPair1, setCrossPair1, t.vecVector1Label)}
                    <span className="text-sm font-bold text-[var(--fh-muted)]">×</span>
                    {renderVectorPairPicker(crossPair2, setCrossPair2, t.vecVector2Label)}
                  </div>
                </div>
              )}

              {/* 8. Collinearity */}
              {selectedOps.includes("collinear") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.collinear}
                  </span>
                  <div className="flex items-center gap-1">
                    {renderPointSelect(
                      colPts[0],
                      (v) => setColPts([v, colPts[1], colPts[2]]),
                      "Collinear point 1"
                    )}
                    {renderPointSelect(
                      colPts[1],
                      (v) => setColPts([colPts[0], v, colPts[2]]),
                      "Collinear point 2"
                    )}
                    {renderPointSelect(
                      colPts[2],
                      (v) => setColPts([colPts[0], colPts[1], v]),
                      "Collinear point 3"
                    )}
                  </div>
                </div>
              )}

              {/* 9. Triangle Area */}
              {selectedOps.includes("triangle_area") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.triangle_area}
                  </span>
                  <div className="flex items-center gap-1">
                    {renderPointSelect(
                      triPts[0],
                      (v) => setTriPts([v, triPts[1], triPts[2]]),
                      "Triangle area point 1"
                    )}
                    {renderPointSelect(
                      triPts[1],
                      (v) => setTriPts([triPts[0], v, triPts[2]]),
                      "Triangle area point 2"
                    )}
                    {renderPointSelect(
                      triPts[2],
                      (v) => setTriPts([triPts[0], triPts[1], v]),
                      "Triangle area point 3"
                    )}
                  </div>
                </div>
              )}

              {/* 10. Parallelogram Area */}
              {selectedOps.includes("parallelogram_area") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.parallelogram_area}
                  </span>
                  <div className="flex items-center gap-1">
                    {renderPointSelect(
                      paraAreaPts[0],
                      (v) => setParaAreaPts([v, paraAreaPts[1], paraAreaPts[2]]),
                      "Parallelogram origin"
                    )}
                    {renderPointSelect(
                      paraAreaPts[1],
                      (v) => setParaAreaPts([paraAreaPts[0], v, paraAreaPts[2]]),
                      "Parallelogram side 1"
                    )}
                    {renderPointSelect(
                      paraAreaPts[2],
                      (v) => setParaAreaPts([paraAreaPts[0], paraAreaPts[1], v]),
                      "Parallelogram side 2"
                    )}
                  </div>
                </div>
              )}

              {/* 11. Linear Combination */}
              {selectedOps.includes("linear_combination") && (
                <div className="flex flex-col gap-2 py-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                      {t.vecOpLabels.linear_combination}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        setLcTerms((prev) => [
                          ...prev.slice(0, 5),
                          {
                            coeff: "1",
                            from: pointLabels[0] ?? "A",
                            to: pointLabels[Math.min(1, pointLabels.length - 1)] ?? "B",
                          },
                        ])
                      }
                      className="khmer-safe min-h-[34px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-[11px] font-bold text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                    >
                      {t.vecAddTermButton}
                    </button>
                  </div>
                  <div className="flex flex-col gap-1.5">
                    {lcTerms.map((term, tIdx) => (
                      <div key={tIdx} className="flex items-center gap-1.5">
                        <input
                          type="text"
                          value={term.coeff}
                          onChange={(e) =>
                            setLcTerms((prev) =>
                              prev.map((item, i) =>
                                i === tIdx ? { ...item, coeff: e.target.value } : item
                              )
                            )
                          }
                          placeholder={t.vecCoeffPlaceholder}
                          aria-label={`Term ${tIdx + 1} coefficient`}
                          className="min-h-[38px] w-16 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2 text-center font-mono text-xs text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                        <span className="text-xs font-bold text-[var(--fh-muted)]">
                          ×
                        </span>
                        {renderVectorPairPicker(
                          [term.from, term.to],
                          ([a, b]) =>
                            setLcTerms((prev) =>
                              prev.map((item, i) =>
                                i === tIdx ? { ...item, from: a, to: b } : item
                              )
                            ),
                          `Term ${tIdx + 1}`
                        )}
                        {lcTerms.length > 1 && (
                          <button
                            type="button"
                            onClick={() =>
                              setLcTerms((prev) => prev.filter((_, i) => i !== tIdx))
                            }
                            aria-label="Remove term"
                            className="flex h-8 w-7 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] hover:text-red-600"
                          >
                            ✕
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 12. Midpoint */}
              {selectedOps.includes("midpoint") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.midpoint}
                  </span>
                  {renderVectorPairPicker(midPair, setMidPair, "Midpoint segment")}
                </div>
              )}

              {/* 13. Parallelogram 4th Vertex */}
              {selectedOps.includes("parallelogram_vertex") && (
                <div className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecOpLabels.parallelogram_vertex}
                  </span>
                  <div className="flex items-center gap-1">
                    {renderPointSelect(
                      paraVertPts[0],
                      (v) => setParaVertPts([v, paraVertPts[1], paraVertPts[2]]),
                      "Parallelogram point A"
                    )}
                    {renderPointSelect(
                      paraVertPts[1],
                      (v) => setParaVertPts([paraVertPts[0], v, paraVertPts[2]]),
                      "Parallelogram point B"
                    )}
                    {renderPointSelect(
                      paraVertPts[2],
                      (v) => setParaVertPts([paraVertPts[0], paraVertPts[1], v]),
                      "Parallelogram point C"
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Arrowless Primary Solve CTA */}
          <button
            type="button"
            disabled={isSolving || selectedOps.length === 0}
            onClick={() => void handleSolve()}
            className="khmer-safe mt-1 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 dark:bg-[#F4F4F5] dark:text-[#09090B]"
          >
            {isSolving ? (
              <>
                <span
                  aria-hidden="true"
                  className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"
                />
                <span>{t.solvingButton}</span>
              </>
            ) : (
              <span>{t.solveButton}</span>
            )}
          </button>
        </section>

            {/* Inline Bilingual Error Banner */}
            {errorMessage && (
              <div
                role="alert"
                className="khmer-safe rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs font-semibold text-red-600 dark:text-red-400"
              >
                {errorMessage}
              </div>
            )}
          </>
        )}
      </div>

      {/* Right Column: Loading Skeleton / MOF 2026 Textbook Solution / Desktop Empty State */}
      <div className="flex flex-col gap-4 lg:col-span-7">
        {isSolving ? (
          <div className="flex flex-col gap-4 py-2">
            {[0, 1].map((idx) => (
              <div
                key={idx}
                className="animate-pulse border-t border-[var(--fh-border)] pt-4 first:border-t-0 first:pt-0"
              >
                <div className="flex items-center gap-2">
                  <div className="h-4 w-8 rounded bg-[var(--fh-elevated)]" />
                  <div className="h-4 w-48 rounded bg-[var(--fh-elevated)]" />
                </div>
                <div className="mt-3 h-12 w-full rounded bg-[var(--fh-elevated)]/70" />
                <div className="mt-2.5 h-8 w-1/2 rounded bg-[var(--fh-elevated)]/50" />
              </div>
            ))}
          </div>
        ) : parsedSolution ? (
          <section className="flex flex-col">
            {/* Clean Textbook Section Heading (no pill badges) */}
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

            {/* Plain-Text Given Points (`គេមាន:`) */}
            {parsedSolution.givenStep && (
              <div className="border-b border-[var(--fh-border)] py-3.5">
                <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                  {language === "en" ? "Given:" : "គេមាន:"}
                </p>
                <div className="mt-1 overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 pl-4 text-sm text-[var(--fh-text)]">
                  <MathDisplay
                    latex={parsedSolution.givenStep.formal_latex}
                    className="inline-block whitespace-nowrap"
                  />
                </div>
              </div>
            )}

            {/* Boxless MOF 2026 Textbook Tasks separated by subtle 1px dividers */}
            <ol className="flex flex-col divide-y divide-[var(--fh-border)]">
              {parsedSolution.sections.map((section, sIdx) => {
                const blocks = groupStepsByConnector(section.steps, language);
                return (
                  <li key={sIdx} className="py-5 first:pt-4">
                    {/* Plain Bold Step Number + Crisp Accent Triangle Bullet `▸` */}
                    <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                      <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                        {sIdx + 1}.
                      </span>
                      <h3 className="khmer-safe flex min-w-0 items-baseline gap-1.5 text-sm font-bold text-[var(--fh-text)]">
                        <span
                          aria-hidden="true"
                          className="shrink-0 text-xs text-[#0075ff] dark:text-[#ffffff]"
                        >
                          ▸
                        </span>
                        <span className="min-w-0 break-words">
                          {section.title}
                        </span>
                      </h3>
                    </div>

                    {/* Classroom Connectors + Vertically Stacked Aligned KaTeX */}
                    {blocks.length > 0 && (
                      <div className="mt-3 flex flex-col gap-2.5">
                        {blocks.map((block, bIdx) => {
                          const heading = formatConnectorLine(
                            block.connector,
                            block.inlineNote
                          );
                          const aligned = buildAlignedLatex(block.lines);
                          return (
                            <div key={bIdx} className="flex flex-col gap-1">
                              {heading && (
                                <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                                  {heading}
                                </p>
                              )}
                              {aligned ? (
                                <div className="overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 pl-4 text-sm text-[var(--fh-text)]">
                                  <MathDisplay
                                    latex={aligned}
                                    className="inline-block whitespace-nowrap"
                                  />
                                </div>
                              ) : (
                                <div className="flex flex-col gap-1 pl-4">
                                  {block.lines.map((line, lIdx) => (
                                    <div
                                      key={lIdx}
                                      className="overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 text-sm text-[var(--fh-text)]"
                                    >
                                      <MathDisplay
                                        latex={line}
                                        className="inline-block whitespace-nowrap"
                                      />
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {/* Plain-Text `ដូចនេះ:` + Sharp 1px Rectangular Box Framing ONLY the Final Answer */}
                    {section.conclusionLatex && (
                      <div className="mt-3 flex flex-wrap items-center gap-x-2.5 gap-y-2">
                        <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                          {t.fsThereforeLabel}:
                        </span>
                        <div className="max-w-full overflow-x-auto overflow-y-hidden no-scrollbar rounded-[2px] border border-[var(--fh-text)] px-3 py-1.5 text-sm font-bold text-[var(--fh-text)]">
                          <MathDisplay
                            latex={section.conclusionLatex}
                            className="inline-block whitespace-nowrap"
                          />
                        </div>
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>
          </section>
        ) : (
          <div className="hidden min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-8 text-center lg:flex">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] text-base font-bold text-[#0075ff] dark:text-[#ffffff]">
              <MathDisplay latex="\vec{u}" />
            </div>
            <p className="khmer-safe mt-4 text-base font-bold text-[var(--fh-text)]">
              {t.vecEmptyResultTitle}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
