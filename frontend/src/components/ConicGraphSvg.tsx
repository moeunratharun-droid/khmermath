"use client";

import { useMemo } from "react";
import type { ConicGraphPayload, ConicGraphPoint } from "@/lib/api";

interface ConicGraphSvgProps {
  graph: ConicGraphPayload;
  ariaLabel?: string;
}

const SVG_W = 520;
const SVG_H = 380;
const PAD = 34;

function niceTickStep(span: number): number {
  const raw = span / 7;
  if (raw <= 0) return 1;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / pow;
  if (norm <= 1.5) return pow;
  if (norm <= 3) return 2 * pow;
  if (norm <= 7) return 5 * pow;
  return 10 * pow;
}

function formatTickLabel(val: number): string {
  if (Math.abs(val) < 1e-9) return "0";
  const rounded = Math.round(val * 100) / 100;
  return Number.isInteger(rounded) ? String(rounded) : String(rounded);
}

function formatPointDisplayLabel(pt: ConicGraphPoint): string {
  // Format F_1 / F_2 / A_1 / A_2 / B_1 / B_2 / M_1 / N_1 / T_1 cleanly
  if (pt.label === "F_1") return "F′";
  if (pt.label === "F_2") return "F";
  if (pt.label === "A_1") return "A′";
  if (pt.label === "A_2") return "A";
  if (pt.label === "B_1") return "B′";
  if (pt.label === "B_2") return "B";
  return pt.label
    .replace(/_1$/, "₁")
    .replace(/_2$/, "₂")
    .replace(/_3$/, "₃")
    .replace(/_4$/, "₄");
}

/**
 * Responsive, theme-aware SVG coordinate plane renderer consuming `ConicGraphPayload`.
 * Light Mode: `#0075ff` curve on crisp `#ffffff` canvas.
 * Dark Mode: `#ffffff` curve on pure `#000000` / `#0c0c0e` monochrome canvas.
 */
