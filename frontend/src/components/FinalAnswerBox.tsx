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
 * Authentic Cambodian BacII boxed `ដូចនេះ` (or `Therefore:` in EN mode) final conclusion
 * with compact Topic pill and subtle emerald SymPy Verified badge.
 */
export function FinalAnswerBox({
  language,
  khmerPrefix,
  answerLatex,
  topicLabel,
}: FinalAnswerBoxProps) {
  const t = UI_STRINGS[language];
  const conclusionLabel =
    language === "en" ? "Therefore:" : khmerPrefix || "ដូចនេះ";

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

      {/* Authentic Boxed `ដូចនេះ` Conclusion Row */}
      <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-3">
        <span className="khmer-safe shrink-0 text-sm font-bold text-[#0A84FF] dark:text-[#E4E4E7]">
          {conclusionLabel}
        </span>

        <div className="min-w-0 flex-1 overflow-x-auto overflow-y-hidden no-scrollbar rounded-xl border-[1.5px] border-[#BFDBFE] bg-[#EFF6FF]/55 px-4 py-2.5 text-center dark:border-[#323238] dark:bg-[#16161A]">
          <MathDisplay
            latex={answerLatex}
            className="inline-block py-0.5 text-base font-bold text-[#0F172A] sm:text-lg dark:text-[#FAFAFA]"
          />
        </div>
      </div>
    </section>
  );
}
