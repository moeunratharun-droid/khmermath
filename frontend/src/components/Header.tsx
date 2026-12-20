"use client";

import type { Language } from "@/types/solver";
import type { AppMode } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";

export type ThemeMode = "dark" | "light";

interface HeaderProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  theme: ThemeMode;
  onToggleTheme: () => void;
  onOpenFormulas: () => void;
  onLogoClick?: () => void;
  appMode: AppMode;
  onAppModeChange: (mode: AppMode) => void;
}

export function Header({
  language,
  onLanguageChange,
  theme,
  onToggleTheme,
  onOpenFormulas,
  onLogoClick,
  appMode,
  onAppModeChange,
}: HeaderProps) {
  const t = UI_STRINGS[language];

  return (
    <header className="sticky top-0 z-20 border-b border-[var(--fh-border)] bg-[var(--fh-surface)]">
      <div className="mx-auto flex w-full max-w-[1120px] items-center justify-between gap-2 px-3.5 py-2.5 sm:px-6">
        {/* Left: Flat Rounded Σ Badge + Brand Title */}
        <button
          type="button"
          onClick={onLogoClick}
          className="flex min-w-0 items-center gap-2 text-left focus:outline-none group"
        >
          <span
            aria-hidden="true"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[var(--fh-cta-bg)] text-base font-bold text-[var(--fh-cta-fg)] transition-opacity group-hover:opacity-90"
          >
            Σ
          </span>
          <span className="truncate text-lg font-bold tracking-tight text-[var(--fh-text)]">
            KhmerMath
          </span>
        </button>

        {/* Center (Desktop >= 768px): Inline 2-Option Segmented Mode Switch */}
        <div
          role="group"
          aria-label="Workspace mode"
          className="hidden items-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-0.5 md:inline-flex"
        >
          <button
            type="button"
            onClick={() => onAppModeChange("solve")}
            aria-pressed={appMode === "solve"}
            className={`khmer-safe rounded-lg px-3.5 py-1.5 text-xs font-bold transition-colors ${
              appMode === "solve"
                ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.modeSolve}
          </button>
          <button
            type="button"
            onClick={() => onAppModeChange("function-study")}
            aria-pressed={appMode === "function-study"}
            className={`khmer-safe rounded-lg px-3.5 py-1.5 text-xs font-bold transition-colors ${
              appMode === "function-study"
                ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.modeFunctionStudy}
          </button>
        </div>

        {/* Right: Formulas Drawer Button + Theme Toggle + Bilingual Pill */}
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          {/* Formulas Reference Button */}
          <button
            type="button"
            onClick={onOpenFormulas}
            aria-label={t.formulasButton}
            className="khmer-safe inline-flex h-8 items-center gap-1.5 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] px-2.5 text-xs font-semibold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)]"
          >
            <svg
              className="h-3.5 w-3.5 shrink-0 text-[var(--fh-cta-bg)]"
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
            className="flex h-8 w-8 items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)] transition-colors hover:border-[var(--fh-cta-bg)] hover:text-[var(--fh-text)]"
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
            className="inline-flex h-8 items-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)] p-0.5"
          >
            <button
              type="button"
              onClick={() => onLanguageChange("km")}
              aria-pressed={language === "km"}
              className={`khmer-safe rounded-lg px-2 py-0.5 text-[11px] font-bold transition-colors ${
                language === "km"
                  ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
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
                  ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              EN
            </button>
          </div>
        </div>
      </div>

      {/* Mobile (< 768px): Compact 2-Column Segmented Mode Bar Attached Inside Bottom of <header> */}
      <div className="border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-3.5 py-2 md:hidden">
        <div
          role="group"
          aria-label="Workspace mode"
          className="grid grid-cols-2 gap-1 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] p-0.5"
        >
          <button
            type="button"
            onClick={() => onAppModeChange("solve")}
            aria-pressed={appMode === "solve"}
            className={`khmer-safe min-h-[44px] rounded-lg px-2 text-xs font-bold transition-colors ${
              appMode === "solve"
                ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                : "text-[var(--fh-muted)]"
            }`}
          >
            {t.modeSolve}
          </button>
          <button
            type="button"
            onClick={() => onAppModeChange("function-study")}
            aria-pressed={appMode === "function-study"}
            className={`khmer-safe min-h-[44px] rounded-lg px-2 text-xs font-bold transition-colors ${
              appMode === "function-study"
                ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                : "text-[var(--fh-muted)]"
            }`}
          >
            {t.modeFunctionStudy}
          </button>
        </div>
      </div>
    </header>
  );
}
