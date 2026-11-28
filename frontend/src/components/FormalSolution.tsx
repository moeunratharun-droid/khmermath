"use client";

import { useState } from "react";
import type { Language, SolvedResponse } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import { StepPopover } from "@/components/StepPopover";

interface FormalSolutionProps {
  solution: SolvedResponse;
  language: Language;
}

/**
 * Displays the Formal Exam Solution (`ដំណោះស្រាយផ្លូវការ`) in a flat connected
 * step timeline matching Black & White (Dark) and White & Blue (Light).
 *
 * Strict separation rule preserved:
 *  - Formal exam lines always stay in Khmer + KaTeX.
 *  - Explanations stay hidden until a student taps a specific step card.
 */
export function FormalSolution({ solution, language }: FormalSolutionProps) {
  const t = UI_STRINGS[language];
  const [expandedStepId, setExpandedStepId] = useState<string | null>(null);

  function toggleStep(stepId: string) {
    setExpandedStepId((current) => (current === stepId ? null : stepId));
  }

  return (
    <section className="rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none">
      {/* Formal Exam Section Header */}
      <div className="flex items-start justify-between gap-2 border-b border-[#E2E8F0] pb-3 dark:border-[#232327]">
        <div>
          <h2 className="khmer-safe text-base font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {t.formalSolutionHeading}
          </h2>
          <p className="khmer-safe mt-0.5 text-xs text-[#64748B] dark:text-[#A1A1AA]">
            {t.tapStepHint}
          </p>
        </div>
        <span className="khmer-safe shrink-0 rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-0.5 text-[11px] font-semibold text-[#475569] dark:border-[#232327] dark:bg-[#0C0C0E] dark:text-[#A1A1AA]">
          {solution.formalIntroKhmer}
        </span>
      </div>

      {/* Vertical Connected Step Timeline */}
      <ol className="relative mt-4 flex flex-col gap-3">
        {solution.steps.map((step, index) => {
          const isSelected = expandedStepId === step.id;
          const isLast = index === solution.steps.length - 1;

          return (
            <li key={step.id} className="relative flex gap-3">
              {/* Left Timeline Node & Vertical Connector Line */}
              <div className="relative flex flex-col items-center">
                <span
                  aria-hidden="true"
                  className={`z-10 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-xs font-bold transition-colors ${
                    isSelected
                      ? "border-[#0A84FF] bg-[#0A84FF] text-[#FFFFFF] dark:border-[#F4F4F5] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                      : "border-[#BFDBFE] bg-[#EFF6FF] text-[#0A84FF] dark:border-[#323238] dark:bg-[#27272A] dark:text-[#F4F4F5]"
                  }`}
                >
                  {index + 1}
                </span>
                {!isLast && (
                  <span
                    aria-hidden="true"
                    className="mt-1 w-0.5 flex-1 rounded-full bg-[#E2E8F0] dark:bg-[#232327]"
                  />
                )}
              </div>

              {/* Right Step Card + Tap-to-Reveal Explanation Drawer */}
              <div className="min-w-0 flex-1 pb-1">
                <button
                  type="button"
                  onClick={() => toggleStep(step.id)}
                  aria-expanded={isSelected}
                  className={`group w-full rounded-xl border px-3.5 py-3 text-left transition-colors ${
                    isSelected
                      ? "border-[#0A84FF] bg-[#EFF6FF]/60 dark:border-[#71717A] dark:bg-[#18181B]"
                      : "border-[#E2E8F0] bg-[#F8FAFC] hover:border-[#BFDBFE] dark:border-[#232327] dark:bg-[#0C0C0E] dark:hover:border-[#3F3F46]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0 flex-1 overflow-x-auto">
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[#0F172A] dark:text-[#FAFAFA]">
                        {step.khmerLead && (
                          <span className="khmer-safe text-xs font-bold text-[#0A84FF] dark:text-[#A1A1AA]">
                            {step.khmerLead}
                          </span>
                        )}
                        <MathDisplay
                          latex={
                            step.khmerNote
                              ? `${step.latex} ${step.khmerNote}`
                              : step.latex
                          }
                          className="text-sm sm:text-base"
                        />
                      </div>
                    </div>

                    <span
                      aria-hidden="true"
                      className={`shrink-0 text-xs transition-transform ${
                        isSelected
                          ? "rotate-180 text-[#0A84FF] dark:text-[#FAFAFA]"
                          : "text-[#64748B] group-hover:text-[#0A84FF] dark:text-[#71717A] dark:group-hover:text-[#FAFAFA]"
                      }`}
                    >
                      ▾
                    </span>
                  </div>
                </button>

                <StepPopover
                  isOpen={isSelected}
                  language={language}
                  title={step.explanation.title}
                  body={step.explanation.body}
                />
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
