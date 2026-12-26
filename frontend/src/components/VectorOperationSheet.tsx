"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
} from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import type {
  VectorExpectedShape,
  VectorOperationInput,
  VectorOperationKind,
} from "@/lib/api";

export type VectorDimension = 3 | 2;
type CategoryId = "basic" | "products" | "geometry" | "space";
type PlaneMode = "three_points" | "point_normal" | "point_vec";
type LineMode = "two_points" | "point_dir" | "point_vec";
type DistanceMode = "coeffs" | "three_points";
type SphereMode = "center_radius" | "center_point" | "diameter";
type TriangleExpected = "equilateral" | "isosceles" | "right_isosceles" | "auto";
type QuadExpected = "parallelogram" | "rectangle" | "rhombus" | "square" | "auto";

interface TermDraft {
  coeff: string;
  from: string;
  to: string;
}

export const THREE_D_ONLY_KINDS = new Set<VectorOperationKind>([
  "cross",
  "plane_equation",
  "point_to_plane_distance",
  "sphere_equation",
  "coplanar",
  "tetrahedron_volume",
]);

export function is3DOnlyVectorKind(kind: VectorOperationKind): boolean {
  return THREE_D_ONLY_KINDS.has(kind);
}

const CATEGORY_OPS: Record<CategoryId, VectorOperationKind[]> = {
  basic: ["point_vector", "magnitude", "midpoint", "linear_combination"],
  products: ["dot", "orthogonal", "angle", "cross"],
  geometry: [
    "right_triangle",
    "triangle_type",
    "collinear",
    "triangle_area",
    "parallelogram_area",
    "parallelogram_vertex",
    "quadrilateral_type",
  ],
  space: [
    "plane_equation",
    "line_equation",
    "point_to_plane_distance",
    "sphere_equation",
    "coplanar",
    "tetrahedron_volume",
  ],
};

function categoryForKind(kind: VectorOperationKind): CategoryId {
  for (const cat of Object.keys(CATEGORY_OPS) as CategoryId[]) {
    if (CATEGORY_OPS[cat].includes(kind)) return cat;
  }
  return "basic";
}

function pickPoint(candidate: string | null | undefined, available: string[], fallbackIdx: number): string {
  if (candidate && available.includes(candidate)) return candidate;
  if (available.length === 0) return candidate || "A";
  return available[Math.min(fallbackIdx, available.length - 1)];
}

