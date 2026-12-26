/**
 * Pure, DOM-free math graph viewport utilities:
 * - Smart auto-framing around key curve/conic features with balanced padding
 * - Cursor/pinch-anchored zoom & drag pan with strict finite/span clamps
 * - Dynamic nice tick generation for adaptive gridlines
 *
 * Directly unit-testable with `node --test`.
 */

export interface GraphViewport {
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
}

export interface GraphPoint {
  x: number;
  y: number;
}

export interface AutoFrameOptions {
  /** Relative padding added to each side of the feature bounding box (default 0.22). */
  paddingRatio?: number;
  /** Minimum initial span on each axis so single-point sets never look cramped (default 6). */
  minSpan?: number;
  /** Maximum initial span on each axis so extreme points don't blow out the view (default 80). */
  maxSpan?: number;
  /** Optional `plotWidth / plotHeight` ratio to enforce isotropic (1:1) scaling (e.g. conics). */
  aspectRatio?: number;
  /** Fallback bounds when no valid finite feature points are provided. */
  fallback?: GraphViewport;
}

export interface ZoomOptions {
  minSpan?: number;
  maxSpan?: number;
  /** Optional `plotWidth / plotHeight` ratio to preserve isotropic scaling at zoom clamps. */
  lockAspectRatio?: number;
}

export const DEFAULT_VIEWPORT: GraphViewport = {
  xMin: -6,
  xMax: 6,
  yMin: -6,
  yMax: 6,
};

