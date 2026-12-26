import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_VIEWPORT,
  MAX_VIEWPORT_SPAN,
  MIN_VIEWPORT_SPAN,
  clampViewport,
  computeNiceTicks,
  computeSmartViewport,
  formatTickNumber,
  panViewportByDelta,
  zoomViewportAroundPoint,
} from "../src/lib/graphViewport.ts";

describe("computeSmartViewport", () => {
  it("frames standard feature points with balanced padding", () => {
    const vp = computeSmartViewport([
      { x: -2, y: -1 },
      { x: 4, y: 5 },
    ]);
    assert.ok(vp.xMin < -2, "left bound should include padding beyond min x");
    assert.ok(vp.xMax > 4, "right bound should include padding beyond max x");
    assert.ok(vp.yMin < -1, "bottom bound should include padding beyond min y");
    assert.ok(vp.yMax > 5, "top bound should include padding beyond max y");
    // Centered symmetrically around feature midpoint (1, 2)
    assert.ok(Math.abs((vp.xMin + vp.xMax) / 2 - 1) < 1e-9);
    assert.ok(Math.abs((vp.yMin + vp.yMax) / 2 - 2) < 1e-9);
  });

  it("falls back cleanly when given empty or non-finite feature points", () => {
    const emptyVp = computeSmartViewport([]);
    assert.deepEqual(emptyVp, DEFAULT_VIEWPORT);

    const nanVp = computeSmartViewport([
      { x: Number.NaN, y: 2 },
      { x: 1, y: Number.POSITIVE_INFINITY },
    ]);
    assert.deepEqual(nanVp, DEFAULT_VIEWPORT);

    const customFallback = { xMin: -10, xMax: 10, yMin: -5, yMax: 5 };
    assert.deepEqual(
      computeSmartViewport([], { fallback: customFallback }),
      customFallback
    );
  });

  it("preserves isotropic aspect ratio when requested (conics)", () => {
    const aspect = 452 / 312;
    const vp = computeSmartViewport(
      [
        { x: 0, y: -3 },
        { x: 0, y: 3 },
      ],
      { aspectRatio: aspect }
    );
    const ratio = (vp.xMax - vp.xMin) / (vp.yMax - vp.yMin);
    assert.ok(Math.abs(ratio - aspect) < 1e-6);
  });
});

describe("zoomViewportAroundPoint and clampViewport", () => {
  it("anchors zoom around the target cursor point", () => {
    const initial = { xMin: -10, xMax: 10, yMin: -10, yMax: 10 };
    // Anchor at (5, 0) which is 75% across X and 50% across Y
    const zoomed = zoomViewportAroundPoint(initial, 0.5, 5, 0);
    assert.ok(Math.abs(zoomed.xMax - zoomed.xMin - 10) < 1e-9);
    const newRatioX = (5 - zoomed.xMin) / (zoomed.xMax - zoomed.xMin);
    const newRatioY = (0 - zoomed.yMin) / (zoomed.yMax - zoomed.yMin);
    assert.ok(Math.abs(newRatioX - 0.75) < 1e-9);
    assert.ok(Math.abs(newRatioY - 0.5) < 1e-9);
  });

  it("clamps extreme zoom-in and zoom-out without NaN or Infinity", () => {
    const initial = { xMin: -5, xMax: 5, yMin: -5, yMax: 5 };
    const zoomedIn = zoomViewportAroundPoint(initial, 1e-9, 0, 0);
    assert.ok(Math.abs(zoomedIn.xMax - zoomedIn.xMin - MIN_VIEWPORT_SPAN) < 1e-9);
    assert.ok(Math.abs(zoomedIn.yMax - zoomedIn.yMin - MIN_VIEWPORT_SPAN) < 1e-9);

    const zoomedOut = zoomViewportAroundPoint(initial, 1e9, 0, 0);
    assert.ok(Math.abs(zoomedOut.xMax - zoomedOut.xMin - MAX_VIEWPORT_SPAN) < 1e-9);
    assert.ok(Math.abs(zoomedOut.yMax - zoomedOut.yMin - MAX_VIEWPORT_SPAN) < 1e-9);

    const sanitized = clampViewport({
      xMin: Number.NaN,
      xMax: 5,
      yMin: -5,
      yMax: 5,
    });
    assert.deepEqual(sanitized, DEFAULT_VIEWPORT);
  });

  it("preserves locked aspect ratio at extreme zoom clamps", () => {
    const aspect = 1.5;
    const initial = { xMin: -6, xMax: 6, yMin: -4, yMax: 4 };
    const zoomedIn = zoomViewportAroundPoint(initial, 1e-6, 0, 0, {
      lockAspectRatio: aspect,
    });
    const ratioIn = (zoomedIn.xMax - zoomedIn.xMin) / (zoomedIn.yMax - zoomedIn.yMin);
    assert.ok(Math.abs(ratioIn - aspect) < 1e-6);

    const zoomedOut = zoomViewportAroundPoint(initial, 1e6, 0, 0, {
      lockAspectRatio: aspect,
    });
    const ratioOut = (zoomedOut.xMax - zoomedOut.xMin) / (zoomedOut.yMax - zoomedOut.yMin);
    assert.ok(Math.abs(ratioOut - aspect) < 1e-6);
  });

  it("pans cleanly by data delta and ignores non-finite deltas", () => {
    const initial = { xMin: -4, xMax: 4, yMin: -4, yMax: 4 };
    assert.deepEqual(panViewportByDelta(initial, 2, -3), {
      xMin: -2,
      xMax: 6,
      yMin: -7,
      yMax: 1,
    });
    assert.deepEqual(panViewportByDelta(initial, Number.NaN, 1), initial);
  });
});

describe("computeNiceTicks and formatTickNumber", () => {
  it("adapts tick intervals cleanly across zoom scales", () => {
    const zoomedInTicks = computeNiceTicks(-0.5, 0.5, 5);
    assert.ok(zoomedInTicks.length >= 3 && zoomedInTicks.length <= 24);
    assert.ok(zoomedInTicks.includes(0));

    const zoomedOutTicks = computeNiceTicks(-100, 100, 6);
    assert.ok(zoomedOutTicks.length >= 3 && zoomedOutTicks.length <= 24);
    assert.equal(formatTickNumber(-0), "0");
    assert.equal(formatTickNumber(0.25), "0.25");
  });
});
