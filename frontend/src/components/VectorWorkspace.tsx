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
import type { NewHistoryEntryInput } from "@/lib/solveHistory";
import { UI_STRINGS } from "@/lib/i18n";
import {
  scanVectorProblem,
  solveVectors,
  type VectorOCRResponse,
  type VectorOperationInput,
  type VectorSolutionStep,
  type VectorSolveResponse,
} from "@/lib/api";
import { MathDisplay } from "@/components/MathDisplay";
import { OcrScanPreviewCard } from "@/components/OcrScanPreviewCard";
import { ScanUploadCard } from "@/components/shared/ScanUploadCard";
import { UnderlineTabBar } from "@/components/UnderlineTabBar";
import { useSwipeTabs } from "@/lib/useSwipeNavigation";
import {
  VisualMathField,
  type MathEditCommand,
  type VisualMathFieldHandle,
} from "@/components/function-study/VisualMathField";
import { SmartDockedKeypad } from "@/components/function-study/SmartDockedKeypad";
import {
  VectorOperationSheet,
  is3DOnlyVectorKind,
  type VectorDimension,
} from "@/components/VectorOperationSheet";
import {
  buildVectorSolveRequest,
  createEmptyDefaultPoints,
  mapOcrResponseToVectorState,
  nextUnusedPointLetter,
  normalizeVectorHistorySnapshot,
  resolveLineCartesianFallback,
  type VectorPointRow,
  type VectorTaskItem,
} from "@/lib/vector3d";

type VectorEntryTab = "manual" | "scan";

export interface VectorWorkspaceHandle {
  restoreHistorySnapshot: (payload: Record<string, unknown>) => void;
}

interface VectorWorkspaceProps {
  language: Language;
  onSolvedHistory?: (entry: NewHistoryEntryInput) => void;
}

type PointRow = VectorPointRow;

interface WorkspaceSnapshot {
  dimension: VectorDimension;
  points: PointRow[];
  tasks: VectorTaskItem[];
  scanUnsupportedQuestions: string[];
  scanWarningsKm: string[];
  scanWarningsEn: string[];
}

const KHMER_CHARS_RE = /[\u1780-\u17FF]/;

function localizeVectorScanWarning(
  raw: string,
  language: Language,
  fallbackKm: string
): string {
  const cleaned = raw.trim();
  if (!cleaned) return "";
  if (language === "km" && !KHMER_CHARS_RE.test(cleaned)) {
    return fallbackKm;
  }
  return cleaned;
}

function createDefaultTasks(): VectorTaskItem[] {
  return [
    {
      id: "task-init-1",
      op: { kind: "point_vector", pairs: [["A", "B"], ["A", "C"]] },
    },
  ];
}

/**
 * Concise single-line label rendered in the flat Exam List (`សំណួរ`).
 */