export function ConicGraphSvg({ graph, ariaLabel }: ConicGraphSvgProps) {
  const {
    xMin,
    xMax,
    yMin,
    yMax,
    toSvgX,
    toSvgY,
    xTicks,
    yTicks,
    curvePaths,
    asymptoteLines,
    tangentLines,
    directrixCoords,
    axisSymCoords,
  } = useMemo(() => {
    // Enforce isotropic (1:1 aspect ratio) coordinate scaling so circles/parabolas/hyperbolas never distort
    const plotW = SVG_W - PAD * 2;
    const plotH = SVG_H - PAD * 2;
    const rawXMin = graph.viewport.x_min;
    const rawXMax = graph.viewport.x_max;
    const rawYMin = graph.viewport.y_min;
    const rawYMax = graph.viewport.y_max;

    const rawSpanX = Math.max(rawXMax - rawXMin, 4);
    const rawSpanY = Math.max(rawYMax - rawYMin, 4);
    const cx = (rawXMin + rawXMax) / 2;
    const cy = (rawYMin + rawYMax) / 2;

    const aspect = plotW / plotH;
    let spanX = rawSpanX;
    let spanY = rawSpanY;
    if (spanX / spanY < aspect) {
      spanX = spanY * aspect;
    } else {
      spanY = spanX / aspect;
    }

    const xLo = cx - spanX / 2;
    const xHi = cx + spanX / 2;
    const yLo = cy - spanY / 2;
    const yHi = cy + spanY / 2;

    const mapX = (x: number) => PAD + ((x - xLo) / (xHi - xLo)) * plotW;
    const mapY = (y: number) => PAD + ((yHi - y) / (yHi - yLo)) * plotH;

    const step = niceTickStep(Math.max(spanX, spanY));
    const xt: number[] = [];
    for (
      let v = Math.ceil(xLo / step) * step;
      v <= xHi + step * 1e-6;
      v += step
    ) {
      if (Math.abs(v) > step * 0.1) xt.push(Math.round(v * 1000) / 1000);
    }
    const yt: number[] = [];
    for (
      let v = Math.ceil(yLo / step) * step;
      v <= yHi + step * 1e-6;
      v += step
    ) {
      if (Math.abs(v) > step * 0.1) yt.push(Math.round(v * 1000) / 1000);
    }

    const [h, k] = graph.center;
    const paths: string[] = [];

    const buildPolylinePath = (pts: Array<[number, number]>): string => {
      if (pts.length < 2) return "";
      return pts
        .map(
          ([px, py], i) =>
            `${i === 0 ? "M" : "L"}${mapX(px).toFixed(2)},${mapY(py).toFixed(2)}`
        )
        .join(" ");
    };

    if (graph.conic_type === "parabola" && graph.p && Math.abs(graph.p) > 1e-9) {
      const p = graph.p;
      const samples = 180;
      const pts: Array<[number, number]> = [];
      if (graph.orientation === "horizontal") {
        // (y - k)^2 = 4p(x - h) -> x = h + (y - k)^2 / (4p)
        const tMin = yLo - k - spanY * 0.15;
        const tMax = yHi - k + spanY * 0.15;
        for (let i = 0; i <= samples; i++) {
          const t = tMin + ((tMax - tMin) * i) / samples;
          const x = h + (t * t) / (4 * p);
          const y = k + t;
          if (x >= xLo - spanX * 0.3 && x <= xHi + spanX * 0.3) {
            pts.push([x, y]);
          }
        }
      } else {
        // (x - h)^2 = 4p(y - k) -> y = k + (x - h)^2 / (4p)
        const tMin = xLo - h - spanX * 0.15;
        const tMax = xHi - h + spanX * 0.15;
        for (let i = 0; i <= samples; i++) {
          const t = tMin + ((tMax - tMin) * i) / samples;
          const x = h + t;
          const y = k + (t * t) / (4 * p);
          if (y >= yLo - spanY * 0.3 && y <= yHi + spanY * 0.3) {
            pts.push([x, y]);
          }
        }
      }
      const d = buildPolylinePath(pts);
      if (d) paths.push(d);
    } else if (
      graph.conic_type === "ellipse" &&
      graph.a &&
      graph.b &&
      graph.a > 0 &&
      graph.b > 0
    ) {
      const rx = graph.orientation === "horizontal" ? graph.a : graph.b;
      const ry = graph.orientation === "horizontal" ? graph.b : graph.a;
      const samples = 180;
      const pts: Array<[number, number]> = [];
      for (let i = 0; i <= samples; i++) {
        const theta = (2 * Math.PI * i) / samples;
        pts.push([h + rx * Math.cos(theta), k + ry * Math.sin(theta)]);
      }
      const d = buildPolylinePath(pts);
      if (d) paths.push(`${d} Z`);
    } else if (
      graph.conic_type === "hyperbola" &&
      graph.a &&
      graph.b &&
      graph.a > 0 &&
      graph.b > 0
    ) {
      const a = graph.a;
      const b = graph.b;
      const samples = 140;
      const maxExtent = Math.max(spanX, spanY) * 1.4;
      const tLimit = Math.acosh(Math.max(1.5, maxExtent / a));
      for (const sign of [-1, 1]) {
        const pts: Array<[number, number]> = [];
        for (let i = 0; i <= samples; i++) {
          const t = -tLimit + (2 * tLimit * i) / samples;
          const x =
            graph.orientation === "horizontal"
              ? h + sign * a * Math.cosh(t)
              : h + b * Math.sinh(t);
          const y =
            graph.orientation === "horizontal"
              ? k + b * Math.sinh(t)
              : k + sign * a * Math.cosh(t);
          if (
            x >= xLo - spanX * 0.4 &&
            x <= xHi + spanX * 0.4 &&
            y >= yLo - spanY * 0.4 &&
            y <= yHi + spanY * 0.4
          ) {
            pts.push([x, y]);
          }
        }
        const d = buildPolylinePath(pts);
        if (d) paths.push(d);
      }
    }

    // Asymptotes clipped to viewport x range
    const asym = graph.asymptotes.map((item) => ({
      x1: mapX(xLo),
      y1: mapY(item.slope * xLo + item.intercept),
      x2: mapX(xHi),
      y2: mapY(item.slope * xHi + item.intercept),
      latex: item.latex,
    }));

    // Tangent lines clipped to viewport
    const tangents = (graph.tangents ?? [])
      .map((item) => {
        if (item.kind === "vertical" && typeof item.x_val === "number") {
          const sx = mapX(item.x_val);
          return {
            x1: sx,
            y1: PAD,
            x2: sx,
            y2: SVG_H - PAD,
            latex: item.latex,
          };
        }
        if (
          typeof item.slope === "number" &&
          typeof item.intercept === "number"
        ) {
          return {
            x1: mapX(xLo),
            y1: mapY(item.slope * xLo + item.intercept),
            x2: mapX(xHi),
            y2: mapY(item.slope * xHi + item.intercept),
            latex: item.latex,
          };
        }
        return null;
      })
      .filter((v): v is NonNullable<typeof v> => v !== null);

    // Directrix line
    const dirLine = graph.directrix
      ? graph.directrix.axis === "x"
        ? {
            x1: mapX(graph.directrix.value),
            y1: PAD,
            x2: mapX(graph.directrix.value),
            y2: SVG_H - PAD,
            labelX: mapX(graph.directrix.value) + 6,
            labelY: PAD + 14,
            label: graph.directrix.latex,
          }
        : {
            x1: PAD,
            y1: mapY(graph.directrix.value),
            x2: SVG_W - PAD,
            y2: mapY(graph.directrix.value),
            labelX: PAD + 6,
            labelY: mapY(graph.directrix.value) - 6,
            label: graph.directrix.latex,
          }
      : null;

    // Axis of symmetry line
    const symLine =
      graph.axis_of_symmetry.axis === "x"
        ? {
            x1: mapX(graph.axis_of_symmetry.value),
            y1: PAD,
            x2: mapX(graph.axis_of_symmetry.value),
            y2: SVG_H - PAD,
            isOriginAxis: Math.abs(graph.axis_of_symmetry.value) < 1e-6,
          }
        : {
            x1: PAD,
            y1: mapY(graph.axis_of_symmetry.value),
            x2: SVG_W - PAD,
            y2: mapY(graph.axis_of_symmetry.value),
            isOriginAxis: Math.abs(graph.axis_of_symmetry.value) < 1e-6,
          };

    return {
      xMin: xLo,
      xMax: xHi,
      yMin: yLo,
      yMax: yHi,
      toSvgX: mapX,
      toSvgY: mapY,
      xTicks: xt,
      yTicks: yt,
      curvePaths: paths,
      asymptoteLines: asym,
      tangentLines: tangents,
      directrixCoords: dirLine,
      axisSymCoords: symLine,
    };
  }, [graph]);

  const xAxisY = Math.min(Math.max(toSvgY(0), PAD), SVG_H - PAD);
  const yAxisX = Math.min(Math.max(toSvgX(0), PAD), SVG_W - PAD);
  const showOriginZero = xMin < 0 && xMax > 0 && yMin < 0 && yMax > 0;

  // Deduplicate notable points (including axis intersections & tangent contacts)
  const dedupedPoints = useMemo(() => {
    const merged: ConicGraphPoint[] = [
      ...graph.notable_points,
      ...(graph.axis_intersections ?? []),
      ...(graph.tangent_contacts ?? []),
    ];
    const out: ConicGraphPoint[] = [];
    for (const pt of merged) {
      const dup = out.find(
        (existing) =>
          Math.abs(existing.x - pt.x) < 1e-4 &&
          Math.abs(existing.y - pt.y) < 1e-4 &&
          (existing.label === pt.label || existing.role === pt.role)
      );
      if (!dup) out.push(pt);
    }
    return out;
  }, [graph.axis_intersections, graph.notable_points, graph.tangent_contacts]);

  return (
    <div className="w-full overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
      <svg
        viewBox={`0 0 ${SVG_W} ${SVG_H}`}
        role="img"
        aria-label={ariaLabel || "Conic section graph"}
        className="block h-auto w-full select-none text-[#0075ff] dark:text-[#ffffff]"
      >
        <defs>
          <clipPath id="conic-plot-clip">
            <rect
              x={PAD}
              y={PAD}
              width={SVG_W - PAD * 2}
              height={SVG_H - PAD * 2}
            />
          </clipPath>
          <marker
            id="conic-axis-arrow"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="var(--fh-muted)" />
          </marker>
        </defs>

        {/* Subtle Coordinate Grid */}
        <g clipPath="url(#conic-plot-clip)" opacity="0.45">
          {xTicks.map((vx) => (
            <line
              key={`gx-${vx}`}
              x1={toSvgX(vx)}
              y1={PAD}
              x2={toSvgX(vx)}
              y2={SVG_H - PAD}
              stroke="var(--fh-border)"
              strokeWidth="1"
            />
          ))}
          {yTicks.map((vy) => (
            <line
              key={`gy-${vy}`}
              x1={PAD}
              y1={toSvgY(vy)}
              x2={SVG_W - PAD}
              y2={toSvgY(vy)}
              stroke="var(--fh-border)"
              strokeWidth="1"
            />
          ))}
        </g>

        {/* Arrowed X & Y Axes */}
        <g>
          <line
            x1={PAD - 4}
            y1={xAxisY}
            x2={SVG_W - PAD + 12}
            y2={xAxisY}
            stroke="var(--fh-muted)"
            strokeWidth="1.35"
            markerEnd="url(#conic-axis-arrow)"
          />
          <line
            x1={yAxisX}
            y1={SVG_H - PAD + 4}
            x2={yAxisX}
            y2={PAD - 12}
            stroke="var(--fh-muted)"
            strokeWidth="1.35"
            markerEnd="url(#conic-axis-arrow)"
          />
          <text
            x={SVG_W - PAD + 16}
            y={xAxisY + 4}
            fontSize="12"
            fontStyle="italic"
            fontWeight="700"
            fill="var(--fh-text)"
          >
            x
          </text>
          <text
            x={yAxisX + 8}
            y={PAD - 10}
            fontSize="12"
            fontStyle="italic"
            fontWeight="700"
            fill="var(--fh-text)"
          >
            y
          </text>
          {showOriginZero && (
            <text
              x={yAxisX - 11}
              y={xAxisY + 14}
              fontSize="10"
              fontWeight="600"
              fill="var(--fh-muted)"
            >
              O
            </text>
          )}
        </g>

        {/* Axis Ticks & Numbers */}
        <g fontSize="9.5" fill="var(--fh-muted)">
          {xTicks.map((vx) => {
            const sx = toSvgX(vx);
            return (
              <g key={`tx-${vx}`}>
                <line
                  x1={sx}
                  y1={xAxisY - 3}
                  x2={sx}
                  y2={xAxisY + 3}
                  stroke="var(--fh-muted)"
                  strokeWidth="1"
                />
                <text x={sx} y={xAxisY + 14} textAnchor="middle">
                  {formatTickLabel(vx)}
                </text>
              </g>
            );
          })}
          {yTicks.map((vy) => {
            const sy = toSvgY(vy);
            return (
              <g key={`ty-${vy}`}>
                <line
                  x1={yAxisX - 3}
                  y1={sy}
                  x2={yAxisX + 3}
                  y2={sy}
                  stroke="var(--fh-muted)"
                  strokeWidth="1"
                />
                <text x={yAxisX - 7} y={sy + 3} textAnchor="end">
                  {formatTickLabel(vy)}
                </text>
              </g>
            );
          })}
        </g>

        {/* Auxiliary Lines (Axis of Symmetry, Dashed Directrix, Dashed Asymptotes) */}
        <g clipPath="url(#conic-plot-clip)">
          {!axisSymCoords.isOriginAxis && (
            <line
              x1={axisSymCoords.x1}
              y1={axisSymCoords.y1}
              x2={axisSymCoords.x2}
              y2={axisSymCoords.y2}
              stroke="var(--fh-muted)"
              strokeWidth="1.1"
              strokeDasharray="3 4"
              opacity="0.7"
            />
          )}

          {directrixCoords && (
            <>
              <line
                x1={directrixCoords.x1}
                y1={directrixCoords.y1}
                x2={directrixCoords.x2}
                y2={directrixCoords.y2}
                stroke="var(--fh-muted)"
                strokeWidth="1.5"
                strokeDasharray="6 4"
              />
              <text
                x={directrixCoords.labelX}
                y={directrixCoords.labelY}
                fontSize="10.5"
                fontWeight="600"
                fill="var(--fh-muted)"
              >
                D: {directrixCoords.label}
              </text>
            </>
          )}

          {asymptoteLines.map((asym, idx) => (
            <line
              key={`asym-${idx}`}
              x1={asym.x1}
              y1={asym.y1}
              x2={asym.x2}
              y2={asym.y2}
              stroke="var(--fh-muted)"
              strokeWidth="1.35"
              strokeDasharray="5 4"
              opacity="0.85"
            />
          ))}

          {/* Exact Plotted Conic Curve (Light #0075ff / Dark #ffffff via currentColor) */}
          {curvePaths.map((d, idx) => (
            <path
              key={`curve-${idx}`}
              d={d}
              fill="none"
              stroke="currentColor"
              strokeWidth="2.35"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          ))}

          {/* Computed Tangent Lines (Light emerald accent / Dark crisp monochrome) */}
          {tangentLines.map((tl, idx) => (
            <line
              key={`tan-${idx}`}
              x1={tl.x1}
              y1={tl.y1}
              x2={tl.x2}
              y2={tl.y2}
              className="stroke-[#059669] dark:stroke-[#d4d4d8]"
              strokeWidth="1.8"
              strokeLinecap="round"
            />
          ))}
        </g>

        {/* Notable Labeled Points (S/I, F, F′, A, B, M₁, N₁, T₁, etc.) */}
        <g>
          {dedupedPoints.map((pt, idx) => {
            const sx = toSvgX(pt.x);
            const sy = toSvgY(pt.y);
            if (sx < PAD - 6 || sx > SVG_W - PAD + 6 || sy < PAD - 6 || sy > SVG_H - PAD + 6) {
              return null;
            }
            const isPrimary =
              pt.role === "vertex" ||
              pt.role === "focus" ||
              pt.role === "given" ||
              pt.role === "solved" ||
              pt.role === "tangent_contact";
            const isTangentContact = pt.role === "tangent_contact";
            const isIntercept = pt.role === "intercept";
            const dx = sx > SVG_W - PAD - 36 ? -10 : 8;
            const dy = sy < PAD + 22 ? 14 : -8;
            const anchor = dx < 0 ? "end" : "start";
            return (
              <g key={`${pt.label}-${idx}`}>
                <circle
                  cx={sx}
                  cy={sy}
                  r={isPrimary ? 4 : 3.3}
                  className={
                    isTangentContact
                      ? "fill-[#059669] stroke-[#059669] dark:fill-[#ffffff] dark:stroke-[#ffffff]"
                      : isIntercept
                        ? "fill-[var(--fh-surface)] stroke-[#0075ff] dark:stroke-[#d4d4d8]"
                        : undefined
                  }
                  fill={
                    isTangentContact || isIntercept
                      ? undefined
                      : pt.role === "focus" || pt.role === "solved"
                        ? "currentColor"
                        : "var(--fh-surface)"
                  }
                  stroke={isTangentContact || isIntercept ? undefined : "currentColor"}
                  strokeWidth="2"
                />
                <text
                  x={sx + dx}
                  y={sy + dy}
                  textAnchor={anchor}
                  fontSize="11"
                  fontWeight="700"
                  fill="var(--fh-text)"
                >
                  {formatPointDisplayLabel(pt)}
                </text>
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}
