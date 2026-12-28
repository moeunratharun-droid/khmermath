import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  buildVectorSolveRequest,
  createEmptyDefaultPoints,
  detectOcrDimension,
  is3DOnlyVectorKind,
  mapOcrResponseToVectorState,
  normalizeVectorHistorySnapshot,
  resolveLineCartesianFallback,
} from "../src/lib/vector3d.ts";
import {
  loadSolveHistory,
  prependHistoryEntry,
  saveSolveHistory,
} from "../src/lib/solveHistory.ts";

function makeMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, v),
    removeItem: (k) => map.delete(k),
  };
}

describe("vector3d payload serialization", () => {
  it("serializes 3D requests with explicit dimension='3d' and additive 3D fields", () => {
    const built = buildVectorSolveRequest({
      dimension: 3,
      points: [
        { label: "A", x: "1", y: "0", z: "2" },
        { label: "B", x: "2", y: "2", z: "0" },
        { label: "C", x: "3", y: "-1", z: "1" },
        { label: "D", x: "0", y: "1", z: "3" },
      ],
      tasks: [
        { id: "t1", op: { kind: "unit_vector", from_pt: "A", to_pt: "B" } },
        { id: "t2", op: { kind: "scalar_triple_product", u: "AB", v: "AC", w: "AD" } },
        {
          id: "t3",
          op: {
            kind: "point_to_line_distance",
            point: "D",
            line_point: "A",
            direction: ["1", "0", "-2"],
            label: "d",
          },
        },
        {
          id: "t4",
          op: {
            kind: "line_plane_intersection",
            line_point: "A",
            direction: ["2", "-1", "1"],
            plane_coeffs: ["1", "1", "1", "-6"],
            label: "d",
            plane2_label: "P",
          },
        },
      ],
    });

    assert.equal(built.ok, true);
    if (!built.ok) return;
    assert.equal(built.request.dimension, "3d");
    assert.deepEqual(built.request.points.A, ["1", "0", "2"]);
    assert.equal(built.request.operations.length, 4);
    assert.equal(built.request.operations[1].w, "AD");
    assert.equal(built.request.operations[2].line_point, "A");
    assert.deepEqual(built.request.operations[2].direction, ["1", "0", "-2"]);
    assert.equal(built.request.operations[3].plane2_label, "P");
  });

  it("allows equation-only 3D plane_relation / parallel_planes_distance even with empty point rows", () => {
    const built = buildVectorSolveRequest({
      dimension: 3,
      points: createEmptyDefaultPoints(),
      tasks: [
        {
          id: "p1",
          op: {
            kind: "plane_relation",
            plane_coeffs: ["2", "-1", "2", "-3"],
            plane2_coeffs: ["4", "-2", "4", "5"],
            label: "P",
            plane2_label: "Q",
          },
        },
        {
          id: "p2",
          op: {
            kind: "parallel_planes_distance",
            plane_coeffs: ["2", "-1", "2", "-3"],
            plane2_coeffs: ["4", "-2", "4", "12"],
            label: "P",
            plane2_label: "Q",
          },
        },
      ],
    });

    assert.equal(built.ok, true);
    if (!built.ok) return;
    assert.equal(built.request.dimension, "3d");
    assert.deepEqual(built.request.points, {});
    assert.equal(built.request.operations.length, 2);
    assert.deepEqual(built.request.operations[0].plane2_coeffs, ["4", "-2", "4", "5"]);
  });

  it("preserves 2D backward compatibility and strips 3D-only ops in 2D mode", () => {
    assert.equal(is3DOnlyVectorKind("unit_vector"), false);
    assert.equal(is3DOnlyVectorKind("plane_relation"), true);
    assert.equal(is3DOnlyVectorKind("line_plane_intersection"), true);

    const built = buildVectorSolveRequest({
      dimension: 2,
      points: [
        { label: "A", x: "1", y: "2", z: "" },
        { label: "B", x: "4", y: "6", z: "" },
      ],
      tasks: [
        { id: "t1", op: { kind: "magnitude", from_pt: "A", to_pt: "B" } },
        { id: "t2", op: { kind: "cross", u: "AB", v: "AB" } },
      ],
    });

    assert.equal(built.ok, true);
    if (!built.ok) return;
    assert.equal(built.request.dimension, "2d");
    assert.deepEqual(built.request.points, { A: ["1", "2"], B: ["4", "6"] });
    assert.equal(built.request.operations.length, 1);
    assert.equal(built.request.operations[0].kind, "magnitude");
  });
});

