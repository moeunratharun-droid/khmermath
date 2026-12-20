"use client";

import type { Language } from "@/types/solver";
import type { VariationTableData } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

interface VariationTableProps {
  data: VariationTableData;
  language: Language;
}

type VerticalSlot = "top" | "mid" | "bottom";

function getRegularNodeSlot(
  nodeIndex: number,
  totalNodes: number,
  directions: Array<"up" | "down" | "const">
): VerticalSlot {
  if (totalNodes <= 1 || directions.length === 0) return "mid";
  if (nodeIndex === 0) {
    const rightDir = directions[0];
    if (rightDir === "up") return "bottom";
    if (rightDir === "down") return "top";
    return "mid";
  }
  if (nodeIndex === totalNodes - 1) {
    const leftDir = directions[directions.length - 1];
    if (leftDir === "up") return "top";
    if (leftDir === "down") return "bottom";
    return "mid";
  }
  const leftDir = directions[nodeIndex - 1];
  const rightDir = directions[nodeIndex];
  if (leftDir === "up" && rightDir === "down") return "top";
  if (leftDir === "down" && rightDir === "up") return "bottom";
  return "mid";
}

function slotToFlexAlign(slot: VerticalSlot): string {
  if (slot === "top") return "items-start";
  if (slot === "bottom") return "items-end";
  return "items-center";
}

function slotToY(slot: VerticalSlot): number {
  if (slot === "top") return 16;
  if (slot === "bottom") return 68;
  return 42;
}

function DoubleVerticalBar({ fullHeight = true }: { fullHeight?: boolean }) {
  return (
    <span
      aria-label="excluded value"
      className={`inline-flex items-stretch justify-center gap-[3px] ${
        fullHeight ? "h-full min-h-[34px]" : "h-7"
      }`}
    >
      <span className="w-[1.5px] bg-[var(--fh-text)]/80" />
      <span className="w-[1.5px] bg-[var(--fh-text)]/80" />
    </span>
  );
}

