import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  buildLineLabelAnchors,
  clipLineToViewport,
  findHorizontalIntersections,
  formatOverlayLabel,
  parseSimpleLatexNumber,
  placeOverlayLabels,
} from "../src/lib/graphOverlays.ts";

describe("formatOverlayLabel", () => {
  it("formats fractions, subscripts, infinity, and minus signs cleanly", () => {
    assert.equal(formatOverlayLabel("x = \\frac{1}{2}"), "x = 1/2");
    assert.equal(formatOverlayLabel("(T_{1}): y = - 3 x + 2"), "(T₁): y = −3x + 2");
    assert.equal(
      formatOverlayLabel("y = x - 1 (+\\infty)"),
      "y = x − 1 (+∞)"
    );
  });
});

describe("clipLineToViewport", () => {
  const vp = { xMin: -5, xMax: 5, yMin: -4, yMax: 4 };

  it("clips vertical asymptotes inside and rejects out-of-view verticals", () => {
    const inside = clipLineToViewport(
      { kind: "vertical_asymptote", label: "x = 1", latex: "x = 1", x_const: 1 },
      vp
    );
    assert.deepEqual(inside, [
      { x: 1, y: -4 },
      { x: 1, y: 4 },
    ]);

    const outside = clipLineToViewport(
      { kind: "vertical_asymptote", label: "x = 9", latex: "x = 9", x_const: 9 },
      vp
    );
    assert.equal(outside, null);
  });

  it("clips oblique and tangent lines strictly to zoomed viewport boundaries", () => {
    // y = 2x + 0 enters at (-2, -4) and exits at (2, 4)
    const clipped = clipLineToViewport(
      { kind: "tangent", label: "(T): y = 2x", latex: "(T): y = 2x", slope: 2, intercept: 0 },
      vp
    );
    assert.ok(clipped);
    assert.equal(clipped[0].x, -2);
    assert.equal(clipped[0].y, -4);
    assert.equal(clipped[1].x, 2);
    assert.equal(clipped[1].y, 4);

    // y = 10 is above yMax = 4 -> returns null
    const offscreen = clipLineToViewport(
      { kind: "horizontal_asymptote", label: "y = 10", latex: "y = 10", slope: 0, intercept: 10 },
      vp
    );
    assert.equal(offscreen, null);
  });
});

describe("placeOverlayLabels", () => {
  const plotRect = { x: 44, y: 20, width: 534, height: 326 };
  const zoomReserved = { x: 454, y: 20, width: 124, height: 44 };

  it("places overlapping candidate labels without collisions and avoids zoom controls", () => {
    const groups = [
      {
        id: "asym-0",
        text: "y = x − 1",
        anchors: buildLineLabelAnchors({ x: 80, y: 300 }, { x: 540, y: 40 }, "oblique_asymptote"),
      },
      {
        id: "tan-0",
        text: "(T): y = x − 1",
        anchors: buildLineLabelAnchors({ x: 80, y: 300 }, { x: 540, y: 40 }, "tangent"),
      },
      {
        id: "near-zoom",
        text: "y = 4",
        anchors: [
          { x: 520, y: 32 },
          { x: 160, y: 32 },
        ],
      },
    ];

    const placed = placeOverlayLabels(groups, plotRect, [zoomReserved]);
    assert.equal(placed.length, 3);

    // Every label stays strictly inside plotRect and outside zoomReserved
    for (const lbl of placed) {
      assert.ok(lbl.x >= plotRect.x);
      assert.ok(lbl.y >= plotRect.y);
      assert.ok(lbl.x + lbl.width <= plotRect.x + plotRect.width);
      assert.ok(lbl.y + lbl.height <= plotRect.y + plotRect.height);

      const hitsZoom = !(
        lbl.x + lbl.width <= zoomReserved.x ||
        zoomReserved.x + zoomReserved.width <= lbl.x ||
        lbl.y + lbl.height <= zoomReserved.y ||
        zoomReserved.y + zoomReserved.height <= lbl.y
      );
      assert.equal(hitsZoom, false, `label ${lbl.id} should not overlap zoom controls`);
    }

    // No two placed labels overlap each other
    for (let i = 0; i < placed.length; i++) {
      for (let j = i + 1; j < placed.length; j++) {
        const a = placed[i];
        const b = placed[j];
        const overlaps = !(
          a.x + a.width <= b.x ||
          b.x + b.width <= a.x ||
          a.y + a.height <= b.y ||
          b.y + b.height <= a.y
        );
        assert.equal(overlaps, false, `labels ${a.id} and ${b.id} must not overlap`);
      }
    }
  });
});

function sampleCurve(fn, xMin, xMax, steps = 200) {
  const seg = [];
  const dx = (xMax - xMin) / steps;
  for (let i = 0; i <= steps; i++) {
    const x = xMin + i * dx;
    seg.push({ x, y: fn(x) });
  }
  return [seg];
}

