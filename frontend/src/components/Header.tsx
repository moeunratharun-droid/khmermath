"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Language } from "@/types/solver";
import type { AppMode } from "@/types/functionStudy";
import type { ConicType } from "@/lib/api";
import { UI_STRINGS } from "@/lib/i18n";

export type ThemeMode = "dark" | "light";

const CONIC_DROPDOWN_TYPES: readonly ConicType[] = [
  "parabola",
  "ellipse",
  "hyperbola",
];

interface HeaderProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  theme: ThemeMode;
  onToggleTheme: () => void;
  onOpenFormulas: () => void;
  onOpenHistory: () => void;
  historyCount?: number;
  onLogoClick?: () => void;
  appMode: AppMode;
  onAppModeChange: (mode: AppMode) => void;
  conicType: ConicType;
  onSelectConicType: (type: ConicType) => void;
}

interface ModeTabItem {
  id: AppMode;
  label: string;
  hasDropdown?: boolean;
}

function CambodiaFlagIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 16" className={className} aria-hidden="true">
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
    <svg viewBox="0 0 24 16" className={className} aria-hidden="true">
      <clipPath id="km-uk-flag-clip">
        <rect width="24" height="16" rx="2" />
      </clipPath>
      <g clipPath="url(#km-uk-flag-clip)">
        <rect width="24" height="16" fill="#012169" />
        <path d="M0 0L24 16M24 0L0 16" stroke="#FFFFFF" strokeWidth="3" />
        <path d="M0 0L24 16M24 0L0 16" stroke="#C8102E" strokeWidth="1.4" />
        <path d="M12 0V16M0 8H24" stroke="#FFFFFF" strokeWidth="4.6" />
        <path d="M12 0V16M0 8H24" stroke="#C8102E" strokeWidth="2.6" />
      </g>
    </svg>
  );
}

interface ScrollableModeTabsProps {
  tabs: ModeTabItem[];
  activeMode: AppMode;
  language: Language;
  onSelect: (mode: AppMode) => void;
  conicsMenuOpen: boolean;
  onToggleConicsMenu: (anchorEl: HTMLButtonElement) => void;
  compact?: boolean;
}

/**
 * X/Twitter-style horizontally scrollable single-row mode tab bar:
 * - Zero wrapping (`whitespace-nowrap`), cross-browser hidden scrollbar (`no-scrollbar`)
 * - Smooth `2.5px` sliding underline synced to active tab offset/width via DOM measurement
 * - Dynamic left/right edge fade masks shown strictly when overflow exists on that side
 * - Smoothly scrolls active tab into view on selection
 */
