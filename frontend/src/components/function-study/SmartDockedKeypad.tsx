"use client";

import { useState } from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import type { MathEditCommand } from "@/components/function-study/VisualMathField";

export type DockKeypadMode = "math" | "domain" | null;
export type DockKeypadVariant = "default" | "complex";

interface SmartDockedKeypadProps {
  mode: DockKeypadMode;
  lastMode: "math" | "domain";
  variant?: DockKeypadVariant;
  zIndexClass?: string;
  language: Language;
  onInsertMath: (template: string) => void;
  onMathCommand: (cmd: MathEditCommand) => void;
  onClearMath: () => void;
  onInsertDomainToken: (token: string) => void;
  onDone: () => void;
}

type KeypadTab = "numbers" | "functions" | "calculus";

interface KeyButton {
  id: string;
  label?: string;
  latexLabel?: string;
  insert?: string;
  isClear?: boolean;
  ariaLabel: string;
  compact?: boolean;
}

/**
 * Reuses the calculator 3-tab, 4-column keypad layout for Function Study visual math editing.
 */
const DOCK_KEYPAD_KEYS: Record<KeypadTab, KeyButton[]> = {
  numbers: [
    // Row 1
    { id: "fs-n-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "fs-n-paren", label: "( )", insert: "(#0)", ariaLabel: "Parentheses", compact: true },
    { id: "fs-n-frac", latexLabel: "\\frac{\\square}{\\square}", insert: "\\frac{#0}{#?}", ariaLabel: "Fraction" },
    { id: "fs-n-div", label: "÷", insert: "\\div ", ariaLabel: "Divide" },
    // Row 2
    { id: "fs-n-7", label: "7", insert: "7", ariaLabel: "7" },
    { id: "fs-n-8", label: "8", insert: "8", ariaLabel: "8" },
    { id: "fs-n-9", label: "9", insert: "9", ariaLabel: "9" },
    { id: "fs-n-mul", label: "×", insert: "\\times ", ariaLabel: "Multiply" },
    // Row 3
    { id: "fs-n-4", label: "4", insert: "4", ariaLabel: "4" },
    { id: "fs-n-5", label: "5", insert: "5", ariaLabel: "5" },
    { id: "fs-n-6", label: "6", insert: "6", ariaLabel: "6" },
    { id: "fs-n-sub", label: "−", insert: "-", ariaLabel: "Minus" },
    // Row 4
    { id: "fs-n-1", label: "1", insert: "1", ariaLabel: "1" },
    { id: "fs-n-2", label: "2", insert: "2", ariaLabel: "2" },
    { id: "fs-n-3", label: "3", insert: "3", ariaLabel: "3" },
    { id: "fs-n-add", label: "+", insert: "+", ariaLabel: "Plus" },
    // Row 5
    { id: "fs-n-x", latexLabel: "x", insert: "x", ariaLabel: "Variable x" },
    { id: "fs-n-0", label: "0", insert: "0", ariaLabel: "0" },
    { id: "fs-n-dot", label: ".", insert: ".", ariaLabel: "Decimal point" },
    { id: "fs-n-eq", label: "=", insert: "=", ariaLabel: "Equals" },
  ],
  functions: [
    // Row 1
    { id: "fs-f-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "fs-f-tan", label: "tan", insert: "\\tan(#0)", ariaLabel: "Tangent", compact: true },
    { id: "fs-f-sin", label: "sin", insert: "\\sin(#0)", ariaLabel: "Sine", compact: true },
    { id: "fs-f-cos", label: "cos", insert: "\\cos(#0)", ariaLabel: "Cosine", compact: true },
    // Row 2
    { id: "fs-f-sqrt", latexLabel: "\\sqrt{\\square}", insert: "\\sqrt{#0}", ariaLabel: "Square root" },
    { id: "fs-f-sq", latexLabel: "\\square^2", insert: "#0^2", ariaLabel: "Squared" },
    { id: "fs-f-pow", latexLabel: "\\square^{\\square}", insert: "#0^{#?}", ariaLabel: "Power" },
    { id: "fs-f-ln", label: "ln", insert: "\\ln(#0)", ariaLabel: "Natural log", compact: true },
    // Row 3
    { id: "fs-f-ex", latexLabel: "e^{\\square}", insert: "e^{#0}", ariaLabel: "Exponential e to the power" },
    { id: "fs-f-emx", latexLabel: "e^{-x}", insert: "e^{-x}", ariaLabel: "e to the negative x" },
    { id: "fs-f-abs", latexLabel: "|\\square|", insert: "|#0|", ariaLabel: "Absolute value" },
    { id: "fs-f-log", latexLabel: "\\log_{\\square}", insert: "\\log_{#0}(#?)", ariaLabel: "Logarithm base a", compact: true },
    // Row 4
    { id: "fs-f-nroot", latexLabel: "\\sqrt[\\square]{\\square}", insert: "\\sqrt[#0]{#?}", ariaLabel: "nth root" },
    { id: "fs-f-cot", label: "cot", insert: "\\cot(#0)", ariaLabel: "Cotangent", compact: true },
    { id: "fs-f-pi", latexLabel: "\\pi", insert: "\\pi", ariaLabel: "Pi" },
    { id: "fs-f-x", latexLabel: "x", insert: "x", ariaLabel: "Variable x" },
  ],
  calculus: [
    // Row 1
    { id: "fs-c-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "fs-c-lim", latexLabel: "\\lim_{x\\to\\square}", insert: "\\lim_{x \\to #0} #?", ariaLabel: "Limit" },
    { id: "fs-c-pinf", latexLabel: "+\\infty", insert: "+\\infty", ariaLabel: "Positive infinity" },
    { id: "fs-c-ninf", latexLabel: "-\\infty", insert: "-\\infty", ariaLabel: "Negative infinity" },
    // Row 2
    { id: "fs-c-x2", latexLabel: "x^2", insert: "x^2", ariaLabel: "x squared" },
    { id: "fs-c-x3", latexLabel: "x^3", insert: "x^3", ariaLabel: "x cubed" },
    { id: "fs-c-exx", latexLabel: "xe^x", insert: "xe^x", ariaLabel: "x times e to the x" },
    { id: "fs-c-inv", latexLabel: "\\frac{1}{\\square}", insert: "\\frac{1}{#0}", ariaLabel: "Reciprocal" },
    // Row 3
    { id: "fs-c-lt", label: "<", insert: "<", ariaLabel: "Less than" },
    { id: "fs-c-gt", label: ">", insert: ">", ariaLabel: "Greater than" },
    { id: "fs-c-le", latexLabel: "\\le", insert: "\\le ", ariaLabel: "Less than or equal" },
    { id: "fs-c-ge", latexLabel: "\\ge", insert: "\\ge ", ariaLabel: "Greater than or equal" },
    // Row 4
    { id: "fs-c-comma", label: ",", insert: ",", ariaLabel: "Comma" },
    { id: "fs-c-y", latexLabel: "y", insert: "y", ariaLabel: "Variable y" },
    { id: "fs-c-e", latexLabel: "e", insert: "e", ariaLabel: "Euler number e" },
    { id: "fs-c-eq", label: "=", insert: "=", ariaLabel: "Equals" },
  ],
};

const COMPLEX_EXTRA_KEYPAD_KEYS: Record<"functions" | "calculus", KeyButton[]> = {
  functions: [
    // Row 1
    { id: "cx-f-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "cx-f-i", latexLabel: "i", insert: "i", ariaLabel: "Imaginary unit i" },
    { id: "cx-f-z", latexLabel: "z", insert: "z", ariaLabel: "Complex variable z" },
    { id: "cx-f-zbar", latexLabel: "\\overline{z}", insert: "\\overline{#0}", ariaLabel: "Complex conjugate" },
    // Row 2
    { id: "cx-f-sqrt", latexLabel: "\\sqrt{\\square}", insert: "\\sqrt{#0}", ariaLabel: "Square root" },
    { id: "cx-f-sq", latexLabel: "\\square^2", insert: "#0^2", ariaLabel: "Squared" },
    { id: "cx-f-pow", latexLabel: "\\square^{\\square}", insert: "#0^{#?}", ariaLabel: "Power" },
    { id: "cx-f-pi", latexLabel: "\\pi", insert: "\\pi", ariaLabel: "Pi" },
    // Row 3
    { id: "cx-f-z1", latexLabel: "z_1", insert: "z_{1}", ariaLabel: "Variable z_1" },
    { id: "cx-f-z2", latexLabel: "z_2", insert: "z_{2}", ariaLabel: "Variable z_2" },
    { id: "cx-f-Z", latexLabel: "Z", insert: "Z", ariaLabel: "Variable Z" },
    { id: "cx-f-semi", label: ";", insert: "; ", ariaLabel: "Semicolon separator" },
    // Row 4
    { id: "cx-f-cos", label: "cos", insert: "\\cos(#0)", ariaLabel: "Cosine", compact: true },
    { id: "cx-f-sin", label: "sin", insert: "\\sin(#0)", ariaLabel: "Sine", compact: true },
    { id: "cx-f-ei", latexLabel: "e^{i\\square}", insert: "e^{i#0}", ariaLabel: "Exponential e^(i theta)" },
    { id: "cx-f-inv", latexLabel: "\\frac{1}{\\square}", insert: "\\frac{1}{#0}", ariaLabel: "Reciprocal" },
  ],
  calculus: [
    // Row 1
    { id: "cx-c-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "cx-c-z1bar", latexLabel: "\\overline{z_1}", insert: "\\overline{z_{1}}", ariaLabel: "Conjugate of z_1" },
    { id: "cx-c-z2bar", latexLabel: "\\overline{z_2}", insert: "\\overline{z_{2}}", ariaLabel: "Conjugate of z_2" },
    { id: "cx-c-z3", latexLabel: "z_3", insert: "z_{3}", ariaLabel: "Variable z_3" },
    // Row 2
    { id: "cx-c-z2p", latexLabel: "z^2", insert: "z^2", ariaLabel: "z squared" },
    { id: "cx-c-z3p", latexLabel: "z^3", insert: "z^3", ariaLabel: "z cubed" },
    { id: "cx-c-ipow", latexLabel: "i^{\\square}", insert: "i^{#0}", ariaLabel: "Power of i" },
    { id: "cx-c-nroot", latexLabel: "\\sqrt[\\square]{\\square}", insert: "\\sqrt[#0]{#?}", ariaLabel: "nth root" },
    // Row 3
    { id: "cx-c-w", latexLabel: "w", insert: "w", ariaLabel: "Variable w" },
    { id: "cx-c-e", latexLabel: "e", insert: "e", ariaLabel: "Euler number e" },
    { id: "cx-c-tan", label: "tan", insert: "\\tan(#0)", ariaLabel: "Tangent", compact: true },
    { id: "cx-c-cot", label: "cot", insert: "\\cot(#0)", ariaLabel: "Cotangent", compact: true },
    // Row 4
    { id: "cx-c-comma", label: ",", insert: ",", ariaLabel: "Comma" },
    { id: "cx-c-semi", label: ";", insert: "; ", ariaLabel: "Semicolon" },
    { id: "cx-c-abs", latexLabel: "|\\square|", insert: "|#0|", ariaLabel: "Modulus" },
    { id: "cx-c-eq", label: "=", insert: "=", ariaLabel: "Equals" },
  ],
};

const QUICK_DOMAIN_TOKENS: Array<{ token: string; ariaLabel: string }> = [
  { token: "ℝ", ariaLabel: "All real numbers R" },
  { token: "\\", ariaLabel: "Set minus backslash" },
  { token: "{", ariaLabel: "Left curly brace" },
  { token: "}", ariaLabel: "Right curly brace" },
  { token: "[", ariaLabel: "Left square bracket" },
  { token: "]", ariaLabel: "Right square bracket" },
  { token: "∪", ariaLabel: "Union" },
  { token: "-∞", ariaLabel: "Negative infinity" },
  { token: "+∞", ariaLabel: "Positive infinity" },
];

export function SmartDockedKeypad({
  mode,
  lastMode,
  variant = "default",
  zIndexClass = "z-40",
  language,
  onInsertMath,
  onMathCommand,
  onClearMath,
  onInsertDomainToken,
  onDone,
}: SmartDockedKeypadProps) {
  const t = UI_STRINGS[language];
  const [activeTab, setActiveTab] = useState<KeypadTab>("numbers");

  const isOpen = mode !== null;
  const renderMode = mode ?? lastMode;
  const activeKeyList: KeyButton[] =
    variant === "complex" && activeTab !== "numbers"
      ? COMPLEX_EXTRA_KEYPAD_KEYS[activeTab]
      : DOCK_KEYPAD_KEYS[activeTab];

  return (
    <div
      aria-hidden={!isOpen}
      data-swipe-ignore="true"
      className={`fs-dock-tray fixed inset-x-0 bottom-0 ${zIndexClass} border-t border-[#E2E8F0] bg-[#FFFFFF]/98 shadow-[0_-8px_24px_rgba(15,23,42,0.08)] backdrop-blur-md dark:border-[#232327] dark:bg-[#0C0C0E]/98 dark:shadow-none ${
        isOpen ? "fs-dock-tray-open pointer-events-auto" : "pointer-events-none"
      }`}
    >
      {renderMode === "domain" ? (
        /* Compact 1-Row Quick Domain Strip + Done Button */
        <div
          role="toolbar"
          aria-label={t.fsQuickDomainAria}
          className="mx-auto flex w-full max-w-[460px] items-center gap-1.5 px-2.5 py-2"
        >
          <div className="flex min-w-0 flex-1 items-center gap-1 overflow-x-auto no-scrollbar py-0.5">
            {QUICK_DOMAIN_TOKENS.map((item) => (
              <button
                key={item.token}
                type="button"
                aria-label={item.ariaLabel}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => onInsertDomainToken(item.token)}
                className="flex min-h-[44px] min-w-[36px] shrink-0 items-center justify-center rounded-lg border border-[#DBEAFE] bg-[#EFF6FF] px-2 text-sm font-semibold text-[#0075ff] transition-colors hover:bg-[#DBEAFE] active:scale-95 select-none dark:border-[#323238] dark:bg-[#1C1C21] dark:text-[#FAFAFA] dark:hover:bg-[#27272A]"
              >
                {item.token}
              </button>
            ))}
          </div>

          <button
            type="button"
            onMouseDown={(e) => e.preventDefault()}
            onClick={onDone}
            className="khmer-safe flex min-h-[44px] shrink-0 items-center justify-center rounded-lg px-3 text-xs font-bold text-[#0075ff] transition-opacity hover:opacity-80 active:scale-95 dark:text-[#FAFAFA]"
          >
            {t.fsDoneButton}
          </button>
        </div>
      ) : (
        /* Docked Calculator Math Keypad + Borderless ← → ⌫ + Done */
        <div className="mx-auto flex w-full max-w-[460px] flex-col gap-2 px-2.5 pt-2 pb-2.5">
          {/* Top Toolbar: Tabs (Left) + Borderless ← → ⌫ + Done (Right) */}
          <div className="flex items-center justify-between gap-1.5 border-b border-[#E2E8F0] pb-2 dark:border-[#232327]">
            <div
              role="tablist"
              aria-label="Math keypad tabs"
              className="inline-flex shrink-0 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-0.5 dark:border-[#232327] dark:bg-[#141417]"
            >
              {(
                [
                  ["numbers", t.tabs.numbers],
                  ["functions", t.tabs.functions],
                  ["calculus", t.tabs.calculus],
                ] as [KeypadTab, string][]
              ).map(([tabKey, tabLabel]) => {
                const isTabActive = activeTab === tabKey;
                return (
                  <button
                    key={tabKey}
                    type="button"
                    role="tab"
                    aria-selected={isTabActive}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => setActiveTab(tabKey)}
                    className={`min-h-[34px] rounded-lg px-2 text-xs font-bold transition-colors sm:px-2.5 ${
                      isTabActive
                        ? "bg-[#0075ff] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                        : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
                    }`}
                  >
                    {tabLabel}
                  </button>
                );
              })}
            </div>

            <div className="flex shrink-0 items-center gap-0.5">
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => onMathCommand("moveToPreviousChar")}
                aria-label="Move cursor left"
                className="flex min-h-[44px] min-w-[34px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                ←
              </button>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => onMathCommand("moveToNextChar")}
                aria-label="Move cursor right"
                className="flex min-h-[44px] min-w-[34px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                →
              </button>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => onMathCommand("deleteBackward")}
                aria-label="Backspace"
                className="flex min-h-[44px] min-w-[34px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                ⌫
              </button>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={onDone}
                className="khmer-safe ml-0.5 flex min-h-[44px] shrink-0 items-center justify-center rounded-lg px-2 text-xs font-bold text-[#0075ff] transition-opacity hover:opacity-80 active:scale-95 dark:text-[#FAFAFA]"
              >
                {t.fsDoneButton}
              </button>
            </div>
          </div>

          {/* 4-Column Flat Key Grid */}
          <div className="grid max-h-[252px] grid-cols-4 gap-1.5 overflow-y-auto fh-scrollbar">
            {activeKeyList.map((key, index) => {
              const isClearKey = Boolean(key.isClear);
              const isOperatorOrFunc =
                activeTab !== "numbers" || index < 4 || index % 4 === 3;
              const isNumKey =
                activeTab === "numbers" && !isClearKey && !isOperatorOrFunc;

              let keyStyle: string;
              if (isClearKey) {
                keyStyle =
                  "border border-[#FECACA] bg-[#FEF2F2] text-[#DC2626] font-bold hover:bg-[#FEE2E2] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171] dark:hover:bg-[#331C1F]";
              } else if (isNumKey) {
                keyStyle =
                  "border border-[#E2E8F0] bg-[#F8FAFC] text-[#0F172A] font-medium hover:border-[#CBD5E1] hover:bg-[#F1F5F9] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#F4F4F5] dark:hover:bg-[#222226]";
              } else {
                keyStyle =
                  "border border-[#DBEAFE] bg-[#EFF6FF] text-[#0075ff] font-semibold hover:bg-[#DBEAFE] dark:border-[#323238] dark:bg-[#25252A] dark:text-[#FFFFFF] dark:hover:bg-[#323238]";
              }

              const textStyle = key.compact
                ? "text-xs sm:text-sm font-semibold"
                : "text-base sm:text-lg";

              return (
                <button
                  key={key.id}
                  type="button"
                  aria-label={key.ariaLabel}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => {
                    if (key.isClear) {
                      onClearMath();
                    } else if (key.insert !== undefined) {
                      onInsertMath(key.insert);
                    }
                  }}
                  className={`${keyStyle} ${textStyle} keypad-katex flex h-11 w-full items-center justify-center overflow-hidden rounded-xl transition-colors active:scale-95 select-none`}
                >
                  {key.latexLabel ? (
                    <MathDisplay latex={key.latexLabel} />
                  ) : (
                    <span>{key.label}</span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