describe("findHorizontalIntersections", () => {
  it("finds 3, 2, and 1 intersections on cubic f(x) = x^3 - 3x", () => {
    const cubicSegs = sampleCurve((x) => x ** 3 - 3 * x, -3, 3, 240);
    const extrema = [
      { x: -1, y: 2 },
      { x: 1, y: -2 },
    ];

    // k = 0 -> 3 roots: -sqrt(3), 0, +sqrt(3)
    const three = findHorizontalIntersections(cubicSegs, 0, { extrema });
    assert.equal(three.length, 3);
    assert.ok(Math.abs(three[0].x - -Math.sqrt(3)) < 0.02);
    assert.ok(Math.abs(three[1].x - 0) < 0.02);
    assert.ok(Math.abs(three[2].x - Math.sqrt(3)) < 0.02);

    // k = 2 (local max) -> 2 roots: x = -1 (tangent) and x = 2
    const two = findHorizontalIntersections(cubicSegs, 2, { extrema });
    assert.equal(two.length, 2);
    assert.ok(Math.abs(two[0].x - -1) < 0.02);
    assert.ok(Math.abs(two[1].x - 2) < 0.02);

    // k = 4 (above local max) -> 1 root
    const one = findHorizontalIntersections(cubicSegs, 4, { extrema });
    assert.equal(one.length, 1);
    assert.ok(one[0].x > 2);
  });

  it("returns 0 intersections when k is above or below the curve range", () => {
    const parabolaSegs = sampleCurve((x) => x * x, -3, 3, 120);
    assert.deepEqual(findHorizontalIntersections(parabolaSegs, -1), []);
    assert.deepEqual(findHorizontalIntersections(parabolaSegs, 12), []);

    // Touching vertex y = 0 deduplicates to exactly 1 intersection at x = 0
    const vertex = findHorizontalIntersections(parabolaSegs, 0);
    assert.equal(vertex.length, 1);
    assert.ok(Math.abs(vertex[0].x) < 1e-6);
  });

  it("never interpolates a false crossing across a vertical asymptote discontinuity", () => {
    // f(x) = 1 / (x - 1), split into two segments around x = 1
    const leftSeg = sampleCurve((x) => 1 / (x - 1), -4, 0.9, 80)[0];
    const rightSeg = sampleCurve((x) => 1 / (x - 1), 1.1, 6, 80)[0];

    // y = 0 is the horizontal asymptote -> 0 intersections (must not bridge -10 to +10)
    const atHA = findHorizontalIntersections([leftSeg, rightSeg], 0, {
      verticalAsymptotes: [1],
    });
    assert.equal(atHA.length, 0);

    // Even if a caller passes an unsplit segment spanning x = 1, verticalAsymptotes prevents false crossing
    const unsplit = [
      { x: 0.95, y: -20 },
      { x: 1.05, y: 20 },
    ];
    assert.equal(
      findHorizontalIntersections([unsplit], 0, { verticalAsymptotes: [1] }).length,
      0
    );

    // y = 2 -> exactly 1 real intersection at x = 1.5
    const atTwo = findHorizontalIntersections([leftSeg, rightSeg], 2, {
      verticalAsymptotes: [1],
    });
    assert.equal(atTwo.length, 1);
    assert.ok(Math.abs(atTwo[0].x - 1.5) < 0.02);
  });

  it("excludes removable holes (x_hole, y_hole) so a hole does not count as an intersection", () => {
    // f(x) = (x^2 - 1)/(x - 1) = x + 1 with removable hole at (1, 2)
    const leftSeg = sampleCurve((x) => x + 1, -2, 0.96, 60)[0];
    const rightSeg = sampleCurve((x) => x + 1, 1.04, 4, 60)[0];
    const holes = [{ x: 1, y: 2 }];

    // At k = 2, the hole (1, 2) must NOT count as an intersection
    const atHole = findHorizontalIntersections([leftSeg, rightSeg], 2, { holes });
    assert.equal(atHole.length, 0);

    // Even if unsplit across (1, 2), hole exclusion still filters out the crossing at (1, 2)
    const unsplitLine = sampleCurve((x) => x + 1, -2, 4, 120);
    assert.equal(
      findHorizontalIntersections(unsplitLine, 2, { holes }).length,
      0
    );

    // At k = 1.5, real intersection at x = 0.5 is preserved
    const awayFromHole = findHorizontalIntersections([leftSeg, rightSeg], 1.5, { holes });
    assert.equal(awayFromHole.length, 1);
    assert.ok(Math.abs(awayFromHole[0].x - 0.5) < 0.02);
  });
});

describe("parseSimpleLatexNumber", () => {
  it("parses integers, fractions, radicals, and constants safely", () => {
    assert.equal(parseSimpleLatexNumber("-2"), -2);
    assert.ok(Math.abs((parseSimpleLatexNumber("-\\frac{4}{27}") ?? 0) - -4 / 27) < 1e-9);
    assert.ok(Math.abs((parseSimpleLatexNumber("\\sqrt{2}") ?? 0) - Math.SQRT2) < 1e-9);
    assert.ok(Math.abs((parseSimpleLatexNumber("e") ?? 0) - Math.E) < 1e-9);
    assert.equal(parseSimpleLatexNumber("+\\infty"), null);
  });
});
