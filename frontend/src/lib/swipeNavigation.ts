/**
 * Pure, conflict-free horizontal touch swipe gesture helpers.
 *
 * Used across all 5 Khcalc workspaces and multi-method solution tabs to switch
 * tabs smoothly on mobile without fighting vertical scrolling, graphs, sliders,
 * MathLive fields, docked keypads, or horizontally scrollable KaTeX/table blocks.
 */

export type SwipeDirection = "left" | "right";

export interface SwipeEvaluationOptions {
  /** Minimum horizontal distance in px to trigger a swipe. Default `48`. */
  minDistancePx?: number;
  /** Required `|dx| / |dy|` dominance ratio so vertical scrolls never trigger. Default `1.5`. */
  horizontalRatio?: number;
  /** Optional max gesture duration in ms. Default `800`. */
  maxDurationMs?: number;
  /** Actual gesture duration in ms (if tracked). */
  durationMs?: number;
}

/**
 * Minimal DOM-like element shape so `isSwipeExcludedElement` can be unit tested
 * directly in Node without a browser DOM.
 */
export interface SwipeTargetLike {
  tagName?: string;
  className?: string | { baseVal?: string };
  getAttribute?: (name: string) => string | null;
  scrollWidth?: number;
  clientWidth?: number;
  parentElement?: SwipeTargetLike | null;
}

const EXCLUDED_TAGS = new Set([
  "SVG",
  "CANVAS",
  "MATH-FIELD",
  "INPUT",
  "TEXTAREA",
  "SELECT",
  "OPTION",
]);

function readClassString(el: SwipeTargetLike): string {
  if (typeof el.className === "string") return el.className;
  if (el.className && typeof el.className.baseVal === "string") {
    return el.className.baseVal;
  }
  return "";
}

/**
 * Returns `true` if a touch gesture started inside an interactive or horizontally
 * scrollable region where tab-swipe navigation must be ignored:
 *  - SVG / Canvas (`FunctionGraph`, `ConicGraphSvg`)
 *  - Range sliders & form inputs (`input`, `textarea`, `select`)
 *  - MathLive fields (`<math-field>`)
 *  - Explicit opt-out zones (`data-swipe-ignore="true"`)
 *  - Horizontally scrollable containers (`overflow-x-auto` / `overflow-x-scroll`
 *    or `scrollWidth > clientWidth + 2`)
 */
export function isSwipeExcludedElement(
  target: SwipeTargetLike | null | undefined,
  stopAt?: SwipeTargetLike | null
): boolean {
  let cur: SwipeTargetLike | null | undefined = target;
  let depth = 0;

  while (cur && depth < 40) {
    depth += 1;

    const tag = (cur.tagName ?? "").toUpperCase();
    if (EXCLUDED_TAGS.has(tag)) {
      return true;
    }

    const swipeIgnore = cur.getAttribute?.("data-swipe-ignore");
    if (swipeIgnore === "true" || swipeIgnore === "") {
      return true;
    }

    const cls = readClassString(cur);
    if (
      /\boverflow-x-(?:auto|scroll)\b/.test(cls) &&
      typeof cur.scrollWidth === "number" &&
      typeof cur.clientWidth === "number" &&
      cur.scrollWidth > cur.clientWidth + 2
    ) {
      return true;
    }

    // Even when scrollWidth/clientWidth are unavailable (e.g. JSDOM/mocked),
    // treat explicit KaTeX / table horizontal scroll wrappers as excluded if they
    // carry `overflow-x-auto` AND either have scroll overflow or no width metrics.
    if (
      /\boverflow-x-(?:auto|scroll)\b/.test(cls) &&
      (typeof cur.scrollWidth !== "number" || typeof cur.clientWidth !== "number")
    ) {
      return true;
    }

    if (stopAt && cur === stopAt) {
      break;
    }
    cur = cur.parentElement;
  }

  return false;
}

/**
 * Evaluate a completed touch gesture `(dx, dy)` and return `"left"`, `"right"`,
 * or `null` if it does not meet strict horizontal swipe thresholds.
 */
export function evaluateHorizontalSwipe(
  dx: number,
  dy: number,
  options: SwipeEvaluationOptions = {}
): SwipeDirection | null {
  if (!Number.isFinite(dx) || !Number.isFinite(dy)) return null;

  const minDist = options.minDistancePx ?? 48;
  const ratio = options.horizontalRatio ?? 1.5;
  const maxDuration = options.maxDurationMs ?? 800;

  if (
    typeof options.durationMs === "number" &&
    (!Number.isFinite(options.durationMs) ||
      options.durationMs < 0 ||
      options.durationMs > maxDuration)
  ) {
    return null;
  }

  const absX = Math.abs(dx);
  const absY = Math.abs(dy);

  if (absX < minDist) return null;
  if (absX <= absY * ratio) return null;

  return dx < 0 ? "left" : "right";
}

/**
 * Given the current tab index, total number of tabs, and swipe direction:
 *  - `"left"` advances to `currentIndex + 1`
 *  - `"right"` moves back to `currentIndex - 1`
 * Returns `null` when already at the boundary or when `totalTabs < 2`.
 */
export function resolveNextTabIndex(
  currentIndex: number,
  totalTabs: number,
  direction: SwipeDirection
): number | null {
  if (totalTabs < 2 || currentIndex < 0 || currentIndex >= totalTabs) {
    return null;
  }
  const next = direction === "left" ? currentIndex + 1 : currentIndex - 1;
  if (next < 0 || next >= totalTabs) {
    return null;
  }
  return next;
}
