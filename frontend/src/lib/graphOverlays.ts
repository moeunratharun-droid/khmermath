/**
 * Pure SVG overlay utilities for `FunctionGraph` asymptote & tangent rendering.
 *
 * Handles:
 *  - Exact clipping of vertical, horizontal, oblique, and tangent lines to the
 *    live zoomed/panned viewport `[xMin, xMax] × [yMin, yMax]`.
 *  - Clean LaTeX-to-SVG-text formatting for equation labels (`x = 1/2`, `y = x − 1`, `(T): y = 2x − 1`).
 *  - Non-overlapping label placement inside the plot frame that avoids zoom controls
 *    and previously placed labels as the user zooms or pans.
 */

export interface OverlayViewport {
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
}

export interface OverlayLineInput {
  kind:
    | "vertical_asymptote"
    | "horizontal_asymptote"
    | "oblique_asymptote"
    | "tangent";
  label: string;
  latex: string;
  x_const?: number | null;
  slope?: number | null;
  intercept?: number | null;
  points?: Array<{ x: number; y: number }>;
}

export interface OverlayPoint {
  x: number;
  y: number;
}

export interface OverlayRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface PlacedOverlayLabel {
  id: string;
  text: string;
  x: number; // left edge of pill rect in SVG px
  y: number; // top edge of pill rect in SVG px
  width: number;
  height: number;
  textX: number; // center x for SVG <text textAnchor="middle">
  textY: number; // baseline y for SVG <text>
}

export interface LabelCandidateGroup {
  id: string;
  text: string;
  /** Ordered preferred center points `(cx, cy)` in SVG pixels. */
  anchors: OverlayPoint[];
}

const EPS = 1e-9;

function replaceSimpleFrac(input: string): string {
  // Iteratively replace `\frac{a}{b}` (non-nested braces) with `a/b` or `(a)/(b)`
  let out = input;
  let guard = 0;
  const fracRe = /\\frac\{([^{}]+)\}\{([^{}]+)\}/g;
  while (fracRe.test(out) && guard < 6) {
    guard += 1;
    out = out.replace(fracRe, (_m, num: string, den: string) => {
      const n = num.trim();
      const d = den.trim();
      const wrapN = /[+\-]/.test(n.slice(1)) ? `(${n})` : n;
      const wrapD = /[+\-\s]/.test(d) ? `(${d})` : d;
      return `${wrapN}/${wrapD}`;
    });
  }
  return out;
}

/**
 * Convert a compact MoEYS LaTeX line/point label into crisp single-line SVG text.
 */
