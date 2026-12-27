import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  evaluateHorizontalSwipe,
  isSwipeExcludedElement,
  resolveNextTabIndex,
} from "../src/lib/swipeNavigation.ts";

describe("evaluateHorizontalSwipe", () => {
  it("recognizes clear left and right swipes above threshold", () => {
    assert.equal(evaluateHorizontalSwipe(-64, 10), "left");
    assert.equal(evaluateHorizontalSwipe(72, -12), "right");
  });

  it("ignores short gestures below 48px threshold", () => {
    assert.equal(evaluateHorizontalSwipe(-47, 0), null);
    assert.equal(evaluateHorizontalSwipe(30, 5), null);
  });

  it("ignores vertical scrolls and diagonal drags that fail 1.5x horizontal ratio", () => {
    // Vertical scroll
    assert.equal(evaluateHorizontalSwipe(12, -120), null);
    // Diagonal drag: |dx| = 60, |dy| = 45 -> 60 <= 45 * 1.5 (67.5)
    assert.equal(evaluateHorizontalSwipe(-60, 45), null);
    // Exact boundary: |dx| = 60, |dy| = 40 -> 60 <= 60 -> ignored
    assert.equal(evaluateHorizontalSwipe(60, 40), null);
  });

  it("ignores overly slow drags exceeding maxDurationMs", () => {
    assert.equal(evaluateHorizontalSwipe(-80, 5, { durationMs: 950 }), null);
    assert.equal(evaluateHorizontalSwipe(-80, 5, { durationMs: 320 }), "left");
  });
});

describe("resolveNextTabIndex", () => {
  it("advances on left swipe and returns on right swipe within bounds", () => {
    assert.equal(resolveNextTabIndex(0, 2, "left"), 1);
    assert.equal(resolveNextTabIndex(1, 2, "right"), 0);
    assert.equal(resolveNextTabIndex(0, 2, "right"), null);
    assert.equal(resolveNextTabIndex(1, 2, "left"), null);
    assert.equal(resolveNextTabIndex(0, 1, "left"), null);
  });
});

describe("isSwipeExcludedElement", () => {
  it("excludes SVG canvases, range inputs, math-field, and data-swipe-ignore zones", () => {
    const svgChild = {
      tagName: "circle",
      parentElement: { tagName: "svg", parentElement: null },
    };
    assert.equal(isSwipeExcludedElement(svgChild), true);

    assert.equal(isSwipeExcludedElement({ tagName: "INPUT" }), true);
    assert.equal(isSwipeExcludedElement({ tagName: "MATH-FIELD" }), true);

    const keypadKey = {
      tagName: "BUTTON",
      parentElement: {
        tagName: "DIV",
        getAttribute: (name) => (name === "data-swipe-ignore" ? "true" : null),
        parentElement: null,
      },
    };
    assert.equal(isSwipeExcludedElement(keypadKey), true);
  });

  it("excludes overflowing overflow-x-auto containers (KaTeX / variation tables) but allows normal content", () => {
    const wideKatex = {
      tagName: "SPAN",
      parentElement: {
        tagName: "DIV",
        className: "overflow-x-auto no-scrollbar",
        scrollWidth: 480,
        clientWidth: 320,
        parentElement: null,
      },
    };
    assert.equal(isSwipeExcludedElement(wideKatex), true);

    const nonOverflowingContainer = {
      tagName: "P",
      parentElement: {
        tagName: "DIV",
        className: "overflow-x-auto",
        scrollWidth: 320,
        clientWidth: 320,
        parentElement: null,
      },
    };
    assert.equal(isSwipeExcludedElement(nonOverflowingContainer), false);

    const plainText = {
      tagName: "DIV",
      className: "flex flex-col gap-3",
      parentElement: null,
    };
    assert.equal(isSwipeExcludedElement(plainText), false);
  });
});
