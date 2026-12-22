"use client";

import { useMemo, useState } from "react";
import type { Language } from "@/types/solver";
import type { PlotData, PlotLine, PlotPoint } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

interface FunctionGraphProps {
  plotData: PlotData;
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

function computeNiceTicks(min: number, max: number, targetCount = 6): number[] {
  const span = max - min;
  if (!Number.isFinite(span) || span <= 0) return [];
  const rawStep = span / targetCount;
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
    if (ticks.length > 24) break;
  }
  return ticks;
}

function formatNum(n: number): string {
  if (!Number.isFinite(n)) return "";
  if (Math.abs(n) < 1e-9) return "0";
  if (Number.isInteger(n)) return String(n);
  return Number(n.toFixed(2)).toString();
}

function buildLineEndpoints(
  line: PlotLine,
  xMin: number,
  xMax: number,
  yMin: number,
  yMax: number
): [PlotPoint, PlotPoint] | null {
  if (line.points.length >= 2) {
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
  if (line.kind === "vertical_asymptote" && typeof line.x_const === "number") {
    return [
      { x: line.x_const, y: yMin },
      { x: line.x_const, y: yMax },
    ];
  }
  if (typeof line.slope === "number" && typeof line.intercept === "number") {
    const m = line.slope;
    const b = line.intercept;
    return [
      { x: xMin, y: m * xMin + b },
      { x: xMax, y: m * xMax + b },
    ];
  }
  return null;
}

export function FunctionGraph({ plotData, language }: FunctionGraphProps) {
  const t = UI_STRINGS[language];

  const [showPrimary, setShowPrimary] = useState(true);
  const [showAux, setShowAux] = useState(true);
  const [showAsymptotes, setShowAsymptotes] = useState(true);
  const [showTangents, setShowTangents] = useState(true);
  const [showMarkers, setShowMarkers] = useState(true);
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

  // Flatten primary curve points for smooth trace slider
  const traceSamples = useMemo(() => {
    if (!primaryCurve) return [];
    const pts: PlotPoint[] = [];
    for (const seg of primaryCurve.segments) {
      for (const p of seg) {
        if (
          Number.isFinite(p.x) &&
          Number.isFinite(p.y) &&
          p.x >= plotData.x_min &&
          p.x <= plotData.x_max &&
          p.y >= plotData.y_min &&
          p.y <= plotData.y_max
        ) {
          pts.push(p);
        }
      }
    }
    pts.sort((a, b) => a.x - b.x);
    return pts;
  }, [primaryCurve, plotData.x_max, plotData.x_min, plotData.y_max, plotData.y_min]);

  const xMin = plotData.x_min;
  const xMax = plotData.x_max;
  const yMin = plotData.y_min;
  const yMax = plotData.y_max;

  const toSvgX = (x: number) => PAD_L + ((x - xMin) / (xMax - xMin || 1)) * PLOT_W;
  const toSvgY = (y: number) => PAD_T + ((yMax - y) / (yMax - yMin || 1)) * PLOT_H;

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
        <svg
          viewBox={`0 0 ${SVG_W} ${SVG_H}`}
          className="h-auto w-full select-none rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]"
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
                    {formatNum(xv)}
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
                    {formatNum(yv)}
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
            {/* Asymptotes */}
            {showAsymptotes &&
              plotData.asymptotes.map((asym, idx) => {
                const pair = buildLineEndpoints(asym, xMin, xMax, yMin, yMax);
                if (!pair) return null;
                return (
                  <line
                    key={`asym-${idx}`}
                    x1={toSvgX(pair[0].x)}
                    y1={toSvgY(pair[0].y)}
                    x2={toSvgX(pair[1].x)}
                    y2={toSvgY(pair[1].y)}
                    stroke="var(--fh-muted)"
                    strokeWidth="1.5"
                    strokeDasharray="6 4"
                  >
                    <title>{asym.label}</title>
                  </line>
                );
              })}

            {/* Tangent Lines */}
            {showTangents &&
              plotData.tangents.map((tan, idx) => {
                const pair = buildLineEndpoints(tan, xMin, xMax, yMin, yMax);
                if (!pair) return null;
                return (
                  <line
                    key={`tan-${idx}`}
                    x1={toSvgX(pair[0].x)}
                    y1={toSvgY(pair[0].y)}
                    x2={toSvgX(pair[1].x)}
                    y2={toSvgY(pair[1].y)}
                    stroke="#D97706"
                    strokeWidth="1.6"
                    strokeDasharray="4 3"
                  />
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

            {/* Key Markers */}
            {showMarkers &&
              plotData.markers.map((mk, idx) => {
                if (!Number.isFinite(mk.x) || !Number.isFinite(mk.y)) return null;
                const cx = toSvgX(mk.x);
                const cy = toSvgY(mk.y);
                return (
                  <g key={`mk-${idx}`}>
                    <circle
                      cx={cx}
                      cy={cy}
                      r="4.5"
                      fill="var(--fh-surface)"
                      stroke="var(--fh-cta-bg)"
                      strokeWidth="2"
                    />
                    <text
                      x={cx + 7}
                      y={cy - 7}
                      fill="var(--fh-text)"
                      fontSize="10"
                      fontWeight="600"
                    >
                      ({formatNum(mk.x)}, {formatNum(mk.y)})
                    </text>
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

      {/* Trace Point Slider & Readout Bar (shown only when Trace is active) */}
      {traceEnabled && traceSamples.length > 1 && activeTracePoint && (
        <div className="border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
              {t.fsTracePointLabel}
            </span>
            <div className="rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 py-1 text-xs font-semibold text-[var(--fh-text)]">
              <MathDisplay
                latex={`\\left(x = ${formatNum(activeTracePoint.x)},\\; f(x) = ${formatNum(activeTracePoint.y)}\\right)`}
              />
            </div>
          </div>

          <div className="mt-2.5 flex items-center gap-3">
            <span className="text-[11px] font-medium text-[var(--fh-muted)]">
              {formatNum(traceSamples[0].x)}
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
              {formatNum(traceSamples[traceSamples.length - 1].x)}
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