export const MIN_VIEWPORT_SPAN = 0.2;
export const MAX_VIEWPORT_SPAN = 400;
const MAX_CENTER_ABS = 10000;
const MAX_FEATURE_COORD_ABS = 1000;

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function clampNumber(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

/**
 * Ensures a viewport always has finite, ordered bounds whose spans stay within
 * `[minSpan, maxSpan]`. Prevents `NaN`, `Infinity`, or zero-span division errors.
 */
export function clampViewport(
  vp: GraphViewport,
  minSpan = MIN_VIEWPORT_SPAN,
  maxSpan = MAX_VIEWPORT_SPAN
): GraphViewport {
  const safeMinSpan = isFiniteNumber(minSpan) && minSpan > 0 ? minSpan : MIN_VIEWPORT_SPAN;
  const safeMaxSpan =
    isFiniteNumber(maxSpan) && maxSpan >= safeMinSpan ? maxSpan : MAX_VIEWPORT_SPAN;

  if (
    !isFiniteNumber(vp.xMin) ||
    !isFiniteNumber(vp.xMax) ||
    !isFiniteNumber(vp.yMin) ||
    !isFiniteNumber(vp.yMax)
  ) {
    return { ...DEFAULT_VIEWPORT };
  }

  const xLo = Math.min(vp.xMin, vp.xMax);
  const xHi = Math.max(vp.xMin, vp.xMax);
  const yLo = Math.min(vp.yMin, vp.yMax);
  const yHi = Math.max(vp.yMin, vp.yMax);

  const cx = clampNumber((xLo + xHi) / 2, -MAX_CENTER_ABS, MAX_CENTER_ABS);
  const cy = clampNumber((yLo + yHi) / 2, -MAX_CENTER_ABS, MAX_CENTER_ABS);
  const spanX = clampNumber(xHi - xLo, safeMinSpan, safeMaxSpan);
  const spanY = clampNumber(yHi - yLo, safeMinSpan, safeMaxSpan);

  return {
    xMin: cx - spanX / 2,
    xMax: cx + spanX / 2,
    yMin: cy - spanY / 2,
    yMax: cy + spanY / 2,
  };
}

function applyAspectRatio(
  vp: GraphViewport,
  aspectRatio: number | undefined,
  minSpan: number,
  maxSpan: number
): GraphViewport {
  if (!isFiniteNumber(aspectRatio) || aspectRatio <= 0) {
    return clampViewport(vp, minSpan, maxSpan);
  }
  const cx = (vp.xMin + vp.xMax) / 2;
  const cy = (vp.yMin + vp.yMax) / 2;
  let spanX = Math.max(vp.xMax - vp.xMin, minSpan);
  let spanY = Math.max(vp.yMax - vp.yMin, minSpan);

  if (spanX / spanY < aspectRatio) {
    spanX = spanY * aspectRatio;
  } else {
    spanY = spanX / aspectRatio;
  }

  if (spanX > maxSpan) {
    spanX = maxSpan;
    spanY = spanX / aspectRatio;
  }
  if (spanY > maxSpan) {
    spanY = maxSpan;
    spanX = spanY * aspectRatio;
  }

  return clampViewport(
    {
      xMin: cx - spanX / 2,
      xMax: cx + spanX / 2,
      yMin: cy - spanY / 2,
      yMax: cy + spanY / 2,
    },
    MIN_VIEWPORT_SPAN,
    MAX_VIEWPORT_SPAN
  );
}

/**
 * Computes balanced initial `[xMin, xMax, yMin, yMax]` bounds around key
 * curve/conic features (extrema, inflection points, intercepts, asymptote
 * intersections, conic vertices/foci) with safe fallbacks and padding.
 */
export function computeSmartViewport(
  featurePoints: readonly GraphPoint[],
  options: AutoFrameOptions = {}
): GraphViewport {
  const paddingRatio = options.paddingRatio ?? 0.22;
  const minSpan = options.minSpan ?? 6;
  const maxSpan = options.maxSpan ?? 80;
  const aspectRatio = options.aspectRatio;
  const fallback = options.fallback ?? DEFAULT_VIEWPORT;

  const validPoints = featurePoints.filter(
    (pt) =>
      isFiniteNumber(pt.x) &&
      isFiniteNumber(pt.y) &&
      Math.abs(pt.x) <= MAX_FEATURE_COORD_ABS &&
      Math.abs(pt.y) <= MAX_FEATURE_COORD_ABS
  );

  if (validPoints.length === 0) {
    const safeFallback = clampViewport(fallback, MIN_VIEWPORT_SPAN, MAX_VIEWPORT_SPAN);
    return applyAspectRatio(safeFallback, aspectRatio, minSpan, maxSpan);
  }

  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;

  for (const pt of validPoints) {
    if (pt.x < minX) minX = pt.x;
    if (pt.x > maxX) maxX = pt.x;
    if (pt.y < minY) minY = pt.y;
    if (pt.y > maxY) maxY = pt.y;
  }

  const rawSpanX = maxX - minX;
  const rawSpanY = maxY - minY;
  const cx = (minX + maxX) / 2;
  const cy = (minY + maxY) / 2;

  const padX = Math.max(rawSpanX * paddingRatio, minSpan * 0.2);
  const padY = Math.max(rawSpanY * paddingRatio, minSpan * 0.2);

  const spanX = clampNumber(rawSpanX + padX * 2, minSpan, maxSpan);
  const spanY = clampNumber(rawSpanY + padY * 2, minSpan, maxSpan);

  const framed: GraphViewport = {
    xMin: cx - spanX / 2,
    xMax: cx + spanX / 2,
    yMin: cy - spanY / 2,
    yMax: cy + spanY / 2,
  };

  return applyAspectRatio(framed, aspectRatio, minSpan, maxSpan);
}

/**
 * Zooms a viewport by `factor` (`< 1` zooms in, `> 1` zooms out) while keeping
 * `(anchorX, anchorY)` fixed at the same relative position inside the viewport.
 */
export function zoomViewportAroundPoint(
  vp: GraphViewport,
  factor: number,
  anchorX: number,
  anchorY: number,
  options: ZoomOptions = {}
): GraphViewport {
  const safeVp = clampViewport(vp);
  if (!isFiniteNumber(factor) || factor <= 0) {
    return safeVp;
  }

  const minSpan = options.minSpan ?? MIN_VIEWPORT_SPAN;
  const maxSpan = options.maxSpan ?? MAX_VIEWPORT_SPAN;
  const spanX = safeVp.xMax - safeVp.xMin;
  const spanY = safeVp.yMax - safeVp.yMin;

  const safeAnchorX = isFiniteNumber(anchorX) ? anchorX : (safeVp.xMin + safeVp.xMax) / 2;
  const safeAnchorY = isFiniteNumber(anchorY) ? anchorY : (safeVp.yMin + safeVp.yMax) / 2;

  const ratioX = (safeAnchorX - safeVp.xMin) / spanX;
  const ratioY = (safeAnchorY - safeVp.yMin) / spanY;

  let nextSpanX: number;
  let nextSpanY: number;

  if (isFiniteNumber(options.lockAspectRatio) && options.lockAspectRatio > 0) {
    const minFactor = Math.max(minSpan / spanX, minSpan / spanY);
    const maxFactor = Math.min(maxSpan / spanX, maxSpan / spanY);
    const clampedFactor =
      minFactor <= maxFactor
        ? clampNumber(factor, minFactor, maxFactor)
        : 1;
    nextSpanX = spanX * clampedFactor;
    nextSpanY = spanY * clampedFactor;
  } else {
    nextSpanX = clampNumber(spanX * factor, minSpan, maxSpan);
    nextSpanY = clampNumber(spanY * factor, minSpan, maxSpan);
  }

  const nextXMin = safeAnchorX - ratioX * nextSpanX;
  const nextYMin = safeAnchorY - ratioY * nextSpanY;

  return clampViewport(
    {
      xMin: nextXMin,
      xMax: nextXMin + nextSpanX,
      yMin: nextYMin,
      yMax: nextYMin + nextSpanY,
    },
    minSpan,
    maxSpan
  );
}

/**
 * Pans a viewport by `(dxData, dyData)` in data coordinates.
 */
export function panViewportByDelta(
  vp: GraphViewport,
  dxData: number,
  dyData: number
): GraphViewport {
  const safeVp = clampViewport(vp);
  if (!isFiniteNumber(dxData) || !isFiniteNumber(dyData)) {
    return safeVp;
  }
  return clampViewport({
    xMin: safeVp.xMin + dxData,
    xMax: safeVp.xMax + dxData,
    yMin: safeVp.yMin + dyData,
    yMax: safeVp.yMax + dyData,
  });
}

/**
 * Generates clean 1-2-5 axis tick values that adapt dynamically as the user
 * zooms in or out, capped at 24 ticks to prevent visual clutter.
 */
export function computeNiceTicks(
  min: number,
  max: number,
  targetCount = 6
): number[] {
  const span = max - min;
  if (!isFiniteNumber(min) || !isFiniteNumber(max) || !isFiniteNumber(span) || span <= 0) {
    return [];
  }
  const safeTarget = Math.max(2, targetCount);
  const rawStep = span / safeTarget;
  const pow10 = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const norm = rawStep / pow10;
  let step: number;
  if (norm <= 1.5) step = 1 * pow10;
  else if (norm <= 3) step = 2 * pow10;
  else if (norm <= 7) step = 5 * pow10;
  else step = 10 * pow10;

  const start = Math.ceil(min / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= max + step * 1e-6; v += step) {
    const clean = Math.abs(v) < step * 1e-6 ? 0 : Number(v.toFixed(6));
    ticks.push(clean);
    if (ticks.length >= 24) break;
  }
  return ticks;
}

/**
 * Formats an axis tick label cleanly without trailing zeros or `-0`.
 */
export function formatTickNumber(val: number): string {
  if (!isFiniteNumber(val)) return "";
  if (Math.abs(val) < 1e-9) return "0";
  if (Number.isInteger(val)) return String(val);
  const abs = Math.abs(val);
  const decimals = abs < 1 ? 3 : 2;
  return Number(val.toFixed(decimals)).toString();
}