describe("vector3d OCR auto-mode switching and state mapping", () => {
  it("auto-switches to 3D mode when OCR detects 3D coordinates or 3D plane/line tasks", () => {
    let seq = 0;
    const makeId = () => `ocr-${++seq}`;

    const ocr3d = {
      status: "ok",
      dimension: 3,
      points: [
        { label: "A", x: "1", y: "-2", z: "0" },
        { label: "M", x: "3", y: "4", z: "-5" },
      ],
      tasks: [
        {
          kind: "line_plane_intersection",
          line_point: "A",
          direction: ["2", "-1", "1"],
          plane_coeffs: ["1", "1", "1", "-6"],
          label: "d",
          plane2_label: "P",
        },
      ],
      unsupported_questions: [],
      warnings_km: ["សូមពិនិត្យសញ្ញា (-) ឡើងវិញ"],
      warnings_en: ["Please verify minus signs"],
    };

    assert.equal(detectOcrDimension(ocr3d), 3);
    const mapped = mapOcrResponseToVectorState(ocr3d, makeId);
    assert.equal(mapped.dimension, 3);
    assert.equal(mapped.points.length, 2);
    assert.equal(mapped.points[1].z, "-5");
    assert.equal(mapped.tasks[0].op.kind, "line_plane_intersection");
    assert.deepEqual(mapped.warningsKm, ["សូមពិនិត្យសញ្ញា (-) ឡើងវិញ"]);

    // Equation-only 3D OCR (0 named points, two parallel planes) stays 3D with empty default point rows
    const ocrEqOnly = {
      status: "ok",
      dimension: 2, // even if backend omits/sets 2, plane2_coeffs forces 3D auto-detect
      points: [],
      tasks: [
        {
          kind: "parallel_planes_distance",
          plane_coeffs: ["2", "-1", "2", "-3"],
          plane2_coeffs: ["4", "-2", "4", "12"],
          label: "P",
          plane2_label: "Q",
        },
      ],
      unsupported_questions: [],
    };
    const mappedEq = mapOcrResponseToVectorState(ocrEqOnly, makeId);
    assert.equal(mappedEq.dimension, 3);
    assert.equal(mappedEq.points.length, 3);
    assert.equal(mappedEq.points[0].x, "");
    assert.equal(mappedEq.tasks[0].op.kind, "parallel_planes_distance");

    // Pure 2D OCR stays in 2D mode
    const ocr2d = {
      status: "ok",
      dimension: 2,
      points: [
        { label: "A", x: "1", y: "2", z: null },
        { label: "B", x: "4", y: "6", z: null },
      ],
      tasks: [{ kind: "magnitude", from_pt: "A", to_pt: "B" }],
      unsupported_questions: [],
    };
    assert.equal(detectOcrDimension(ocr2d), 2);
    const mapped2d = mapOcrResponseToVectorState(ocr2d, makeId);
    assert.equal(mapped2d.dimension, 2);
    assert.equal(mapped2d.points[0].z, "");
  });
});

describe("vector3d history round-trip & Cartesian line fallback", () => {
  it("round-trips both legacy 2D and new 3D vector history entries cleanly", () => {
    const storage = makeMemoryStorage();

    // Legacy 2D entry (points without z)
    let entries = prependHistoryEntry(
      [],
      {
        mode: "vectors",
        titleText: "A(1,2), B(4,6)",
        subtitleKm: "វ៉ិចទ័រ 2D · 1 សំណួរ",
        subtitleEn: "Vectors 2D · 1 ops",
        payload: {
          dimension: 2,
          points: [
            { label: "A", x: "1", y: "2" },
            { label: "B", x: "4", y: "6" },
          ],
          tasks: [{ id: "h-2d", op: { kind: "magnitude", from_pt: "A", to_pt: "B" } }],
          solvedOps: [{ kind: "magnitude", from_pt: "A", to_pt: "B" }],
          response: { status: "solved", dimension: 2, verified: true, steps: [], results: {} },
        },
      },
      { now: 1000, id: "vec-2d" }
    );

    // New 3D entry with additive plane2_coeffs
    entries = prependHistoryEntry(
      entries,
      {
        mode: "vectors",
        titleText: "(P) ∥ (Q)",
        subtitleKm: "វ៉ិចទ័រ 3D · 1 សំណួរ",
        subtitleEn: "Vectors 3D · 1 ops",
        payload: {
          dimension: "3d",
          points: createEmptyDefaultPoints(),
          tasks: [
            {
              id: "h-3d",
              op: {
                kind: "plane_relation",
                plane_coeffs: ["2", "-1", "2", "-3"],
                plane2_coeffs: ["4", "-2", "4", "5"],
              },
            },
          ],
          response: { status: "solved", dimension: 3, verified: true, steps: [], results: {} },
        },
      },
      { now: 2000, id: "vec-3d" }
    );

    saveSolveHistory(storage, entries);
    const loaded = loadSolveHistory(storage);
    assert.equal(loaded.length, 2);

    const snap3d = normalizeVectorHistorySnapshot(loaded[0].payload);
    assert.equal(snap3d.dimension, 3);
    assert.equal(snap3d.tasks[0].op.kind, "plane_relation");
    assert.equal(snap3d.solvedOps.length, 1);

    const snap2d = normalizeVectorHistorySnapshot(loaded[1].payload);
    assert.equal(snap2d.dimension, 2);
    assert.equal(snap2d.points[0].z, "");
    assert.equal(snap2d.tasks[0].op.kind, "magnitude");
  });

  it("falls back to cartesian_latex when symmetric_latex is null (zero direction component)", () => {
    const fallback = resolveLineCartesianFallback({
      label: "d",
      parametric_latex: "\\begin{cases} x = 1 \\\\ y = 5 + 2t \\\\ z = -2 - 3t \\end{cases}",
      symmetric_latex: null,
      cartesian_latex: "\\begin{cases} x = 1 \\\\ \\frac{y - 5}{2} = \\frac{z + 2}{-3} \\end{cases}",
    });
    assert.deepEqual(fallback, {
      label: "d",
      cartesianLatex: "\\begin{cases} x = 1 \\\\ \\frac{y - 5}{2} = \\frac{z + 2}{-3} \\end{cases}",
    });

    // When symmetric_latex is already present, no duplicate fallback is needed
    const noFallback = resolveLineCartesianFallback({
      label: "d",
      symmetric_latex: "\\frac{x - 1}{2} = \\frac{y + 2}{3} = \\frac{z}{-2}",
      cartesian_latex: "\\frac{x - 1}{2} = \\frac{y + 2}{3} = \\frac{z}{-2}",
    });
    assert.equal(noFallback, null);
  });
});