export function formatOverlayLabel(raw: string): string {
  if (!raw) return "";
  let s = raw.trim();

  // Strip display/sizing wrappers
  s = s.replace(/\\(?:displaystyle|left|right|limits|quad|qquad|,|;|:|!)/g, " ");
  s = s.replace(/\\text\{([^{}]*)\}/g, "$1");
  s = replaceSimpleFrac(s);
  s = s.replace(/\\sqrt\{([^{}]+)\}/g, "√($1)");
  s = s.replace(/\\pm\s*\\infty/g, "±∞");
  s = s.replace(/\\infty/g, "∞");
  s = s.replace(/\\pi\b/g, "π");
  s = s.replace(/\\cdot/g, "·");
  s = s.replace(/\\times/g, "×");

  // Subscripts like `T_{1}` -> `T₁`, `A_{2}` -> `A₂`
  const subDigits: Record<string, string> = {
    "0": "₀",
    "1": "₁",
    "2": "₂",
    "3": "₃",
    "4": "₄",
    "5": "₅",
    "6": "₆",
    "7": "₇",
    "8": "₈",
    "9": "₉",
  };
  s = s.replace(/([A-Za-z])_\{?([0-9]+)\}?/g, (_m, letter: string, digits: string) => {
    const mapped = digits
      .split("")
      .map((d) => subDigits[d] ?? d)
      .join("");
    return `${letter}${mapped}`;
  });

  // Clean remaining braces and whitespace
  s = s.replace(/[{}]/g, "");
  s = s.replace(/\s+/g, " ").trim();
  // Tighten spacing around unary minus (after =, (, ,, or start) like `= - 3 x` -> `= -3x`
  s = s.replace(/(^|[(=,]\s*)-\s+/g, "$1-");
  s = s.replace(/(\d)\s+([a-zA-Z])/g, "$1$2");
  // Use typographic minus for subtraction / negative numbers
  s = s.replace(/-/g, "−");

  return s;
}

/**
 * Clip an infinite vertical, horizontal, oblique, or tangent line strictly to
 * `[xMin, xMax] × [yMin, yMax]`. Returns `null` when the line does not intersect
 * the visible viewport.
 */
export function clipLineToViewport(
  line: OverlayLineInput,
  viewport: OverlayViewport
): [OverlayPoint, OverlayPoint] | null {
  const { xMin, xMax, yMin, yMax } = viewport;
  if (
    !Number.isFinite(xMin) ||
    !Number.isFinite(xMax) ||
    !Number.isFinite(yMin) ||
    !Number.isFinite(yMax) ||
    xMax <= xMin ||
    yMax <= yMin
  ) {
    return null;
  }

  if (line.kind === "vertical_asymptote" && typeof line.x_const === "number") {
    const xc = line.x_const;
    if (!Number.isFinite(xc) || xc < xMin - EPS || xc > xMax + EPS) {
      return null;
    }
    return [
      { x: xc, y: yMin },
      { x: xc, y: yMax },
    ];
  }

  if (
    typeof line.slope === "number" &&
    typeof line.intercept === "number" &&
    Number.isFinite(line.slope) &&
    Number.isFinite(line.intercept)
  ) {
    const m = line.slope;
    const b = line.intercept;
    const candidates: OverlayPoint[] = [];

    // Intersections with left/right vertical boundaries
    for (const xv of [xMin, xMax]) {
      const yv = m * xv + b;
      if (yv >= yMin - 1e-6 && yv <= yMax + 1e-6) {
        candidates.push({
          x: xv,
          y: Math.min(Math.max(yv, yMin), yMax),
        });
      }
    }

    // Intersections with bottom/top horizontal boundaries
    if (Math.abs(m) > EPS) {
      for (const yv of [yMin, yMax]) {
        const xv = (yv - b) / m;
        if (xv >= xMin - 1e-6 && xv <= xMax + 1e-6) {
          candidates.push({
            x: Math.min(Math.max(xv, xMin), xMax),
            y: yv,
          });
        }
      }
    }

    // Deduplicate corner hits
    const uniq: OverlayPoint[] = [];
    for (const pt of candidates) {
      if (
        !uniq.some(
          (u) => Math.abs(u.x - pt.x) < 1e-5 && Math.abs(u.y - pt.y) < 1e-5
        )
      ) {
        uniq.push(pt);
      }
    }

    if (uniq.length < 2) return null;
    uniq.sort((a, bPt) => (a.x !== bPt.x ? a.x - bPt.x : a.y - bPt.y));
    return [uniq[0], uniq[uniq.length - 1]];
  }

  // Fallback to pre-sampled backend points if slope/intercept unavailable
  if (line.points && line.points.length >= 2) {
    const first = line.points[0];
    const last = line.points[line.points.length - 1];
    if (
      Number.isFinite(first.x) &&
      Number.isFinite(first.y) &&
      Number.isFinite(last.x) &&
      Number.isFinite(last.y)
    ) {
      return [first, last];
    }
  }

  return null;
}

/**
 * Generate ordered SVG anchor candidates along a clipped line segment so labels
 * stay legible, near the line, and away from corners/zoom controls.
 */
export function buildLineLabelAnchors(
  p0Svg: OverlayPoint,
  p1Svg: OverlayPoint,
  kind: OverlayLineInput["kind"]
): OverlayPoint[] {
  const dx = p1Svg.x - p0Svg.x;
  const dy = p1Svg.y - p0Svg.y;
  const len = Math.hypot(dx, dy);
  if (len < 12) return [];

  // Unit normal pointing slightly "above/right" of the line
  let nx = -dy / len;
  let ny = dx / len;
  if (ny > 0) {
    nx = -nx;
    ny = -ny;
  }

  const normalOffset = 14;

  if (kind === "vertical_asymptote") {
    // Prefer near top-left/top-right of vertical line, then lower along the line
    const xLine = p0Svg.x;
    const topY = Math.min(p0Svg.y, p1Svg.y);
    const botY = Math.max(p0Svg.y, p1Svg.y);
    const h = botY - topY;
    const tList = [0.14, 0.28, 0.72, 0.86, 0.5];
    const out: OverlayPoint[] = [];
    for (const t of tList) {
      const y = topY + h * t;
      out.push({ x: xLine + 28, y });
      out.push({ x: xLine - 28, y });
    }
    return out;
  }

  if (kind === "horizontal_asymptote") {
    // Prefer left side first (avoids top-right zoom controls), then right, then center
    const leftX = Math.min(p0Svg.x, p1Svg.x);
    const rightX = Math.max(p0Svg.x, p1Svg.x);
    const w = rightX - leftX;
    const yLine = p0Svg.y;
    const tList = [0.16, 0.34, 0.66, 0.84, 0.5];
    const out: OverlayPoint[] = [];
    for (const t of tList) {
      const x = leftX + w * t;
      out.push({ x, y: yLine - 13 });
      out.push({ x, y: yLine + 13 });
    }
    return out;
  }

  // Oblique asymptote or tangent line: sample along the visible segment on both sides
  const tList =
    kind === "tangent" ? [0.76, 0.24, 0.58, 0.42, 0.86, 0.14] : [0.22, 0.78, 0.4, 0.6, 0.12, 0.88];
  const out: OverlayPoint[] = [];
  for (const t of tList) {
    const bx = p0Svg.x + dx * t;
    const by = p0Svg.y + dy * t;
    out.push({ x: bx + nx * normalOffset, y: by + ny * normalOffset });
    out.push({ x: bx - nx * normalOffset, y: by - ny * normalOffset });
  }
  return out;
}

function rectsOverlap(a: OverlayRect, b: OverlayRect, gap = 3): boolean {
  return !(
    a.x + a.width + gap <= b.x ||
    b.x + b.width + gap <= a.x ||
    a.y + a.height + gap <= b.y ||
    b.y + b.height + gap <= a.y
  );
}

function estimateLabelSize(text: string): { width: number; height: number } {
  // Compact 10px font: ~6.1px per character + 10px horizontal padding
  const width = Math.max(28, Math.min(180, Math.ceil(text.length * 6.1) + 10));
  const height = 16;
  return { width, height };
}

function clampRectToPlot(rect: OverlayRect, plotRect: OverlayRect): OverlayRect {
  const margin = 4;
  const minX = plotRect.x + margin;
  const maxX = Math.max(minX, plotRect.x + plotRect.width - rect.width - margin);
  const minY = plotRect.y + margin;
  const maxY = Math.max(minY, plotRect.y + plotRect.height - rect.height - margin);
  return {
    x: Math.min(Math.max(rect.x, minX), maxX),
    y: Math.min(Math.max(rect.y, minY), maxY),
    width: rect.width,
    height: rect.height,
  };
}

/**
 * Place a set of overlay labels strictly inside `plotRect` without overlapping
 * `reservedRects` or any previously placed label.
 */
export function placeOverlayLabels(
  groups: LabelCandidateGroup[],
  plotRect: OverlayRect,
  reservedRects: OverlayRect[] = []
): PlacedOverlayLabel[] {
  const occupied: OverlayRect[] = [...reservedRects];
  const placed: PlacedOverlayLabel[] = [];

  for (const group of groups) {
    const text = group.text.trim();
    if (!text || group.anchors.length === 0) continue;

    const { width, height } = estimateLabelSize(text);
    let chosen: OverlayRect | null = null;

    // 1. Try each preferred anchor directly
    for (const anchor of group.anchors) {
      const candidate = clampRectToPlot(
        {
          x: anchor.x - width / 2,
          y: anchor.y - height / 2,
          width,
          height,
        },
        plotRect
      );
      if (!occupied.some((occ) => rectsOverlap(candidate, occ))) {
        chosen = candidate;
        break;
      }
    }

    // 2. Fallback: nudge vertically around the first anchor until free
    if (!chosen) {
      const base = group.anchors[0];
      const offsets = [18, -18, 34, -34, 50, -50];
      for (const dy of offsets) {
        const candidate = clampRectToPlot(
          {
            x: base.x - width / 2,
            y: base.y + dy - height / 2,
            width,
            height,
          },
          plotRect
        );
        if (!occupied.some((occ) => rectsOverlap(candidate, occ))) {
          chosen = candidate;
          break;
        }
      }
    }

    // 3. Final fallback: place at clamped first anchor
    if (!chosen) {
      const base = group.anchors[0];
      chosen = clampRectToPlot(
        {
          x: base.x - width / 2,
          y: base.y - height / 2,
          width,
          height,
        },
        plotRect
      );
    }

    occupied.push(chosen);
    placed.push({
      id: group.id,
      text,
      x: chosen.x,
      y: chosen.y,
      width: chosen.width,
      height: chosen.height,
      textX: chosen.x + chosen.width / 2,
      textY: chosen.y + chosen.height - 4.5,
    });
  }

  return placed;
}

export interface HorizontalIntersectionOptions {
  /** Known vertical asymptote x-positions; never interpolate across them. */
  verticalAsymptotes?: number[];
  /** Known removable holes `(x, y)`; exclude crossings at these points. */
  holes?: OverlayPoint[];
  /** Known local extrema `(x, y)` so tangent touches at `y = k` are preserved despite discrete sampling. */
  extrema?: OverlayPoint[];
  /** Tolerance for treating a sample point as lying directly on `y = k`. Default `1e-4`. */
  yTolerance?: number;
  /** Minimum x-spacing to keep two crossings distinct. Default `0.02`. */
  dedupeXTolerance?: number;
  /** Optional vertical jump guard within a single segment (safety net for unsplit discontinuities). */
  maxSegmentJump?: number;
  /** X-distance tolerance for excluding a removable hole. Default `0.08`. */
  holeXTolerance?: number;
  /** Y-distance tolerance for excluding a removable hole. Default `0.08`. */
  holeYTolerance?: number;
}

/**
 * Find all real intersection points `(x, k)` between a plotted curve's sampled
 * segments and the horizontal line `y = k`.
 *
 * Pure & deterministic:
 *  - Never interpolates across segment boundaries, vertical asymptotes, or large jumps.
 *  - Excludes removable holes `(x_hole, y_hole)`.
 *  - Deduplicates near-identical crossings (e.g., exact sample hits or local extrema touches).
 */
export function findHorizontalIntersections(
  segments: ReadonlyArray<ReadonlyArray<OverlayPoint>>,
  k: number,
  options: HorizontalIntersectionOptions = {}
): OverlayPoint[] {
  if (!Number.isFinite(k) || !Array.isArray(segments) || segments.length === 0) {
    return [];
  }

  const verticalAsymptotes = (options.verticalAsymptotes ?? []).filter(Number.isFinite);
  const holes = (options.holes ?? []).filter(
    (h) => Number.isFinite(h.x) && Number.isFinite(h.y)
  );
  const extrema = (options.extrema ?? []).filter(
    (ex) => Number.isFinite(ex.x) && Number.isFinite(ex.y)
  );
  const yTol = options.yTolerance ?? 1e-4;
  const dedupeXTol = options.dedupeXTolerance ?? 0.02;
  const maxJump =
    typeof options.maxSegmentJump === "number" && Number.isFinite(options.maxSegmentJump)
      ? options.maxSegmentJump
      : null;
  const holeXTol = options.holeXTolerance ?? 0.08;
  const holeYTol = options.holeYTolerance ?? 0.08;

  const rawXs: number[] = [];

  for (const seg of segments) {
    if (!Array.isArray(seg) || seg.length === 0) continue;

    // Single-point segment check
    if (seg.length === 1) {
      const p = seg[0];
      if (Number.isFinite(p.x) && Number.isFinite(p.y) && Math.abs(p.y - k) <= yTol) {
        rawXs.push(p.x);
      }
      continue;
    }

    for (let i = 0; i < seg.length - 1; i++) {
      const p0 = seg[i];
      const p1 = seg[i + 1];
      if (
        !Number.isFinite(p0.x) ||
        !Number.isFinite(p0.y) ||
        !Number.isFinite(p1.x) ||
        !Number.isFinite(p1.y)
      ) {
        continue;
      }

      const d0 = p0.y - k;
      const d1 = p1.y - k;

      // Exact/near-exact hits on sample points
      if (Math.abs(d0) <= yTol) {
        rawXs.push(p0.x);
      }
      if (Math.abs(d1) <= yTol) {
        rawXs.push(p1.x);
      }

      // Skip interpolation if a vertical asymptote lies between p0.x and p1.x
      const xLo = Math.min(p0.x, p1.x);
      const xHi = Math.max(p0.x, p1.x);
      const crossesVA = verticalAsymptotes.some(
        (va) => va >= xLo - 1e-7 && va <= xHi + 1e-7
      );
      if (crossesVA) {
        continue;
      }

      // Skip interpolation across extreme vertical discontinuity jumps
      if (maxJump !== null && Math.abs(p1.y - p0.y) > maxJump) {
        continue;
      }

      // Strict sign change -> linear interpolation
      if ((d0 < -yTol && d1 > yTol) || (d0 > yTol && d1 < -yTol)) {
        const denom = d1 - d0;
        if (Math.abs(denom) > EPS) {
          const t = -d0 / denom;
          if (t >= 0 && t <= 1) {
            rawXs.push(p0.x + t * (p1.x - p0.x));
          }
        }
      }
    }
  }

  // Include exact local extrema touches when `k` sits right on an extremum level
  for (const ex of extrema) {
    if (Math.abs(ex.y - k) <= Math.max(yTol, 1e-3)) {
      rawXs.push(ex.x);
    }
  }

  // Exclude removable holes `(x_hole, y_hole)`
  const filteredXs = rawXs.filter(
    (xCross) =>
      !holes.some(
        (h) =>
          Math.abs(xCross - h.x) <= holeXTol && Math.abs(k - h.y) <= holeYTol
      )
  );

  if (filteredXs.length === 0) return [];

  // Sort ascending and deduplicate clusters within `dedupeXTol`
  filteredXs.sort((a, b) => a - b);

  const merged: OverlayPoint[] = [];
  let clusterSum = filteredXs[0];
  let clusterCount = 1;
  let clusterLast = filteredXs[0];

  for (let i = 1; i < filteredXs.length; i++) {
    const xVal = filteredXs[i];
    if (xVal - clusterLast <= dedupeXTol) {
      clusterSum += xVal;
      clusterCount += 1;
      clusterLast = xVal;
    } else {
      merged.push({ x: clusterSum / clusterCount, y: k });
      clusterSum = xVal;
      clusterCount = 1;
      clusterLast = xVal;
    }
  }
  merged.push({ x: clusterSum / clusterCount, y: k });

  return merged;
}

export interface RootDiscussionCriticalValue {
  value: number;
  label: string;
}

/**
 * Safely parse simple MoEYS LaTeX numeric constants (integers, decimals, fractions,
 * `e`, `\pi`, `\sqrt{n}`) into a finite JS number without `eval`.
 */
export function parseSimpleLatexNumber(raw: string): number | null {
  if (!raw || typeof raw !== "string") return null;
  let s = raw
    .trim()
    .replace(/\\(?:displaystyle|left|right|quad|qquad|,|;|:|!)/g, "")
    .replace(/−/g, "-")
    .replace(/\s+/g, "");

  if (!s || /\\infty|∞|x|y|k|m/i.test(s.replace(/\\pi/g, "").replace(/\\sqrt/g, "").replace(/\\frac/g, ""))) {
    // Allow standalone `e` or `e^n`, reject arbitrary variables
    if (!/^[+-]?(?:\d+(?:\.\d+)?|e(?:\^\{?[+-]?\d+\}?)?)$/.test(s)) {
      // Continue below only for known LaTeX constructs
      if (!/^[-+]?(?:\\frac\{[^{}]+\}\{[^{}]+\}|\\sqrt\{[^{}]+\}|\\pi|\d+(?:\.\d+)?)$/.test(s)) {
        return null;
      }
    }
  }

  let sign = 1;
  if (s.startsWith("-")) {
    sign = -1;
    s = s.slice(1);
  } else if (s.startsWith("+")) {
    s = s.slice(1);
  }

  // Plain number
  if (/^\d+(?:\.\d+)?$/.test(s)) {
    const n = Number(s);
    return Number.isFinite(n) ? sign * n : null;
  }

  // Exact constants `e`, `\pi`
  if (s === "e") return sign * Math.E;
  if (s === "\\pi") return sign * Math.PI;

  // `e^n` or `e^{n}`
  const expMatch = s.match(/^e\^\{?([+-]?\d+(?:\.\d+)?)\}?$/);
  if (expMatch) {
    const p = Number(expMatch[1]);
    return Number.isFinite(p) ? sign * Math.exp(p) : null;
  }

  // `\sqrt{n}`
  const sqrtMatch = s.match(/^\\sqrt\{(\d+(?:\.\d+)?)\}$/);
  if (sqrtMatch) {
    const inner = Number(sqrtMatch[1]);
    return Number.isFinite(inner) && inner >= 0 ? sign * Math.sqrt(inner) : null;
  }

  // `\frac{num}{den}`
  const fracMatch = s.match(/^\\frac\{([^{}]+)\}\{([^{}]+)\}$/);
  if (fracMatch) {
    const num = parseSimpleLatexNumber(fracMatch[1]);
    const den = parseSimpleLatexNumber(fracMatch[2]);
    if (num !== null && den !== null && Math.abs(den) > EPS) {
      return sign * (num / den);
    }
  }

  return null;
}