function formatExamListRowSummary(
  op: VectorOperationInput,
  language: Language
): string {
  const t = UI_STRINGS[language];
  const base = t.vecOpLabels[op.kind];

  switch (op.kind) {
    case "point_vector": {
      const pairs =
        op.pairs && op.pairs.length > 0
          ? op.pairs.map(([a, b]) => `${a}${b}`).join(", ")
          : op.from_pt && op.to_pt
            ? `${op.from_pt}${op.to_pt}`
            : "";
      return pairs ? `${base}: ${pairs}` : base;
    }
    case "magnitude":
    case "unit_vector": {
      const seg = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : op.vec || op.u || "";
      return seg ? `${base}: ${seg}` : base;
    }
    case "midpoint": {
      const seg = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : "";
      return seg ? `${base} ${seg}` : base;
    }
    case "linear_combination": {
      const expr = (op.terms ?? [])
        .map((tm, i) => {
          const c = String(tm.coeff).trim();
          if (i === 0) return `${c}${tm.vec}`;
          return c.startsWith("-") ? ` - ${c.slice(1)}${tm.vec}` : ` + ${c}${tm.vec}`;
        })
        .join("");
      return expr ? `${base}: ${expr}` : base;
    }
    case "dot":
      return `${base}: ${op.u ?? ""} · ${op.v ?? ""}`;
    case "orthogonal":
      return `${op.u ?? ""} ⊥ ${op.v ?? ""}`;
    case "angle":
      return `${base}: (${op.u ?? ""}, ${op.v ?? ""})`;
    case "cross":
      return `${base}: ${op.u ?? ""} × ${op.v ?? ""}`;
    case "scalar_triple_product":
      return op.u && op.v && op.w
        ? `${base}: [${op.u}, ${op.v}, ${op.w}]`
        : `${base}: ${(op.points ?? []).join(", ")}`;
    case "parallelepiped_volume":
      return op.u && op.v && op.w
        ? `${base} (${op.u}, ${op.v}, ${op.w})`
        : `${base} ${(op.points ?? []).join("")}`;
    case "right_triangle": {
      const tri = (op.points ?? []).join("");
      const at = op.at_vertex && op.at_vertex !== "auto" ? op.at_vertex : null;
      if (!at) {
        return language === "km" ? `△${tri} កែង` : `△${tri} right triangle`;
      }
      return language === "km"
        ? `△${tri} កែងត្រង់ ${at}`
        : `△${tri} right-angled at ${at}`;
    }
    case "collinear":
      return `${base}: ${(op.points ?? []).join(", ")}`;
    case "triangle_area":
      return `${base} △${(op.points ?? []).join("")}`;
    case "parallelogram_area":
      return `${base} ${(op.points ?? []).join("")}`;
    case "parallelogram_vertex": {
      const lbl = op.label || "D";
      return `${base} ${lbl} (${(op.points ?? []).join("")}${lbl})`;
    }
    case "plane_equation": {
      if (op.points && op.points.length === 3 && !op.normal && !op.vec && !op.u) {
        return `${base} (${op.points.join("")})`;
      }
      const pt = op.point || op.points?.[0] || "M";
      if (op.normal && op.normal.length === 3) {
        return `${base} (${pt}, n=(${op.normal.join(",")}))`;
      }
      const vRef = op.vec || op.u || (op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : "");
      return `${base} (${pt} ⊥ ${vRef})`;
    }
    case "plane_relation": {
      const p1 = op.label || "P";
      const p2 = op.plane2_label || "Q";
      return `${base}: (${p1}), (${p2})`;
    }
    case "parallel_planes_distance": {
      const p1 = op.label || "P";
      const p2 = op.plane2_label || "Q";
      return `d((${p1}), (${p2}))`;
    }
    case "line_equation": {
      if (op.from_pt && op.to_pt) {
        return `${base} (${op.from_pt}${op.to_pt})`;
      }
      if (op.points && op.points.length === 2 && !op.direction && !op.vec && !op.u) {
        return `${base} (${op.points.join("")})`;
      }
      const pt = op.point || op.points?.[0] || "M";
      if (op.direction && op.direction.length >= 2) {
        return `${base} (${pt}, u=(${op.direction.join(",")}))`;
      }
      return `${base} (${pt}, ${op.vec || op.u || ""})`;
    }
    case "point_to_plane_distance": {
      const pt = op.point || op.from_pt || "M";
      if (op.points && op.points.length === 3) {
        return `d(${pt}, (${op.points.join("")}))`;
      }
      const pl = op.label || "P";
      return `d(${pt}, (${pl}))`;
    }
    case "point_to_line_distance": {
      const pt = op.point || "M";
      const ln = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : op.label || "d";
      return `d(${pt}, (${ln}))`;
    }
    case "line_plane_intersection": {
      const ln = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : op.label || "d";
      const pl = op.points && op.points.length === 3 ? op.points.join("") : op.plane2_label || "P";
      return `(${ln}) ∩ (${pl})`;
    }
    case "sphere_equation": {
      if (op.radius != null) {
        const c = op.center || op.point || "I";
        return `${base} (${c}, R=${op.radius})`;
      }
      if (op.surface_point) {
        const c = op.center || op.point || "I";
        return `${base} (${c}, ${op.surface_point})`;
      }
      const diam = op.diameter
        ? op.diameter.join("")
        : op.points && op.points.length === 2
          ? op.points.join("")
          : "";
      return language === "km"
        ? `${base} (អង្កត់ផ្ចិត ${diam})`
        : `${base} (diameter ${diam})`;
    }
    case "triangle_type": {
      const tri = (op.points ?? []).join("");
      const exp = op.expected ?? "auto";
      if (exp === "equilateral") {
        return language === "km" ? `△${tri} សម័ង្ស` : `△${tri} equilateral`;
      }
      if (exp === "isosceles") {
        return language === "km" ? `△${tri} សមបាត` : `△${tri} isosceles`;
      }
      if (exp === "right_isosceles") {
        return language === "km" ? `△${tri} កែងសមបាត` : `△${tri} right-isosceles`;
      }
      return `${base} △${tri}`;
    }
    case "coplanar":
      return op.u && op.v && op.w
        ? `${base}: ${op.u}, ${op.v}, ${op.w}`
        : `${base}: ${(op.points ?? []).join(", ")}`;
    case "tetrahedron_volume":
      return `${base} ${(op.points ?? []).join("")}`;
    case "quadrilateral_type": {
      const quad = (op.points ?? []).join("");
      const exp = op.expected ?? "auto";
      if (exp === "rectangle") {
        return `${quad} (${t.vecQuadRectangle})`;
      }
      if (exp === "rhombus") {
        return `${quad} (${t.vecQuadRhombus})`;
      }
      if (exp === "square") {
        return `${quad} (${t.vecQuadSquare})`;
      }
      if (exp === "parallelogram") {
        return `${quad} (${t.vecQuadParallelogram})`;
      }
      return `${base} ${quad}`;
    }
  }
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
    const at = op.at_vertex && op.at_vertex !== "auto" ? op.at_vertex : null;
    if (!at) {
      return language === "km"
        ? `បង្ហាញថាត្រីកោណ ${tri} ជាត្រីកោណកែង`
        : `Prove right triangle ${tri}`;
    }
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
  if (op.kind === "plane_equation") {
    if (op.points && op.points.length === 3 && !op.normal && !op.vec && !op.u) {
      return language === "km"
        ? `សរសេរសមីការប្លង់កាត់តាម ${op.points.join(", ")}`
        : `Plane equation through ${op.points.join(", ")}`;
    }
    return base;
  }
  if (op.kind === "line_equation") {
    if (op.from_pt && op.to_pt) {
      return language === "km"
        ? `សរសេរសមីការបន្ទាត់ (${op.from_pt}${op.to_pt})`
        : `Line equation (${op.from_pt}${op.to_pt})`;
    }
    return base;
  }
  if (op.kind === "point_to_plane_distance") {
    const pt = op.point || op.from_pt || "M";
    const pl = op.points && op.points.length === 3 ? op.points.join("") : op.label || "P";
    return language === "km"
      ? `គណនាចម្ងាយពី ${pt} ទៅប្លង់ (${pl})`
      : `Distance from ${pt} to plane (${pl})`;
  }
  if (op.kind === "sphere_equation") {
    return language === "km" ? "សរសេរសមីការស្វ៊ែរ" : "Sphere equation";
  }
  if (op.kind === "triangle_type" && op.points && op.points.length === 3) {
    const tri = op.points.join("");
    const exp = op.expected ?? "auto";
    if (exp === "equilateral") {
      return language === "km"
        ? `បង្ហាញថាត្រីកោណ ${tri} ជាត្រីកោណសម័ង្ស`
        : `Check equilateral triangle ${tri}`;
    }
    if (exp === "isosceles") {
      return language === "km"
        ? `បង្ហាញថាត្រីកោណ ${tri} ជាត្រីកោណសមបាត`
        : `Check isosceles triangle ${tri}`;
    }
    if (exp === "right_isosceles") {
      return language === "km"
        ? `បង្ហាញថាត្រីកោណ ${tri} ជាត្រីកោណកែងសមបាត`
        : `Check right-isosceles triangle ${tri}`;
    }
    return language === "km"
      ? `កំណត់ប្រភេទត្រីកោណ ${tri}`
      : `Classify triangle ${tri}`;
  }
  if (op.kind === "coplanar" && op.points && op.points.length === 4) {
    const pts = op.points.join(", ");
    return language === "km"
      ? `ពិនិត្យភាពរួមប្លង់នៃ ${pts}`
      : `Check coplanarity of ${pts}`;
  }
  if (op.kind === "coplanar" && op.u && op.v && op.w) {
    return language === "km"
      ? `ពិនិត្យភាពរួមប្លង់នៃ ${op.u}, ${op.v}, ${op.w}`
      : `Check coplanarity of ${op.u}, ${op.v}, ${op.w}`;
  }
  if (op.kind === "scalar_triple_product") {
    return base;
  }
  if (op.kind === "parallelepiped_volume") {
    return base;
  }
  if (op.kind === "plane_relation") {
    const p1 = op.label || "P";
    const p2 = op.plane2_label || "Q";
    return language === "km"
      ? `ពិនិត្យភាពស្រប / កែងរវាង (${p1}) និង (${p2})`
      : `Plane relation between (${p1}) and (${p2})`;
  }
  if (op.kind === "parallel_planes_distance") {
    const p1 = op.label || "P";
    const p2 = op.plane2_label || "Q";
    return language === "km"
      ? `គណនាចម្ងាយរវាងប្លង់ (${p1}) និង (${p2})`
      : `Distance between parallel planes (${p1}) and (${p2})`;
  }
  if (op.kind === "point_to_line_distance") {
    const pt = op.point || "M";
    const ln = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : op.label || "d";
    return language === "km"
      ? `គណនាចម្ងាយពី ${pt} ទៅបន្ទាត់ (${ln})`
      : `Distance from ${pt} to line (${ln})`;
  }
  if (op.kind === "line_plane_intersection") {
    const ln = op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : op.label || "d";
    const pl = op.points && op.points.length === 3 ? op.points.join("") : op.plane2_label || "P";
    return language === "km"
      ? `រកចំណុចប្រសព្វរវាង (${ln}) និង (${pl})`
      : `Intersection of line (${ln}) and plane (${pl})`;
  }
  if (op.kind === "tetrahedron_volume" && op.points && op.points.length === 4) {
    const tet = op.points.join("");
    return language === "km"
      ? `គណនាមាឌតេត្រាអែត ${tet}`
      : `Volume of tetrahedron ${tet}`;
  }
  if (op.kind === "quadrilateral_type" && op.points && op.points.length === 4) {
    const quad = op.points.join("");
    return language === "km"
      ? `កំណត់ប្រភេទចតុកោណ ${quad}`
      : `Classify quadrilateral ${quad}`;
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
  if (endIdx > cursor && allSteps[endIdx - 1]?.connector_km === "ដូចនេះ") {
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

  const countThreePointPlaneSteps = (pts: string[], baseIdx: number): number => {
    let c = consumeImplicitPair(`${pts[0]}${pts[1]}`) + consumeImplicitPair(`${pts[0]}${pts[2]}`);
    // n = AB x AC
    c += 1;
    // Optional normalized n_1
    const maybeNorm = bodySteps[baseIdx + c];
    if (maybeNorm && maybeNorm.formal_latex.trim().startsWith("\\vec{n}_1")) {
      c += 1;
    }
    // substitution + expanded equation
    c += 2;
    return c;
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
      const rtRes = response.results?.right_triangle as
        | { at_vertex?: string | null; is_right_triangle?: boolean }
        | undefined;
      const resolvedAt =
        (op.at_vertex && op.at_vertex !== "auto" ? op.at_vertex : null) ??
        rtRes?.at_vertex ??
        null;
      if (resolvedAt && verts.includes(resolvedAt)) {
        const others = verts.filter((v) => v !== resolvedAt);
        if (others.length >= 2) {
          expected += consumeImplicitPair(`${resolvedAt}${others[0]}`);
          expected += consumeImplicitPair(`${resolvedAt}${others[1]}`);
        }
        expected += 2;
      } else {
        // Auto-detect found no right angle -> 3 dot-product verification steps
        expected += 3;
      }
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
    } else if (op.kind === "plane_equation") {
      if (op.points && op.points.length === 3 && !op.normal && !op.vec && !op.u) {
        expected = countThreePointPlaneSteps(op.points, idx);
      } else {
        if (op.vec || op.u) {
          expected += consumeImplicitPair(op.vec || op.u);
        } else if (op.from_pt && op.to_pt) {
          expected += consumeImplicitPair(`${op.from_pt}${op.to_pt}`);
        }
        expected += 3; // anchor+normal, substitution, raw eq
        const maybeSimp = bodySteps[idx + expected];
        if (maybeSimp && maybeSimp.is_continuation && maybeSimp.formal_latex.trim().startsWith("\\Rightarrow")) {
          expected += 1;
        }
      }
    } else if (op.kind === "line_equation") {
      if (op.from_pt && op.to_pt) {
        expected += consumeImplicitPair(`${op.from_pt}${op.to_pt}`);
      } else if (op.points && op.points.length === 2 && !op.direction && !op.vec && !op.u) {
        expected += consumeImplicitPair(`${op.points[0]}${op.points[1]}`);
      } else if (op.vec || op.u) {
        expected += consumeImplicitPair(op.vec || op.u);
      }
      expected += 2; // anchor+dir, parametric
      const maybeSym = bodySteps[idx + expected];
      if (maybeSym && maybeSym.inline_note_en === "symmetric equation") {
        expected += 1;
      }
    } else if (op.kind === "point_to_plane_distance") {
      if (op.plane_coeffs) {
        expected = 3; // given plane + formula + substitution
      } else if (op.points && op.points.length === 3) {
        expected = countThreePointPlaneSteps(op.points, idx) + 2;
      }
    } else if (op.kind === "sphere_equation") {
      if (op.radius != null) {
        expected = 3; // center+R, standard, general
      } else if (op.surface_point) {
        expected =
          consumeImplicitPair(`${op.center ?? op.point ?? ""}${op.surface_point}`) + 3;
      } else {
        expected = 4; // midpoint, R, standard, general
      }
    } else if (op.kind === "triangle_type") {
      const pts = op.points ?? [];
      if (pts.length === 3) {
        expected +=
          consumeImplicitPair(`${pts[0]}${pts[1]}`) +
          consumeImplicitPair(`${pts[0]}${pts[2]}`) +
          consumeImplicitPair(`${pts[1]}${pts[2]}`);
      }
      expected += 4; // 3 side lengths + comparison step
      const maybeDot = bodySteps[idx + expected];
      if (maybeDot && maybeDot.connector_km === "ហើយ") {
        expected += 1;
      }
    } else if (op.kind === "coplanar" || op.kind === "tetrahedron_volume") {
      const pts = op.points ?? [];
      if (pts.length === 4) {
        expected +=
          consumeImplicitPair(`${pts[0]}${pts[1]}`) +
          consumeImplicitPair(`${pts[0]}${pts[2]}`) +
          consumeImplicitPair(`${pts[0]}${pts[3]}`);
      }
      expected += 3; // cross + triple product + implication/formula
    } else if (op.kind === "quadrilateral_type") {
      const pts = op.points ?? [];
      if (pts.length === 4) {
        expected +=
          consumeImplicitPair(`${pts[0]}${pts[1]}`) +
          consumeImplicitPair(`${pts[3]}${pts[2]}`) +
          consumeImplicitPair(`${pts[0]}${pts[3]}`);
      }
      expected += 1; // parallelogram vector equality check
      const maybeDot = bodySteps[idx + expected];
      const maybeLens = bodySteps[idx + expected + 1];
      if (maybeDot?.connector_km === "គេបាន" && maybeLens?.connector_km === "ហើយ") {
        expected += 2;
      }
    } else if (op.kind === "unit_vector") {
      const key = op.vec || op.u || (op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : "");
      expected = consumeImplicitPair(key) + 3;
    } else if (op.kind === "scalar_triple_product" || op.kind === "parallelepiped_volume") {
      if (op.u && op.v && op.w) {
        expected += consumeImplicitPair(op.u) + consumeImplicitPair(op.v) + consumeImplicitPair(op.w);
      } else if (op.points && op.points.length === 4) {
        expected +=
          consumeImplicitPair(`${op.points[0]}${op.points[1]}`) +
          consumeImplicitPair(`${op.points[0]}${op.points[2]}`) +
          consumeImplicitPair(`${op.points[0]}${op.points[3]}`);
      }
      expected += 3;
    } else if (op.kind === "plane_relation") {
      expected = 3;
      const maybeExtra = bodySteps[idx + expected];
      if (maybeExtra && maybeExtra.connector_km === "ដោយ") {
        expected += 1;
      }
    } else if (op.kind === "point_to_line_distance") {
      if (op.from_pt && op.to_pt && !op.direction && !op.vec && !op.u) {
        expected += consumeImplicitPair(`${op.from_pt}${op.to_pt}`);
      } else if (op.vec || op.u) {
        expected += consumeImplicitPair(op.vec || op.u);
      }
      expected += 4;
    } else if (op.kind === "parallel_planes_distance") {
      expected = 2;
      const maybeThird = bodySteps[idx + expected];
      if (maybeThird && (maybeThird.connector_km === "តាមរូបមន្ត" || maybeThird.connector_km === "គេបាន")) {
        expected += 2;
        if (maybeThird.connector_km === "គេបាន") {
          expected += 1;
        }
      }
    } else if (op.kind === "line_plane_intersection") {
      if (op.from_pt && op.to_pt && !op.direction && !op.vec && !op.u) {
        expected += consumeImplicitPair(`${op.from_pt}${op.to_pt}`);
      } else if (op.vec || op.u) {
        expected += consumeImplicitPair(op.vec || op.u);
      }
      if (op.points && op.points.length === 3 && !op.plane_coeffs) {
        expected += countThreePointPlaneSteps(op.points, idx + expected);
      }
      expected += 3;
    }

    const isLast = opIdx === submittedOps.length - 1;
    const sliceEnd = isLast ? bodySteps.length : Math.min(bodySteps.length, idx + expected);
    const slice = bodySteps.slice(idx, sliceEnd);
    idx = sliceEnd;

    // For 3D lines with a zero direction component (`symmetric_latex == null`),
    // append the backend's safe `cartesian_latex` cleanly as a KaTeX step.
    const enrichedSlice = [...slice];
    if (op.kind === "line_equation") {
      const cartFallback = resolveLineCartesianFallback(response.results?.line_equation);
      if (cartFallback) {
        enrichedSlice.push({
          step_number: enrichedSlice.length + 1,
          formal_latex: `(${cartFallback.label}):\\; ${cartFallback.cartesianLatex}`,
          formal_khmer_prefix: "នោះ",
          connector_km: "នោះ",
          connector_en: "Therefore",
          inline_note_km: "សមីការកាដេស្យង់ (គ្មានការចែកនឹងសូន្យ)",
          inline_note_en: "Cartesian form (zero-component safe)",
          is_continuation: false,
          explanation_km: "",
          explanation_en: "",
        });
      }
    }

    sections.push({
      title: formatOperationHeading(op, language),
      steps: enrichedSlice,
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

export const VectorWorkspace = forwardRef<
  VectorWorkspaceHandle,
  VectorWorkspaceProps
>(function VectorWorkspace({ language, onSolvedHistory }, ref) {
  const t = UI_STRINGS[language];

  const [entryTab, setEntryTab] = useState<VectorEntryTab>("manual");
  const entrySwipeHandlers = useSwipeTabs({
    currentIndex: entryTab === "manual" ? 0 : 1,
    totalTabs: 2,
    onSelectIndex: (idx) => {
      setScanError(null);
      setEntryTab(idx === 0 ? "manual" : "scan");
    },
  });
  const [dimension, setDimension] = useState<VectorDimension>(3);
  const [points, setPoints] = useState<PointRow[]>(createEmptyDefaultPoints);
  const [tasks, setTasks] = useState<VectorTaskItem[]>(createDefaultTasks);

  // Shared SmartDockedKeypad target binding for 2D/3D VisualMathField coordinate inputs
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
    (fieldId: string) => (node: HTMLDivElement | null) => {
      if (node) {
        fieldContainersRef.current.set(fieldId, node);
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
        fieldContainersRef.current
          .get(fieldId)
          ?.scrollIntoView({ behavior: "smooth", block: "center" });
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

  useImperativeHandle(ref, () => ({
    restoreHistorySnapshot(payload: Record<string, unknown>) {
      const snap = normalizeVectorHistorySnapshot(payload);
      closeKeypad();
      setDimension(snap.dimension);
      setPoints(snap.points);
      setTasks(snap.tasks);
      setSolvedOps(snap.solvedOps);
      setResponse(snap.response);
      setEntryTab("manual");
      setErrorMessage(null);
    },
  }));

  // Bottom sheet state
  const taskIdCounterRef = useRef(1);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [sheetSessionKey, setSheetSessionKey] = useState(0);
  const [editingTaskId, setEditingTaskId] = useState<string | null>(null);

  // Clear + Undo toast state
  const [undoSnapshot, setUndoSnapshot] = useState<WorkspaceSnapshot | null>(null);
  const undoTimerRef = useRef<number | null>(null);

  // Scan-to-Fill OCR state
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const [isScanning, setIsScanning] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);
  const [scanPreviewUrl, setScanPreviewUrl] = useState<string | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);
  const [showScanBanner, setShowScanBanner] = useState(false);
  const [scanUnsupportedQuestions, setScanUnsupportedQuestions] = useState<string[]>([]);
  const [scanWarningsKm, setScanWarningsKm] = useState<string[]>([]);
  const [scanWarningsEn, setScanWarningsEn] = useState<string[]>([]);

  // Solve state
  const [isSolving, setIsSolving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [response, setResponse] = useState<VectorSolveResponse | null>(null);
  const [solvedOps, setSolvedOps] = useState<VectorOperationInput[]>([]);

  const pointLabels = useMemo(() => points.map((p) => p.label), [points]);

  const editingTask = useMemo(
    () => tasks.find((item) => item.id === editingTaskId) ?? null,
    [tasks, editingTaskId]
  );

  useEffect(() => {
    return () => {
      if (undoTimerRef.current !== null) {
        window.clearTimeout(undoTimerRef.current);
      }
    };
  }, []);

  const nextTaskId = useCallback(() => {
    taskIdCounterRef.current += 1;
    return `task-${taskIdCounterRef.current}`;
  }, []);

  function dismissUndoToast() {
    if (undoTimerRef.current !== null) {
      window.clearTimeout(undoTimerRef.current);
      undoTimerRef.current = null;
    }
    setUndoSnapshot(null);
  }

  function handleDimensionChange(nextDim: VectorDimension) {
    closeKeypad();
    setDimension(nextDim);
    setErrorMessage(null);
    if (nextDim === 2) {
      setTasks((prev) => prev.filter((item) => !is3DOnlyVectorKind(item.op.kind)));
    }
  }

  function handleClear() {
    closeKeypad();
    // Capture snapshot for one-tap Undo
    const snapshot: WorkspaceSnapshot = {
      dimension,
      points: points.map((p) => ({ ...p })),
      tasks: tasks.map((item) => ({ id: item.id, op: item.op })),
      scanUnsupportedQuestions: [...scanUnsupportedQuestions],
      scanWarningsKm: [...scanWarningsKm],
      scanWarningsEn: [...scanWarningsEn],
    };

    if (undoTimerRef.current !== null) {
      window.clearTimeout(undoTimerRef.current);
    }
    setUndoSnapshot(snapshot);
    undoTimerRef.current = window.setTimeout(() => {
      setUndoSnapshot(null);
      undoTimerRef.current = null;
    }, 6000);

    setDimension(3);
    setPoints(createEmptyDefaultPoints());
    setTasks([]);
    setShowScanBanner(false);
    setScanUnsupportedQuestions([]);
    setScanWarningsKm([]);
    setScanWarningsEn([]);
    setScanPreviewUrl(null);
    setScanError(null);
    setErrorMessage(null);
    setResponse(null);
    setSolvedOps([]);
  }

  function handleUndoClear() {
    if (!undoSnapshot) return;
    setDimension(undoSnapshot.dimension);
    setPoints(undoSnapshot.points);
    setTasks(undoSnapshot.tasks);
    setScanUnsupportedQuestions(undoSnapshot.scanUnsupportedQuestions);
    setScanWarningsKm(undoSnapshot.scanWarningsKm);
    setScanWarningsEn(undoSnapshot.scanWarningsEn);
    setErrorMessage(null);
    dismissUndoToast();
  }

  function handleOpenAddSheet() {
    closeKeypad();
    setEditingTaskId(null);
    setSheetSessionKey((k) => k + 1);
    setSheetOpen(true);
    setErrorMessage(null);
  }

  function handleOpenEditSheet(taskId: string) {
    closeKeypad();
    setEditingTaskId(taskId);
    setSheetSessionKey((k) => k + 1);
    setSheetOpen(true);
    setErrorMessage(null);
  }

  function handleSaveSheetOp(op: VectorOperationInput) {
    setErrorMessage(null);
    if (editingTaskId) {
      setTasks((prev) =>
        prev.map((item) => (item.id === editingTaskId ? { ...item, op } : item))
      );
    } else {
      setTasks((prev) => [...prev.slice(0, 15), { id: nextTaskId(), op }]);
    }
    setEditingTaskId(null);
  }

  function handleRemoveTask(taskId: string) {
    setTasks((prev) => prev.filter((item) => item.id !== taskId));
    setErrorMessage(null);
  }

  const applyScannedVectorData = useCallback(
    (data: VectorOCRResponse) => {
      const mapped = mapOcrResponseToVectorState(data, nextTaskId);
      closeKeypad();
      dismissUndoToast();
      setDimension(mapped.dimension);
      setPoints(mapped.points);
      setTasks(mapped.tasks);
      setScanUnsupportedQuestions(mapped.unsupportedQuestions);
      setScanWarningsKm(mapped.warningsKm);
      setScanWarningsEn(mapped.warningsEn);
      setShowScanBanner(true);
      setScanError(null);
      setErrorMessage(null);
      setResponse(null);
      setSolvedOps([]);
      setEntryTab("manual");
    },
    [closeKeypad, nextTaskId]
  );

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

  function handleAddPoint() {
    if (points.length >= 16) return;
    const nextLabel = nextUnusedPointLetter(pointLabels);
    setPoints((prev) => [...prev, { label: nextLabel, x: "", y: "", z: "" }]);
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

  async function handleSolve() {
    closeKeypad();
    const built = buildVectorSolveRequest({ dimension, points, tasks });
    if (!built.ok) {
      setErrorMessage(
        built.reason === "no_ops" ? t.vecNoOpsError : t.vecInvalidCoordError
      );
      return;
    }

    const { request: payload, activeOps } = built;

    setErrorMessage(null);
    setIsSolving(true);
    const apiRes = await solveVectors(payload);
    setIsSolving(false);

    if (!apiRes.ok) {
      setErrorMessage(language === "km" ? apiRes.messageKm : apiRes.messageEn);
      return;
    }

    setSolvedOps(activeOps);
    setResponse(apiRes.data);
    const ptSummary = points
      .filter((p) => p.x.trim() || p.y.trim() || (dimension === 3 && p.z.trim()))
      .map((p) =>
        dimension === 3
          ? `${p.label}(${p.x || 0},${p.y || 0},${p.z || 0})`
          : `${p.label}(${p.x || 0},${p.y || 0})`
      )
      .slice(0, 3)
      .join(", ");
    onSolvedHistory?.({
      mode: "vectors",
      titleText: ptSummary || `Vectors (${dimension}D)`,
      subtitleKm: `វ៉ិចទ័រ ${dimension}D · ${activeOps.length} សំណួរ`,
      subtitleEn: `Vectors ${dimension}D · ${activeOps.length} ops`,
      payload: {
        dimension,
        points,
        tasks,
        solvedOps: activeOps,
        response: apiRes.data,
      },
    });
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  const parsedSolution = useMemo(() => {
    if (!response) return null;
    return partitionVectorSolution(response, solvedOps, language);
  }, [response, solvedOps, language]);

  const activeScanWarnings = useMemo(() => {
    const rawList = language === "km" ? scanWarningsKm : scanWarningsEn;
    const deduped: string[] = [];
    for (const item of rawList) {
      const loc = localizeVectorScanWarning(
        item,
        language,
        t.vecScanWarningFallback
      );
      if (loc && !deduped.includes(loc)) {
        deduped.push(loc);
      }
    }
    return deduped;
  }, [language, scanWarningsEn, scanWarningsKm, t.vecScanWarningFallback]);

  // -------------------------------------------------------------------------
  // DEDICATED FULL-SCREEN SOLUTIONS VIEW (Opened ONLY when solve succeeds)
  // -------------------------------------------------------------------------
  if (parsedSolution !== null) {
    return (
      <div className="mx-auto flex w-full max-w-[760px] flex-col gap-4">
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

        <section className="flex min-w-0 flex-col">
          {/* Plain-Text Given Points (`គេមាន:`) */}
          {parsedSolution.givenStep && (
            <div className="border-b border-[var(--fh-border)] pb-3.5 pt-1">
              <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                {language === "en" ? "Given:" : "គេមាន:"}
              </p>
              <div className="mt-1 max-w-full overflow-x-auto overflow-y-hidden py-0.5 pl-4 text-sm text-[var(--fh-text)] no-scrollbar">
                <MathDisplay
                  latex={parsedSolution.givenStep.formal_latex}
                  className="inline-block whitespace-nowrap"
                />
              </div>
            </div>
          )}

          {/* Boxless MOF 2026 Textbook Tasks separated by subtle 1px dividers */}
          <ol className="flex min-w-0 flex-col divide-y divide-[var(--fh-border)]">
            {parsedSolution.sections.map((section, sIdx) => {
              const blocks = groupStepsByConnector(section.steps, language);
              return (
                <li key={sIdx} className="min-w-0 py-5 first:pt-4">
                  {/* Plain Bold Step Number + Crisp Accent Triangle Bullet `▸` */}
                  <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                    <span className="khmer-safe shrink-0 text-sm font-bold text-[var(--fh-text)]">
                      {sIdx + 1}.
                    </span>
                    <h2 className="khmer-safe flex min-w-0 items-baseline gap-1.5 text-sm font-bold text-[var(--fh-text)]">
                      <span
                        aria-hidden="true"
                        className="shrink-0 text-xs text-[#0075ff] dark:text-[#ffffff]"
                      >
                        ▸
                      </span>
                      <span className="min-w-0 break-words">
                        {section.title}
                      </span>
                    </h2>
                  </div>

                  {/* Classroom Connectors + Vertically Stacked Aligned KaTeX */}
                  {blocks.length > 0 && (
                    <div className="mt-3 flex min-w-0 flex-col gap-2.5">
                      {blocks.map((block, bIdx) => {
                        const heading = formatConnectorLine(
                          block.connector,
                          block.inlineNote
                        );
                        const aligned = buildAlignedLatex(block.lines);
                        return (
                          <div key={bIdx} className="flex min-w-0 flex-col gap-1">
                            {heading && (
                              <p className="khmer-safe text-sm font-medium text-[var(--fh-text)]">
                                {heading}
                              </p>
                            )}
                            {aligned ? (
                              <div className="max-w-full overflow-x-auto overflow-y-hidden py-0.5 pl-4 text-sm text-[var(--fh-text)] no-scrollbar">
                                <MathDisplay
                                  latex={aligned}
                                  className="inline-block whitespace-nowrap"
                                />
                              </div>
                            ) : (
                              <div className="flex min-w-0 flex-col gap-1 pl-4">
                                {block.lines.map((line, lIdx) => (
                                  <div
                                    key={lIdx}
                                    className="max-w-full overflow-x-auto overflow-y-hidden py-0.5 text-sm text-[var(--fh-text)] no-scrollbar"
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
                      <div className="max-w-full overflow-x-auto overflow-y-hidden rounded-[2px] border border-[var(--fh-text)] px-3 py-1.5 text-sm font-bold text-[var(--fh-text)] no-scrollbar">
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
      </div>
    );
  }

  const keypadOpen =
    activeFieldId !== null && entryTab === "manual" && response === null && !sheetOpen;

  return (
    <>
      <div
        {...entrySwipeHandlers}
        className={`mx-auto flex w-full max-w-[460px] flex-col gap-3.5 ${
          keypadOpen ? "pb-[290px]" : ""
        }`}
      >
        {/* Underline Method Tabs (shared across all 5 workspaces) */}
        <UnderlineTabBar
          ariaLabel="Vector input method"
          activeId={entryTab}
          onSelect={(tab) => {
            setScanError(null);
            setEntryTab(tab);
          }}
          tabs={[
            { id: "manual", label: t.vecManualTab },
            { id: "scan", label: t.vecScanTab },
          ]}
        />

          {/* SCAN PANEL: Camera, Upload, Silent Drag-and-Drop & Silent Ctrl+V Paste */}
          {entryTab === "scan" ? (
            <section
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragOver(true);
              }}
              onDragLeave={() => setIsDragOver(false)}
              onDrop={handleDrop}
              className="flex flex-col gap-3"
            >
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

              {/* Crisp Preview Thumbnail with Retake / Replace / Remove */}
              {scanPreviewUrl && (
                <OcrScanPreviewCard
                  language={language}
                  previewUrl={scanPreviewUrl}
                  altText={t.vecScanHeading}
                  isScanning={isScanning}
                  onRetake={() => cameraInputRef.current?.click()}
                  onReplace={() => uploadInputRef.current?.click()}
                  onRemove={() => {
                    setScanPreviewUrl(null);
                    setScanError(null);
                  }}
                />
              )}

              {/* Loading State or Unified Scan Upload Card */}
              {isScanning ? (
                <div
                  role="status"
                  className="khmer-safe flex min-h-[46px] w-full items-center justify-center gap-2.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 py-2 text-sm font-bold leading-normal text-[var(--fh-text)]"
                >
                  <span
                    aria-hidden="true"
                    className="h-4 w-4 animate-spin rounded-full border-2 border-[#0075ff] border-t-transparent dark:border-[#ffffff] dark:border-t-transparent"
                  />
                  <span>{t.vecScanReadingStatus}</span>
                </div>
              ) : !scanPreviewUrl ? (
                <ScanUploadCard
                  language={language}
                  onSelectPhoto={() => uploadInputRef.current?.click()}
                  isDragOver={isDragOver}
                />
              ) : null}

              {/* Clean Scan Error Recovery */}
              {!isScanning && scanError && (
                <div
                  role="alert"
                  className="rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-3.5"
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
              {/* Compact Scanned Image Reference above Editable Fields */}
              {scanPreviewUrl && (
                <OcrScanPreviewCard
                  language={language}
                  previewUrl={scanPreviewUrl}
                  altText={t.vecScanHeading}
                  compact
                  onReplace={() => {
                    setScanError(null);
                    setEntryTab("scan");
                  }}
                  onRemove={() => setScanPreviewUrl(null)}
                />
              )}

              {/* Top Controls Row: Flat 2D / 3D Underline Switch (Left) + Bare Borderless Clear Trash Icon (Right) */}
              <div className="flex items-end justify-between gap-3">
                <div className="min-w-[140px] flex-1">
                  <UnderlineTabBar
                    ariaLabel="Vector dimension"
                    activeId={dimension === 2 ? "2d" : "3d"}
                    onSelect={(next) => handleDimensionChange(next === "2d" ? 2 : 3)}
                    tabs={[
                      { id: "2d", label: "2D" },
                      { id: "3d", label: "3D" },
                    ]}
                  />
                </div>

                {/* Clear Option B: Bare Borderless Trash Icon (>=44px tap target) */}
                <button
                  type="button"
                  onClick={handleClear}
                  aria-label={t.vecClearButton}
                  title={t.vecClearButton}
                  className="flex h-11 w-11 items-center justify-center rounded-xl text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:hover:text-red-400 dark:focus-visible:ring-[#ffffff]"
                >
                  <svg
                    className="h-[19px] w-[19px]"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.9"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M3 6h18" />
                    <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" />
                    <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
                    <line x1="10" y1="11" x2="10" y2="17" />
                    <line x1="14" y1="11" x2="14" y2="17" />
                  </svg>
                </button>
              </div>

              {/* Compact Inline Undo Toast after Clear */}
              {undoSnapshot && (
                <div
                  role="status"
                  aria-live="polite"
                  className="fh-toast flex items-center justify-between gap-2 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3.5 py-2 text-xs text-[var(--fh-text)]"
                >
                  <span className="khmer-safe font-medium">
                    {t.vecClearedToast}
                  </span>
                  <button
                    type="button"
                    onClick={handleUndoClear}
                    className="khmer-safe inline-flex min-h-[36px] shrink-0 items-center rounded-lg px-2.5 text-xs font-bold text-[#0075ff] transition-colors hover:bg-[#0075ff]/10 active:scale-95 dark:text-[#ffffff] dark:hover:bg-[#ffffff]/10"
                  >
                    {t.vecUndoButton}
                  </button>
                </div>
              )}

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
                    {activeScanWarnings.map((warn, wIdx) => (
                      <p
                        key={wIdx}
                        className="khmer-safe text-[11px] text-[var(--fh-muted)]"
                      >
                        {t.vecScanNotesPrefix}: {warn}
                      </p>
                    ))}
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
                <div className="border-l-2 border-[var(--fh-border)] py-0.5 pl-3 text-xs text-[var(--fh-muted)]">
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

              {/* Flat Points Input Section (`ចំណុច`) — VisualMathField wired to SmartDockedKeypad */}
              <section className="flex flex-col gap-2 border-b border-[var(--fh-border)] pb-3.5">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="khmer-safe text-xs font-bold leading-normal text-[var(--fh-text)]">
                    {t.vecPointsHeading} ({dimension}D)
                  </h2>
                  <button
                    type="button"
                    onClick={handleAddPoint}
                    disabled={points.length >= 16}
                    className="khmer-safe inline-flex min-h-[44px] items-center rounded-xl px-2.5 text-xs font-bold leading-normal text-[#0075ff] transition-colors hover:bg-[#0075ff]/5 disabled:opacity-40 sm:min-h-[36px] dark:text-[#ffffff] dark:hover:bg-[#ffffff]/10"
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

                {/* Editable Point Rows (empty by default, hide placeholder on focus, SmartDockedKeypad wired) */}
                <div className="flex flex-col gap-2">
                  {points.map((pt) => {
                    const axes: Array<"x" | "y" | "z"> =
                      dimension === 3 ? ["x", "y", "z"] : ["x", "y"];
                    return (
                      <div key={pt.label} className="flex items-center gap-1.5">
                        <span className="w-6 shrink-0 text-center text-sm font-bold text-[var(--fh-text)]">
                          {pt.label}
                        </span>
                        {axes.map((axis) => {
                          const fieldId = `pt:${pt.label}:${axis}`;
                          return (
                            <div
                              key={fieldId}
                              ref={registerFieldContainer(fieldId)}
                              className="min-w-0 flex-1"
                            >
                              <VisualMathField
                                ref={registerFieldHandle(fieldId)}
                                value={pt[axis]}
                                placeholder={axis}
                                ariaLabel={`${pt.label} ${axis}`}
                                isActive={activeFieldId === fieldId}
                                showClearButton={false}
                                onActivate={() => activateField(fieldId)}
                                onChange={(val) =>
                                  handlePointCoordChange(pt.label, axis, val)
                                }
                                onSubmit={() => void handleSolve()}
                              />
                            </div>
                          );
                        })}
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
                    );
                  })}
                </div>
              </section>

              {/* Flat Exam List (`សំណួរ`) — Crisp Numbered Single-Line Rows + 1px Hairline Dividers */}
              <section className="flex flex-col gap-2.5 pt-1">
                <div className="flex items-baseline justify-between gap-2 px-0.5">
                  <h2 className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                    {t.vecQuestionsHeading}
                  </h2>
                  {tasks.length > 0 && (
                    <span className="khmer-safe text-xs text-[var(--fh-muted)]">
                      {tasks.length} {t.fsActivePartsUnit}
                    </span>
                  )}
                </div>

                {tasks.length > 0 ? (
                  <ol className="flex flex-col divide-y divide-[var(--fh-border)] border-y border-[var(--fh-border)]">
                    {tasks.map((item, idx) => {
                      const summary = formatExamListRowSummary(item.op, language);
                      return (
                        <li
                          key={item.id}
                          className="flex min-w-0 items-center justify-between gap-1"
                        >
                          <button
                            type="button"
                            onClick={() => handleOpenEditSheet(item.id)}
                            className="khmer-safe flex min-h-[44px] min-w-0 flex-1 items-center gap-2 py-2 pr-1 text-left text-sm text-[var(--fh-text)] transition-colors hover:text-[#0075ff] dark:hover:text-[#ffffff]"
                          >
                            <span className="shrink-0 font-bold text-[var(--fh-text)]">
                              {idx + 1}.
                            </span>
                            <span className="min-w-0 flex-1 truncate font-medium">
                              {summary}
                            </span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleRemoveTask(item.id)}
                            aria-label={`${t.vecRemoveQuestionLabel} ${idx + 1}`}
                            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-base text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 active:scale-95 dark:hover:text-red-400"
                          >
                            ×
                          </button>
                        </li>
                      );
                    })}
                  </ol>
                ) : (
                  <p className="khmer-safe border-y border-[var(--fh-border)] py-3 text-xs text-[var(--fh-muted)]">
                    {t.vecEmptyQuestionsHint}
                  </p>
                )}

                {/* Single Clean `+ បន្ថែមសំណួរ` Action Button */}
                <button
                  type="button"
                  onClick={handleOpenAddSheet}
                  disabled={tasks.length >= 16}
                  className="khmer-safe inline-flex min-h-[44px] w-full items-center justify-center rounded-xl border border-dashed border-[var(--fh-border)] bg-transparent px-4 text-xs font-bold text-[#0075ff] transition-colors hover:border-[#0075ff] hover:bg-[#0075ff]/5 active:scale-[0.99] disabled:opacity-40 dark:text-[#ffffff] dark:hover:border-[#ffffff] dark:hover:bg-[#ffffff]/5"
                >
                  {t.vecAddQuestionButton}
                </button>

                {/* Arrowless Primary Solve CTA */}
                <button
                  type="button"
                  disabled={isSolving || tasks.length === 0}
                  onClick={() => void handleSolve()}
                  className="khmer-safe mt-1 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 dark:bg-[#ffffff] dark:text-[#000000]"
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

      {/* Shared SmartDockedKeypad for 2D/3D VisualMathField coordinate entry */}
      <SmartDockedKeypad
        mode={keypadOpen ? "math" : null}
        lastMode="math"
        language={language}
        onInsertMath={handleKeypadInsert}
        onMathCommand={handleKeypadCommand}
        onClearMath={handleKeypadClear}
        onInsertDomainToken={() => {}}
        onDone={closeKeypad}
      />

      {/* 60fps 28-Operation Bottom Sheet Picker */}
      <VectorOperationSheet
        isOpen={sheetOpen}
        sessionKey={sheetSessionKey}
        language={language}
        dimension={dimension}
        pointLabels={pointLabels}
        initialOp={editingTask?.op ?? null}
        onClose={() => {
          setSheetOpen(false);
          setEditingTaskId(null);
        }}
        onSave={handleSaveSheetOp}
      />
    </>
  );
});
