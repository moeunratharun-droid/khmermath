"use client";

import { useEffect, useRef, useState } from "react";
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

function CambodiaFlagIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 16"
      className={className}
      aria-hidden="true"
    >
      <rect width="24" height="16" rx="2" fill="#032EA1" />
      <rect y="4" width="24" height="8" fill="#E00025" />
      {/* Minimal crisp Angkor Wat 3-tower silhouette */}
      <path
        d="M7.2 10.6h9.6v.8H7.2zm.7-.8h8.2v.6H7.9zm.8-.8h6.6v.6H8.7zm.6-.9h1.1v.9H9.3zm2.1-1.3h1.2v2.2h-1.2zm2.2 1.3h1.1v.9h-1.1zM12 5.4l.7 1.4h-1.4zM9.85 6.8l.55 1.3H9.3zm4.3 0l.55 1.3h-1.1z"
        fill="#FFFFFF"
      />
    </svg>
  );
}

function UkFlagIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 16"
      className={className}
      aria-hidden="true"
    >
      <clipPath id="km-uk-flag-clip">
        <rect width="24" height="16" rx="2" />
      </clipPath>
      <g clipPath="url(#km-uk-flag-clip)">
        <rect width="24" height="16" fill="#012169" />
        <path
          d="M0 0L24 16M24 0L0 16"
          stroke="#FFFFFF"
          strokeWidth="3"
        />
        <path
          d="M0 0L24 16M24 0L0 16"
          stroke="#C8102E"
          strokeWidth="1.4"
        />
        <path
          d="M12 0V16M0 8H24"
          stroke="#FFFFFF"
          strokeWidth="4.6"
        />
        <path
          d="M12 0V16M0 8H24"
          stroke="#C8102E"
          strokeWidth="2.6"
        />
      </g>
    </svg>
  );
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
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!menuOpen) return;
    const handlePointerDown = (event: PointerEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    };
    document.addEventListener("pointerdown", handlePointerDown);
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen]);

  const isStudyMode = appMode === "function-study";

  return (
    <header className="sticky top-0 z-20 border-b border-[var(--fh-border)] bg-[var(--fh-surface)]">
      {/* Main Row: Bare Monochrome Σ (Left) + Desktop Sliding Tabs (Center) + 2 Borderless Icons (Right) */}
      <div className="mx-auto flex w-full max-w-[1120px] items-center justify-between gap-2 px-3.5 sm:px-6">
        {/* Left: Bare Monochrome Σ Symbol Only (Black in Light Mode, White in Dark Mode) */}
        <button
          type="button"
          onClick={onLogoClick}
          aria-label="KhmerMath"
          className="inline-flex h-12 min-w-[44px] items-center justify-start text-2xl font-bold leading-none text-[#09090b] transition-opacity hover:opacity-75 focus:outline-none dark:text-[#ffffff]"
        >
          Σ
        </button>

        {/* Center (Desktop >= 768px): Boxless Mode Tabs with 2.5px Sliding Underline */}
        <div
          role="tablist"
          aria-label="Workspace mode"
          className="relative hidden h-12 w-[300px] grid-cols-2 items-stretch md:grid"
        >
          <button
            type="button"
            role="tab"
            aria-selected={!isStudyMode}
            onClick={() => onAppModeChange("solve")}
            className={`khmer-safe flex items-center justify-center px-3 text-sm font-bold transition-colors ${
              !isStudyMode
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.modeSolve}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={isStudyMode}
            onClick={() => onAppModeChange("function-study")}
            className={`khmer-safe flex items-center justify-center px-3 text-sm font-bold transition-colors ${
              isStudyMode
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            {t.modeFunctionStudy}
          </button>
          <span
            aria-hidden="true"
            className={`pointer-events-none absolute bottom-0 left-0 h-[2.5px] w-1/2 rounded-full bg-[#0075ff] transition-transform duration-250 ease-out dark:bg-[#ffffff] ${
              isStudyMode ? "translate-x-full" : "translate-x-0"
            }`}
          />
        </div>

        {/* Right: Exactly 2 Borderless Icons (Open-Book Formulas + ≡ Utility Menu) */}
        <div className="flex shrink-0 items-center gap-0.5">
          <button
            type="button"
            onClick={onOpenFormulas}
            aria-label={t.formulasButton}
            title={t.formulasButton}
            className="flex h-11 w-11 items-center justify-center rounded-xl text-[var(--fh-text)] transition-opacity hover:opacity-70 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:focus-visible:ring-[#ffffff]"
          >
            <svg
              className="h-[20px] w-[20px]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.9"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" />
              <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" />
            </svg>
          </button>

          <div ref={menuRef} className="relative">
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-label={t.menuButtonLabel}
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              className="flex h-11 w-11 items-center justify-center rounded-xl text-[var(--fh-text)] transition-opacity hover:opacity-70 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:focus-visible:ring-[#ffffff]"
            >
              <svg
                className="h-[20px] w-[20px]"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <line x1="4" y1="6" x2="20" y2="6" />
                <line x1="4" y1="12" x2="20" y2="12" />
                <line x1="4" y1="18" x2="20" y2="18" />
              </svg>
            </button>

            {menuOpen && (
              <div
                role="menu"
                aria-label={t.menuButtonLabel}
                className="absolute right-0 top-full z-40 mt-1.5 w-52 rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-2 shadow-lg dark:shadow-none"
              >
                {/* Language Row: Icon-Only Cambodia & UK Flags (NO / divider) */}
                <div className="flex items-center justify-between gap-2 px-2 py-1">
                  <span className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
                    {t.menuLanguageLabel}
                  </span>
                  <div
                    role="group"
                    aria-label={t.menuLanguageLabel}
                    className="flex items-center gap-1"
                  >
                    <button
                      type="button"
                      onClick={() => onLanguageChange("km")}
                      aria-label="ភាសាខ្មែរ"
                      aria-pressed={language === "km"}
                      className={`flex h-11 w-11 items-center justify-center rounded-lg transition-all active:scale-95 ${
                        language === "km"
                          ? "opacity-100"
                          : "opacity-35 grayscale hover:opacity-75 hover:grayscale-0"
                      }`}
                    >
                      <CambodiaFlagIcon className="h-4 w-6 rounded-[2px] ring-1 ring-black/10 dark:ring-white/15" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onLanguageChange("en")}
                      aria-label="English"
                      aria-pressed={language === "en"}
                      className={`flex h-11 w-11 items-center justify-center rounded-lg transition-all active:scale-95 ${
                        language === "en"
                          ? "opacity-100"
                          : "opacity-35 grayscale hover:opacity-75 hover:grayscale-0"
                      }`}
                    >
                      <UkFlagIcon className="h-4 w-6 rounded-[2px] ring-1 ring-black/10 dark:ring-white/15" />
                    </button>
                  </div>
                </div>

                {/* Theme Row: Icon-Only Sun & Moon (NO / divider) */}
                <div className="mt-1 flex items-center justify-between gap-2 border-t border-[var(--fh-border)] px-2 pt-2 pb-1">
                  <span className="khmer-safe text-xs font-medium text-[var(--fh-muted)]">
                    {t.menuThemeLabel}
                  </span>
                  <div
                    role="group"
                    aria-label={t.menuThemeLabel}
                    className="flex items-center gap-1"
                  >
                    <button
                      type="button"
                      onClick={() => {
                        if (theme !== "light") onToggleTheme();
                      }}
                      aria-label="Light mode"
                      aria-pressed={theme === "light"}
                      className={`flex h-11 w-11 items-center justify-center rounded-lg transition-all active:scale-95 ${
                        theme === "light"
                          ? "text-[#0075ff]"
                          : "text-[var(--fh-muted)] opacity-45 hover:opacity-80"
                      }`}
                    >
                      <svg
                        className="h-[18px] w-[18px]"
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
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (theme !== "dark") onToggleTheme();
                      }}
                      aria-label="Dark mode"
                      aria-pressed={theme === "dark"}
                      className={`flex h-11 w-11 items-center justify-center rounded-lg transition-all active:scale-95 ${
                        theme === "dark"
                          ? "text-[#ffffff]"
                          : "text-[var(--fh-muted)] opacity-45 hover:opacity-80"
                      }`}
                    >
                      <svg
                        className="h-[18px] w-[18px]"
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
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Mobile (< 768px): Boxless Full-Width Mode Tabs with 2.5px Sliding Underline */}
      <div className="md:hidden">
        <div
          role="tablist"
          aria-label="Workspace mode"
          className="relative grid grid-cols-2"
        >
          <button
            type="button"
            role="tab"
            aria-selected={!isStudyMode}
            onClick={() => onAppModeChange("solve")}
            className={`khmer-safe flex min-h-[44px] items-center justify-center px-2 text-xs font-bold transition-colors sm:text-sm ${
              !isStudyMode
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)]"
            }`}
          >
            {t.modeSolve}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={isStudyMode}
            onClick={() => onAppModeChange("function-study")}
            className={`khmer-safe flex min-h-[44px] items-center justify-center px-2 text-xs font-bold transition-colors sm:text-sm ${
              isStudyMode
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)]"
            }`}
          >
            {t.modeFunctionStudy}
          </button>
          <span
            aria-hidden="true"
            className={`pointer-events-none absolute bottom-0 left-0 h-[2.5px] w-1/2 rounded-full bg-[#0075ff] transition-transform duration-250 ease-out dark:bg-[#ffffff] ${
              isStudyMode ? "translate-x-full" : "translate-x-0"
            }`}
          />
        </div>
      </div>
    </header>
  );
}