function splitPairRef(
  ref: string | null | undefined,
  available: string[],
  fallbackAIdx = 0,
  fallbackBIdx = 1
): [string, string] {
  const fbA = pickPoint(undefined, available, fallbackAIdx);
  const fbB = pickPoint(undefined, available, fallbackBIdx);
  if (!ref) return [fbA, fbB];
  const m = ref.trim().match(/^([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)$/);
  if (!m) return [fbA, fbB];
  return [
    pickPoint(m[1], available, fallbackAIdx),
    pickPoint(m[2], available, fallbackBIdx),
  ];
}

function nextUnusedLetter(used: string[]): string {
  const usedSet = new Set(used);
  for (const ch of "DEFGHIJKLMNOPQRSTUVWXYZABC") {
    if (!usedSet.has(ch)) return ch;
  }
  return "D";
}

interface VectorOperationSheetProps {
  isOpen: boolean;
  sessionKey: number;
  language: Language;
  dimension: VectorDimension;
  pointLabels: string[];
  initialOp: VectorOperationInput | null;
  onClose: () => void;
  onSave: (op: VectorOperationInput) => void;
}

interface VectorSheetFormProps {
  language: Language;
  dimension: VectorDimension;
  pointLabels: string[];
  initialOp: VectorOperationInput | null;
  onSave: (op: VectorOperationInput) => void;
  onCancel: () => void;
}

function VectorSheetForm({
  language,
  dimension,
  pointLabels,
  initialOp,
  onSave,
  onCancel,
}: VectorSheetFormProps) {
  const t = UI_STRINGS[language];
  const isEditing = initialOp !== null;

  const p0 = pickPoint(undefined, pointLabels, 0);
  const p1 = pickPoint(undefined, pointLabels, 1);
  const p2 = pickPoint(undefined, pointLabels, 2);
  const p3 = pickPoint(undefined, pointLabels, 3);

  const initialKind: VectorOperationKind = useMemo(() => {
    if (initialOp && !(dimension === 2 && is3DOnlyVectorKind(initialOp.kind))) {
      return initialOp.kind;
    }
    return "point_vector";
  }, [initialOp, dimension]);

  const [activeCategory, setActiveCategory] = useState<CategoryId>(() =>
    categoryForKind(initialKind)
  );
  const [kind, setKind] = useState<VectorOperationKind>(initialKind);
  const [formError, setFormError] = useState<string | null>(null);

  // Basic
  const [pairs, setPairs] = useState<Array<[string, string]>>(() => {
    if (initialOp?.kind === "point_vector") {
      if (initialOp.pairs && initialOp.pairs.length > 0) {
        return initialOp.pairs.map(([a, b]) => [
          pickPoint(a, pointLabels, 0),
          pickPoint(b, pointLabels, 1),
        ]);
      }
      if (initialOp.from_pt && initialOp.to_pt) {
        return [[pickPoint(initialOp.from_pt, pointLabels, 0), pickPoint(initialOp.to_pt, pointLabels, 1)]];
      }
    }
    return [[p0, p1]];
  });

  const [singlePair, setSinglePair] = useState<[string, string]>(() => {
    if (initialOp?.kind === "magnitude" || initialOp?.kind === "midpoint") {
      if (initialOp.from_pt && initialOp.to_pt) {
        return [pickPoint(initialOp.from_pt, pointLabels, 0), pickPoint(initialOp.to_pt, pointLabels, 1)];
      }
      if (initialOp.vec) return splitPairRef(initialOp.vec, pointLabels);
    }
    return [p0, p1];
  });

  const [lcTerms, setLcTerms] = useState<TermDraft[]>(() => {
    if (initialOp?.kind === "linear_combination" && initialOp.terms && initialOp.terms.length > 0) {
      return initialOp.terms.map((tm) => {
        const [from, to] = splitPairRef(tm.vec, pointLabels);
        return { coeff: String(tm.coeff), from, to };
      });
    }
    return [
      { coeff: "", from: p0, to: p1 },
      { coeff: "", from: p0, to: p2 },
    ];
  });

  // Two-vector operations (dot, orthogonal, angle, cross)
  const [vecPair1, setVecPair1] = useState<[string, string]>(() => {
    if (
      initialOp &&
      (initialOp.kind === "dot" ||
        initialOp.kind === "orthogonal" ||
        initialOp.kind === "angle" ||
        initialOp.kind === "cross")
    ) {
      return splitPairRef(initialOp.u, pointLabels, 0, 1);
    }
    return [p0, p1];
  });

  const [vecPair2, setVecPair2] = useState<[string, string]>(() => {
    if (
      initialOp &&
      (initialOp.kind === "dot" ||
        initialOp.kind === "orthogonal" ||
        initialOp.kind === "angle" ||
        initialOp.kind === "cross")
    ) {
      return splitPairRef(initialOp.v, pointLabels, 0, 2);
    }
    return [p0, p2];
  });

  // Three-point geometry (right_triangle, collinear, triangle_area, parallelogram_area, parallelogram_vertex)
  const [triplePts, setTriplePts] = useState<[string, string, string]>(() => {
    if (initialOp?.points && initialOp.points.length >= 3) {
      if (initialOp.kind === "parallelogram_area" && initialOp.points.length === 4) {
        return [
          pickPoint(initialOp.points[0], pointLabels, 0),
          pickPoint(initialOp.points[1], pointLabels, 1),
          pickPoint(initialOp.points[3], pointLabels, 2),
        ];
      }
      return [
        pickPoint(initialOp.points[0], pointLabels, 0),
        pickPoint(initialOp.points[1], pointLabels, 1),
        pickPoint(initialOp.points[2], pointLabels, 2),
      ];
    }
    return [p0, p1, p2];
  });

  const [atVertex, setAtVertex] = useState<string>(() => {
    if (initialOp?.kind === "right_triangle") {
      if (!initialOp.at_vertex || initialOp.at_vertex === "auto") {
        return "auto";
      }
      return pickPoint(initialOp.at_vertex, pointLabels, 0);
    }
    return "auto";
  });

  // Space Geometry — Plane Equation
  const [planeMode, setPlaneMode] = useState<PlaneMode>(() => {
    if (initialOp?.kind === "plane_equation") {
      if (initialOp.normal && initialOp.normal.length === 3) return "point_normal";
      if (initialOp.vec || initialOp.u || (initialOp.from_pt && initialOp.to_pt)) return "point_vec";
    }
    return "three_points";
  });
  const [planePoint, setPlanePoint] = useState<string>(() =>
    pickPoint(initialOp?.kind === "plane_equation" ? initialOp.point : undefined, pointLabels, 0)
  );
  const [planeNormal, setPlaneNormal] = useState<[string, string, string]>(() => {
    if (initialOp?.kind === "plane_equation" && initialOp.normal && initialOp.normal.length === 3) {
      return [
        String(initialOp.normal[0]),
        String(initialOp.normal[1]),
        String(initialOp.normal[2]),
      ];
    }
    return ["", "", ""];
  });
  const [planePerpPair, setPlanePerpPair] = useState<[string, string]>(() => {
    if (initialOp?.kind === "plane_equation") {
      if (initialOp.from_pt && initialOp.to_pt) {
        return [pickPoint(initialOp.from_pt, pointLabels, 0), pickPoint(initialOp.to_pt, pointLabels, 1)];
      }
      if (initialOp.vec || initialOp.u) {
        return splitPairRef(initialOp.vec || initialOp.u, pointLabels);
      }
    }
    return [p0, p1];
  });

  // Space Geometry — Line Equation
  const [lineMode, setLineMode] = useState<LineMode>(() => {
    if (initialOp?.kind === "line_equation") {
      if (initialOp.direction && initialOp.direction.length >= 2) return "point_dir";
      if (initialOp.vec || initialOp.u) return "point_vec";
    }
    return "two_points";
  });
  const [lineTwoPts, setLineTwoPts] = useState<[string, string]>(() => {
    if (initialOp?.kind === "line_equation") {
      if (initialOp.from_pt && initialOp.to_pt) {
        return [pickPoint(initialOp.from_pt, pointLabels, 0), pickPoint(initialOp.to_pt, pointLabels, 1)];
      }
      if (initialOp.points && initialOp.points.length === 2) {
        return [pickPoint(initialOp.points[0], pointLabels, 0), pickPoint(initialOp.points[1], pointLabels, 1)];
      }
    }
    return [p0, p1];
  });
  const [linePoint, setLinePoint] = useState<string>(() =>
    pickPoint(initialOp?.kind === "line_equation" ? initialOp.point : undefined, pointLabels, 0)
  );
  const [lineDir, setLineDir] = useState<[string, string, string]>(() => {
    if (initialOp?.kind === "line_equation" && initialOp.direction) {
      return [
        String(initialOp.direction[0] ?? ""),
        String(initialOp.direction[1] ?? ""),
        String(initialOp.direction[2] ?? ""),
      ];
    }
    return ["", "", ""];
  });
  const [lineVecPair, setLineVecPair] = useState<[string, string]>(() => {
    if (initialOp?.kind === "line_equation" && (initialOp.vec || initialOp.u)) {
      return splitPairRef(initialOp.vec || initialOp.u, pointLabels);
    }
    return [p0, p1];
  });

  // Space Geometry — Point-to-Plane Distance
  const [distMode, setDistMode] = useState<DistanceMode>(() => {
    if (initialOp?.kind === "point_to_plane_distance") {
      if (initialOp.points && initialOp.points.length === 3) return "three_points";
    }
    return "coeffs";
  });
  const [distPoint, setDistPoint] = useState<string>(() =>
    pickPoint(
      initialOp?.kind === "point_to_plane_distance" ? initialOp.point || initialOp.from_pt : undefined,
      pointLabels,
      pointLabels.length > 3 ? 3 : 0
    )
  );
  const [distCoeffs, setDistCoeffs] = useState<[string, string, string, string]>(() => {
    if (
      initialOp?.kind === "point_to_plane_distance" &&
      initialOp.plane_coeffs &&
      initialOp.plane_coeffs.length === 4
    ) {
      return [
        String(initialOp.plane_coeffs[0]),
        String(initialOp.plane_coeffs[1]),
        String(initialOp.plane_coeffs[2]),
        String(initialOp.plane_coeffs[3]),
      ];
    }
    return ["", "", "", ""];
  });
  const [distPlanePts, setDistPlanePts] = useState<[string, string, string]>(() => {
    if (
      initialOp?.kind === "point_to_plane_distance" &&
      initialOp.points &&
      initialOp.points.length === 3
    ) {
      return [
        pickPoint(initialOp.points[0], pointLabels, 0),
        pickPoint(initialOp.points[1], pointLabels, 1),
        pickPoint(initialOp.points[2], pointLabels, 2),
      ];
    }
    return [p0, p1, p2];
  });

  // Space Geometry — Sphere Equation
  const [sphereMode, setSphereMode] = useState<SphereMode>(() => {
    if (initialOp?.kind === "sphere_equation") {
      if (initialOp.surface_point) return "center_point";
      if (initialOp.diameter || (initialOp.points && initialOp.points.length === 2)) return "diameter";
    }
    return "center_radius";
  });
  const [sphereCenter, setSphereCenter] = useState<string>(() =>
    pickPoint(
      initialOp?.kind === "sphere_equation" ? initialOp.center || initialOp.point : undefined,
      pointLabels,
      0
    )
  );
  const [sphereRadius, setSphereRadius] = useState<string>(() =>
    initialOp?.kind === "sphere_equation" && initialOp.radius != null
      ? String(initialOp.radius)
      : ""
  );
  const [sphereSurfPt, setSphereSurfPt] = useState<string>(() =>
    pickPoint(
      initialOp?.kind === "sphere_equation" ? initialOp.surface_point : undefined,
      pointLabels,
      1
    )
  );
  const [sphereDiameter, setSphereDiameter] = useState<[string, string]>(() => {
    if (initialOp?.kind === "sphere_equation") {
      if (initialOp.diameter) {
        return [pickPoint(initialOp.diameter[0], pointLabels, 0), pickPoint(initialOp.diameter[1], pointLabels, 1)];
      }
      if (initialOp.points && initialOp.points.length === 2) {
        return [pickPoint(initialOp.points[0], pointLabels, 0), pickPoint(initialOp.points[1], pointLabels, 1)];
      }
    }
    return [p0, p1];
  });

  // BacII Proof & Solid Geometry (triangle_type, coplanar, tetrahedron_volume, quadrilateral_type)
  const [triExpected, setTriExpected] = useState<TriangleExpected>(() => {
    const exp = initialOp?.kind === "triangle_type" ? initialOp.expected : undefined;
    if (
      exp === "equilateral" ||
      exp === "isosceles" ||
      exp === "right_isosceles" ||
      exp === "auto"
    ) {
      return exp;
    }
    return "equilateral";
  });

  const [quadExpected, setQuadExpected] = useState<QuadExpected>(() => {
    const exp = initialOp?.kind === "quadrilateral_type" ? initialOp.expected : undefined;
    if (
      exp === "parallelogram" ||
      exp === "rectangle" ||
      exp === "rhombus" ||
      exp === "square" ||
      exp === "auto"
    ) {
      return exp;
    }
    return "auto";
  });

  const [quadPts, setQuadPts] = useState<[string, string, string, string]>(() => {
    if (
      initialOp &&
      (initialOp.kind === "coplanar" ||
        initialOp.kind === "tetrahedron_volume" ||
        initialOp.kind === "quadrilateral_type") &&
      initialOp.points &&
      initialOp.points.length === 4
    ) {
      return [
        pickPoint(initialOp.points[0], pointLabels, 0),
        pickPoint(initialOp.points[1], pointLabels, 1),
        pickPoint(initialOp.points[2], pointLabels, 2),
        pickPoint(initialOp.points[3], pointLabels, 3),
      ];
    }
    return [p0, p1, p2, p3];
  });

  const categories: Array<{ id: CategoryId; label: string }> = [
    { id: "basic", label: t.vecCatBasic },
    { id: "products", label: t.vecCatProducts },
    { id: "geometry", label: t.vecCatGeometry },
    { id: "space", label: t.vecCatSpace },
  ];

  const categoryOps = useMemo(
    () =>
      CATEGORY_OPS[activeCategory].filter(
        (opKind) => !(dimension === 2 && is3DOnlyVectorKind(opKind))
      ),
    [activeCategory, dimension]
  );

  function handleSelectCategory(cat: CategoryId) {
    setActiveCategory(cat);
    setFormError(null);
    const available = CATEGORY_OPS[cat].filter(
      (k) => !(dimension === 2 && is3DOnlyVectorKind(k))
    );
    if (available.length > 0 && !available.includes(kind)) {
      setKind(available[0]);
    }
  }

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
        onChange={(e) => {
          setFormError(null);
          onChange(e.target.value);
        }}
        aria-label={ariaLabel}
        className="min-h-[40px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2.5 text-xs font-bold text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
      >
        {optionsList.map((lbl) => (
          <option key={lbl} value={lbl}>
            {lbl}
          </option>
        ))}
      </select>
    );
  }

  function renderPairPicker(
    pair: [string, string],
    onChange: (next: [string, string]) => void,
    labelPrefix: string
  ) {
    const a = pickPoint(pair[0], pointLabels, 0);
    const b = pickPoint(pair[1], pointLabels, 1);
    return (
      <div className="inline-flex items-center gap-1">
        {renderPointSelect(a, (v) => onChange([v, b]), `${labelPrefix} start`)}
        <span aria-hidden="true" className="text-xs font-bold text-[var(--fh-muted)]">
          →
        </span>
        {renderPointSelect(b, (v) => onChange([a, v]), `${labelPrefix} end`)}
      </div>
    );
  }

  function renderTriplePicker(
    pts: [string, string, string],
    onChange: (next: [string, string, string]) => void,
    prefix: string
  ) {
    const a = pickPoint(pts[0], pointLabels, 0);
    const b = pickPoint(pts[1], pointLabels, 1);
    const c = pickPoint(pts[2], pointLabels, 2);
    return (
      <div className="flex flex-wrap items-center gap-1.5">
        {renderPointSelect(a, (v) => onChange([v, b, c]), `${prefix} 1`)}
        {renderPointSelect(b, (v) => onChange([a, v, c]), `${prefix} 2`)}
        {renderPointSelect(c, (v) => onChange([a, b, v]), `${prefix} 3`)}
      </div>
    );
  }

  function renderQuadPicker(
    pts: [string, string, string, string],
    onChange: (next: [string, string, string, string]) => void,
    prefix: string
  ) {
    const a = pickPoint(pts[0], pointLabels, 0);
    const b = pickPoint(pts[1], pointLabels, 1);
    const c = pickPoint(pts[2], pointLabels, 2);
    const d = pickPoint(pts[3], pointLabels, 3);
    return (
      <div className="flex flex-wrap items-center gap-1.5">
        {renderPointSelect(a, (v) => onChange([v, b, c, d]), `${prefix} 1`)}
        {renderPointSelect(b, (v) => onChange([a, v, c, d]), `${prefix} 2`)}
        {renderPointSelect(c, (v) => onChange([a, b, v, d]), `${prefix} 3`)}
        {renderPointSelect(d, (v) => onChange([a, b, c, v]), `${prefix} 4`)}
      </div>
    );
  }

  function renderSubModePills<T extends string>(
    options: Array<{ id: T; label: string }>,
    current: T,
    onChange: (next: T) => void
  ) {
    return (
      <div className="flex flex-wrap gap-1.5">
        {options.map((opt) => {
          const active = opt.id === current;
          return (
            <button
              key={opt.id}
              type="button"
              aria-pressed={active}
              onClick={() => {
                setFormError(null);
                onChange(opt.id);
              }}
              className={`khmer-safe min-h-[36px] rounded-lg border px-2.5 text-xs font-semibold transition-colors ${
                active
                  ? "border-[#0075ff] bg-[#0075ff]/10 text-[#0075ff] dark:border-[#ffffff] dark:bg-[#ffffff]/10 dark:text-[#ffffff]"
                  : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>
    );
  }

  function handleConfirm() {
    setFormError(null);
    if (dimension === 2 && is3DOnlyVectorKind(kind)) {
      setFormError(t.vec3dOnlyHint);
      return;
    }

    if (kind === "point_vector") {
      const cleaned: Array<[string, string]> = (
        pairs.length > 0 ? pairs : [[p0, p1] as [string, string]]
      ).map(([a, b]) => [pickPoint(a, pointLabels, 0), pickPoint(b, pointLabels, 1)]);
      onSave({ kind: "point_vector", pairs: cleaned });
      return;
    }

    if (kind === "magnitude") {
      const [a, b] = [
        pickPoint(singlePair[0], pointLabels, 0),
        pickPoint(singlePair[1], pointLabels, 1),
      ];
      onSave({ kind: "magnitude", from_pt: a, to_pt: b });
      return;
    }

    if (kind === "midpoint") {
      const [a, b] = [
        pickPoint(singlePair[0], pointLabels, 0),
        pickPoint(singlePair[1], pointLabels, 1),
      ];
      onSave({ kind: "midpoint", from_pt: a, to_pt: b, label: "I" });
      return;
    }

    if (kind === "linear_combination") {
      const terms = lcTerms.map((tm) => ({
        coeff: tm.coeff.trim() || "1",
        vec: `${pickPoint(tm.from, pointLabels, 0)}${pickPoint(tm.to, pointLabels, 1)}`,
      }));
      onSave({ kind: "linear_combination", terms });
      return;
    }

    if (kind === "dot" || kind === "orthogonal" || kind === "angle" || kind === "cross") {
      const u = `${pickPoint(vecPair1[0], pointLabels, 0)}${pickPoint(vecPair1[1], pointLabels, 1)}`;
      const v = `${pickPoint(vecPair2[0], pointLabels, 0)}${pickPoint(vecPair2[1], pointLabels, 2)}`;
      onSave({ kind, u, v });
      return;
    }

    if (kind === "right_triangle") {
      const verts: [string, string, string] = [
        pickPoint(triplePts[0], pointLabels, 0),
        pickPoint(triplePts[1], pointLabels, 1),
        pickPoint(triplePts[2], pointLabels, 2),
      ];
      const safeAt =
        atVertex === "auto"
          ? null
          : verts.includes(atVertex)
            ? atVertex
            : null;
      onSave({ kind: "right_triangle", points: verts, at_vertex: safeAt });
      return;
    }

    if (kind === "collinear" || kind === "triangle_area" || kind === "parallelogram_area") {
      const verts: [string, string, string] = [
        pickPoint(triplePts[0], pointLabels, 0),
        pickPoint(triplePts[1], pointLabels, 1),
        pickPoint(triplePts[2], pointLabels, 2),
      ];
      onSave({ kind, points: verts });
      return;
    }

    if (kind === "parallelogram_vertex") {
      const verts: [string, string, string] = [
        pickPoint(triplePts[0], pointLabels, 0),
        pickPoint(triplePts[1], pointLabels, 1),
        pickPoint(triplePts[2], pointLabels, 2),
      ];
      onSave({
        kind: "parallelogram_vertex",
        points: verts,
        label: initialOp?.label || nextUnusedLetter(pointLabels),
      });
      return;
    }

    if (kind === "plane_equation") {
      if (planeMode === "three_points") {
        const verts: [string, string, string] = [
          pickPoint(triplePts[0], pointLabels, 0),
          pickPoint(triplePts[1], pointLabels, 1),
          pickPoint(triplePts[2], pointLabels, 2),
        ];
        onSave({ kind: "plane_equation", points: verts, label: "P" });
        return;
      }
      const pt = pickPoint(planePoint, pointLabels, 0);
      if (planeMode === "point_normal") {
        const vals = planeNormal.map((s) => s.trim());
        if (vals.some((v) => !v)) {
          setFormError(t.vecInvalidCoordError);
          return;
        }
        onSave({ kind: "plane_equation", point: pt, normal: vals, label: "P" });
        return;
      }
      const perp = `${pickPoint(planePerpPair[0], pointLabels, 0)}${pickPoint(planePerpPair[1], pointLabels, 1)}`;
      onSave({ kind: "plane_equation", point: pt, vec: perp, label: "P" });
      return;
    }

    if (kind === "line_equation") {
      if (lineMode === "two_points") {
        onSave({
          kind: "line_equation",
          from_pt: pickPoint(lineTwoPts[0], pointLabels, 0),
          to_pt: pickPoint(lineTwoPts[1], pointLabels, 1),
          label: "d",
        });
        return;
      }
      const pt = pickPoint(linePoint, pointLabels, 0);
      if (lineMode === "point_dir") {
        const dirSlice = (dimension === 3 ? lineDir : [lineDir[0], lineDir[1]]).map((s) =>
          s.trim()
        );
        if (dirSlice.some((v) => !v)) {
          setFormError(t.vecInvalidCoordError);
          return;
        }
        onSave({ kind: "line_equation", point: pt, direction: dirSlice, label: "d" });
        return;
      }
      const vRef = `${pickPoint(lineVecPair[0], pointLabels, 0)}${pickPoint(lineVecPair[1], pointLabels, 1)}`;
      onSave({ kind: "line_equation", point: pt, vec: vRef, label: "d" });
      return;
    }

    if (kind === "point_to_plane_distance") {
      const pt = pickPoint(distPoint, pointLabels, pointLabels.length > 3 ? 3 : 0);
      if (distMode === "coeffs") {
        const vals = distCoeffs.map((s) => s.trim());
        if (vals.some((v) => !v)) {
          setFormError(t.vecInvalidCoordError);
          return;
        }
        onSave({
          kind: "point_to_plane_distance",
          point: pt,
          plane_coeffs: vals,
          label: "P",
        });
        return;
      }
      const verts: [string, string, string] = [
        pickPoint(distPlanePts[0], pointLabels, 0),
        pickPoint(distPlanePts[1], pointLabels, 1),
        pickPoint(distPlanePts[2], pointLabels, 2),
      ];
      onSave({
        kind: "point_to_plane_distance",
        point: pt,
        points: verts,
        label: verts.join(""),
      });
      return;
    }

    if (kind === "sphere_equation") {
      if (sphereMode === "center_radius") {
        const rad = sphereRadius.trim();
        if (!rad) {
          setFormError(t.vecInvalidCoordError);
          return;
        }
        onSave({
          kind: "sphere_equation",
          center: pickPoint(sphereCenter, pointLabels, 0),
          radius: rad,
          label: "S",
        });
        return;
      }
      if (sphereMode === "center_point") {
        onSave({
          kind: "sphere_equation",
          center: pickPoint(sphereCenter, pointLabels, 0),
          surface_point: pickPoint(sphereSurfPt, pointLabels, 1),
          label: "S",
        });
        return;
      }
      onSave({
        kind: "sphere_equation",
        diameter: [
          pickPoint(sphereDiameter[0], pointLabels, 0),
          pickPoint(sphereDiameter[1], pointLabels, 1),
        ],
        label: "S",
      });
      return;
    }

    if (kind === "triangle_type") {
      const verts: [string, string, string] = [
        pickPoint(triplePts[0], pointLabels, 0),
        pickPoint(triplePts[1], pointLabels, 1),
        pickPoint(triplePts[2], pointLabels, 2),
      ];
      onSave({
        kind: "triangle_type",
        points: verts,
        expected: triExpected as VectorExpectedShape,
      });
      return;
    }

    if (kind === "coplanar" || kind === "tetrahedron_volume") {
      const verts: [string, string, string, string] = [
        pickPoint(quadPts[0], pointLabels, 0),
        pickPoint(quadPts[1], pointLabels, 1),
        pickPoint(quadPts[2], pointLabels, 2),
        pickPoint(quadPts[3], pointLabels, 3),
      ];
      onSave({ kind, points: verts });
      return;
    }

    if (kind === "quadrilateral_type") {
      const verts: [string, string, string, string] = [
        pickPoint(quadPts[0], pointLabels, 0),
        pickPoint(quadPts[1], pointLabels, 1),
        pickPoint(quadPts[2], pointLabels, 2),
        pickPoint(quadPts[3], pointLabels, 3),
      ];
      onSave({
        kind: "quadrilateral_type",
        points: verts,
        expected: quadExpected as VectorExpectedShape,
      });
    }
  }

  const safeRtVerts: [string, string, string] = [
    pickPoint(triplePts[0], pointLabels, 0),
    pickPoint(triplePts[1], pointLabels, 1),
    pickPoint(triplePts[2], pointLabels, 2),
  ];

  // Keep reference to p3 to avoid unused variable warning when pointLabels has 4+ points
  void p3;

  return (
    <>
      {/* 4 Compact Horizontal Category Tabs */}
      <div
        role="tablist"
        aria-label="Vector operation categories"
        className="flex shrink-0 items-center gap-1 overflow-x-auto border-b border-[var(--fh-border)] bg-[var(--fh-surface)] px-3.5 no-scrollbar"
      >
        {categories.map((cat) => {
          const active = cat.id === activeCategory;
          return (
            <button
              key={cat.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => handleSelectCategory(cat.id)}
              className={`khmer-safe relative min-h-[44px] shrink-0 whitespace-nowrap px-3 text-xs font-bold transition-colors ${
                active
                  ? "text-[#0075ff] dark:text-[#ffffff]"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              <span>{cat.label}</span>
              {active && (
                <span
                  aria-hidden="true"
                  className="absolute right-1.5 bottom-0 left-1.5 h-[2px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
                />
              )}
            </button>
          );
        })}
      </div>

      {/* Scrollable Sheet Body */}
      <div className="flex-1 overflow-y-auto overscroll-contain [contain:layout_paint] px-4 py-3.5 fh-scrollbar">
        {/* Operation Selector Pills for Active Category */}
        <div className="flex flex-wrap gap-1.5">
          {categoryOps.map((opKind) => {
            const active = opKind === kind;
            return (
              <button
                key={opKind}
                type="button"
                aria-pressed={active}
                onClick={() => {
                  setKind(opKind);
                  setFormError(null);
                }}
                className={`khmer-safe min-h-[40px] rounded-xl border px-3 text-xs font-semibold transition-colors ${
                  active
                    ? "border-[#0075ff] bg-[#0075ff] text-[#ffffff] dark:border-[#ffffff] dark:bg-[#ffffff] dark:text-[#000000]"
                    : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                }`}
              >
                {t.vecOpLabels[opKind]}
              </button>
            );
          })}
        </div>

        {dimension === 2 &&
          (activeCategory === "products" || activeCategory === "space") && (
            <p className="khmer-safe mt-2 text-[11px] text-[var(--fh-muted)]">
              {t.vec3dOnlyHint}:{" "}
              {activeCategory === "products"
                ? t.vecOpLabels.cross
                : `${t.vecOpLabels.plane_equation}, ${t.vecOpLabels.point_to_plane_distance}, ${t.vecOpLabels.sphere_equation}, ${t.vecOpLabels.coplanar}, ${t.vecOpLabels.tetrahedron_volume}`}
            </p>
          )}

        {/* Operation Parameter Panel */}
        <div className="mt-4 border-t border-[var(--fh-border)] pt-3.5">
          {/* 1. Vector Components (multi-pair) */}
          {kind === "point_vector" && (
            <div className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                  {t.vecOpLabels.point_vector}
                </span>
                <button
                  type="button"
                  onClick={() =>
                    setPairs((prev) => [...prev.slice(0, 11), [p0, p1]])
                  }
                  className="khmer-safe min-h-[36px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 text-xs font-bold text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                >
                  {t.vecAddPairButton}
                </button>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {pairs.map((pair, idx) => (
                  <div
                    key={idx}
                    className="inline-flex items-center gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-1"
                  >
                    {renderPairPicker(
                      pair,
                      (next) =>
                        setPairs((prev) =>
                          prev.map((item, i) => (i === idx ? next : item))
                        ),
                      `Vector ${idx + 1}`
                    )}
                    {pairs.length > 1 && (
                      <button
                        type="button"
                        onClick={() =>
                          setPairs((prev) => prev.filter((_, i) => i !== idx))
                        }
                        aria-label="Remove pair"
                        className="flex h-8 w-7 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] hover:text-red-600"
                      >
                        ×
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 2. Magnitude / 3. Midpoint */}
          {(kind === "magnitude" || kind === "midpoint") && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                {t.vecOpLabels[kind]}
              </span>
              {renderPairPicker(singlePair, setSinglePair, t.vecOpLabels[kind])}
            </div>
          )}

          {/* 4. Linear Combination */}
          {kind === "linear_combination" && (
            <div className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                  {t.vecOpLabels.linear_combination}
                </span>
                <button
                  type="button"
                  onClick={() =>
                    setLcTerms((prev) => [
                      ...prev.slice(0, 5),
                      { coeff: "1", from: p0, to: p1 },
                    ])
                  }
                  className="khmer-safe min-h-[36px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 text-xs font-bold text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                >
                  {t.vecAddTermButton}
                </button>
              </div>
              <div className="flex flex-col gap-2">
                {lcTerms.map((term, idx) => (
                  <div key={idx} className="flex items-center gap-1.5">
                    <input
                      type="text"
                      value={term.coeff}
                      onChange={(e) =>
                        setLcTerms((prev) =>
                          prev.map((item, i) =>
                            i === idx ? { ...item, coeff: e.target.value } : item
                          )
                        )
                      }
                      placeholder={t.vecCoeffPlaceholder}
                      aria-label={`Term ${idx + 1} coefficient`}
                      className="min-h-[40px] w-16 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 text-center font-mono text-xs text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                    />
                    <span className="text-xs font-bold text-[var(--fh-muted)]">
                      ×
                    </span>
                    {renderPairPicker(
                      [term.from, term.to],
                      ([a, b]) =>
                        setLcTerms((prev) =>
                          prev.map((item, i) =>
                            i === idx ? { ...item, from: a, to: b } : item
                          )
                        ),
                      `Term ${idx + 1}`
                    )}
                    {lcTerms.length > 1 && (
                      <button
                        type="button"
                        onClick={() =>
                          setLcTerms((prev) => prev.filter((_, i) => i !== idx))
                        }
                        aria-label="Remove term"
                        className="flex h-8 w-7 items-center justify-center rounded-lg text-xs text-[var(--fh-muted)] hover:text-red-600"
                      >
                        ×
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 5–8. Dot / Orthogonal / Angle / 3D Cross */}
          {(kind === "dot" ||
            kind === "orthogonal" ||
            kind === "angle" ||
            kind === "cross") && (
            <div className="flex flex-col gap-2">
              <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                {t.vecOpLabels[kind]}
              </span>
              <div className="flex flex-wrap items-center gap-2">
                {renderPairPicker(vecPair1, setVecPair1, t.vecVector1Label)}
                <span className="text-sm font-bold text-[var(--fh-muted)]">
                  {kind === "dot"
                    ? "·"
                    : kind === "orthogonal"
                      ? "⊥"
                      : kind === "cross"
                        ? "×"
                        : ","}
                </span>
                {renderPairPicker(vecPair2, setVecPair2, t.vecVector2Label)}
              </div>
            </div>
          )}

          {/* 9. Right Triangle Proof */}
          {kind === "right_triangle" && (
            <div className="flex flex-col gap-2.5">
              <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                {t.vecOpLabels.right_triangle}
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-[var(--fh-muted)]">
                  △
                </span>
                {renderTriplePicker(safeRtVerts, setTriplePts, "Triangle vertex")}
                <span className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
                  {t.vecAtVertexLabel}
                </span>
                <select
                  value={
                    atVertex === "auto" || !safeRtVerts.includes(atVertex)
                      ? "auto"
                      : atVertex
                  }
                  onChange={(e) => {
                    setFormError(null);
                    setAtVertex(e.target.value);
                  }}
                  aria-label={t.vecAtVertexLabel}
                  className="khmer-safe min-h-[40px] rounded-lg border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2.5 text-xs font-bold text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                >
                  <option value="auto">{t.vecShapeAuto}</option>
                  {Array.from(new Set(safeRtVerts)).map((lbl) => (
                    <option key={lbl} value={lbl}>
                      {lbl}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {/* 10–13. Collinear / Triangle Area / Parallelogram Area / 4th Vertex */}
          {(kind === "collinear" ||
            kind === "triangle_area" ||
            kind === "parallelogram_area" ||
            kind === "parallelogram_vertex") && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                {t.vecOpLabels[kind]}
              </span>
              {renderTriplePicker(triplePts, setTriplePts, t.vecPointsLabel)}
            </div>
          )}

          {/* 14. Plane Equation (3D) */}
          {kind === "plane_equation" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "three_points", label: t.vecPlaneMode3Pts },
                  { id: "point_normal", label: t.vecPlaneModePointNormal },
                  { id: "point_vec", label: t.vecPlaneModePointPerpVec },
                ],
                planeMode,
                setPlaneMode
              )}
              {planeMode === "three_points" && (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                    {t.vecPointsLabel}
                  </span>
                  {renderTriplePicker(triplePts, setTriplePts, "Plane point")}
                </div>
              )}
              {planeMode === "point_normal" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecPointLabel}
                    </span>
                    {renderPointSelect(planePoint, setPlanePoint, t.vecPointLabel)}
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecNormalVectorLabel}
                    </span>
                    <div className="grid grid-cols-3 gap-2">
                      {(["a", "b", "c"] as const).map((axis, idx) => (
                        <input
                          key={axis}
                          type="text"
                          value={planeNormal[idx]}
                          onChange={(e) => {
                            const next: [string, string, string] = [...planeNormal];
                            next[idx] = e.target.value;
                            setPlaneNormal(next);
                          }}
                          aria-label={`Normal ${axis}`}
                          placeholder={(["1", "-2", "1"] as const)[idx]}
                          className="min-h-[40px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      ))}
                    </div>
                  </div>
                </div>
              )}
              {planeMode === "point_vec" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecPointLabel}
                    </span>
                    {renderPointSelect(planePoint, setPlanePoint, t.vecPointLabel)}
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      ⊥ {t.vecVectorLabel}
                    </span>
                    {renderPairPicker(planePerpPair, setPlanePerpPair, "Normal vector")}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* 15. Line Equation (3D / 2D) */}
          {kind === "line_equation" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "two_points", label: t.vecLineMode2Pts },
                  { id: "point_dir", label: t.vecLineModePointDir },
                  { id: "point_vec", label: t.vecLineModePointVec },
                ],
                lineMode,
                setLineMode
              )}
              {lineMode === "two_points" && (
                <div className="flex items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                    {t.vecPointsLabel}
                  </span>
                  {renderPairPicker(lineTwoPts, setLineTwoPts, "Line points")}
                </div>
              )}
              {lineMode === "point_dir" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecPointLabel}
                    </span>
                    {renderPointSelect(linePoint, setLinePoint, t.vecPointLabel)}
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecDirectionVectorLabel}
                    </span>
                    <div
                      className={`grid gap-2 ${
                        dimension === 3 ? "grid-cols-3" : "grid-cols-2"
                      }`}
                    >
                      {(dimension === 3 ? (["a", "b", "c"] as const) : (["a", "b"] as const)).map(
                        (axis, idx) => (
                          <input
                            key={axis}
                            type="text"
                            value={lineDir[idx]}
                            onChange={(e) => {
                              const next: [string, string, string] = [...lineDir];
                              next[idx] = e.target.value;
                              setLineDir(next);
                            }}
                            aria-label={`Direction ${axis}`}
                            placeholder={(["1", "2", "-1"] as const)[idx]}
                            className="min-h-[40px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                          />
                        )
                      )}
                    </div>
                  </div>
                </div>
              )}
              {lineMode === "point_vec" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecPointLabel}
                    </span>
                    {renderPointSelect(linePoint, setLinePoint, t.vecPointLabel)}
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecDirectionVectorLabel}
                    </span>
                    {renderPairPicker(lineVecPair, setLineVecPair, "Direction vector")}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* 16. Point-to-Plane Distance (3D) */}
          {kind === "point_to_plane_distance" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "coeffs", label: t.vecDistModeCoeffs },
                  { id: "three_points", label: t.vecDistMode3Pts },
                ],
                distMode,
                setDistMode
              )}
              <div className="flex items-center justify-between gap-2">
                <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                  {t.vecPointLabel}
                </span>
                {renderPointSelect(distPoint, setDistPoint, "Target point")}
              </div>
              {distMode === "coeffs" ? (
                <div className="flex flex-col gap-1.5">
                  <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                    {t.vecPlaneCoeffsLabel}
                  </span>
                  <div className="grid grid-cols-4 gap-1.5">
                    {(["a", "b", "c", "d"] as const).map((axis, idx) => (
                      <div key={axis} className="flex flex-col items-center gap-0.5">
                        <span className="text-[11px] font-semibold text-[var(--fh-muted)]">
                          {axis}
                        </span>
                        <input
                          type="text"
                          value={distCoeffs[idx]}
                          onChange={(e) => {
                            const next: [string, string, string, string] = [...distCoeffs];
                            next[idx] = e.target.value;
                            setDistCoeffs(next);
                          }}
                          aria-label={`Plane coefficient ${axis}`}
                          placeholder={(["3", "-1", "-2", "-1"] as const)[idx]}
                          className="min-h-[40px] w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-1.5 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                    {t.vecPointsLabel}
                  </span>
                  {renderTriplePicker(distPlanePts, setDistPlanePts, "Plane point")}
                </div>
              )}
            </div>
          )}

          {/* 17. Sphere Equation (3D) */}
          {kind === "sphere_equation" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "center_radius", label: t.vecSphereModeCenterRadius },
                  { id: "center_point", label: t.vecSphereModeCenterPoint },
                  { id: "diameter", label: t.vecSphereModeDiameter },
                ],
                sphereMode,
                setSphereMode
              )}
              {sphereMode === "center_radius" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecCenterLabel}
                    </span>
                    {renderPointSelect(sphereCenter, setSphereCenter, t.vecCenterLabel)}
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecRadiusLabel}
                    </span>
                    <input
                      type="text"
                      value={sphereRadius}
                      onChange={(e) => setSphereRadius(e.target.value)}
                      aria-label={t.vecRadiusLabel}
                      placeholder="3"
                      className="min-h-[40px] w-24 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2 text-center font-mono text-sm text-[var(--fh-text)] focus:border-[#0075ff] focus:outline-none dark:focus:border-[#ffffff]"
                    />
                  </div>
                </div>
              )}
              {sphereMode === "center_point" && (
                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecCenterLabel}
                    </span>
                    {renderPointSelect(sphereCenter, setSphereCenter, t.vecCenterLabel)}
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                      {t.vecSurfacePointLabel}
                    </span>
                    {renderPointSelect(sphereSurfPt, setSphereSurfPt, t.vecSurfacePointLabel)}
                  </div>
                </div>
              )}
              {sphereMode === "diameter" && (
                <div className="flex items-center justify-between gap-2">
                  <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                    {t.vecDiameterLabel}
                  </span>
                  {renderPairPicker(sphereDiameter, setSphereDiameter, t.vecDiameterLabel)}
                </div>
              )}
            </div>
          )}

          {/* 18. Triangle Type (2D / 3D) */}
          {kind === "triangle_type" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "equilateral", label: t.vecTriEquilateral },
                  { id: "isosceles", label: t.vecTriIsosceles },
                  { id: "right_isosceles", label: t.vecTriRightIsosceles },
                  { id: "auto", label: t.vecShapeAuto },
                ],
                triExpected,
                setTriExpected
              )}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                  △ {t.vecPointsLabel}
                </span>
                {renderTriplePicker(triplePts, setTriplePts, "Triangle vertex")}
              </div>
            </div>
          )}

          {/* 19–20. Coplanar & Tetrahedron Volume (3D) */}
          {(kind === "coplanar" || kind === "tetrahedron_volume") && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
                {t.vecOpLabels[kind]}
              </span>
              {renderQuadPicker(quadPts, setQuadPts, t.vecPointsLabel)}
            </div>
          )}

          {/* 21. Quadrilateral Type (2D / 3D) */}
          {kind === "quadrilateral_type" && (
            <div className="flex flex-col gap-3">
              {renderSubModePills(
                [
                  { id: "auto", label: t.vecShapeAuto },
                  { id: "parallelogram", label: t.vecQuadParallelogram },
                  { id: "rectangle", label: t.vecQuadRectangle },
                  { id: "rhombus", label: t.vecQuadRhombus },
                  { id: "square", label: t.vecQuadSquare },
                ],
                quadExpected,
                setQuadExpected
              )}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
                  {t.vecPointsLabel} (A, B, C, D)
                </span>
                {renderQuadPicker(quadPts, setQuadPts, "Quadrilateral vertex")}
              </div>
            </div>
          )}

          {formError && (
            <p
              role="alert"
              className="khmer-safe mt-3 text-xs font-semibold text-red-600 dark:text-red-400"
            >
              {formError}
            </p>
          )}
        </div>
      </div>

      {/* Sheet Footer Actions */}
      <div className="flex shrink-0 items-center gap-2 border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-3">
        <button
          type="button"
          onClick={onCancel}
          className="khmer-safe flex min-h-[44px] flex-1 items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-4 text-xs font-bold text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
        >
          {t.vecSheetCancelButton}
        </button>
        <button
          type="button"
          onClick={handleConfirm}
          className="khmer-safe flex min-h-[44px] flex-[2] items-center justify-center rounded-xl bg-[#0075ff] px-4 text-xs font-bold text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] dark:bg-[#F4F4F5] dark:text-[#09090B]"
        >
          {isEditing ? t.vecSheetSaveButton : t.vecSheetAddConfirmButton}
        </button>
      </div>
    </>
  );
}

