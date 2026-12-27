"use client";

import { useMemo, useRef, useState } from "react";
import type { Language } from "@/types/solver";
import type {
  PlotData,
  PlotLine,
  PlotPoint,
  StudyTaskResult,
} from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import {
  computeNiceTicks,
  computeSmartViewport,
  formatTickNumber,
  type GraphPoint,
} from "@/lib/graphViewport";
import {
  buildLineLabelAnchors,
  clipLineToViewport,
  findHorizontalIntersections,
  formatOverlayLabel,
  parseSimpleLatexNumber,
  placeOverlayLabels,
  type LabelCandidateGroup,
  type OverlayPoint,
  type RootDiscussionCriticalValue,
} from "@/lib/graphOverlays";
import { useGraphPanZoom } from "@/lib/useGraphPanZoom";
import { MathDisplay } from "@/components/MathDisplay";

interface FunctionGraphProps {
  plotData: PlotData;
  results?: StudyTaskResult[];
  language: Language;
}

const SVG_W = 600;
const SVG_H = 380;
const PAD_L = 44;
const PAD_R = 22;
const PAD_T = 20;
const PAD_B = 34;
const PLOT_W = SVG_W - PAD_L - PAD_R;
const PLOT_H = SVG_H - PAD_T - PAD_B;
const PLOT_RECT = { x: PAD_L, y: PAD_T, width: PLOT_W, height: PLOT_H };
const ZOOM_CONTROLS_RESERVED = {
  x: PAD_L + PLOT_W - 124,
  y: PAD_T,
  width: 124,
  height: 44,
};