function ScrollableModeTabs({
  tabs,
  activeMode,
  language,
  onSelect,
  conicsMenuOpen,
  onToggleConicsMenu,
  compact = false,
}: ScrollableModeTabsProps) {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const indicatorRef = useRef<HTMLSpanElement | null>(null);
  const tabRefs = useRef<Partial<Record<AppMode, HTMLButtonElement | null>>>({});
  const hasMeasuredRef = useRef(false);
  const [fades, setFades] = useState<{ left: boolean; right: boolean }>({
    left: false,
    right: false,
  });

  const updateFades = useCallback(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;
    const { scrollLeft, scrollWidth, clientWidth } = scroller;
    if (clientWidth === 0) return;
    const nextLeft = scrollLeft > 2;
    const nextRight = scrollLeft + clientWidth < scrollWidth - 2;
    setFades((prev) =>
      prev.left === nextLeft && prev.right === nextRight
        ? prev
        : { left: nextLeft, right: nextRight }
    );
  }, []);

  const syncIndicator = useCallback(
    (animate: boolean) => {
      const indicator = indicatorRef.current;
      const activeBtn = tabRefs.current[activeMode];
      if (!indicator || !activeBtn) return;
      const width = activeBtn.offsetWidth;
      if (width === 0) return;
      const left = activeBtn.offsetLeft;

      if (!animate) {
        indicator.style.transition = "none";
      } else {
        indicator.style.transition =
          "transform 250ms cubic-bezier(0.32, 0.72, 0, 1), width 250ms cubic-bezier(0.32, 0.72, 0, 1), opacity 150ms ease-out";
      }
      indicator.style.transform = `translate3d(${left}px, 0, 0)`;
      indicator.style.width = `${width}px`;
      indicator.style.opacity = "1";
      hasMeasuredRef.current = true;
    },
    [activeMode]
  );

  // Measure indicator on activeMode or language change, and smoothly scroll active tab into view
  useEffect(() => {
    const raf = window.requestAnimationFrame(() => {
      syncIndicator(hasMeasuredRef.current);
      updateFades();
      const activeBtn = tabRefs.current[activeMode];
      if (activeBtn && activeBtn.offsetWidth > 0) {
        activeBtn.scrollIntoView({
          inline: "nearest",
          block: "nearest",
          behavior: hasMeasuredRef.current ? "smooth" : "auto",
        });
      }
    });
    return () => window.cancelAnimationFrame(raf);
  }, [activeMode, language, syncIndicator, updateFades]);

  // Re-measure cleanly on resize / font load / breakpoint visibility change
  useEffect(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;

    const handleMeasure = () => {
      syncIndicator(false);
      updateFades();
    };

    const observer =
      typeof ResizeObserver !== "undefined"
        ? new ResizeObserver(handleMeasure)
        : null;
    observer?.observe(scroller);
    window.addEventListener("resize", handleMeasure);

    return () => {
      observer?.disconnect();
      window.removeEventListener("resize", handleMeasure);
    };
  }, [syncIndicator, updateFades]);

  return (
    <div className="relative min-w-0 max-w-full">
      {/* Dynamic Left Edge Fade Mask (only when scrollable left) */}
      <span
        aria-hidden="true"
        className={`pointer-events-none absolute inset-y-0 left-0 z-10 w-6 bg-gradient-to-r from-[var(--fh-surface)] to-transparent transition-opacity duration-150 ${
          fades.left ? "opacity-100" : "opacity-0"
        }`}
      />

      {/* Horizontally Scrollable Single-Row Tab Track */}
      <div
        ref={scrollRef}
        role="tablist"
        aria-label="Workspace mode"
        onScroll={updateFades}
        className="flex w-full overflow-x-auto no-scrollbar"
      >
        <div className="relative mx-auto inline-flex min-w-max items-stretch">
          {tabs.map((tab) => {
            const isActive = tab.id === activeMode;
            const isDropdownTab = Boolean(tab.hasDropdown);
            return (
              <button
                key={tab.id}
                ref={(el) => {
                  tabRefs.current[tab.id] = el;
                }}
                type="button"
                role="tab"
                aria-selected={isActive}
                aria-haspopup={isDropdownTab ? "menu" : undefined}
                aria-expanded={isDropdownTab ? conicsMenuOpen : undefined}
                onClick={(event) => {
                  if (isDropdownTab) {
                    onToggleConicsMenu(event.currentTarget);
                  } else {
                    onSelect(tab.id);
                  }
                }}
                className={`khmer-safe flex shrink-0 whitespace-nowrap items-center justify-center gap-1 font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#0075ff] dark:focus-visible:ring-[#ffffff] ${
                  compact
                    ? "min-h-[44px] px-4 text-xs sm:text-sm"
                    : "h-12 px-4 text-sm"
                } ${
                  isActive
                    ? "text-[#0075ff] dark:text-[#ffffff]"
                    : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                }`}
              >
                <span>{tab.label}</span>
                {isDropdownTab && (
                  <span
                    aria-hidden="true"
                    className={`inline-block text-[10px] leading-none transition-transform duration-150 ${
                      conicsMenuOpen ? "rotate-180" : ""
                    }`}
                  >
                    ▾
                  </span>
                )}
              </button>
            );
          })}

          {/* Smooth 2.5px Sliding Active Underline Indicator */}
          <span
            ref={indicatorRef}
            aria-hidden="true"
            style={{ width: 0, opacity: 0 }}
            className="pointer-events-none absolute bottom-0 left-0 h-[2.5px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
          />
        </div>
      </div>

      {/* Dynamic Right Edge Fade Mask (only when scrollable right) */}
      <span
        aria-hidden="true"
        className={`pointer-events-none absolute inset-y-0 right-0 z-10 w-6 bg-gradient-to-l from-[var(--fh-surface)] to-transparent transition-opacity duration-150 ${
          fades.right ? "opacity-100" : "opacity-0"
        }`}
      />
    </div>
  );
}