/**
 * Smooth 60fps Bottom Sheet (< lg) / Side Sheet (>= lg) for choosing & editing
 * any of the 17 Grade 12 Vector & Space Geometry operations.
 * Mirrors FormulaDrawer's GPU discipline: translate3d, bg-black/45 (zero backdrop-blur),
 * persistent mount after first open, and zero-re-render ref-based drag dismiss.
 */
export function VectorOperationSheet({
  isOpen,
  sessionKey,
  language,
  dimension,
  pointLabels,
  initialOp,
  onClose,
  onSave,
}: VectorOperationSheetProps) {
  const t = UI_STRINGS[language];
  const [hasMountedOnce, setHasMountedOnce] = useState(false);
  const [isVisible, setIsVisible] = useState(false);
  const [isAnimating, setIsAnimating] = useState(false);

  const sheetRef = useRef<HTMLDivElement | null>(null);
  const backdropRef = useRef<HTMLButtonElement | null>(null);
  const dragStartYRef = useRef<number | null>(null);
  const dragStartTimeRef = useRef<number>(0);

  const triggerClose = useCallback(() => {
    setIsAnimating(true);
    setIsVisible(false);
    onClose();
  }, [onClose]);

  useEffect(() => {
    let raf1: number | null = null;
    let raf2: number | null = null;
    let settleTimer: number | null = null;

    if (isOpen) {
      raf1 = window.requestAnimationFrame(() => {
        setHasMountedOnce(true);
        setIsAnimating(true);
        raf2 = window.requestAnimationFrame(() => {
          setIsVisible(true);
        });
      });
      settleTimer = window.setTimeout(() => {
        setIsAnimating(false);
      }, 320);
    } else if (hasMountedOnce) {
      raf1 = window.requestAnimationFrame(() => {
        setIsAnimating(true);
        setIsVisible(false);
      });
      settleTimer = window.setTimeout(() => {
        setIsAnimating(false);
      }, 300);
    }

    return () => {
      if (raf1 !== null) window.cancelAnimationFrame(raf1);
      if (raf2 !== null) window.cancelAnimationFrame(raf2);
      if (settleTimer !== null) window.clearTimeout(settleTimer);
    };
  }, [isOpen, hasMountedOnce]);

  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        triggerClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen, triggerClose]);

  function handlePointerDown(event: ReactPointerEvent<HTMLDivElement>) {
    if (typeof window !== "undefined" && window.innerWidth >= 1024) return;
    if (event.pointerType === "mouse" && event.button !== 0) return;
    const target = event.target as HTMLElement | null;
    if (target?.closest("button, input, select, a")) return;

    dragStartYRef.current = event.clientY;
    dragStartTimeRef.current = performance.now();

    sheetRef.current?.classList.add("fh-sheet-dragging");
    backdropRef.current?.classList.add("fh-backdrop-dragging");

    try {
      event.currentTarget.setPointerCapture(event.pointerId);
    } catch {
      // Ignore if pointer capture is unavailable
    }
  }

  function handlePointerMove(event: ReactPointerEvent<HTMLDivElement>) {
    if (dragStartYRef.current === null) return;
    const deltaY = Math.max(0, event.clientY - dragStartYRef.current);

    if (sheetRef.current) {
      sheetRef.current.style.transform =
        deltaY > 0 ? `translate3d(0, ${deltaY}px, 0)` : "";
    }
    if (backdropRef.current) {
      backdropRef.current.style.opacity =
        deltaY > 0 ? String(Math.max(0.12, 1 - deltaY / 320)) : "";
    }
  }

  function handlePointerEnd(event: ReactPointerEvent<HTMLDivElement>) {
    if (dragStartYRef.current === null) return;
    const finalDelta = Math.max(0, event.clientY - dragStartYRef.current);
    const elapsedMs = Math.max(1, performance.now() - dragStartTimeRef.current);
    const velocityY = finalDelta / elapsedMs;

    dragStartYRef.current = null;

    try {
      if (event.currentTarget.hasPointerCapture(event.pointerId)) {
        event.currentTarget.releasePointerCapture(event.pointerId);
      }
    } catch {
      // Ignore release errors
    }

    const shouldDismiss =
      finalDelta > 95 || (velocityY > 0.55 && finalDelta > 35);

    const sheetEl = sheetRef.current;
    const backdropEl = backdropRef.current;

    if (shouldDismiss) {
      sheetEl?.classList.remove("fh-sheet-dragging", "fh-sheet-open");
      backdropEl?.classList.remove("fh-backdrop-dragging", "fh-backdrop-open");
      if (sheetEl) sheetEl.style.transform = "";
      if (backdropEl) backdropEl.style.opacity = "";
      triggerClose();
      return;
    }

    sheetEl?.classList.remove("fh-sheet-dragging");
    backdropEl?.classList.remove("fh-backdrop-dragging");
    if (sheetEl) sheetEl.style.transform = "";
    if (backdropEl) backdropEl.style.opacity = "";
  }

  const isMounted = isOpen || hasMountedOnce;
  if (!isMounted) return null;

  const isClosedIdle = !isVisible && !isAnimating;
  const shouldUseWillChange = isVisible || isAnimating;
  const sheetTitle = initialOp ? t.vecSheetTitleEdit : t.vecSheetTitleAdd;

  return (
    <div
      aria-hidden={!isVisible}
      className={`fixed inset-0 z-50 flex items-end justify-center lg:items-stretch lg:justify-end ${
        isVisible ? "pointer-events-auto" : "pointer-events-none"
      } ${isClosedIdle ? "invisible" : "visible"}`}
      role="dialog"
      aria-modal={isVisible}
      aria-label={sheetTitle}
    >
      {/* Flat Translucent Scrim (zero backdrop-blur for 60fps GPU motion) */}
      <button
        ref={backdropRef}
        type="button"
        tabIndex={isVisible ? 0 : -1}
        aria-label={t.formulaCloseLabel}
        onClick={triggerClose}
        className={`fh-backdrop fixed inset-0 bg-black/45 lg:bg-black/50 ${
          isVisible ? "fh-backdrop-open" : ""
        }`}
      />

      {/* GPU-Accelerated Sheet Panel */}
      <div
        ref={sheetRef}
        className={`fh-sheet relative z-10 flex h-[min(78dvh,560px)] w-full max-w-full flex-col overflow-hidden rounded-t-2xl border-t border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-text)] lg:h-full lg:w-[440px] lg:rounded-none lg:border-t-0 lg:border-l ${
          isVisible ? "fh-sheet-open" : ""
        } ${shouldUseWillChange ? "will-change-transform" : ""}`}
      >
        {/* Drag Handle + Sheet Header */}
        <div
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerEnd}
          onPointerCancel={handlePointerEnd}
          className="shrink-0 bg-[var(--fh-surface)]"
        >
          <div className="flex cursor-grab justify-center pt-2.5 pb-1.5 touch-none active:cursor-grabbing lg:hidden">
            <span
              aria-hidden="true"
              className="h-1 w-10 rounded-full bg-[var(--fh-border)]"
            />
          </div>

          <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] px-4 py-2">
            <h2 className="khmer-safe text-base font-bold text-[var(--fh-text)]">
              {sheetTitle}
            </h2>
            <button
              type="button"
              onClick={triggerClose}
              aria-label={t.formulaCloseLabel}
              className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)] active:scale-95 sm:min-h-[36px] sm:min-w-[36px]"
            >
              <svg
                className="h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M18 6 6 18" />
                <path d="m6 6 12 12" />
              </svg>
            </button>
          </div>
        </div>

        <VectorSheetForm
          key={sessionKey}
          language={language}
          dimension={dimension}
          pointLabels={pointLabels}
          initialOp={initialOp}
          onSave={(op) => {
            onSave(op);
            triggerClose();
          }}
          onCancel={triggerClose}
        />
      </div>
    </div>
  );
}
