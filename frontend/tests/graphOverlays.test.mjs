import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  buildLineLabelAnchors,
  clipLineToViewport,
  formatOverlayLabel,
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
