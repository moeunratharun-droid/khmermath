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

function isNegInfLatex(latex: string): boolean {
  const norm = latex.replace(/\s+/g, "");
  return norm === "-\\infty" || norm === "-oo" || norm === "-∞";
}

function isPosInfLatex(latex: string): boolean {
  const norm = latex.replace(/\s+/g, "");
  return (
    norm === "+\\infty" ||
    norm === "\\infty" ||
    norm === "+oo" ||
    norm === "oo" ||
    norm === "+∞" ||
    norm === "∞"
  );
}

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
  if (slot === "top") return 10;
  if (slot === "bottom") return 58;
  return 34;
}

function DoubleVerticalBar({ fullHeight = true }: { fullHeight?: boolean }) {
  return (
    <span
      aria-label="excluded value"
      className={`inline-flex items-stretch justify-center gap-[3px] ${
        fullHeight ? "h-full min-h-[28px]" : "h-6"
      }`}
    >
      <span className="w-[1.25px] bg-[var(--fh-text)]" />
      <span className="w-[1.25px] bg-[var(--fh-text)]" />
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

  if (direction === "up" && y1 <= y2) {
    y1 = 58;
    y2 = 10;
  } else if (direction === "down" && y1 >= y2) {
    y1 = 10;
    y2 = 58;
  } else if (direction === "const") {
    y1 = 34;
    y2 = 34;
  }

  const x1 = 5;
  const x2 = 79;
  const angle = Math.atan2(y2 - y1, x2 - x1);
  const headLen = 8.5;
  const hx1 = x2 - headLen * Math.cos(angle - Math.PI / 6);
  const hy1 = y2 - headLen * Math.sin(angle - Math.PI / 6);
  const hx2 = x2 - headLen * Math.cos(angle + Math.PI / 6);
  const hy2 = y2 - headLen * Math.sin(angle + Math.PI / 6);

  return (
    <svg
      viewBox="0 0 84 68"
      className="h-[68px] w-full min-w-[68px] select-none"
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
        strokeWidth="1.9"
        strokeLinecap="round"
      />
      <polyline
        points={`${hx1},${hy1} ${x2},${y2} ${hx2},${hy2}`}
        fill="none"
        stroke="var(--fh-text)"
        strokeWidth="1.9"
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

  // Detect finite domain boundaries so undefined outer regions render with classic diagonal hatching
  const hasLeftUndefined = !isNegInfLatex(nodes[0].x_latex);
  const hasRightUndefined = !isPosInfLatex(nodes[nodes.length - 1].x_latex);
  const isLeftOpen = data.domain_latex.trim().startsWith("(");
  const isRightOpen = data.domain_latex.trim().endsWith(")");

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

  type ColItem =
    | { kind: "node"; idx: number }
    | { kind: "interval"; idx: number }
    | { kind: "undef_inf"; label: string }
    | { kind: "undef_hatch"; side: "left" | "right" };

  const columns: ColItem[] = [];
  if (hasLeftUndefined) {
    columns.push({ kind: "undef_inf", label: "-\\infty" });
    columns.push({ kind: "undef_hatch", side: "left" });
  }
  for (let i = 0; i < nodes.length; i++) {
    columns.push({ kind: "node", idx: i });
    if (i < intervals.length) {
      columns.push({ kind: "interval", idx: i });
    }
  }
  if (hasRightUndefined) {
    columns.push({ kind: "undef_hatch", side: "right" });
    columns.push({ kind: "undef_inf", label: "+\\infty" });
  }

  return (
    <div className="mt-1">
      {/* Classic Plain Textbook Table Caption */}
      <div className="mb-1.5 flex flex-wrap items-baseline justify-between gap-2">
        <span className="khmer-safe text-xs font-bold text-[var(--fh-text)]">
          {t.fsVariationTableTitle}:
        </span>
        {data.domain_latex && (
          <div className="overflow-x-auto no-scrollbar text-xs text-[var(--fh-muted)]">
            <MathDisplay latex={`D_{${data.fn_name}} = ${data.domain_latex}`} />
          </div>
        )}
      </div>

      {/* Crisp Single-Line MOF 2026 Grid Table */}
      <div className="overflow-x-auto border border-[var(--fh-text)]/80 fh-scrollbar">
        <table className="w-full min-w-[300px] border-collapse text-center">
          <tbody>
            {/* Row 1: x */}
            <tr className="border-b border-[var(--fh-text)]/80">
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-text)]/80 bg-[var(--bg-page)] px-2 py-1.5 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex="x" />
              </th>
              {columns.map((col, cIdx) => {
                if (col.kind === "undef_inf") {
                  return (
                    <td
                      key={`x-uinf-${cIdx}`}
                      className="whitespace-nowrap px-2 py-1.5 text-sm font-semibold text-[var(--fh-text)]"
                    >
                      <MathDisplay latex={col.label} />
                    </td>
                  );
                }
                if (col.kind === "undef_hatch") {
                  return (
                    <td
                      key={`x-uh-${col.side}`}
                      className="min-w-[44px] px-1 py-1.5"
                    />
                  );
                }
                if (col.kind === "interval") {
                  return (
                    <td
                      key={`x-iv-${col.idx}`}
                      className="min-w-[68px] px-1 py-1.5"
                    />
                  );
                }
                const node = nodes[col.idx];
                return (
                  <td
                    key={`x-nd-${col.idx}`}
                    className="whitespace-nowrap px-2 py-1.5 text-sm font-semibold text-[var(--fh-text)]"
                  >
                    <MathDisplay latex={node.x_latex} />
                  </td>
                );
              })}
            </tr>

            {/* Row 2: f'(x) / g'(x) */}
            <tr className="border-b border-[var(--fh-text)]/80">
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-text)]/80 bg-[var(--bg-page)] px-2 py-1.5 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex={`${data.fn_name}'(x)`} />
              </th>
              {columns.map((col, cIdx) => {
                if (col.kind === "undef_inf") {
                  return (
                    <td
                      key={`d-uinf-${cIdx}`}
                      className="textbook-hatch h-[34px] px-1 py-0"
                    />
                  );
                }
                if (col.kind === "undef_hatch") {
                  return (
                    <td
                      key={`d-uh-${col.side}`}
                      className="textbook-hatch h-[34px] min-w-[44px] px-1 py-0"
                    />
                  );
                }
                if (col.kind === "interval") {
                  const iv = intervals[col.idx];
                  const signDisplay =
                    iv.deriv_sign === "-" ? "−" : iv.deriv_sign;
                  return (
                    <td
                      key={`d-iv-${col.idx}`}
                      className="px-2 py-1 text-base font-bold text-[var(--fh-text)]"
                    >
                      {signDisplay}
                    </td>
                  );
                }
                const node = nodes[col.idx];
                const isOpenFiniteLeft =
                  col.idx === 0 && hasLeftUndefined && isLeftOpen;
                const isOpenFiniteRight =
                  col.idx === nodes.length - 1 &&
                  hasRightUndefined &&
                  isRightOpen;

                return (
                  <td
                    key={`d-nd-${col.idx}`}
                    className="h-[34px] px-2 py-0 text-center align-middle"
                  >
                    {node.is_asymptote ||
                    node.deriv_mark === "||" ||
                    isOpenFiniteLeft ||
                    isOpenFiniteRight ? (
                      <div className="flex h-full items-center justify-center">
                        <DoubleVerticalBar />
                      </div>
                    ) : node.deriv_mark === "0" ? (
                      <span className="inline-block text-sm font-bold text-[var(--fh-text)]">
                        0
                      </span>
                    ) : (col.idx === 0 && hasLeftUndefined) ||
                      (col.idx === nodes.length - 1 && hasRightUndefined) ? (
                      <div className="flex h-full items-center justify-center">
                        <span className="h-full min-h-[28px] w-[1px] bg-[var(--fh-text)]" />
                      </div>
                    ) : null}
                  </td>
                );
              })}
            </tr>

            {/* Row 3: f(x) / g(x) */}
            <tr>
              <th
                scope="row"
                className="sticky left-0 z-10 w-[56px] min-w-[56px] border-r border-[var(--fh-text)]/80 bg-[var(--bg-page)] px-2 py-1.5 text-center text-sm font-bold text-[var(--fh-text)]"
              >
                <MathDisplay latex={`${data.fn_name}(x)`} />
              </th>
              {columns.map((col, cIdx) => {
                if (col.kind === "undef_inf") {
                  return (
                    <td
                      key={`f-uinf-${cIdx}`}
                      className="textbook-hatch h-[74px] px-1 py-0"
                    />
                  );
                }
                if (col.kind === "undef_hatch") {
                  return (
                    <td
                      key={`f-uh-${col.side}`}
                      className="textbook-hatch h-[74px] min-w-[44px] px-1 py-0"
                    />
                  );
                }
                if (col.kind === "interval") {
                  const iv = intervals[col.idx];
                  const fromSlot = nodeSlots[col.idx].rightSlot;
                  const toSlot = nodeSlots[col.idx + 1].leftSlot;
                  return (
                    <td
                      key={`f-iv-${col.idx}`}
                      className="h-[74px] px-0 py-0.5 align-middle"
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
                const isOpenFiniteLeft =
                  col.idx === 0 && hasLeftUndefined && isLeftOpen;
                const isOpenFiniteRight =
                  col.idx === nodes.length - 1 &&
                  hasRightUndefined &&
                  isRightOpen;

                if (node.is_asymptote) {
                  return (
                    <td
                      key={`f-nd-${col.idx}`}
                      className="h-[74px] whitespace-nowrap px-1 py-0.5 align-middle"
                    >
                      <div className="flex h-[68px] items-stretch justify-center gap-1.5">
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

                if (isOpenFiniteLeft || isOpenFiniteRight) {
                  return (
                    <td
                      key={`f-nd-${col.idx}`}
                      className="h-[74px] whitespace-nowrap px-1 py-0.5 align-middle"
                    >
                      <div className="flex h-[68px] items-stretch justify-center gap-1.5">
                        {isOpenFiniteRight && node.f_value_latex && (
                          <div
                            className={`flex ${slotToFlexAlign(slot.regularSlot)} text-xs font-semibold text-[var(--fh-text)]`}
                          >
                            <MathDisplay latex={node.f_value_latex} />
                          </div>
                        )}
                        <DoubleVerticalBar />
                        {isOpenFiniteLeft && node.f_value_latex && (
                          <div
                            className={`flex ${slotToFlexAlign(slot.regularSlot)} text-xs font-semibold text-[var(--fh-text)]`}
                          >
                            <MathDisplay latex={node.f_value_latex} />
                          </div>
                        )}
                      </div>
                    </td>
                  );
                }

                return (
                  <td
                    key={`f-nd-${col.idx}`}
                    className="h-[74px] whitespace-nowrap px-1.5 py-0.5 align-middle"
                  >
                    <div
                      className={`flex h-[68px] justify-center ${slotToFlexAlign(slot.regularSlot)} text-xs font-semibold text-[var(--fh-text)] sm:text-sm`}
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

      {/* Plain Textbook Extrema Line (zero pill boxes) */}
      {data.extrema.length > 0 && (
        <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-xs text-[var(--fh-text)]">
          <span className="khmer-safe font-semibold text-[var(--fh-muted)]">
            {t.fsExtremaLabel}:
          </span>
          {data.extrema.map((ex, idx) => (
            <span
              key={`${ex.kind}-${ex.x_latex}-${idx}`}
              className="khmer-safe inline-flex items-baseline gap-1"
            >
              <span>{language === "km" ? ex.label_km : ex.label_en}</span>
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
