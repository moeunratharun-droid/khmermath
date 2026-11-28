"use client";

import { useEffect, useState } from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { CLICKABLE_SYMBOLS, SPECIAL_ANGLES } from "@/data/formulaReferences";
import { MathDisplay } from "@/components/MathDisplay";

interface FormulaDrawerProps {
  isOpen: boolean;
  language: Language;
  onClose: () => void;
  onInsertSymbol: (latex: string) => void;
}

type RefTab = "unit_circle" | "symbols";

const SVG_CENTER = 110;
const SVG_RADIUS = 72;

export function FormulaDrawer({
  isOpen,
  language,
  onClose,
  onInsertSymbol,
}: FormulaDrawerProps) {
  const t = UI_STRINGS[language];
  const [activeTab, setActiveTab] = useState<RefTab>("unit_circle");
  const [selectedAngleId, setSelectedAngleId] = useState<string>("deg-45");
  const [lastInsertedId, setLastInsertedId] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const selectedAngle =
    SPECIAL_ANGLES.find((a) => a.id === selectedAngleId) ?? SPECIAL_ANGLES[2];
  const svgAngles = SPECIAL_ANGLES.filter((a) => a.inSvg);

  const px = SVG_CENTER + SVG_RADIUS * selectedAngle.cosVal;
  const py = SVG_CENTER - SVG_RADIUS * selectedAngle.sinVal;

  function handleSymbolClick(id: string, latex: string) {
    onInsertSymbol(latex);
    setLastInsertedId(id);
    window.setTimeout(() => {
      setLastInsertedId((curr) => (curr === id ? null : curr));
    }, 900);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end"
      role="dialog"
      aria-modal="true"
      aria-label={t.formulasTitle}
    >
      {/* Flat Dark Backdrop */}
      <button
        type="button"
        aria-label="Close formula drawer"
        onClick={onClose}
        className="fixed inset-0 bg-black/50 transition-opacity"
      />

      {/* Slide-over Drawer Panel */}
      <div className="relative z-10 flex h-full w-full max-w-[400px] flex-col border-l border-[#E2E8F0] bg-[#FFFFFF] text-[#0F172A] dark:border-[#232327] dark:bg-[#111113] dark:text-[#FAFAFA]">
        {/* Drawer Header */}
        <div className="flex items-center justify-between border-b border-[#E2E8F0] px-4 py-3.5 dark:border-[#232327]">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] text-[#0A84FF] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]">
              <svg
                className="h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
              </svg>
            </span>
            <h2 className="khmer-safe text-base font-bold">{t.formulasTitle}</h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B] transition-colors hover:border-[#0A84FF] hover:text-[#0A84FF] dark:border-[#232327] dark:bg-[#18181B] dark:text-[#A1A1AA] dark:hover:border-[#3F3F46] dark:hover:text-[#FAFAFA]"
          >
            ✕
          </button>
        </div>

        {/* Strictly 2 Evenly Spaced Tabs */}
        <div className="px-4 pt-3">
          <div className="grid grid-cols-2 gap-1 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-1 dark:border-[#232327] dark:bg-[#0C0C0E]">
            <button
              type="button"
              onClick={() => setActiveTab("unit_circle")}
              className={`khmer-safe rounded-lg px-2 py-1.5 text-xs font-bold transition-colors ${
                activeTab === "unit_circle"
                  ? "bg-[#0A84FF] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                  : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
              }`}
            >
              {language === "km" ? "រង្វង់ត្រីកោណមាត្រ" : "Unit Circle"}
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("symbols")}
              className={`khmer-safe rounded-lg px-2 py-1.5 text-xs font-bold transition-colors ${
                activeTab === "symbols"
                  ? "bg-[#0A84FF] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                  : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
              }`}
            >
              {language === "km" ? "និមិត្តសញ្ញា & ថេរ" : "Symbols & Constants"}
            </button>
          </div>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto px-4 py-4">
          {activeTab === "unit_circle" && (
            <div className="flex flex-col gap-3.5">
              {/* Interactive Clickable SVG Unit Circle */}
              <div className="rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 dark:border-[#232327] dark:bg-[#0C0C0E]">
                <svg
                  viewBox="0 0 220 220"
                  className="mx-auto h-48 w-48 select-none"
                  role="img"
                  aria-label="Interactive unit circle"
                >
                  {/* Axes */}
                  <line
                    x1="18"
                    y1={SVG_CENTER}
                    x2="202"
                    y2={SVG_CENTER}
                    className="stroke-[#CBD5E1] dark:stroke-[#27272A]"
                    strokeWidth="1.2"
                  />
                  <line
                    x1={SVG_CENTER}
                    y1="18"
                    x2={SVG_CENTER}
                    y2="202"
                    className="stroke-[#CBD5E1] dark:stroke-[#27272A]"
                    strokeWidth="1.2"
                  />

                  {/* Main Unit Circle */}
                  <circle
                    cx={SVG_CENTER}
                    cy={SVG_CENTER}
                    r={SVG_RADIUS}
                    fill="none"
                    className="stroke-[#94A3B8] dark:stroke-[#3F3F46]"
                    strokeWidth="1.5"
                  />

                  {/* Axis labels */}
                  <text
                    x="204"
                    y={SVG_CENTER + 4}
                    className="fill-[#64748B] dark:fill-[#71717A] text-[10px] font-semibold"
                  >
                    x
                  </text>
                  <text
                    x={SVG_CENTER - 4}
                    y="13"
                    className="fill-[#64748B] dark:fill-[#71717A] text-[10px] font-semibold"
                  >
                    y
                  </text>

                  {/* Dashed cos / sin projections for selected angle */}
                  <line
                    x1={px}
                    y1={py}
                    x2={px}
                    y2={SVG_CENTER}
                    className="stroke-[#0A84FF]/60 dark:stroke-[#A1A1AA]/60"
                    strokeDasharray="3 3"
                    strokeWidth="1.2"
                  />
                  <line
                    x1={px}
                    y1={py}
                    x2={SVG_CENTER}
                    y2={py}
                    className="stroke-[#0A84FF]/60 dark:stroke-[#A1A1AA]/60"
                    strokeDasharray="3 3"
                    strokeWidth="1.2"
                  />

                  {/* Radius Vector */}
                  <line
                    x1={SVG_CENTER}
                    y1={SVG_CENTER}
                    x2={px}
                    y2={py}
                    className="stroke-[#0A84FF] dark:stroke-[#FAFAFA]"
                    strokeWidth="2"
                  />

                  {/* Origin dot */}
                  <circle
                    cx={SVG_CENTER}
                    cy={SVG_CENTER}
                    r="2.5"
                    className="fill-[#64748B] dark:fill-[#71717A]"
                  />

                  {/* Clickable Special Angle Points: 0, π/6, π/4, π/3, π/2 */}
                  {svgAngles.map((ang) => {
                    const ax = SVG_CENTER + SVG_RADIUS * ang.cosVal;
                    const ay = SVG_CENTER - SVG_RADIUS * ang.sinVal;
                    const lx = SVG_CENTER + (SVG_RADIUS + 18) * ang.cosVal;
                    const ly = SVG_CENTER - (SVG_RADIUS + 16) * ang.sinVal;
                    const isSelected = ang.id === selectedAngle.id;
                    const shortLabel =
                      ang.deg === 0
                        ? "0"
                        : ang.deg === 30
                          ? "π/6"
                          : ang.deg === 45
                            ? "π/4"
                            : ang.deg === 60
                              ? "π/3"
                              : "π/2";

                    return (
                      <g
                        key={ang.id}
                        onClick={() => setSelectedAngleId(ang.id)}
                        className="cursor-pointer"
                      >
                        {/* Invisible larger hit target */}
                        <circle cx={ax} cy={ay} r="13" fill="transparent" />
                        <circle
                          cx={ax}
                          cy={ay}
                          r={isSelected ? 6 : 4.2}
                          className={
                            isSelected
                              ? "fill-[#0A84FF] stroke-[#FFFFFF] dark:fill-[#FAFAFA] dark:stroke-[#09090B]"
                              : "fill-[#FFFFFF] stroke-[#0A84FF] hover:fill-[#EFF6FF] dark:fill-[#18181B] dark:stroke-[#A1A1AA] dark:hover:fill-[#27272A]"
                          }
                          strokeWidth="1.8"
                        />
                        <text
                          x={lx}
                          y={ly + 3}
                          textAnchor="middle"
                          className={`text-[10px] font-bold ${
                            isSelected
                              ? "fill-[#0A84FF] dark:fill-[#FAFAFA]"
                              : "fill-[#64748B] dark:fill-[#A1A1AA]"
                          }`}
                        >
                          {shortLabel}
                        </text>
                      </g>
                    );
                  })}
                </svg>

                {/* Live Readout Strip for Selected Angle */}
                <div className="mt-2 grid grid-cols-3 gap-1.5 border-t border-[#E2E8F0] pt-2.5 text-center text-xs dark:border-[#232327]">
                  <div className="rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] px-2 py-1.5 dark:border-[#232327] dark:bg-[#111113]">
                    <span className="block text-[10px] font-semibold text-[#64748B] dark:text-[#71717A]">
                      sin
                    </span>
                    <MathDisplay
                      latex={selectedAngle.sinLatex}
                      className="text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]"
                    />
                  </div>
                  <div className="rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] px-2 py-1.5 dark:border-[#232327] dark:bg-[#111113]">
                    <span className="block text-[10px] font-semibold text-[#64748B] dark:text-[#71717A]">
                      cos
                    </span>
                    <MathDisplay
                      latex={selectedAngle.cosLatex}
                      className="text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]"
                    />
                  </div>
                  <div className="rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] px-2 py-1.5 dark:border-[#232327] dark:bg-[#111113]">
                    <span className="block text-[10px] font-semibold text-[#64748B] dark:text-[#71717A]">
                      tan
                    </span>
                    <MathDisplay
                      latex={selectedAngle.tanLatex}
                      className="text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]"
                    />
                  </div>
                </div>
              </div>

              {/* Exact Reference Table (Clickable Rows Sync with SVG) */}
              <div className="overflow-x-auto rounded-2xl border border-[#E2E8F0] dark:border-[#232327]">
                <table className="w-full text-center text-xs">
                  <thead>
                    <tr className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B] dark:border-[#232327] dark:bg-[#0C0C0E] dark:text-[#A1A1AA]">
                      <th className="px-2 py-2.5 font-semibold">Deg</th>
                      <th className="px-2 py-2.5 font-semibold">Rad</th>
                      <th className="px-2 py-2.5 font-semibold">sin</th>
                      <th className="px-2 py-2.5 font-semibold">cos</th>
                      <th className="px-2 py-2.5 font-semibold">tan</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0] dark:divide-[#232327]">
                    {SPECIAL_ANGLES.map((row) => {
                      const active = row.id === selectedAngle.id;
                      return (
                        <tr
                          key={row.id}
                          onClick={() => setSelectedAngleId(row.id)}
                          className={`cursor-pointer transition-colors ${
                            active
                              ? "bg-[#EFF6FF] dark:bg-[#18181B]"
                              : "hover:bg-[#F8FAFC] dark:hover:bg-[#18181B]/60"
                          }`}
                        >
                          <td
                            className={`px-2 py-2.5 font-bold ${
                              active
                                ? "text-[#0A84FF] dark:text-[#FAFAFA]"
                                : "text-[#475569] dark:text-[#A1A1AA]"
                            }`}
                          >
                            {row.degLabel}
                          </td>
                          <td className="px-2 py-2.5">
                            <MathDisplay latex={row.radLatex} />
                          </td>
                          <td className="px-2 py-2.5">
                            <MathDisplay latex={row.sinLatex} />
                          </td>
                          <td className="px-2 py-2.5">
                            <MathDisplay latex={row.cosLatex} />
                          </td>
                          <td className="px-2 py-2.5">
                            <MathDisplay latex={row.tanLatex} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeTab === "symbols" && (
            <div className="flex flex-col gap-3">
              <p className="khmer-safe text-xs text-[#64748B] dark:text-[#A1A1AA]">
                {language === "km"
                  ? "ចុចលើនិមិត្តសញ្ញាណាមួយ ដើម្បីបញ្ចូលផ្ទាល់ទៅក្នុងប្រអប់គណនា"
                  : "Tap any symbol to insert it directly into the math input"}
              </p>

              <div className="grid grid-cols-2 gap-2">
                {CLICKABLE_SYMBOLS.map((item) => {
                  const justInserted = lastInsertedId === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={() =>
                        handleSymbolClick(item.id, item.insertLatex)
                      }
                      className={`flex items-center gap-2.5 rounded-xl border p-2.5 text-left transition-colors active:scale-[0.98] ${
                        justInserted
                          ? "border-[#0A84FF] bg-[#EFF6FF] dark:border-[#FAFAFA] dark:bg-[#25252A]"
                          : "border-[#E2E8F0] bg-[#F8FAFC] hover:border-[#0A84FF] hover:bg-[#FFFFFF] dark:border-[#232327] dark:bg-[#0C0C0E] dark:hover:border-[#3F3F46] dark:hover:bg-[#18181B]"
                      }`}
                    >
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] text-base font-bold text-[#0A84FF] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]">
                        <MathDisplay latex={item.displayLatex} />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="khmer-safe truncate text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]">
                          {item.name[language]}
                        </p>
                        <p className="khmer-safe truncate text-[11px] text-[#64748B] dark:text-[#71717A]">
                          {justInserted
                            ? language === "km"
                              ? "បានបញ្ចូល ✓"
                              : "Inserted ✓"
                            : item.note[language]}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
