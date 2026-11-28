"use client";

import type { BilingualText, Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";

interface StepPopoverProps {
  isOpen: boolean;
  language: Language;
  title: BilingualText;
  body: BilingualText;
}

/**
 * Smoothly animated "why" explanation drawer shown underneath a tapped step.
 * Hidden by default to preserve strict separation from the formal exam paper view.
 */
export function StepPopover({
  isOpen,
  language,
  title,
  body,
}: StepPopoverProps) {
  const t = UI_STRINGS[language];

  return (
    <div
      className={`grid transition-all duration-200 ease-out ${
        isOpen ? "grid-rows-[1fr] opacity-100 mt-1.5" : "grid-rows-[0fr] opacity-0"
      }`}
      aria-hidden={!isOpen}
    >
      <div className="overflow-hidden">
        <div className="rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] px-3.5 py-2.5 text-left dark:border-[#27272A] dark:bg-[#18181B]">
          <p className="khmer-safe text-[11px] font-bold tracking-wide text-[#0A84FF] dark:text-[#A1A1AA]">
            {t.whyThisStep}
          </p>
          <p className="khmer-safe mt-0.5 text-xs font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {title[language]}
          </p>
          <p className="khmer-safe mt-1 text-xs text-[#475569] dark:text-[#A1A1AA]">
            {body[language]}
          </p>
        </div>
      </div>
    </div>
  );
}
