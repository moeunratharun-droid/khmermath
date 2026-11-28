"use client";

import type { Language, UnsupportedResponse } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

interface UnsupportedCardProps {
  response: UnsupportedResponse;
  language: Language;
  onTrySupportedExample: () => void;
  onEditProblem: () => void;
}

/**
 * Clean flat fallback card shown when a problem type is not supported yet.
 * Aligns with the "Never Guess" rule in AGENTS.md and supports Black & White (Dark)
 * and White & Blue (Light) themes.
 */
export function UnsupportedCard({
  response,
  language,
  onTrySupportedExample,
  onEditProblem,
}: UnsupportedCardProps) {
  const t = UI_STRINGS[language];

  return (
    <section className="rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none">
      <div className="flex items-start gap-3">
        <span
          aria-hidden="true"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#FECACA] bg-[#FEF2F2] text-base font-bold text-[#DC2626] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171]"
        >
          !
        </span>
        <div className="min-w-0">
          <h2 className="khmer-safe text-base font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {t.unsupportedTitle}
          </h2>
          <p className="khmer-safe mt-1 text-sm text-[#475569] dark:text-[#A1A1AA]">
            {response.reason[language]}
          </p>
        </div>
      </div>

      {/* Submitted expression preview */}
      <div className="mt-4 overflow-x-auto rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2.5 text-center dark:border-[#232327] dark:bg-[#0C0C0E]">
        <MathDisplay
          latex={response.problemLatex}
          className="text-base text-[#0F172A] dark:text-[#FAFAFA]"
        />
      </div>

      {/* Currently supported topics list (from api.ts untouched) */}
      <div className="mt-4 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 dark:border-[#232327] dark:bg-[#0C0C0E]">
        <p className="khmer-safe text-xs font-bold text-[#0A84FF] dark:text-[#FAFAFA]">
          {t.currentlySupportedHeading}
        </p>
        <ul className="mt-2 flex flex-col gap-1.5 text-xs text-[#475569] dark:text-[#A1A1AA]">
          {response.supportedTopics.map((topic, idx) => (
            <li key={idx} className="khmer-safe flex items-start gap-2">
              <span
                className="mt-0.5 text-[#059669] dark:text-[#10B981]"
                aria-hidden="true"
              >
                ✓
              </span>
              <span>{topic[language]}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Actions */}
      <div className="mt-5 flex flex-col gap-2">
        <button
          type="button"
          onClick={onTrySupportedExample}
          className="khmer-safe w-full rounded-xl bg-[#0A84FF] py-3 text-sm font-bold text-[#FFFFFF] transition-colors hover:bg-[#0070E0] active:scale-[0.99] dark:bg-[#F4F4F5] dark:text-[#09090B] dark:hover:bg-[#FFFFFF]"
        >
          {t.trySupportedExample}
        </button>
        <button
          type="button"
          onClick={onEditProblem}
          className="khmer-safe w-full rounded-xl border border-[#E2E8F0] bg-[#FFFFFF] py-2.5 text-sm font-semibold text-[#0F172A] transition-colors hover:border-[#0A84FF] hover:text-[#0A84FF] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA] dark:hover:border-[#3F3F46] dark:hover:bg-[#25252A]"
        >
          {t.editProblemButton}
        </button>
      </div>
    </section>
  );
}
