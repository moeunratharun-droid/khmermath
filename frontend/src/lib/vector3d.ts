/**
 * Pure 2D / 3D Vector state, payload serialization, OCR auto-mode detection,
 * line Cartesian fallback, and history snapshot normalization helpers.
 *
 * Kept free of JSX and runtime path-alias imports so `node --test` can execute
 * targeted unit tests directly with zero bundler overhead.
 */

import type {
  VectorOCRResponse,
  VectorOperationInput,
  VectorOperationKind,
  VectorSolveRequest,
  VectorSolveResponse,
} from "@/lib/api";

export type VectorDimension = 3 | 2;

export interface VectorPointRow {
  label: string;
  x: string;
  y: string;
  z: string;
}

export interface VectorTaskItem {
  id: string;
  op: VectorOperationInput;
}

export interface VectorHistorySnapshot {
  dimension: VectorDimension;
  points: VectorPointRow[];
  tasks: VectorTaskItem[];
  solvedOps: VectorOperationInput[];
  response: VectorSolveResponse | null;
}

export const THREE_D_ONLY_VECTOR_KINDS = new Set<VectorOperationKind>([
  "cross",
  "plane_equation",
  "point_to_plane_distance",
  "sphere_equation",
  "coplanar",
  "tetrahedron_volume",
  "scalar_triple_product",
  "parallelepiped_volume",
  "plane_relation",
  "point_to_line_distance",
  "parallel_planes_distance",
  "line_plane_intersection",
]);

export function is3DOnlyVectorKind(kind: VectorOperationKind): boolean {
  return THREE_D_ONLY_VECTOR_KINDS.has(kind);
}

export function createEmptyDefaultPoints(): VectorPointRow[] {
  return [
    { label: "A", x: "", y: "", z: "" },
    { label: "B", x: "", y: "", z: "" },
    { label: "C", x: "", y: "", z: "" },
  ];
}

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

export function nextUnusedPointLetter(used: string[]): string {
  const usedSet = new Set(used);
  for (const ch of ALPHABET) {
    if (!usedSet.has(ch)) return ch;
  }
  return `P${used.length + 1}`;
}

export function pickPointLabel(
  candidate: string | null | undefined,
  available: string[],
  fallbackIdx: number
): string {
  if (candidate && available.includes(candidate)) return candidate;
  if (available.length === 0) return candidate || "A";
  return available[Math.min(fallbackIdx, available.length - 1)];
}

