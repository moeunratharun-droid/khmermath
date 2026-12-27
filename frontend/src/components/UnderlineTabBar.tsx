"use client";

export interface UnderlineTabItem<T extends string = string> {
  id: T;
  label: string;
  disabled?: boolean;
}

interface UnderlineTabBarProps<T extends string = string> {
  tabs: ReadonlyArray<UnderlineTabItem<T>>;
  activeId: T;
  onSelect: (id: T) => void;
  ariaLabel: string;
  /** `"equal"` for fixed 2-column entry tabs; `"scrollable"` for variable-count method tabs. */
  layout?: "equal" | "scrollable";
  className?: string;
}

/**
 * Shared flat underline tab bar used uniformly across all 5 Khcalc workspaces
 * and multi-method solution switchers.
 *
 * - Zero outer boxes or layout shift when switching tabs
 * - Stable 44px touch targets
 * - Crisp 2px active underline (`#0075ff` Light / `#ffffff` Dark)
 * - Khmer-safe `leading-normal` typography
 */
export function UnderlineTabBar<T extends string = string>({
  tabs,
  activeId,
  onSelect,
  ariaLabel,
  layout = "equal",
  className = "",
}: UnderlineTabBarProps<T>) {
  if (layout === "scrollable") {
    return (
      <div
        role="tablist"
        aria-label={ariaLabel}
        data-swipe-ignore="true"
        className={`flex w-full overflow-x-auto no-scrollbar border-b border-[var(--fh-border)] ${className}`}
      >
        {tabs.map((tab) => {
          const isActive = tab.id === activeId;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              disabled={tab.disabled}
              onClick={() => onSelect(tab.id)}
              className={`khmer-safe relative flex min-h-[44px] shrink-0 items-center justify-center whitespace-nowrap px-3 text-xs font-bold leading-normal transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#0075ff] disabled:opacity-50 sm:text-sm dark:focus-visible:ring-[#ffffff] ${
                isActive
                  ? "text-[#0075ff] dark:text-[#ffffff]"
                  : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
              }`}
            >
              <span>{tab.label}</span>
              {isActive && (
                <span
                  aria-hidden="true"
                  className="absolute right-0 bottom-0 left-0 h-[2px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
                />
              )}
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className={`grid border-b border-[var(--fh-border)] ${
        tabs.length === 2 ? "grid-cols-2" : "grid-flow-col auto-cols-fr"
      } ${className}`}
    >
      {tabs.map((tab) => {
        const isActive = tab.id === activeId;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={isActive}
            disabled={tab.disabled}
            onClick={() => onSelect(tab.id)}
            className={`khmer-safe relative flex min-h-[44px] min-w-0 items-center justify-center px-2 text-xs font-bold leading-normal transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#0075ff] disabled:opacity-50 sm:text-sm dark:focus-visible:ring-[#ffffff] ${
              isActive
                ? "text-[#0075ff] dark:text-[#ffffff]"
                : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
            }`}
          >
            <span className="truncate">{tab.label}</span>
            {isActive && (
              <span
                aria-hidden="true"
                className="absolute right-0 bottom-0 left-0 h-[2px] rounded-full bg-[#0075ff] dark:bg-[#ffffff]"
              />
            )}
          </button>
        );
      })}
    </div>
  );
}
