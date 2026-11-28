"use client";

import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";

export type ThemeMode = "dark" | "light";

interface HeaderProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  theme: ThemeMode;
  onToggleTheme: () => void;
  onOpenFormulas: () => void;
  onLogoClick?: () => void;
}

export function Header({
  language,
  onLanguageChange,
  theme,
  onToggleTheme,
  onOpenFormulas,
  onLogoClick,
}: HeaderProps) {
  const t = UI_STRINGS[language];

  return (
    <header className="sticky top-0 z-20 border-b border-[#E2E8F0] bg-[#FFFFFF] dark:border-[#232327] dark:bg-[#111113]">
      <div className="mx-auto flex w-full max-w-[1120px] items-center justify-between gap-2 px-3.5 py-3 sm:px-6">
        {/* Left: Flat Rounded Σ Badge + Brand Title */}
        <button
          type="button"
          onClick={onLogoClick}
          className="flex min-w-0 items-center gap-2 text-left focus:outline-none group"
        >
          <span
            aria-hidden="true"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#0A84FF] text-base font-bold text-[#FFFFFF] transition-colors group-hover:bg-[#0070E0] dark:bg-[#F4F4F5] dark:text-[#09090B] dark:group-hover:bg-[#FFFFFF]"
          >
            Σ
          </span>
          <span className="truncate text-lg font-bold tracking-tight text-[#0F172A] dark:text-[#FAFAFA]">
            KhmerMath
          </span>
        </button>

        {/* Right: Formulas Drawer Button + Theme Toggle + Bilingual Pill */}
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          {/* Formulas Reference Button */}
          <button
            type="button"
            onClick={onOpenFormulas}
            aria-label={t.formulasButton}
            className="khmer-safe inline-flex h-8 items-center gap-1.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 text-xs font-semibold text-[#0F172A] transition-colors hover:border-[#0A84FF] hover:text-[#0A84FF] dark:border-[#232327] dark:bg-[#18181B] dark:text-[#FAFAFA] dark:hover:border-[#3F3F46] dark:hover:bg-[#25252A]"
          >
            <svg
              className="h-3.5 w-3.5 shrink-0 text-[#0A84FF] dark:text-[#FAFAFA]"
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
            <span>{t.formulasButton}</span>
          </button>

          {/* Sun / Moon Theme Toggle */}
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={
              theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"
            }
            className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] text-[#475569] transition-colors hover:border-[#0A84FF] hover:text-[#0A84FF] dark:border-[#232327] dark:bg-[#18181B] dark:text-[#A1A1AA] dark:hover:border-[#3F3F46] dark:hover:text-[#FAFAFA]"
          >
            {theme === "dark" ? (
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
                <circle cx="12" cy="12" r="4" />
                <path d="M12 2v2" />
                <path d="M12 20v2" />
                <path d="m4.93 4.93 1.41 1.41" />
                <path d="m17.66 17.66 1.41 1.41" />
                <path d="M2 12h2" />
                <path d="M20 12h2" />
                <path d="m6.34 17.66-1.41 1.41" />
                <path d="m19.07 4.93-1.41 1.41" />
              </svg>
            ) : (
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
                <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
              </svg>
            )}
          </button>

          {/* Bilingual Pill Toggle */}
          <div
            role="group"
            aria-label="Language switcher"
            className="inline-flex h-8 items-center rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-0.5 dark:border-[#232327] dark:bg-[#0C0C0E]"
          >
            <button
              type="button"
              onClick={() => onLanguageChange("km")}
              aria-pressed={language === "km"}
              className={`khmer-safe rounded-lg px-2 py-0.5 text-[11px] font-bold transition-colors ${
                language === "km"
                  ? "bg-[#0A84FF] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                  : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
              }`}
            >
              ខ្មែរ
            </button>
            <button
              type="button"
              onClick={() => onLanguageChange("en")}
              aria-pressed={language === "en"}
              className={`rounded-lg px-2 py-0.5 text-[11px] font-bold transition-colors ${
                language === "en"
                  ? "bg-[#0A84FF] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                  : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
              }`}
            >
              EN
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