function formatMarkerOverlayLabel(
  kind: string,
  label: string,
  x: number,
  y: number
): string {
  const coords = `(${formatTickNumber(x)}, ${formatTickNumber(y)})`;
  if (kind === "tangent_point") {
    const formatted = formatOverlayLabel(label);
    // Keep short named point like `A(0, 1)` or `A₁(1, 2)` when readable; fallback to `A(x, y)`
    if (formatted && formatted.length <= 18) return formatted;
    const prefix = formatted.match(/^([A-Za-z][₀-₉]?)\(/)?.[1] ?? "A";
    return `${prefix}${coords}`;
  }
  if (kind === "point" && label.startsWith("I(")) {
    return `I${coords}`;
  }
  return coords;
}

export function FunctionGraph({
  plotData,
  results,
  language,
}: FunctionGraphProps) {
  const t = UI_STRINGS[language];
  const svgRef = useRef<SVGSVGElement | null>(null);

  const [showPrimary, setShowPrimary] = useState(true);
  const [showAux, setShowAux] = useState(true);
  const [showAsymptotes, setShowAsymptotes] = useState(true);
  const [showTangents, setShowTangents] = useState(true);
  const [showMarkers, setShowMarkers] = useState(true);
  const [showKLine, setShowKLine] = useState(true);
  const [kState, setKState] = useState<{ key: string; value: number } | null>(
    null
  );
  const [traceEnabled, setTraceEnabled] = useState(false);
  const [traceIndex, setTraceIndex] = useState<number>(0);

  const primaryCurve = useMemo(
    () =>
      plotData.curves.find((c) => c.name === "f" || c.name === "(C_f)") ??
      plotData.curves[0] ??
      null,
    [plotData.curves]
  );

  const auxCurve = useMemo(
    () =>
      plotData.curves.find(
        (c) =>
          c !== primaryCurve &&
          (c.name === "g" || c.name === "(C_g)" || plotData.curves.length > 1)
      ) ?? null,
    [plotData.curves, primaryCurve]
  );

  // Smart auto-framing around extrema, inflection points, intercepts & asymptote intersections
  const initialViewport = useMemo(() => {
    const featurePoints: GraphPoint[] = [];

    for (const mk of plotData.markers) {
      if (Number.isFinite(mk.x) && Number.isFinite(mk.y)) {
        featurePoints.push({ x: mk.x, y: mk.y });
      }
    }

    const vertXs: number[] = [];
    const nonVertLines: Array<{ m: number; b: number }> = [];
    for (const asym of plotData.asymptotes) {
      if (asym.kind === "vertical_asymptote" && typeof asym.x_const === "number") {
        vertXs.push(asym.x_const);
        featurePoints.push({ x: asym.x_const, y: 0 });
      } else if (
        typeof asym.slope === "number" &&
        typeof asym.intercept === "number"
      ) {
        nonVertLines.push({ m: asym.slope, b: asym.intercept });
        featurePoints.push({ x: 0, y: asym.intercept });
      }
    }

    for (const vx of vertXs) {
      for (const line of nonVertLines) {
        featurePoints.push({ x: vx, y: line.m * vx + line.b });
      }
    }

    const backendFallback = {
      xMin: plotData.x_min,
      xMax: plotData.x_max,
      yMin: plotData.y_min,
      yMax: plotData.y_max,
    };

    if (featurePoints.length === 0) {
      return computeSmartViewport([], { fallback: backendFallback });
    }

    // Keep origin visible when all key features are nearby for textbook orientation
    const maxAbs = featurePoints.reduce(
      (acc, pt) => Math.max(acc, Math.abs(pt.x), Math.abs(pt.y)),
      0
    );
    if (maxAbs <= 12) {
      featurePoints.push({ x: 0, y: 0 });
    }

    return computeSmartViewport(featurePoints, {
      paddingRatio: 0.25,
      minSpan: 8,
      maxSpan: 80,
      fallback: backendFallback,
    });
  }, [
    plotData.asymptotes,
    plotData.markers,
    plotData.x_max,
    plotData.x_min,
    plotData.y_max,
    plotData.y_min,
  ]);

  const {
    viewport,
    isDragging,
    isModified,
    zoomIn,
    zoomOut,
    reset,
    pointerHandlers,
  } = useGraphPanZoom({
    svgRef,
    initialViewport,
    bounds: {
      svgWidth: SVG_W,
      svgHeight: SVG_H,
      padLeft: PAD_L,
      padRight: PAD_R,
      padTop: PAD_T,
      padBottom: PAD_B,
    },
  });

  const { xMin, xMax, yMin, yMax } = viewport;

  // Extract `f(x) = k` root-discussion configuration only when a solved root_discussion task exists
  const rootDiscussionConfig = useMemo(() => {
    if (!results || results.length === 0) return null;
    const task = results.find(
      (r) => r.type === "root_discussion" && r.status === "solved"
    );
    if (!task) return null;

    const rawParam =
      task.data && typeof task.data.param_name === "string"
        ? task.data.param_name.trim()
        : "";
    const paramName = rawParam || "k";

    const crits: RootDiscussionCriticalValue[] = [];
    const addCrit = (val: number, label: string) => {
      if (!Number.isFinite(val)) return;
      if (crits.some((c) => Math.abs(c.value - val) < 1e-3)) return;
      crits.push({ value: val, label });
    };

    const rawCritLatex = task.data?.critical_y_latex;
    if (Array.isArray(rawCritLatex)) {
      for (const item of rawCritLatex) {
        if (typeof item !== "string") continue;
        const parsed = parseSimpleLatexNumber(item);
        if (parsed !== null) {
          addCrit(parsed, formatOverlayLabel(item) || formatTickNumber(parsed));
        }
      }
    }

    const extremaPoints: OverlayPoint[] = [];
    for (const mk of plotData.markers) {
      if (mk.kind === "extremum" && Number.isFinite(mk.x) && Number.isFinite(mk.y)) {
        extremaPoints.push({ x: mk.x, y: mk.y });
        addCrit(
          mk.y,
          formatOverlayLabel(mk.y_latex) || formatTickNumber(mk.y)
        );
      }
    }

    const verticalAsymptotes: number[] = [];
    for (const asym of plotData.asymptotes) {
      if (
        asym.kind === "vertical_asymptote" &&
        typeof asym.x_const === "number" &&
        Number.isFinite(asym.x_const)
      ) {
        verticalAsymptotes.push(asym.x_const);
      } else if (
        asym.kind === "horizontal_asymptote" &&
        typeof asym.intercept === "number" &&
        Number.isFinite(asym.intercept)
      ) {
        addCrit(asym.intercept, formatTickNumber(asym.intercept));
      }
    }

    crits.sort((a, b) => a.value - b.value);

    // Compute sensible slider range around initial viewport & critical values
    let minBound = initialViewport.yMin;
    let maxBound = initialViewport.yMax;
    for (const c of crits) {
      if (c.value - 1 < minBound) minBound = c.value - 1;
      if (c.value + 1 > maxBound) maxBound = c.value + 1;
    }
    const sliderMin = Math.floor(minBound * 10) / 10;
    const sliderMax = Math.ceil(maxBound * 10) / 10;
    const span = Math.max(1, sliderMax - sliderMin);
    const sliderStep = span <= 12 ? 0.05 : span <= 30 ? 0.1 : 0.25;

    let defaultK = 0;
    if (crits.length >= 2) {
      defaultK = Math.round(((crits[0].value + crits[1].value) / 2) * 100) / 100;
    } else if (crits.length === 1) {
      const candidate = Math.round((crits[0].value + 1) * 100) / 100;
      defaultK = candidate <= sliderMax - 0.5 ? candidate : crits[0].value;
    } else if (0 < sliderMin || 0 > sliderMax) {
      defaultK = Math.round(((sliderMin + sliderMax) / 2) * 100) / 100;
    }

    return {
      paramName,
      criticalValues: crits,
      extremaPoints,
      verticalAsymptotes,
      sliderMin,
      sliderMax,
      sliderStep,
      defaultK,
      key: `${paramName}:${plotData.x_min}:${plotData.x_max}:${primaryCurve?.latex ?? ""}`,
    };
  }, [
    results,
    plotData.markers,
    plotData.asymptotes,
    plotData.x_min,
    plotData.x_max,
    initialViewport.yMin,
    initialViewport.yMax,
    primaryCurve?.latex,
  ]);

  const kValue = rootDiscussionConfig
    ? kState && kState.key === rootDiscussionConfig.key
      ? kState.value
      : rootDiscussionConfig.defaultK
    : 0;

  const setKValue = (next: number) => {
    if (!rootDiscussionConfig || !Number.isFinite(next)) return;
    setKState({ key: rootDiscussionConfig.key, value: next });
  };

  const kIntersections = useMemo(() => {
    if (!rootDiscussionConfig || !primaryCurve) return [];
    return findHorizontalIntersections(primaryCurve.segments, kValue, {
      verticalAsymptotes: rootDiscussionConfig.verticalAsymptotes,
      extrema: rootDiscussionConfig.extremaPoints,
      maxSegmentJump: (initialViewport.yMax - initialViewport.yMin) * 0.9,
    });
  }, [
    rootDiscussionConfig,
    primaryCurve,
    kValue,
    initialViewport.yMax,
    initialViewport.yMin,
  ]);

  // Flatten primary curve points for smooth trace slider within current view
  const traceSamples = useMemo(() => {
    if (!primaryCurve) return [];
    const pts: PlotPoint[] = [];
    for (const seg of primaryCurve.segments) {
      for (const p of seg) {
        if (
          Number.isFinite(p.x) &&
          Number.isFinite(p.y) &&
          p.x >= xMin &&
          p.x <= xMax &&
          p.y >= yMin &&
          p.y <= yMax
        ) {
          pts.push(p);
        }
      }
    }
    pts.sort((a, b) => a.x - b.x);
    return pts;
  }, [primaryCurve, xMax, xMin, yMax, yMin]);

  const toSvgX = (x: number) => PAD_L + ((x - xMin) / (xMax - xMin || 1)) * PLOT_W;
  const toSvgY = (y: number) => PAD_T + ((yMax - y) / (yMax - yMin || 1)) * PLOT_H;

  // Clip asymptotes & tangents to the live zoomed/panned viewport and place non-overlapping labels
  const overlayLayout = useMemo(() => {
    const mapX = (x: number) => PAD_L + ((x - xMin) / (xMax - xMin || 1)) * PLOT_W;
    const mapY = (y: number) => PAD_T + ((yMax - y) / (yMax - yMin || 1)) * PLOT_H;

    const clippedAsymptotes: Array<{
      id: string;
      line: PlotLine;
      p0: OverlayPoint;
      p1: OverlayPoint;
    }> = [];
    const clippedTangents: Array<{
      id: string;
      line: PlotLine;
      p0: OverlayPoint;
      p1: OverlayPoint;
    }> = [];
    let clippedKLine: { p0: OverlayPoint; p1: OverlayPoint } | null = null;
    const candidateGroups: LabelCandidateGroup[] = [];

    if (rootDiscussionConfig && showKLine) {
      const seg = clipLineToViewport(
        {
          kind: "horizontal_asymptote",
          label: `y = ${rootDiscussionConfig.paramName}`,
          latex: `y = ${rootDiscussionConfig.paramName}`,
          slope: 0,
          intercept: kValue,
        },
        viewport
      );
      if (seg) {
        const p0 = { x: mapX(seg[0].x), y: mapY(seg[0].y) };
        const p1 = { x: mapX(seg[1].x), y: mapY(seg[1].y) };
        clippedKLine = { p0, p1 };
        const kLabelText = `y = ${rootDiscussionConfig.paramName} = ${formatTickNumber(kValue)}`;
        candidateGroups.push({
          id: "k-line",
          text: kLabelText,
          anchors: buildLineLabelAnchors(p0, p1, "horizontal_asymptote"),
        });
      }
    }

    if (showAsymptotes) {
      plotData.asymptotes.forEach((asym, idx) => {
        const seg = clipLineToViewport(asym, viewport);
        if (!seg) return;
        const p0 = { x: mapX(seg[0].x), y: mapY(seg[0].y) };
        const p1 = { x: mapX(seg[1].x), y: mapY(seg[1].y) };
        const id = `asym-${idx}`;
        clippedAsymptotes.push({ id, line: asym, p0, p1 });
        const text = formatOverlayLabel(asym.label || asym.latex);
        if (text) {
          candidateGroups.push({
            id,
            text,
            anchors: buildLineLabelAnchors(p0, p1, asym.kind),
          });
        }
      });
    }

    if (showTangents) {
      plotData.tangents.forEach((tan, idx) => {
        const seg = clipLineToViewport(tan, viewport);
        if (!seg) return;
        const p0 = { x: mapX(seg[0].x), y: mapY(seg[0].y) };
        const p1 = { x: mapX(seg[1].x), y: mapY(seg[1].y) };
        const id = `tan-${idx}`;
        clippedTangents.push({ id, line: tan, p0, p1 });
        const text = formatOverlayLabel(tan.label || tan.latex);
        if (text) {
          candidateGroups.push({
            id,
            text,
            anchors: buildLineLabelAnchors(p0, p1, "tangent"),
          });
        }
      });
    }

    if (showMarkers) {
      plotData.markers.forEach((mk, idx) => {
        if (
          !Number.isFinite(mk.x) ||
          !Number.isFinite(mk.y) ||
          mk.x < xMin ||
          mk.x > xMax ||
          mk.y < yMin ||
          mk.y > yMax
        ) {
          return;
        }
        const cx = mapX(mk.x);
        const cy = mapY(mk.y);
        const text = formatMarkerOverlayLabel(mk.kind, mk.label, mk.x, mk.y);
        candidateGroups.push({
          id: `mk-${idx}`,
          text,
          anchors: [
            { x: cx + 24, y: cy - 15 },
            { x: cx - 24, y: cy - 15 },
            { x: cx + 24, y: cy + 16 },
            { x: cx - 24, y: cy + 16 },
          ],
        });
      });
    }

    const placedList = placeOverlayLabels(candidateGroups, PLOT_RECT, [
      ZOOM_CONTROLS_RESERVED,
    ]);
    const labelById = new Map(placedList.map((item) => [item.id, item]));

    return {
      clippedAsymptotes,
      clippedTangents,
      clippedKLine,
      labelById,
    };
  }, [
    kValue,
    plotData.asymptotes,
    plotData.markers,
    plotData.tangents,
    rootDiscussionConfig,
    showAsymptotes,
    showKLine,
    showMarkers,
    showTangents,
    viewport,
    xMax,
    xMin,
    yMax,
    yMin,
  ]);

  const xTicks = useMemo(() => computeNiceTicks(xMin, xMax, 6), [xMin, xMax]);
  const yTicks = useMemo(() => computeNiceTicks(yMin, yMax, 5), [yMin, yMax]);

  const axisXInBounds = yMin <= 0 && yMax >= 0;
  const axisYInBounds = xMin <= 0 && xMax >= 0;
  const yZeroSvg = axisXInBounds ? toSvgY(0) : PAD_T + PLOT_H;
  const xZeroSvg = axisYInBounds ? toSvgX(0) : PAD_L;

  const clampedTraceIdx =
    traceSamples.length > 0
      ? Math.min(Math.max(traceIndex, 0), traceSamples.length - 1)
      : 0;
  const activeTracePoint =
    traceEnabled && traceSamples.length > 0
      ? traceSamples[clampedTraceIdx]
      : null;

  function renderSegments(segments: PlotPoint[][], stroke: string, width: number) {
    return segments.map((seg, idx) => {
      if (seg.length < 2) return null;
      const d = seg
        .map(
          (pt, i) =>
            `${i === 0 ? "M" : "L"}${toSvgX(pt.x).toFixed(2)},${toSvgY(pt.y).toFixed(2)}`
        )
        .join(" ");
      return (
        <path
          key={idx}
          d={d}
          fill="none"
          stroke={stroke}
          strokeWidth={width}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      );
    });
  }

  return (
    <section className="overflow-hidden rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
      {/* Header + Layer Visibility Toggles */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--fh-border)] px-4 py-3">
        <h3 className="khmer-safe text-sm font-bold text-[var(--fh-text)]">
          {t.fsGraphTitle}
        </h3>

        <div className="flex flex-wrap items-center gap-1.5">
          {primaryCurve && (
            <button
              type="button"
              onClick={() => setShowPrimary((v) => !v)}
              aria-pressed={showPrimary}
              className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showPrimary
                  ? "border-[var(--fh-cta-bg)] bg-[var(--fh-elevated)] text-[var(--fh-text)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-[var(--fh-cta-bg)]" />
              <MathDisplay
                latex={
                  primaryCurve.name.startsWith("(")
                    ? primaryCurve.name
                    : `(C_${primaryCurve.name})`
                }
              />
            </button>
          )}

          {auxCurve && (
            <button
              type="button"
              onClick={() => setShowAux((v) => !v)}
              aria-pressed={showAux}
              className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showAux
                  ? "border-[#059669] bg-[var(--fh-elevated)] text-[var(--fh-text)] dark:border-[#10B981]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-[#059669] dark:bg-[#10B981]" />
              <MathDisplay latex="(C_g)" />
            </button>
          )}

          {plotData.asymptotes.length > 0 && (
            <button
              type="button"
              onClick={() => setShowAsymptotes((v) => !v)}
              aria-pressed={showAsymptotes}
              className={`khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showAsymptotes
                  ? "border-[var(--fh-text)]/40 bg-[var(--fh-elevated)] text-[var(--fh-text)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="w-3 border-t-2 border-dashed border-[var(--fh-muted)]" />
              <span>{t.fsGraphAsymptotesLayer}</span>
            </button>
          )}

          {plotData.tangents.length > 0 && (
            <button
              type="button"
              onClick={() => setShowTangents((v) => !v)}
              aria-pressed={showTangents}
              className={`khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showTangents
                  ? "border-[#D97706] bg-[var(--fh-elevated)] text-[var(--fh-text)] dark:border-[#F59E0B]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="w-3 border-t-2 border-[#D97706] dark:border-[#F59E0B]" />
              <span>{t.fsGraphTangentsLayer}</span>
            </button>
          )}

          {plotData.markers.length > 0 && (
            <button
              type="button"
              onClick={() => setShowMarkers((v) => !v)}
              aria-pressed={showMarkers}
              className={`khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showMarkers
                  ? "border-[var(--fh-text)]/40 bg-[var(--fh-elevated)] text-[var(--fh-text)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="h-2 w-2 rounded-full border-2 border-[var(--fh-text)] bg-[var(--fh-surface)]" />
              <span>{t.fsGraphPointsLayer}</span>
            </button>
          )}

          {rootDiscussionConfig && (
            <button
              type="button"
              onClick={() => setShowKLine((v) => !v)}
              aria-pressed={showKLine}
              className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                showKLine
                  ? "border-[#E11D48] bg-[var(--fh-elevated)] text-[var(--fh-text)] dark:border-[#FFFFFF]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] opacity-60"
              }`}
            >
              <span className="w-3 border-t-2 border-dotted border-[#E11D48] dark:border-[#FFFFFF]" />
              <MathDisplay latex={`y = ${rootDiscussionConfig.paramName}`} />
            </button>
          )}

          {traceSamples.length > 1 && (
            <button
              type="button"
              onClick={() => {
                setTraceEnabled((prev) => {
                  const next = !prev;
                  if (next) {
                    setTraceIndex(Math.floor(traceSamples.length / 2));
                  }
                  return next;
                });
              }}
              aria-pressed={traceEnabled}
              className={`khmer-safe inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors sm:min-h-[36px] ${
                traceEnabled
                  ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              <svg
                className="h-3.5 w-3.5 shrink-0"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <circle cx="12" cy="12" r="3" />
                <path d="M12 2v4M12 18v4M2 12h4M18 12h4" />
              </svg>
              <span>{t.fsTracePointLabel}</span>
            </button>
          )}
        </div>
      </div>

      {/* Interactive SVG Coordinate Plane */}
      <div className="bg-[var(--fh-canvas)] p-2.5 sm:p-3">
        <div className="relative">
          {/* Compact Theme-Aware Zoom & Reset Controls */}
          <div
            role="group"
            aria-label={language === "km" ? "គ្រប់គ្រងពង្រីកក្រាហ្វិក" : "Graph zoom controls"}
            className="absolute top-2 right-2 z-10 flex items-center gap-0.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]/92 p-0.5 shadow-sm backdrop-blur-sm dark:shadow-none"
          >
            <button
              type="button"
              onClick={zoomIn}
              aria-label={language === "km" ? "ពង្រីក" : "Zoom in"}
              title={language === "km" ? "ពង្រីក" : "Zoom in"}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-base font-bold text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[#0075ff] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:hover:text-[#ffffff] dark:focus-visible:ring-[#ffffff]"
            >
              +
            </button>
            <button
              type="button"
              onClick={zoomOut}
              aria-label={language === "km" ? "បង្រួម" : "Zoom out"}
              title={language === "km" ? "បង្រួម" : "Zoom out"}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-base font-bold text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[#0075ff] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:hover:text-[#ffffff] dark:focus-visible:ring-[#ffffff]"
            >
              −
            </button>
            <button
              type="button"
              onClick={reset}
              disabled={!isModified}
              aria-label={language === "km" ? "កំណត់ក្រាហ្វិកឡើងវិញ" : "Reset graph view"}
              title={language === "km" ? "កំណត់ឡើងវិញ" : "Reset view"}
              className={`flex h-9 w-9 items-center justify-center rounded-lg transition-colors active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] disabled:opacity-35 dark:focus-visible:ring-[#ffffff] ${
                isModified
                  ? "text-[#0075ff] hover:bg-[var(--fh-elevated)] dark:text-[#ffffff]"
                  : "text-[var(--fh-muted)]"
              }`}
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
                <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
                <path d="M3 3v5h5" />
              </svg>
            </button>
          </div>

          <svg
            ref={svgRef}
            viewBox={`0 0 ${SVG_W} ${SVG_H}`}
            style={{ touchAction: "none" }}
            {...pointerHandlers}
            className={`h-auto w-full select-none rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] ${
              isDragging ? "cursor-grabbing" : "cursor-grab"
            }`}
            role="img"
            aria-label={t.fsGraphTitle}
          >
          <defs>
            <clipPath id="fs-graph-clip">
              <rect x={PAD_L} y={PAD_T} width={PLOT_W} height={PLOT_H} />
            </clipPath>
          </defs>

          {/* Grid Lines & Tick Labels */}
          {xTicks.map((xv) => {
            const sx = toSvgX(xv);
            return (
              <g key={`xt-${xv}`}>
                <line
                  x1={sx}
                  y1={PAD_T}
                  x2={sx}
                  y2={PAD_T + PLOT_H}
                  stroke="var(--fh-border)"
                  strokeWidth="1"
                  strokeOpacity="0.7"
                />
                {xv !== 0 && (
                  <text
                    x={sx}
                    y={
                      axisXInBounds
                        ? Math.min(yZeroSvg + 14, PAD_T + PLOT_H + 16)
                        : PAD_T + PLOT_H + 16
                    }
                    textAnchor="middle"
                    fill="var(--fh-muted)"
                    fontSize="10"
                  >
                    {formatTickNumber(xv)}
                  </text>
                )}
              </g>
            );
          })}

          {yTicks.map((yv) => {
            const sy = toSvgY(yv);
            return (
              <g key={`yt-${yv}`}>
                <line
                  x1={PAD_L}
                  y1={sy}
                  x2={PAD_L + PLOT_W}
                  y2={sy}
                  stroke="var(--fh-border)"
                  strokeWidth="1"
                  strokeOpacity="0.7"
                />
                {yv !== 0 && (
                  <text
                    x={
                      axisYInBounds
                        ? Math.max(xZeroSvg - 6, PAD_L - 6)
                        : PAD_L - 6
                    }
                    y={sy + 3.5}
                    textAnchor="end"
                    fill="var(--fh-muted)"
                    fontSize="10"
                  >
                    {formatTickNumber(yv)}
                  </text>
                )}
              </g>
            );
          })}

          {/* Coordinate Axes */}
          {axisXInBounds && (
            <g>
              <line
                x1={PAD_L}
                y1={yZeroSvg}
                x2={PAD_L + PLOT_W}
                y2={yZeroSvg}
                stroke="var(--fh-text)"
                strokeOpacity="0.65"
                strokeWidth="1.4"
              />
              <polygon
                points={`${PAD_L + PLOT_W},${yZeroSvg} ${PAD_L + PLOT_W - 7},${yZeroSvg - 3.5} ${PAD_L + PLOT_W - 7},${yZeroSvg + 3.5}`}
                fill="var(--fh-text)"
                fillOpacity="0.7"
              />
              <text
                x={PAD_L + PLOT_W - 4}
                y={yZeroSvg - 8}
                textAnchor="end"
                fill="var(--fh-text)"
                fontSize="11"
                fontWeight="700"
              >
                x
              </text>
            </g>
          )}

          {axisYInBounds && (
            <g>
              <line
                x1={xZeroSvg}
                y1={PAD_T + PLOT_H}
                x2={xZeroSvg}
                y2={PAD_T}
                stroke="var(--fh-text)"
                strokeOpacity="0.65"
                strokeWidth="1.4"
              />
              <polygon
                points={`${xZeroSvg},${PAD_T} ${xZeroSvg - 3.5},${PAD_T + 7} ${xZeroSvg + 3.5},${PAD_T + 7}`}
                fill="var(--fh-text)"
                fillOpacity="0.7"
              />
              <text
                x={xZeroSvg + 8}
                y={PAD_T + 10}
                fill="var(--fh-text)"
                fontSize="11"
                fontWeight="700"
              >
                y
              </text>
            </g>
          )}

          {axisXInBounds && axisYInBounds && (
            <text
              x={xZeroSvg - 7}
              y={yZeroSvg + 13}
              textAnchor="end"
              fill="var(--fh-muted)"
              fontSize="10"
              fontWeight="600"
            >
              O
            </text>
          )}

          {/* Clipped Plot Layers */}
          <g clipPath="url(#fs-graph-clip)">
            {/* Asymptotes (dashed BacII style + non-overlapping labels) */}
            {showAsymptotes &&
              overlayLayout.clippedAsymptotes.map(({ id, line, p0, p1 }) => {
                const lbl = overlayLayout.labelById.get(id);
                return (
                  <g key={id}>
                    <line
                      x1={p0.x}
                      y1={p0.y}
                      x2={p1.x}
                      y2={p1.y}
                      stroke="var(--fh-muted)"
                      strokeWidth="1.5"
                      strokeDasharray="6 4"
                    >
                      <title>{line.label || line.latex}</title>
                    </line>
                    {lbl && (
                      <g pointerEvents="none">
                        <rect
                          x={lbl.x}
                          y={lbl.y}
                          width={lbl.width}
                          height={lbl.height}
                          rx="3"
                          fill="var(--fh-surface)"
                          fillOpacity="0.9"
                          stroke="var(--fh-border)"
                          strokeWidth="0.75"
                        />
                        <text
                          x={lbl.textX}
                          y={lbl.textY}
                          textAnchor="middle"
                          fill="var(--fh-muted)"
                          fontSize="9.5"
                          fontWeight="600"
                        >
                          {lbl.text}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}

            {/* Tangent Lines (solid distinct overlay + non-overlapping labels) */}
            {showTangents &&
              overlayLayout.clippedTangents.map(({ id, line, p0, p1 }) => {
                const lbl = overlayLayout.labelById.get(id);
                return (
                  <g key={id}>
                    <line
                      x1={p0.x}
                      y1={p0.y}
                      x2={p1.x}
                      y2={p1.y}
                      stroke="#D97706"
                      strokeWidth="1.8"
                    >
                      <title>{line.label || line.latex}</title>
                    </line>
                    {lbl && (
                      <g pointerEvents="none">
                        <rect
                          x={lbl.x}
                          y={lbl.y}
                          width={lbl.width}
                          height={lbl.height}
                          rx="3"
                          fill="var(--fh-surface)"
                          fillOpacity="0.92"
                          stroke="#D97706"
                          strokeOpacity="0.5"
                          strokeWidth="0.8"
                        />
                        <text
                          x={lbl.textX}
                          y={lbl.textY}
                          textAnchor="middle"
                          fill="#D97706"
                          fontSize="9.5"
                          fontWeight="700"
                        >
                          {lbl.text}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}

            {/* Auxiliary Curve (C_g) */}
            {showAux &&
              auxCurve &&
              renderSegments(auxCurve.segments, "#059669", 2.1)}

            {/* Primary Curve (C_f) */}
            {showPrimary &&
              primaryCurve &&
              renderSegments(primaryCurve.segments, "var(--fh-cta-bg)", 2.5)}

            {/* Interactive y = k Horizontal Line + Intersection Markers */}
            {rootDiscussionConfig && showKLine && overlayLayout.clippedKLine && (
              <g>
                <line
                  x1={overlayLayout.clippedKLine.p0.x}
                  y1={overlayLayout.clippedKLine.p0.y}
                  x2={overlayLayout.clippedKLine.p1.x}
                  y2={overlayLayout.clippedKLine.p1.y}
                  className="stroke-[#E11D48] dark:stroke-[#FFFFFF]"
                  strokeWidth="1.9"
                  strokeDasharray="8 3 2 3"
                >
                  <title>{`y = ${rootDiscussionConfig.paramName} = ${formatTickNumber(kValue)}`}</title>
                </line>
                {(() => {
                  const lbl = overlayLayout.labelById.get("k-line");
                  if (!lbl) return null;
                  return (
                    <g pointerEvents="none">
                      <rect
                        x={lbl.x}
                        y={lbl.y}
                        width={lbl.width}
                        height={lbl.height}
                        rx="4"
                        fill="var(--fh-surface)"
                        fillOpacity="0.94"
                        className="stroke-[#E11D48]/60 dark:stroke-[#FFFFFF]/65"
                        strokeWidth="0.9"
                      />
                      <text
                        x={lbl.textX}
                        y={lbl.textY}
                        textAnchor="middle"
                        className="fill-[#E11D48] dark:fill-[#FFFFFF]"
                        fontSize="9.5"
                        fontWeight="700"
                      >
                        {lbl.text}
                      </text>
                    </g>
                  );
                })()}
                {kIntersections.map((pt, idx) => {
                  if (
                    pt.x < xMin ||
                    pt.x > xMax ||
                    pt.y < yMin ||
                    pt.y > yMax
                  ) {
                    return null;
                  }
                  const cx = toSvgX(pt.x);
                  const cy = toSvgY(pt.y);
                  return (
                    <g key={`k-int-${idx}`}>
                      <circle
                        cx={cx}
                        cy={cy}
                        r="7"
                        fill="none"
                        className="stroke-[#E11D48]/35 dark:stroke-[#FFFFFF]/40"
                        strokeWidth="1.5"
                      />
                      <circle
                        cx={cx}
                        cy={cy}
                        r="4.6"
                        className="fill-[#E11D48] dark:fill-[#FFFFFF]"
                        stroke="var(--fh-surface)"
                        strokeWidth="2"
                      >
                        <title>{`(${formatTickNumber(pt.x)}, ${formatTickNumber(pt.y)})`}</title>
                      </circle>
                    </g>
                  );
                })}
              </g>
            )}

            {/* Key Markers (with BacII horizontal tangent ticks at extrema & distinct tangency dots) */}
            {showMarkers &&
              plotData.markers.map((mk, idx) => {
                if (
                  !Number.isFinite(mk.x) ||
                  !Number.isFinite(mk.y) ||
                  mk.x < xMin ||
                  mk.x > xMax ||
                  mk.y < yMin ||
                  mk.y > yMax
                ) {
                  return null;
                }
                const cx = toSvgX(mk.x);
                const cy = toSvgY(mk.y);
                const isTangentPt = mk.kind === "tangent_point";
                const isExtremum = mk.kind === "extremum";
                const lbl = overlayLayout.labelById.get(`mk-${idx}`);
                return (
                  <g key={`mk-${idx}`}>
                    {/* Classic MoEYS BacII short horizontal tangent indicator (↔) at local extrema */}
                    {isExtremum && showTangents && (
                      <g stroke="#D97706" strokeWidth="1.35" strokeLinecap="round">
                        <line x1={cx - 14} y1={cy} x2={cx + 14} y2={cy} />
                        <path
                          d={`M${cx - 10.5},${cy - 2.6} L${cx - 14.5},${cy} L${cx - 10.5},${cy + 2.6}`}
                          fill="none"
                        />
                        <path
                          d={`M${cx + 10.5},${cy - 2.6} L${cx + 14.5},${cy} L${cx + 10.5},${cy + 2.6}`}
                          fill="none"
                        />
                      </g>
                    )}
                    <circle
                      cx={cx}
                      cy={cy}
                      r={isTangentPt ? "5" : "4.5"}
                      fill={isTangentPt ? "#D97706" : "var(--fh-surface)"}
                      stroke={isTangentPt ? "var(--fh-surface)" : "var(--fh-cta-bg)"}
                      strokeWidth="2"
                    >
                      <title>{mk.label}</title>
                    </circle>
                    {isTangentPt && (
                      <circle
                        cx={cx}
                        cy={cy}
                        r="6.2"
                        fill="none"
                        stroke="#D97706"
                        strokeOpacity="0.45"
                        strokeWidth="1.1"
                      />
                    )}
                    {lbl && (
                      <g pointerEvents="none">
                        <rect
                          x={lbl.x}
                          y={lbl.y}
                          width={lbl.width}
                          height={lbl.height}
                          rx="3"
                          fill="var(--fh-surface)"
                          fillOpacity="0.88"
                        />
                        <text
                          x={lbl.textX}
                          y={lbl.textY}
                          textAnchor="middle"
                          fill={isTangentPt ? "#D97706" : "var(--fh-text)"}
                          fontSize="9.5"
                          fontWeight={isTangentPt ? "700" : "600"}
                        >
                          {lbl.text}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}

            {/* Active Trace Point Crosshair + Dot */}
            {activeTracePoint && (
              <g>
                <line
                  x1={toSvgX(activeTracePoint.x)}
                  y1={PAD_T}
                  x2={toSvgX(activeTracePoint.x)}
                  y2={PAD_T + PLOT_H}
                  stroke="var(--fh-cta-bg)"
                  strokeOpacity="0.35"
                  strokeDasharray="3 3"
                  strokeWidth="1.1"
                />
                <line
                  x1={PAD_L}
                  y1={toSvgY(activeTracePoint.y)}
                  x2={PAD_L + PLOT_W}
                  y2={toSvgY(activeTracePoint.y)}
                  stroke="var(--fh-cta-bg)"
                  strokeOpacity="0.35"
                  strokeDasharray="3 3"
                  strokeWidth="1.1"
                />
                <circle
                  cx={toSvgX(activeTracePoint.x)}
                  cy={toSvgY(activeTracePoint.y)}
                  r="6"
                  fill="var(--fh-cta-bg)"
                  stroke="var(--fh-surface)"
                  strokeWidth="2"
                />
              </g>
            )}
          </g>
        </svg>
        </div>
      </div>

      {/* Compact Textbook Equation Legend for Active Asymptotes & Tangents */}
      {((showAsymptotes && plotData.asymptotes.length > 0) ||
        (showTangents && plotData.tangents.length > 0)) && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-2.5 text-xs text-[var(--fh-text)]">
          {showAsymptotes &&
            plotData.asymptotes.map((asym, idx) => (
              <div
                key={`leg-asym-${idx}`}
                className="inline-flex max-w-full items-center gap-1.5 overflow-x-auto no-scrollbar"
              >
                <span
                  className="w-3.5 shrink-0 border-t-2 border-dashed border-[var(--fh-muted)]"
                  aria-hidden="true"
                />
                <MathDisplay
                  latex={asym.latex || asym.label}
                  className="whitespace-nowrap text-[var(--fh-muted)]"
                />
              </div>
            ))}
          {showTangents &&
            plotData.tangents.map((tan, idx) => (
              <div
                key={`leg-tan-${idx}`}
                className="inline-flex max-w-full items-center gap-1.5 overflow-x-auto no-scrollbar"
              >
                <span
                  className="w-3.5 shrink-0 border-t-2 border-[#D97706] dark:border-[#F59E0B]"
                  aria-hidden="true"
                />
                <MathDisplay
                  latex={tan.latex || tan.label}
                  className="whitespace-nowrap text-[var(--fh-text)]"
                />
              </div>
            ))}
        </div>
      )}

      {/* Interactive y = k Root Discussion Control Bar (only when root_discussion task is present) */}
      {rootDiscussionConfig && (
        <div className="border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="khmer-safe text-xs font-semibold text-[var(--fh-muted)]">
              {language === "km"
                ? `បន្ទាត់ y = ${rootDiscussionConfig.paramName}`
                : `Line y = ${rootDiscussionConfig.paramName}`}
            </span>
            <div className="khmer-safe inline-flex items-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 py-1 text-xs font-bold text-[var(--fh-text)]">
              <span className="tabular-nums">
                {`${rootDiscussionConfig.paramName} = ${
                  Number.isInteger(kValue)
                    ? kValue.toFixed(1)
                    : formatTickNumber(kValue)
                }`}
              </span>
              <span aria-hidden="true">→</span>
              <span className="text-[#E11D48] dark:text-[#FFFFFF]">
                {language === "km"
                  ? `${kIntersections.length} ឫស`
                  : `${kIntersections.length} ${
                      kIntersections.length === 1 ? "root" : "roots"
                    }`}
              </span>
            </div>
          </div>

          <div className="mt-1.5 flex items-center gap-3">
            <span className="text-[11px] font-medium tabular-nums text-[var(--fh-muted)]">
              {formatTickNumber(rootDiscussionConfig.sliderMin)}
            </span>
            <input
              type="range"
              min={rootDiscussionConfig.sliderMin}
              max={rootDiscussionConfig.sliderMax}
              step={rootDiscussionConfig.sliderStep}
              value={Math.min(
                Math.max(kValue, rootDiscussionConfig.sliderMin),
                rootDiscussionConfig.sliderMax
              )}
              onChange={(e) => {
                setShowKLine(true);
                setKValue(Number(e.target.value));
              }}
              aria-label={
                language === "km"
                  ? `តម្លៃ ${rootDiscussionConfig.paramName}`
                  : `Value of ${rootDiscussionConfig.paramName}`
              }
              className="h-2 min-h-[44px] flex-1 cursor-pointer accent-[#0075ff] dark:accent-[#ffffff]"
            />
            <span className="text-[11px] font-medium tabular-nums text-[var(--fh-muted)]">
              {formatTickNumber(rootDiscussionConfig.sliderMax)}
            </span>
          </div>

          {rootDiscussionConfig.criticalValues.length > 0 && (
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
              {rootDiscussionConfig.criticalValues.map((cv, idx) => {
                const isActive = Math.abs(kValue - cv.value) <= 1e-3 && showKLine;
                return (
                  <button
                    key={`crit-${idx}`}
                    type="button"
                    onClick={() => {
                      setShowKLine(true);
                      setKValue(cv.value);
                    }}
                    aria-pressed={isActive}
                    className={`khmer-safe inline-flex min-h-[40px] items-center rounded-lg border px-2.5 py-1 text-xs font-semibold tabular-nums transition-colors sm:min-h-[34px] ${
                      isActive
                        ? "border-[#0075ff] bg-[#0075ff] text-white dark:border-[#ffffff] dark:bg-[#ffffff] dark:text-[#000000]"
                        : "border-[var(--fh-border)] bg-[var(--fh-elevated)] text-[var(--fh-text)] hover:border-[#0075ff] dark:hover:border-[#ffffff]"
                    }`}
                  >
                    {`${rootDiscussionConfig.paramName} = ${cv.label}`}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Trace Point Slider & Readout Bar (shown only when Trace is active) */}
      {traceEnabled && traceSamples.length > 1 && activeTracePoint && (
        <div className="border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
              {t.fsTracePointLabel}
            </span>
            <div className="rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 py-1 text-xs font-semibold text-[var(--fh-text)]">
              <MathDisplay
                latex={`\\left(x = ${formatTickNumber(activeTracePoint.x)},\\; f(x) = ${formatTickNumber(activeTracePoint.y)}\\right)`}
              />
            </div>
          </div>

          <div className="mt-2.5 flex items-center gap-3">
            <span className="text-[11px] font-medium text-[var(--fh-muted)]">
              {formatTickNumber(traceSamples[0].x)}
            </span>
            <input
              type="range"
              min={0}
              max={traceSamples.length - 1}
              value={clampedTraceIdx}
              onChange={(e) => setTraceIndex(Number(e.target.value))}
              aria-label={t.fsTracePointLabel}
              className="h-2 flex-1 cursor-pointer accent-[var(--fh-cta-bg)]"
            />
            <span className="text-[11px] font-medium text-[var(--fh-muted)]">
              {formatTickNumber(traceSamples[traceSamples.length - 1].x)}
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