export function sanitizePairRef(
  ref: string | null | undefined,
  avail: string[],
  fbA = 0,
  fbB = 1
): string {
  const a = pickPointLabel(undefined, avail, fbA);
  const b = pickPointLabel(undefined, avail, fbB);
  if (!ref) return `${a}${b}`;
  const m = ref.trim().match(/^([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)$/);
  if (!m) return `${a}${b}`;
  return `${pickPointLabel(m[1], avail, fbA)}${pickPointLabel(m[2], avail, fbB)}`;
}

/**
 * True when an operation is self-contained via inline plane/line coefficients
 * and does not depend on named point rows.
 */
export function isEquationOnly3DOp(op: VectorOperationInput): boolean {
  if (op.kind === "plane_relation" || op.kind === "parallel_planes_distance") {
    return (
      Array.isArray(op.plane_coeffs) &&
      op.plane_coeffs.length === 4 &&
      Array.isArray(op.plane2_coeffs) &&
      op.plane2_coeffs.length === 4
    );
  }
  if (op.kind === "line_plane_intersection") {
    return (
      Array.isArray(op.line_point_coords) &&
      op.line_point_coords.length === 3 &&
      Array.isArray(op.direction) &&
      op.direction.length === 3 &&
      Array.isArray(op.plane_coeffs) &&
      op.plane_coeffs.length === 4
    );
  }
  return false;
}

/**
 * Re-align point references inside an operation against the current `avail`
 * point labels right before submission while preserving additive 3D fields.
 */
export function sanitizeOpForPoints(
  op: VectorOperationInput,
  avail: string[]
): VectorOperationInput {
  const safePair = (pair: [string, string]): [string, string] => [
    pickPointLabel(pair[0], avail, 0),
    pickPointLabel(pair[1], avail, 1),
  ];
  const safeTriple = (
    pts: string[] | null | undefined
  ): [string, string, string] => [
    pickPointLabel(pts?.[0], avail, 0),
    pickPointLabel(pts?.[1], avail, 1),
    pickPointLabel(pts?.[2], avail, 2),
  ];
  const safeQuad = (
    pts: string[] | null | undefined
  ): [string, string, string, string] => [
    pickPointLabel(pts?.[0], avail, 0),
    pickPointLabel(pts?.[1], avail, 1),
    pickPointLabel(pts?.[2], avail, 2),
    pickPointLabel(pts?.[3], avail, 3),
  ];

  switch (op.kind) {
    case "point_vector": {
      const pairs =
        op.pairs && op.pairs.length > 0
          ? op.pairs.map(safePair)
          : op.from_pt && op.to_pt
            ? [safePair([op.from_pt, op.to_pt])]
            : [safePair(["A", "B"])];
      return { kind: "point_vector", pairs };
    }
    case "magnitude":
    case "unit_vector": {
      if (op.from_pt && op.to_pt) {
        const [a, b] = safePair([op.from_pt, op.to_pt]);
        return { kind: op.kind, from_pt: a, to_pt: b };
      }
      return { kind: op.kind, vec: sanitizePairRef(op.vec ?? op.u, avail) };
    }
    case "midpoint": {
      const [a, b] = safePair([op.from_pt ?? "A", op.to_pt ?? "B"]);
      return { kind: "midpoint", from_pt: a, to_pt: b, label: op.label || "I" };
    }
    case "linear_combination": {
      const terms = (op.terms ?? []).map((tm) => ({
        coeff: String(tm.coeff).trim() || "1",
        vec: sanitizePairRef(tm.vec, avail),
      }));
      return { kind: "linear_combination", terms };
    }
    case "dot":
    case "orthogonal":
    case "angle":
    case "cross": {
      return {
        kind: op.kind,
        u: sanitizePairRef(op.u, avail, 0, 1),
        v: sanitizePairRef(op.v, avail, 0, 2),
      };
    }
    case "right_triangle": {
      const verts = safeTriple(op.points);
      const rawAt = op.at_vertex?.trim();
      const atV =
        !rawAt || rawAt.toLowerCase() === "auto"
          ? null
          : verts.includes(rawAt)
            ? rawAt
            : null;
      return { kind: "right_triangle", points: verts, at_vertex: atV };
    }
    case "collinear":
    case "triangle_area":
    case "parallelogram_area": {
      return { kind: op.kind, points: safeTriple(op.points) };
    }
    case "parallelogram_vertex": {
      return {
        kind: "parallelogram_vertex",
        points: safeTriple(op.points),
        label: op.label || nextUnusedPointLetter(avail),
      };
    }
    case "plane_equation": {
      if (op.points && op.points.length === 3 && !op.normal && !op.vec && !op.u) {
        return {
          kind: "plane_equation",
          points: safeTriple(op.points),
          label: op.label || "P",
        };
      }
      const pt = pickPointLabel(op.point ?? op.points?.[0], avail, 0);
      if (op.normal && op.normal.length === 3) {
        return {
          kind: "plane_equation",
          point: pt,
          normal: op.normal,
          label: op.label || "P",
        };
      }
      return {
        kind: "plane_equation",
        point: pt,
        vec: sanitizePairRef(
          op.vec ?? op.u ?? (op.from_pt && op.to_pt ? `${op.from_pt}${op.to_pt}` : undefined),
          avail
        ),
        label: op.label || "P",
      };
    }
    case "line_equation": {
      if (
        (op.from_pt && op.to_pt) ||
        (op.points && op.points.length === 2 && !op.direction && !op.vec && !op.u)
      ) {
        const [a, b] = safePair([
          op.from_pt ?? op.points?.[0] ?? "A",
          op.to_pt ?? op.points?.[1] ?? "B",
        ]);
        return { kind: "line_equation", from_pt: a, to_pt: b, label: op.label || "d" };
      }
      const pt = pickPointLabel(op.point ?? op.points?.[0], avail, 0);
      if (op.direction && op.direction.length >= 2) {
        return {
          kind: "line_equation",
          point: pt,
          direction: op.direction,
          label: op.label || "d",
        };
      }
      return {
        kind: "line_equation",
        point: pt,
        vec: sanitizePairRef(op.vec ?? op.u, avail),
        label: op.label || "d",
      };
    }
    case "point_to_plane_distance": {
      const pt = pickPointLabel(op.point ?? op.from_pt, avail, 0);
      if (op.plane_coeffs && op.plane_coeffs.length === 4) {
        return {
          kind: "point_to_plane_distance",
          point: pt,
          plane_coeffs: op.plane_coeffs,
          label: op.label || "P",
        };
      }
      const verts = safeTriple(op.points);
      return {
        kind: "point_to_plane_distance",
        point: pt,
        points: verts,
        label: op.label || verts.join(""),
      };
    }
    case "sphere_equation": {
      if (op.radius != null) {
        return {
          kind: "sphere_equation",
          center: pickPointLabel(op.center ?? op.point ?? op.points?.[0], avail, 0),
          radius: op.radius,
          label: op.label || "S",
        };
      }
      if (op.surface_point) {
        return {
          kind: "sphere_equation",
          center: pickPointLabel(op.center ?? op.point, avail, 0),
          surface_point: pickPointLabel(op.surface_point, avail, 1),
          label: op.label || "S",
        };
      }
      const [a, b] = safePair([
        op.diameter?.[0] ?? op.points?.[0] ?? op.from_pt ?? "A",
        op.diameter?.[1] ?? op.points?.[1] ?? op.to_pt ?? "B",
      ]);
      return {
        kind: "sphere_equation",
        diameter: [a, b],
        label: op.label || "S",
      };
    }
    case "triangle_type": {
      return {
        kind: "triangle_type",
        points: safeTriple(op.points),
        expected: op.expected ?? "auto",
      };
    }
    case "coplanar":
    case "scalar_triple_product":
    case "parallelepiped_volume": {
      if (op.u && op.v && op.w) {
        return {
          kind: op.kind,
          u: sanitizePairRef(op.u, avail, 0, 1),
          v: sanitizePairRef(op.v, avail, 0, 2),
          w: sanitizePairRef(op.w, avail, 0, 3),
        };
      }
      return {
        kind: op.kind,
        points: safeQuad(op.points),
      };
    }
    case "tetrahedron_volume": {
      return {
        kind: "tetrahedron_volume",
        points: safeQuad(op.points),
      };
    }
    case "quadrilateral_type": {
      return {
        kind: "quadrilateral_type",
        points: safeQuad(op.points),
        expected: op.expected ?? "auto",
      };
    }
    case "plane_relation":
    case "parallel_planes_distance": {
      return {
        kind: op.kind,
        plane_coeffs: op.plane_coeffs ?? ["1", "0", "0", "0"],
        plane2_coeffs: op.plane2_coeffs ?? ["1", "0", "0", "1"],
        label: op.label || "P",
        plane2_label: op.plane2_label || "Q",
      };
    }
    case "point_to_line_distance": {
      const pt = pickPointLabel(op.point, avail, 0);
      const base: VectorOperationInput = {
        kind: "point_to_line_distance",
        point: pt,
        label: op.label || "d",
      };
      if (op.from_pt && op.to_pt && !op.direction && !op.vec && !op.u) {
        const [a, b] = safePair([op.from_pt, op.to_pt]);
        return { ...base, from_pt: a, to_pt: b };
      }
      if (op.line_point_coords && op.line_point_coords.length === 3) {
        return {
          ...base,
          line_point_coords: op.line_point_coords,
          direction: op.direction ?? undefined,
          vec: !op.direction ? sanitizePairRef(op.vec ?? op.u, avail) : undefined,
        };
      }
      return {
        ...base,
        line_point: pickPointLabel(op.line_point ?? op.from_pt, avail, 1),
        direction: op.direction ?? undefined,
        vec: !op.direction ? sanitizePairRef(op.vec ?? op.u, avail) : undefined,
      };
    }
    case "line_plane_intersection": {
      const base: VectorOperationInput = {
        kind: "line_plane_intersection",
        label: op.label || "d",
        plane2_label: op.plane2_label || "P",
      };
      const planePart: Partial<VectorOperationInput> =
        op.plane_coeffs && op.plane_coeffs.length === 4
          ? { plane_coeffs: op.plane_coeffs }
          : { points: safeTriple(op.points) };

      if (op.from_pt && op.to_pt && !op.direction && !op.vec && !op.u) {
        const [a, b] = safePair([op.from_pt, op.to_pt]);
        return { ...base, ...planePart, from_pt: a, to_pt: b };
      }
      if (op.line_point_coords && op.line_point_coords.length === 3) {
        return {
          ...base,
          ...planePart,
          line_point_coords: op.line_point_coords,
          direction: op.direction ?? undefined,
          vec: !op.direction ? sanitizePairRef(op.vec ?? op.u, avail) : undefined,
        };
      }
      return {
        ...base,
        ...planePart,
        line_point: pickPointLabel(op.line_point ?? op.point ?? op.from_pt, avail, 0),
        direction: op.direction ?? undefined,
        vec: !op.direction ? sanitizePairRef(op.vec ?? op.u, avail) : undefined,
      };
    }
  }
}

export type BuildVectorRequestResult =
  | { ok: true; request: VectorSolveRequest; activeOps: VectorOperationInput[] }
  | { ok: false; reason: "no_ops" | "invalid_coords" };

/**
 * Serialize workspace state into a validated `VectorSolveRequest` with explicit
 * `dimension: "2d" | "3d"`. Allows empty point rows when all active operations
 * are self-contained 3D equation operations (e.g. `plane_relation`).
 */
export function buildVectorSolveRequest(params: {
  dimension: VectorDimension;
  points: VectorPointRow[];
  tasks: VectorTaskItem[];
}): BuildVectorRequestResult {
  const { dimension, points, tasks } = params;
  const pointLabels = points.map((p) => p.label);

  const activeOps = tasks
    .filter((item) => !(dimension === 2 && is3DOnlyVectorKind(item.op.kind)))
    .map((item) => sanitizeOpForPoints(item.op, pointLabels));

  if (activeOps.length === 0) {
    return { ok: false, reason: "no_ops" };
  }

  const allEquationOnly =
    dimension === 3 && activeOps.every((op) => isEquationOnly3DOp(op));

  const pointsPayload: Record<string, string[]> = {};
  for (const pt of points) {
    const xs = pt.x.trim();
    const ys = pt.y.trim();
    const zs = pt.z.trim();
    const isAllEmpty = !xs && !ys && (dimension === 2 || !zs);

    if (allEquationOnly && isAllEmpty) {
      continue;
    }
    if (!xs || !ys || (dimension === 3 && !zs)) {
      return { ok: false, reason: "invalid_coords" };
    }
    pointsPayload[pt.label] = dimension === 3 ? [xs, ys, zs] : [xs, ys];
  }

  return {
    ok: true,
    activeOps,
    request: {
      dimension: dimension === 3 ? "3d" : "2d",
      points: pointsPayload,
      operations: activeOps,
    },
  };
}

/**
 * Determine whether an OCR response represents a 3D or 2D vector problem.
 * Auto-selects 3D whenever `dimension === 3`, any point includes a `z` coord,
 * or any extracted task uses a 3D-only operation or 3D plane/line fields.
 */
export function detectOcrDimension(data: VectorOCRResponse): VectorDimension {
  if (data.dimension === 3) return 3;
  if (
    Array.isArray(data.points) &&
    data.points.some((pt) => pt.z != null && String(pt.z).trim() !== "")
  ) {
    return 3;
  }
  if (
    Array.isArray(data.tasks) &&
    data.tasks.some(
      (task) =>
        is3DOnlyVectorKind(task.kind) ||
        (Array.isArray(task.plane_coeffs) && task.plane_coeffs.length === 4) ||
        (Array.isArray(task.plane2_coeffs) && task.plane2_coeffs.length === 4) ||
        (Array.isArray(task.line_point_coords) && task.line_point_coords.length === 3)
    )
  ) {
    return 3;
  }
  return 2;
}

export function mapOcrResponseToVectorState(
  data: VectorOCRResponse,
  makeTaskId: () => string
): {
  dimension: VectorDimension;
  points: VectorPointRow[];
  tasks: VectorTaskItem[];
  unsupportedQuestions: string[];
  warningsKm: string[];
  warningsEn: string[];
} {
  const dimension = detectOcrDimension(data);
  const mappedPoints: VectorPointRow[] =
    Array.isArray(data.points) && data.points.length > 0
      ? data.points.map((pt) => ({
          label: pt.label,
          x: pt.x,
          y: pt.y,
          z: pt.z ?? (dimension === 3 ? "0" : ""),
        }))
      : createEmptyDefaultPoints();

  const labels = mappedPoints.map((p) => p.label);

  const mappedTasks: VectorTaskItem[] = (data.tasks ?? [])
    .filter((task) => !(dimension === 2 && is3DOnlyVectorKind(task.kind)))
    .slice(0, 16)
    .map((op) => ({
      id: makeTaskId(),
      op: sanitizeOpForPoints(op, labels),
    }));

  if (mappedTasks.length === 0 && labels.length >= 2) {
    mappedTasks.push({
      id: makeTaskId(),
      op: { kind: "point_vector", pairs: [[labels[0], labels[1]]] },
    });
  }

  const warningsKm: string[] =
    data.warnings_km && data.warnings_km.length > 0
      ? data.warnings_km
      : data.notes_km
        ? [data.notes_km]
        : data.warnings && data.warnings.length > 0
          ? data.warnings
          : data.notes
            ? [data.notes]
            : [];

  const warningsEn: string[] =
    data.warnings_en && data.warnings_en.length > 0
      ? data.warnings_en
      : data.notes_en
        ? [data.notes_en]
        : data.warnings && data.warnings.length > 0
          ? data.warnings
          : data.notes
            ? [data.notes]
            : [];

  return {
    dimension,
    points: mappedPoints,
    tasks: mappedTasks,
    unsupportedQuestions: data.unsupported_questions ?? [],
    warningsKm,
    warningsEn,
  };
}

/**
 * Safely normalize a persisted history payload (supporting both legacy 2D
 * entries without `z` or with string dimension and new 3D entries).
 */
export function normalizeVectorHistorySnapshot(
  payload: Record<string, unknown>
): VectorHistorySnapshot {
  const rawDim = payload.dimension;
  let dimension: VectorDimension = 3;
  if (rawDim === 2 || rawDim === "2d" || rawDim === "2") {
    dimension = 2;
  } else if (rawDim === 3 || rawDim === "3d" || rawDim === "3") {
    dimension = 3;
  }

  const points: VectorPointRow[] = Array.isArray(payload.points)
    ? (payload.points as Array<Record<string, unknown>>)
        .filter((p) => p && typeof p.label === "string")
        .map((p) => ({
          label: String(p.label),
          x: typeof p.x === "string" ? p.x : String(p.x ?? ""),
          y: typeof p.y === "string" ? p.y : String(p.y ?? ""),
          z: typeof p.z === "string" ? p.z : String(p.z ?? ""),
        }))
    : createEmptyDefaultPoints();

  const tasks: VectorTaskItem[] = Array.isArray(payload.tasks)
    ? (payload.tasks as VectorTaskItem[])
    : [];

  const solvedOps: VectorOperationInput[] = Array.isArray(payload.solvedOps)
    ? (payload.solvedOps as VectorOperationInput[])
    : tasks.map((item) => item.op);

  const response =
    payload.response && typeof payload.response === "object"
      ? (payload.response as VectorSolveResponse)
      : null;

  return {
    dimension,
    points: points.length >= 2 ? points : createEmptyDefaultPoints(),
    tasks,
    solvedOps,
    response,
  };
}

/**
 * Extract the displayable Cartesian/symmetric KaTeX string for a 3D line result,
 * falling back cleanly to `cartesian_latex` when `symmetric_latex` is `null`
 * (zero direction component edge case).
 */
export function resolveLineCartesianFallback(
  lineResult: unknown
): { label: string; cartesianLatex: string } | null {
  if (!lineResult || typeof lineResult !== "object") return null;
  const r = lineResult as Record<string, unknown>;
  const sym = typeof r.symmetric_latex === "string" ? r.symmetric_latex.trim() : "";
  const cart = typeof r.cartesian_latex === "string" ? r.cartesian_latex.trim() : "";
  if (sym || !cart) return null;
  const label = typeof r.label === "string" && r.label.trim() ? r.label.trim() : "d";
  return { label, cartesianLatex: cart };
}