function VariationArrowSvg({
  fromSlot,
  toSlot,
  direction,
}: {
  fromSlot: VerticalSlot;
  toSlot: VerticalSlot;
  direction: "up" | "down" | "const";
}) {
  let y1 = slotToY(fromSlot);
  let y2 = slotToY(toSlot);

  // Ensure clearly visible diagonal slope for monotone up/down segments
  if (direction === "up" && y1 <= y2) {
    y1 = 66;
    y2 = 18;
  } else if (direction === "down" && y1 >= y2) {
    y1 = 18;
    y2 = 66;
  } else if (direction === "const") {
    y1 = 42;
    y2 = 42;
  }

  const x1 = 10;
  const x2 = 74;
  const angle = Math.atan2(y2 - y1, x2 - x1);
  const headLen = 8.5;
  const hx1 = x2 - headLen * Math.cos(angle - Math.PI / 6);
  const hy1 = y2 - headLen * Math.sin(angle - Math.PI / 6);
  const hx2 = x2 - headLen * Math.cos(angle + Math.PI / 6);
  const hy2 = y2 - headLen * Math.sin(angle + Math.PI / 6);

  return (
    <svg
      viewBox="0 0 84 84"
      className="h-[84px] w-full min-w-[68px] select-none"
      role="img"
      aria-label={
        direction === "up"
          ? "increasing"
          : direction === "down"
            ? "decreasing"
            : "constant"
      }
    >
      <line
        x1={x1}
        y1={y1}
        x2={x2}
        y2={y2}
        stroke="var(--fh-text)"
        strokeWidth="1.75"
        strokeLinecap="round"
      />
      <polyline
        points={`${hx1},${hy1} ${x2},${y2} ${hx2},${hy2}`}
        fill="none"
        stroke="var(--fh-text)"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function VariationTable({ data, language }: VariationTableProps) {
  const t = UI_STRINGS[language];
  const nodes = data.x_nodes;
  const intervals = data.intervals;

  if (nodes.length === 0) return null;

  const directions = intervals.map((iv) => iv.direction);

  // Precompute left/right vertical slots for each node so arrows meet values cleanly
  const nodeSlots = nodes.map((node, idx) => {
    if (node.is_asymptote) {
      const leftDir = idx > 0 ? directions[idx - 1] : undefined;
      const rightDir = idx < directions.length ? directions[idx] : undefined;
      const leftSlot: VerticalSlot =
        leftDir === "up" ? "top" : leftDir === "down" ? "bottom" : "mid";
      const rightSlot: VerticalSlot =
        rightDir === "up" ? "bottom" : rightDir === "down" ? "top" : "mid";
      return { leftSlot, rightSlot, regularSlot: "mid" as VerticalSlot };
    }
    const regularSlot = getRegularNodeSlot(idx, nodes.length, directions);
    return {
      leftSlot: regularSlot,
      rightSlot: regularSlot,
      regularSlot,
    };
  });

  // Build alternating sequence of node and interval columns
  type ColItem =
    | { kind: "node"; idx: number }
    | { kind: "interval"; idx: number };

  const columns: ColItem[] = [];
  for (let i = 0; i < nodes.length; i++) {
    columns.push({ kind: "node", idx: i });
    if (i < intervals.length) {
      columns.push({ kind: "interval", idx: i });
    }
  }

  return (
    <div className="mt-3 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)]">
      {/* Table Header */}
      <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] bg-[var(--fh-elevated)]/60 px-3 py-2">
        <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
          {t.fsVariationTableTitle}
        </span>
        {data.domain_latex && (
          <div className="overflow-x-auto no-scrollbar text-xs text-[var(--fh-muted)]">
            <MathDisplay latex={`D_{${data.fn_name}} = ${data.domain_latex}`} />
          </div>
        )}
      </div>

      {/* Scrollable MoEYS Variation Grid with Sticky Left Column */}
      <div className="overflow-x-auto fh-scrollbar">
        <table className="w-full min-w-[320px] border-collapse text-center">
          <tbody>
            {/* Row 1: x */}
            <tr className="border-b border-[var(--fh-border)]">
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 py-2.5 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex="x" />
              </th>
              {columns.map((col) => {
                if (col.kind === "interval") {
                  return (
                    <td
                      key={`x-iv-${col.idx}`}
                      className="min-w-[68px] px-1 py-2.5"
                    />
                  );
                }
                const node = nodes[col.idx];
                return (
                  <td
                    key={`x-nd-${col.idx}`}
                    className="whitespace-nowrap px-2.5 py-2.5 text-sm font-semibold text-[var(--fh-text)]"
                  >
                    <MathDisplay latex={node.x_latex} />
                  </td>
                );
              })}
            </tr>

            {/* Row 2: f'(x) / g'(x) */}
            <tr className="border-b border-[var(--fh-border)]">
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 py-2 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex={`${data.fn_name}'(x)`} />
              </th>
              {columns.map((col) => {
                if (col.kind === "interval") {
                  const iv = intervals[col.idx];
                  const signDisplay =
                    iv.deriv_sign === "-" ? "−" : iv.deriv_sign;
                  return (
                    <td
                      key={`d-iv-${col.idx}`}
                      className="px-2 py-2 text-base font-bold text-[var(--fh-text)]"
                    >
                      {signDisplay}
                    </td>
                  );
                }
                const node = nodes[col.idx];
                return (
                  <td
                    key={`d-nd-${col.idx}`}
                    className="h-[42px] px-2 py-0 text-center align-middle"
                  >
                    {node.is_asymptote || node.deriv_mark === "||" ? (
                      <div className="flex h-full items-center justify-center">
                        <DoubleVerticalBar />
                      </div>
                    ) : node.deriv_mark === "0" ? (
                      <span className="inline-block text-sm font-bold text-[var(--fh-text)]">
                        0
                      </span>
                    ) : null}
                  </td>
                );
              })}
            </tr>

            {/* Row 3: f(x) / g(x) */}
            <tr>
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2 py-3 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex={`${data.fn_name}(x)`} />
              </th>
              {columns.map((col) => {
                if (col.kind === "interval") {
                  const iv = intervals[col.idx];
                  const fromSlot = nodeSlots[col.idx].rightSlot;
                  const toSlot = nodeSlots[col.idx + 1].leftSlot;
                  return (
                    <td
                      key={`f-iv-${col.idx}`}
                      className="h-[96px] px-0.5 py-1.5 align-middle"
                    >
                      <VariationArrowSvg
                        fromSlot={fromSlot}
                        toSlot={toSlot}
                        direction={iv.direction}
                      />
                    </td>
                  );
                }

                const node = nodes[col.idx];
                const slot = nodeSlots[col.idx];

                if (node.is_asymptote) {
                  return (
                    <td
                      key={`f-nd-${col.idx}`}
                      className="h-[96px] whitespace-nowrap px-1.5 py-1.5 align-middle"
                    >
                      <div className="flex h-[84px] items-stretch justify-center gap-1.5">
                        <div
                          className={`flex ${slotToFlexAlign(slot.leftSlot)} text-xs font-semibold text-[var(--fh-text)]`}
                        >
                          {node.f_left_latex ? (
                            <MathDisplay latex={node.f_left_latex} />
                          ) : (
                            <span className="w-2" />
                          )}
                        </div>
                        <DoubleVerticalBar />
                        <div
                          className={`flex ${slotToFlexAlign(slot.rightSlot)} text-xs font-semibold text-[var(--fh-text)]`}
                        >
                          {node.f_right_latex ? (
                            <MathDisplay latex={node.f_right_latex} />
                          ) : (
                            <span className="w-2" />
                          )}
                        </div>
                      </div>
                    </td>
                  );
                }

                return (
                  <td
                    key={`f-nd-${col.idx}`}
                    className="h-[96px] whitespace-nowrap px-2 py-1.5 align-middle"
                  >
                    <div
                      className={`flex h-[84px] justify-center ${slotToFlexAlign(slot.regularSlot)} text-xs font-semibold text-[var(--fh-text)] sm:text-sm`}
                    >
                      {node.f_value_latex ? (
                        <MathDisplay latex={node.f_value_latex} />
                      ) : null}
                    </div>
                  </td>
                );
              })}
            </tr>
          </tbody>
        </table>
      </div>

      {/* Extrema Summary Pills */}
      {data.extrema.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 border-t border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2">
          <span className="khmer-safe text-[11px] font-bold text-[var(--fh-muted)]">
            {t.fsExtremaLabel}:
          </span>
          {data.extrema.map((ex, idx) => (
            <span
              key={`${ex.kind}-${ex.x_latex}-${idx}`}
              className="khmer-safe inline-flex items-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 py-1 text-xs font-medium text-[var(--fh-text)]"
            >
              <span className="font-semibold text-[var(--fh-muted)]">
                {language === "km" ? ex.label_km : ex.label_en}
              </span>
              <MathDisplay
                latex={`\\left(${ex.x_latex},\\; ${ex.y_latex}\\right)`}
              />
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
