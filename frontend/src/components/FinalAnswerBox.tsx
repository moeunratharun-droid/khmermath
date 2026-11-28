"use client";

import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";

interface FinalAnswerBoxProps {
  language: Language;
  khmerPrefix: string;
  answerLatex: string;
  topicLabel?: string;
}

/**
 * Flat verified Final Answer card with Topic pill and subtle emerald SymPy Verified badge.
 */
export function FinalAnswerBox({
  language,
  khmerPrefix,
  answerLatex,
  topicLabel,
}: FinalAnswerBoxProps) {
  const t = UI_STRINGS[language];

  return (
    <section className="rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none">
      {/* Top Row: Topic Pill + Emerald SymPy Verified Pill */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        {topicLabel ? (
          <span className="khmer-safe inline-flex items-center rounded-full border border-[#DBEAFE] bg-[#EFF6FF] px-2.5 py-0.5 text-[11px] font-semibold text-[#0A84FF] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]">
            {topicLabel}
          </span>
        ) : (
          <span className="khmer-safe text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {t.finalAnswerHeading}
          </span>
        )}

        <span className="khmer-safe inline-flex items-center gap-1 rounded-full border border-[#059669]/25 bg-[#059669]/10 px-2.5 py-0.5 text-[11px] font-semibold text-[#059669] dark:border-[#10B981]/25 dark:bg-[#10B981]/10 dark:text-[#10B981]">
          <svg
            className="h-3 w-3 shrink-0"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20 6 9 17l-5-5" />
          </svg>
          <span>{t.sympyVerified}</span>
        </span>
      </div>

      {/* Subtle Inner Final Answer Surface */}
      <div className="mt-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-4 py-3.5 text-center dark:border-[#232327] dark:bg-[#0C0C0E]">
        <p className="khmer-safe text-[11px] font-semibold text-[#64748B] dark:text-[#71717A]">
          {t.finalAnswerHeading}
        </p>
        <div className="mt-1.5 flex flex-wrap items-center justify-center gap-2 overflow-x-auto">
          <span className="khmer-safe text-sm font-bold text-[#0A84FF] dark:text-[#A1A1AA]">
            {khmerPrefix}
          </span>
          <MathDisplay
            latex={answerLatex}
            className="text-lg font-bold text-[#0F172A] dark:text-[#FAFAFA]"
          />
        </div>
      </div>
    </section>
  );
}