export function Header({
  language,
  onLanguageChange,
  theme,
  onToggleTheme,
  onOpenFormulas,
  onOpenHistory,
  historyCount = 0,
  onLogoClick,
  appMode,
  onAppModeChange,
  conicType,
  onSelectConicType,
}: HeaderProps) {
  const t = UI_STRINGS[language];
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);
  const [conicsMenuPos, setConicsMenuPos] = useState<{
    top: number;
    left: number;
  } | null>(null);
  const conicsMenuRef = useRef<HTMLDivElement | null>(null);
  const conicsAnchorRef = useRef<HTMLButtonElement | null>(null);
  const conicsMenuOpen = conicsMenuPos !== null;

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

  useEffect(() => {
    if (!conicsMenuOpen) return;
    const handlePointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (
        conicsMenuRef.current?.contains(target) ||
        conicsAnchorRef.current?.contains(target)
      ) {
        return;
      }
      setConicsMenuPos(null);
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setConicsMenuPos(null);
      }
    };
    const handleViewportChange = (event: Event) => {
      if (
        event.type === "scroll" &&
        conicsMenuRef.current?.contains(event.target as Node)
      ) {
        return;
      }
      setConicsMenuPos(null);
    };
    document.addEventListener("pointerdown", handlePointerDown);
    window.addEventListener("keydown", handleKeyDown);
    window.addEventListener("resize", handleViewportChange);
    window.addEventListener("scroll", handleViewportChange, true);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      window.removeEventListener("keydown", handleKeyDown);
      window.removeEventListener("resize", handleViewportChange);
      window.removeEventListener("scroll", handleViewportChange, true);
    };
  }, [conicsMenuOpen]);

  const handleToggleConicsMenu = useCallback(
    (anchorEl: HTMLButtonElement) => {
      setMenuOpen(false);
      if (conicsMenuOpen) {
        setConicsMenuPos(null);
        return;
      }
      conicsAnchorRef.current = anchorEl;
      const rect = anchorEl.getBoundingClientRect();
      const dropdownWidth = 176;
      const clampedLeft = Math.max(
        12,
        Math.min(rect.left, window.innerWidth - dropdownWidth - 12)
      );
      setConicsMenuPos({
        top: Math.round(rect.bottom + 4),
        left: Math.round(clampedLeft),
      });
      if (appMode !== "conics") {
        onAppModeChange("conics");
      }
    },
    [appMode, conicsMenuOpen, onAppModeChange]
  );

  const handleSelectMode = useCallback(
    (mode: AppMode) => {
      setConicsMenuPos(null);
      onAppModeChange(mode);
    },
    [onAppModeChange]
  );

  const modeTabs: ModeTabItem[] = [
    { id: "solve", label: t.modeSolve },
    { id: "function-study", label: t.modeFunctionStudy },
    { id: "vectors", label: t.modeVectors },
    { id: "conics", label: t.modeConics, hasDropdown: true },
    { id: "complex", label: t.modeComplex },
  ];

  return (
    <header className="sticky top-0 z-20 border-b border-[var(--fh-border)] bg-[var(--fh-surface)]">
      {/* Main Row: Bare Monochrome Σ (Left) + Desktop Scrollable Mode Tabs (Center) + 2 Borderless Icons (Right) */}
      <div className="mx-auto flex w-full max-w-[1120px] items-center justify-between gap-2 px-3.5 sm:px-6">
        {/* Left: Bare Monochrome Σ Symbol Only (Black in Light Mode, White in Dark Mode) */}
        <button
          type="button"
          onClick={onLogoClick}
          aria-label="KhmerMath"
          className="inline-flex h-12 min-w-[44px] shrink-0 items-center justify-start text-2xl font-bold leading-none text-[#09090b] transition-opacity hover:opacity-75 focus:outline-none dark:text-[#ffffff]"
        >
          Σ
        </button>

        {/* Center (Desktop >= 768px): X-Style Horizontally Scrollable Mode Tabs */}
        <div className="hidden min-w-0 flex-1 justify-center md:flex">
          <ScrollableModeTabs
            tabs={modeTabs}
            activeMode={appMode}
            language={language}
            onSelect={handleSelectMode}
            conicsMenuOpen={conicsMenuOpen}
            onToggleConicsMenu={handleToggleConicsMenu}
          />
        </div>

        {/* Right: Borderless Utility Icons (History Clock + Open-Book Formulas + ≡ Menu) */}
        <div className="flex shrink-0 items-center gap-0.5">
          <button
            type="button"
            onClick={onOpenHistory}
            aria-label={language === "km" ? "ប្រវត្តិដោះស្រាយ" : "Solve History"}
            title={language === "km" ? "ប្រវត្តិដោះស្រាយ" : "Solve History"}
            className="relative flex h-11 w-11 items-center justify-center rounded-xl text-[var(--fh-text)] transition-opacity hover:opacity-70 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:focus-visible:ring-[#ffffff]"
          >
            <svg
              className="h-[19px] w-[19px]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.9"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
              <path d="M12 7v5l3 2" />
            </svg>
            {historyCount > 0 && (
              <span
                aria-hidden="true"
                className="absolute top-2 right-2 h-1.5 w-1.5 rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
              />
            )}
          </button>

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

      {/* Mobile (< 768px): Full-Width X-Style Horizontally Scrollable Mode Tabs */}
      <div className="md:hidden">
        <ScrollableModeTabs
          tabs={modeTabs}
          activeMode={appMode}
          language={language}
          onSelect={handleSelectMode}
          conicsMenuOpen={conicsMenuOpen}
          onToggleConicsMenu={handleToggleConicsMenu}
          compact
        />
      </div>

      {/* Fixed-position 3-item Conics Dropdown (never clipped by overflow-x-auto) */}
      {conicsMenuPos && (
        <div
          ref={conicsMenuRef}
          role="menu"
          aria-label={t.modeConics}
          style={{ top: conicsMenuPos.top, left: conicsMenuPos.left }}
          className="fixed z-50 flex max-h-[min(60vh,280px)] w-44 flex-col gap-0.5 overflow-y-auto overscroll-contain rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-1.5 shadow-lg dark:shadow-none"
        >
          {CONIC_DROPDOWN_TYPES.map((itemType) => {
            const isSelected = appMode === "conics" && conicType === itemType;
            return (
              <button
                key={itemType}
                type="button"
                role="menuitemradio"
                aria-checked={isSelected}
                onClick={() => {
                  setConicsMenuPos(null);
                  onSelectConicType(itemType);
                }}
                className={`khmer-safe flex min-h-[44px] w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left text-sm leading-relaxed transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0075ff] dark:focus-visible:ring-[#ffffff] ${
                  isSelected
                    ? "bg-[#0075ff]/10 font-bold text-[#0075ff] active:bg-[#0075ff]/15 dark:bg-white/10 dark:text-[#ffffff] dark:active:bg-white/15"
                    : "font-medium text-[var(--fh-text)] hover:bg-[var(--fh-chip-bg)] active:bg-[var(--fh-chip-bg)]"
                }`}
              >
                <span className="min-w-0 flex-1">{t.conicTypeLabels[itemType]}</span>
                {isSelected && (
                  <span aria-hidden="true" className="shrink-0 text-xs font-bold">
                    ✓
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}
    </header>
  );
}
