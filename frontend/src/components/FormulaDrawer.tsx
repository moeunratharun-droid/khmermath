"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
  type CSSProperties,
  type KeyboardEvent as ReactKeyboardEvent,
  type PointerEvent as ReactPointerEvent,
} from "react";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { MathDisplay } from "@/components/MathDisplay";
import {
  FORMULA_CHAPTERS,
  GRADE_LEVELS,
  UNIT_CIRCLE_ANGLES,
  countFormulasForGrade,
  getChaptersForGrade,
  toKhmerNumber,
  type FormulaItem,
  type GradeFilter,
  type GradeLevel,
  type UnitCircleAngle,
} from "@/data/formulasCatalog";

const PINNED_STORAGE_KEY = "khmermath-pinned-formulas-v1";
const RECENT_STORAGE_KEY = "khmermath-recent-formulas-v1";
const GRADE_STORAGE_KEY = "khmermath-formula-grade-v1";
const FORMULA_STORAGE_EVENT = "khmermath-formula-storage-change";
const MAX_RECENT = 6;

const GRADE_OPTIONS: GradeFilter[] = ["all", ...GRADE_LEVELS];

function parseGradeFilter(raw: string | null): GradeFilter | null {
  if (!raw) return null;
  if (raw === "all") return "all";
  const num = Number(raw);
  if (
    num === 7 ||
    num === 8 ||
    num === 9 ||
    num === 10 ||
    num === 11 ||
    num === 12
  ) {
    return num as GradeLevel;
  }
  return null;
}

function subscribeFormulaStorage(callback: () => void): () => void {
  window.addEventListener("storage", callback);
  window.addEventListener(FORMULA_STORAGE_EVENT, callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(FORMULA_STORAGE_EVENT, callback);
  };
}

function getPinnedSnapshot(): string {
  try {
    return window.localStorage.getItem(PINNED_STORAGE_KEY) ?? "[]";
  } catch {
    return "[]";
  }
}

function getRecentSnapshot(): string {
  try {
    return window.localStorage.getItem(RECENT_STORAGE_KEY) ?? "[]";
  } catch {
    return "[]";
  }
}

function getGradeSnapshot(): string {
  try {
    return window.localStorage.getItem(GRADE_STORAGE_KEY) ?? "12";
  } catch {
    return "12";
  }
}

function getDefaultGradeSnapshot(): string {
  return "12";
}

function getEmptyArraySnapshot(): string {
  return "[]";
}

function parseIdList(raw: string, limit?: number): string[] {
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    const list = parsed.filter((x): x is string => typeof x === "string");
    return limit !== undefined ? list.slice(0, limit) : list;
  } catch {
    return [];
  }
}

const UC_CENTER = 130;
const UC_RADIUS = 80;
const UC_LABEL_RADIUS = 104;

export interface FormulaDrawerProps {
  isOpen: boolean;
  language: Language;
  onClose: () => void;
  onInsertSymbol: (latex: string) => void;
  onTryExample?: (latex: string) => void;
}

function ConicMiniSvg({
  type,
}: {
  type: "parabola" | "ellipse" | "hyperbola";
}) {
  return (
    <div className="flex items-center justify-center border-b border-[var(--fh-border)] bg-[var(--fh-canvas)] px-3 py-2.5">
      <svg
        viewBox="0 0 180 86"
        className="h-[72px] w-[160px] select-none"
        role="img"
        aria-label={type}
      >
        {/* Axes */}
        <line
          x1="12"
          y1="43"
          x2="168"
          y2="43"
          stroke="var(--fh-border)"
          strokeWidth="1.2"
        />
        <line
          x1="90"
          y1="8"
          x2="90"
          y2="78"
          stroke="var(--fh-border)"
          strokeWidth="1.2"
        />

        {type === "parabola" && (
          <>
            {/* Directrix D: x = -p */}
            <line
              x1="64"
              y1="10"
              x2="64"
              y2="76"
              stroke="var(--fh-muted)"
              strokeDasharray="3 3"
              strokeWidth="1.2"
            />
            <text
              x="54"
              y="20"
              fill="var(--fh-muted)"
              fontSize="9"
              fontWeight="600"
            >
              D
            </text>
            {/* Horizontal parabola opening right */}
            <path
              d="M 142 12 Q 38 43 142 74"
              pathLength={100}
              fill="none"
              stroke="var(--fh-cta-bg)"
              strokeWidth="2"
              strokeLinecap="round"
              className="fh-conic-curve"
            />
            {/* Vertex S & Focus F */}
            <circle cx="90" cy="43" r="2.8" fill="var(--fh-text)" />
            <circle cx="116" cy="43" r="3.2" fill="var(--fh-cta-bg)" />
            <text
              x="116"
              y="35"
              textAnchor="middle"
              fill="var(--fh-text)"
              fontSize="9"
              fontWeight="700"
            >
              F
            </text>
          </>
        )}

        {type === "ellipse" && (
          <>
            <ellipse
              cx="90"
              cy="43"
              rx="58"
              ry="28"
              pathLength={100}
              fill="none"
              stroke="var(--fh-cta-bg)"
              strokeWidth="2"
              className="fh-conic-curve"
            />
            {/* Center & Foci */}
            <circle cx="90" cy="43" r="2.4" fill="var(--fh-muted)" />
            <circle cx="52" cy="43" r="3" fill="var(--fh-cta-bg)" />
            <circle cx="128" cy="43" r="3" fill="var(--fh-cta-bg)" />
            <text
              x="52"
              y="35"
              textAnchor="middle"
              fill="var(--fh-text)"
              fontSize="9"
              fontWeight="700"
            >
              F₁
            </text>
            <text
              x="128"
              y="35"
              textAnchor="middle"
              fill="var(--fh-text)"
              fontSize="9"
              fontWeight="700"
            >
              F₂
            </text>
          </>
        )}

        {type === "hyperbola" && (
          <>
            {/* Asymptotes */}
            <line
              x1="28"
              y1="12"
              x2="152"
              y2="74"
              stroke="var(--fh-muted)"
              strokeDasharray="3 3"
              strokeWidth="1.1"
            />
            <line
              x1="28"
              y1="74"
              x2="152"
              y2="12"
              stroke="var(--fh-muted)"
              strokeDasharray="3 3"
              strokeWidth="1.1"
            />
            {/* Left & Right branches */}
            <path
              d="M 32 14 Q 82 43 32 72"
              pathLength={100}
              fill="none"
              stroke="var(--fh-cta-bg)"
              strokeWidth="2"
              strokeLinecap="round"
              className="fh-conic-curve"
            />
            <path
              d="M 148 14 Q 98 43 148 72"
              pathLength={100}
              fill="none"
              stroke="var(--fh-cta-bg)"
              strokeWidth="2"
              strokeLinecap="round"
              className="fh-conic-curve"
            />
            {/* Foci */}
            <circle cx="42" cy="43" r="3" fill="var(--fh-cta-bg)" />
            <circle cx="138" cy="43" r="3" fill="var(--fh-cta-bg)" />
            <text
              x="42"
              y="35"
              textAnchor="middle"
              fill="var(--fh-text)"
              fontSize="9"
              fontWeight="700"
            >
              F₁
            </text>
            <text
              x="138"
              y="35"
              textAnchor="middle"
              fill="var(--fh-text)"
              fontSize="9"
              fontWeight="700"
            >
              F₂
            </text>
          </>
        )}
      </svg>
    </div>
  );
}

function InteractiveUnitCircleCard({
  language,
  cardIndex,
}: {
  language: Language;
  cardIndex: number;
}) {
  const t = UI_STRINGS[language];
  const [selectedAngleId, setSelectedAngleId] = useState<string>("deg-45");
  const [armRotation, setArmRotation] = useState<number>(-45);

  const angles = UNIT_CIRCLE_ANGLES;
  const selected =
    angles.find((a) => a.id === selectedAngleId) ?? angles[2];

  const px = UC_CENTER + UC_RADIUS * selected.cos_val;
  const py = UC_CENTER - UC_RADIUS * selected.sin_val;

  function selectAngle(ang: UnitCircleAngle) {
    setSelectedAngleId(ang.id);
    setArmRotation((prev) => {
      const target = -ang.deg;
      let delta = (((target - prev) % 360) + 540) % 360 - 180;
      if (delta === -180) delta = 180;
      return prev + delta;
    });
  }

  function handleDotKeyDown(
    event: ReactKeyboardEvent<SVGGElement>,
    ang: UnitCircleAngle
  ) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      selectAngle(ang);
    }
  }

  const revealStyle =
    cardIndex < 6 ? { animationDelay: `${cardIndex * 30}ms` } : undefined;

  return (
    <div
      style={revealStyle}
      className={`overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] ${
        cardIndex < 6 ? "fh-card-reveal" : ""
      }`}
    >
      {/* Section Header */}
      <div className="flex items-center justify-between border-b border-[var(--fh-border)] px-3.5 py-2.5">
        <h3 className="khmer-safe text-sm font-bold text-[var(--fh-text)]">
          {t.formulaUnitCircleTitle}
        </h3>
        <span className="text-xs font-semibold text-[var(--fh-muted)]">
          {selected.deg_label} ({selected.short_label})
        </span>
      </div>

      {/* 16-Angle Interactive Unit Circle SVG */}
      <div className="bg-[var(--fh-canvas)] px-3 py-3">
        <svg
          viewBox="0 0 260 260"
          className="mx-auto h-56 w-56 max-w-full select-none"
          role="img"
          aria-label={t.formulaUnitCircleTitle}
        >
          {/* Coordinate Axes */}
          <line
            x1="18"
            y1={UC_CENTER}
            x2="242"
            y2={UC_CENTER}
            stroke="var(--fh-border)"
            strokeWidth="1.2"
          />
          <line
            x1={UC_CENTER}
            y1="18"
            x2={UC_CENTER}
            y2="242"
            stroke="var(--fh-border)"
            strokeWidth="1.2"
          />

          {/* Main Circle */}
          <circle
            cx={UC_CENTER}
            cy={UC_CENTER}
            r={UC_RADIUS}
            fill="none"
            stroke="var(--fh-muted)"
            strokeOpacity="0.45"
            strokeWidth="1.5"
          />

          {/* Axis Labels */}
          <text
            x="246"
            y={UC_CENTER + 4}
            fill="var(--fh-muted)"
            fontSize="10"
            fontWeight="600"
          >
            x
          </text>
          <text
            x={UC_CENTER - 3}
            y="12"
            fill="var(--fh-muted)"
            fontSize="10"
            fontWeight="600"
          >
            y
          </text>

          {/* Dashed cos & sin projections */}
          <line
            x1={px}
            y1={py}
            x2={px}
            y2={UC_CENTER}
            stroke="var(--fh-cta-bg)"
            strokeOpacity="0.5"
            strokeDasharray="3 3"
            strokeWidth="1.2"
            className="fh-uc-proj"
          />
          <line
            x1={px}
            y1={py}
            x2={UC_CENTER}
            y2={py}
            stroke="var(--fh-cta-bg)"
            strokeOpacity="0.5"
            strokeDasharray="3 3"
            strokeWidth="1.2"
            className="fh-uc-proj"
          />

          {/* Smoothly Rotating Active Radius Arm & Highlight Ring */}
          <g
            className="fh-uc-arm"
            style={{ transform: `rotate(${armRotation}deg)` }}
          >
            <line
              x1={UC_CENTER}
              y1={UC_CENTER}
              x2={UC_CENTER + UC_RADIUS}
              y2={UC_CENTER}
              stroke="var(--fh-cta-bg)"
              strokeWidth="2"
              strokeLinecap="round"
            />
            <circle
              cx={UC_CENTER + UC_RADIUS}
              cy={UC_CENTER}
              r="8.5"
              fill="var(--fh-cta-bg)"
              fillOpacity="0.16"
            />
          </g>

          <circle
            cx={UC_CENTER}
            cy={UC_CENTER}
            r="2.5"
            fill="var(--fh-muted)"
          />

          {/* 16 Interactive Angle Points (Tap/Click + Enter/Space) */}
          {angles.map((ang) => {
            const ax = UC_CENTER + UC_RADIUS * ang.cos_val;
            const ay = UC_CENTER - UC_RADIUS * ang.sin_val;
            const lx = UC_CENTER + UC_LABEL_RADIUS * ang.cos_val;
            const ly = UC_CENTER - UC_LABEL_RADIUS * ang.sin_val;
            const isSelected = ang.id === selected.id;

            return (
              <g
                key={ang.id}
                role="button"
                tabIndex={0}
                aria-label={`${ang.deg_label} (${ang.short_label})`}
                aria-pressed={isSelected}
                onClick={() => selectAngle(ang)}
                onKeyDown={(e) => handleDotKeyDown(e, ang)}
                className="cursor-pointer focus:outline-none"
              >
                <circle cx={ax} cy={ay} r="11" fill="transparent" />
                <circle
                  cx={ax}
                  cy={ay}
                  r={isSelected ? 5.5 : 3.5}
                  fill={isSelected ? "var(--fh-cta-bg)" : "var(--fh-surface)"}
                  stroke={isSelected ? "var(--fh-surface)" : "var(--fh-cta-bg)"}
                  strokeWidth="1.6"
                  style={{ transition: "r 200ms ease-out, fill 200ms ease-out" }}
                />
                <text
                  x={lx}
                  y={ly + 3}
                  textAnchor="middle"
                  fill={isSelected ? "var(--fh-text)" : "var(--fh-muted)"}
                  fontSize="8.5"
                  fontWeight={isSelected ? "700" : "500"}
                >
                  {ang.short_label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Live sin / cos / tan / cot Readout Strip (Flat 1px Dividers) */}
      <div className="grid grid-cols-4 divide-x divide-[var(--fh-border)] border-t border-[var(--fh-border)] bg-[var(--fh-surface)] text-center">
        {[
          { label: "sin", latex: selected.sin_latex },
          { label: "cos", latex: selected.cos_latex },
          { label: "tan", latex: selected.tan_latex },
          { label: "cot", latex: selected.cot_latex },
        ].map((cell) => (
          <div key={cell.label} className="px-1.5 py-2">
            <span className="block text-[10px] font-semibold text-[var(--fh-muted)]">
              {cell.label}
            </span>
            <div className="mt-0.5 flex min-h-[24px] items-center justify-center overflow-x-auto no-scrollbar">
              <MathDisplay
                latex={cell.latex}
                className="text-xs font-bold text-[var(--fh-text)]"
              />
            </div>
          </div>
        ))}
      </div>

      {/* Synced 16-Angle Reference Table */}
      <div className="border-t border-[var(--fh-border)]">
        <div className="px-3.5 py-2 text-xs font-semibold text-[var(--fh-muted)]">
          {t.formulaSpecialAnglesTitle}
        </div>
        <div className="max-h-56 overflow-auto border-t border-[var(--fh-border)] fh-scrollbar">
          <table className="w-full min-w-[300px] text-center text-xs">
            <thead className="sticky top-0 z-10 bg-[var(--fh-elevated)] text-[var(--fh-muted)]">
              <tr className="border-b border-[var(--fh-border)]">
                <th className="px-2 py-2 font-semibold">Deg</th>
                <th className="px-2 py-2 font-semibold">Rad</th>
                <th className="px-2 py-2 font-semibold">sin</th>
                <th className="px-2 py-2 font-semibold">cos</th>
                <th className="px-2 py-2 font-semibold">tan</th>
                <th className="px-2 py-2 font-semibold">cot</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--fh-border)] bg-[var(--fh-surface)]">
              {angles.map((row) => {
                const active = row.id === selected.id;
                return (
                  <tr
                    key={row.id}
                    onClick={() => selectAngle(row)}
                    className={`cursor-pointer transition-colors ${
                      active
                        ? "bg-[var(--fh-elevated)] font-semibold"
                        : "hover:bg-[var(--fh-canvas)]"
                    }`}
                  >
                    <td
                      className={`px-2 py-2 font-semibold ${
                        active
                          ? "text-[var(--fh-text)]"
                          : "text-[var(--fh-muted)]"
                      }`}
                    >
                      {row.deg_label}
                    </td>
                    <td className="px-2 py-2">
                      <MathDisplay latex={row.rad_latex} />
                    </td>
                    <td className="px-2 py-2">
                      <MathDisplay latex={row.sin_latex} />
                    </td>
                    <td className="px-2 py-2">
                      <MathDisplay latex={row.cos_latex} />
                    </td>
                    <td className="px-2 py-2">
                      <MathDisplay latex={row.tan_latex} />
                    </td>
                    <td className="px-2 py-2">
                      <MathDisplay latex={row.cot_latex} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function FormulaDrawer({
  isOpen,
  language,
  onClose,
  onInsertSymbol,
  onTryExample,
}: FormulaDrawerProps) {
  const t = UI_STRINGS[language];
  const [sessionGrade, setSessionGrade] = useState<GradeFilter | null>(null);
  const [isGradeMenuOpen, setIsGradeMenuOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState<string>("all");
  const [keepOpen, setKeepOpen] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [poppingPinId, setPoppingPinId] = useState<string | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [shouldKeepMounted, setShouldKeepMounted] = useState(false);
  const [isVisible, setIsVisible] = useState(false);
  const [sheetSnap, setSheetSnap] = useState<"half" | "full">("half");
  const [dragDeltaY, setDragDeltaY] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const dragStartYRef = useRef<number | null>(null);
  const dragStartTimeRef = useRef<number>(0);
  const toastTimerRef = useRef<number | null>(null);
  const copyTimerRef = useRef<number | null>(null);
  const pinPopTimerRef = useRef<number | null>(null);
  const gradeMenuRef = useRef<HTMLDivElement | null>(null);
  const pillBarRef = useRef<HTMLDivElement | null>(null);

  const isMounted = isOpen || shouldKeepMounted;

  // Hydration-safe localStorage persistence for selected grade (defaults to Grade 12).
  const gradeRaw = useSyncExternalStore(
    subscribeFormulaStorage,
    getGradeSnapshot,
    getDefaultGradeSnapshot
  );
  const selectedGrade: GradeFilter = useMemo(
    () => sessionGrade ?? parseGradeFilter(gradeRaw) ?? 12,
    [gradeRaw, sessionGrade]
  );

  // Mount/unmount lifecycle so both enter (double rAF) and exit (240ms) animate cleanly.
  useEffect(() => {
    let raf1: number | null = null;
    let raf2: number | null = null;
    let closeTimer: number | null = null;

    if (isOpen) {
      raf1 = window.requestAnimationFrame(() => {
        raf2 = window.requestAnimationFrame(() => {
          setShouldKeepMounted(true);
          setIsVisible(true);
          setSheetSnap("half");
          setDragDeltaY(0);
          setIsDragging(false);
        });
      });
    } else {
      raf1 = window.requestAnimationFrame(() => {
        setIsVisible(false);
        setIsGradeMenuOpen(false);
        setDragDeltaY(0);
        setIsDragging(false);
      });
      closeTimer = window.setTimeout(() => {
        setShouldKeepMounted(false);
      }, 240);
    }

    return () => {
      if (raf1 !== null) window.cancelAnimationFrame(raf1);
      if (raf2 !== null) window.cancelAnimationFrame(raf2);
      if (closeTimer !== null) window.clearTimeout(closeTimer);
    };
  }, [isOpen]);

  // Hydration-safe localStorage persistence via useSyncExternalStore.
  const pinnedRaw = useSyncExternalStore(
    subscribeFormulaStorage,
    getPinnedSnapshot,
    getEmptyArraySnapshot
  );
  const recentRaw = useSyncExternalStore(
    subscribeFormulaStorage,
    getRecentSnapshot,
    getEmptyArraySnapshot
  );
  const pinnedIds = useMemo(() => parseIdList(pinnedRaw), [pinnedRaw]);
  const recentIds = useMemo(
    () => parseIdList(recentRaw, MAX_RECENT),
    [recentRaw]
  );

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
      if (pinPopTimerRef.current !== null) {
        window.clearTimeout(pinPopTimerRef.current);
      }
    };
  }, []);

  // Close grade dropdown on outside click
  useEffect(() => {
    if (!isGradeMenuOpen) return;
    const handlePointerDown = (e: MouseEvent | PointerEvent) => {
      const container = gradeMenuRef.current;
      if (container && !container.contains(e.target as Node)) {
        setIsGradeMenuOpen(false);
      }
    };
    document.addEventListener("pointerdown", handlePointerDown);
    return () => document.removeEventListener("pointerdown", handlePointerDown);
  }, [isGradeMenuOpen]);

  // Escape closes the grade dropdown first; otherwise closes the drawer
  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (isGradeMenuOpen) {
          e.stopPropagation();
          setIsGradeMenuOpen(false);
        } else {
          onClose();
        }
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen, isGradeMenuOpen, onClose]);

  // Convert vertical mouse-wheel scrolling to horizontal scroll on the chapter pill row
  useEffect(() => {
    const el = pillBarRef.current;
    if (!el || !isMounted) return;
    const handleWheel = (e: WheelEvent) => {
      if (el.scrollWidth <= el.clientWidth) return;
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        el.scrollLeft += e.deltaY;
        e.preventDefault();
      }
    };
    el.addEventListener("wheel", handleWheel, { passive: false });
    return () => el.removeEventListener("wheel", handleWheel);
  }, [isMounted, selectedGrade]);

  const showToast = useCallback((msg: string) => {
    setToastMessage(msg);
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => {
      setToastMessage(null);
      toastTimerRef.current = null;
    }, 1800);
  }, []);

  const gradeCounts = useMemo(() => {
    const counts = new Map<GradeFilter, number>();
    for (const opt of GRADE_OPTIONS) {
      counts.set(opt, countFormulasForGrade(opt));
    }
    return counts;
  }, []);

  const gradeChapters = useMemo(
    () => getChaptersForGrade(selectedGrade),
    [selectedGrade]
  );

  const formulaLookup = useMemo(() => {
    const map = new Map<string, FormulaItem>();
    for (const ch of FORMULA_CHAPTERS) {
      for (const sec of ch.sections) {
        for (const f of sec.formulas) {
          map.set(f.id, f);
        }
      }
    }
    return map;
  }, []);

  const pinnedSet = useMemo(() => new Set(pinnedIds), [pinnedIds]);

  const recentFormulas = useMemo(() => {
    const out: FormulaItem[] = [];
    for (const id of recentIds) {
      const item = formulaLookup.get(id);
      if (item) out.push(item);
    }
    return out;
  }, [recentIds, formulaLookup]);

  const filteredChapters = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    // On the Saved (`pinned`) tab, show all saved formulas across grades so the count always matches
    const sourceChapters =
      activeFilter === "pinned"
        ? getChaptersForGrade("all")
        : gradeChapters;

    return sourceChapters
      .map((ch, idx) => ({
        ...ch,
        displayNumEn: String(idx + 1),
        displayNumKm: toKhmerNumber(idx + 1),
      }))
      .filter((ch) => {
        if (activeFilter === "all" || activeFilter === "pinned") return true;
        return ch.id === activeFilter;
      })
      .map((ch) => {
        const chapterKeywords = (ch.keywords ?? []).join(" ").toLowerCase();
        const chapterMatchesQuery =
          q.length > 0 &&
          (ch.title_km.toLowerCase().includes(q) ||
            ch.title_en.toLowerCase().includes(q) ||
            ch.displayNumKm.includes(q) ||
            ch.displayNumEn === q ||
            chapterKeywords.includes(q));

        const sections = ch.sections
          .map((sec) => {
            const sectionKeywords = (sec.keywords ?? []).join(" ").toLowerCase();
            const sectionMatchesQuery =
              q.length > 0 &&
              (sec.title_km.toLowerCase().includes(q) ||
                sec.title_en.toLowerCase().includes(q) ||
                sectionKeywords.includes(q));

            const formulas = sec.formulas.filter((f) => {
              if (activeFilter === "pinned" && !pinnedSet.has(f.id)) {
                return false;
              }
              if (!q) return true;
              if (chapterMatchesQuery || sectionMatchesQuery) return true;
              const fKeywords = (f.keywords ?? []).join(" ").toLowerCase();
              const fNoteKm = (f.noteKm ?? "").toLowerCase();
              const fNoteEn = (f.noteEn ?? "").toLowerCase();
              return (
                f.label_km.toLowerCase().includes(q) ||
                f.label_en.toLowerCase().includes(q) ||
                fNoteKm.includes(q) ||
                fNoteEn.includes(q) ||
                f.display_latex.toLowerCase().includes(q) ||
                fKeywords.includes(q)
              );
            });

            return { ...sec, formulas };
          })
          .filter((sec) => sec.formulas.length > 0);

        const showUnitCircle =
          Boolean(ch.has_unit_circle) &&
          activeFilter !== "pinned" &&
          (!q ||
            chapterMatchesQuery ||
            "រង្វង់ត្រីកោណមាត្រ".includes(q) ||
            "unit circle".includes(q) ||
            "sin".includes(q) ||
            "cos".includes(q) ||
            "tan".includes(q) ||
            "cot".includes(q));

        return { ...ch, sections, showUnitCircle };
      })
      .filter((ch) => ch.sections.length > 0 || ch.showUnitCircle);
  }, [activeFilter, gradeChapters, pinnedSet, searchQuery]);

  function handleSelectGrade(grade: GradeFilter) {
    setSessionGrade(grade);
    setIsGradeMenuOpen(false);
    try {
      window.localStorage.setItem(GRADE_STORAGE_KEY, String(grade));
      window.dispatchEvent(new Event(FORMULA_STORAGE_EVENT));
    } catch {
      // Ignore storage errors (sessionGrade keeps selection active)
    }
    if (activeFilter !== "pinned") {
      setActiveFilter("all");
    }
  }

  function formatGradeLabel(grade: GradeFilter, compact = false): string {
    if (grade === "all") {
      return compact ? t.formulaGradeAllShort : t.formulaGradeAll;
    }
    return language === "km"
      ? `${t.formulaGradePrefix}${toKhmerNumber(grade)}`
      : `${t.formulaGradePrefix}${grade}`;
  }

  function togglePin(id: string) {
    const next = pinnedIds.includes(id)
      ? pinnedIds.filter((item) => item !== id)
      : [id, ...pinnedIds];
    try {
      window.localStorage.setItem(PINNED_STORAGE_KEY, JSON.stringify(next));
      window.dispatchEvent(new Event(FORMULA_STORAGE_EVENT));
    } catch {
      // Ignore storage errors
    }
    setPoppingPinId(id);
    if (pinPopTimerRef.current !== null) {
      window.clearTimeout(pinPopTimerRef.current);
    }
    pinPopTimerRef.current = window.setTimeout(() => {
      setPoppingPinId((curr) => (curr === id ? null : curr));
      pinPopTimerRef.current = null;
    }, 340);
  }

  function recordRecent(id: string) {
    const next = [id, ...recentIds.filter((item) => item !== id)].slice(
      0,
      MAX_RECENT
    );
    try {
      window.localStorage.setItem(RECENT_STORAGE_KEY, JSON.stringify(next));
      window.dispatchEvent(new Event(FORMULA_STORAGE_EVENT));
    } catch {
      // Ignore storage errors
    }
  }

  function handleInsertFormula(item: FormulaItem) {
    onInsertSymbol(item.insert_latex);
    recordRecent(item.id);
    if (keepOpen) {
      showToast(t.formulaInsertedToast);
    } else {
      onClose();
    }
  }

  function handleTrySectionExample(exampleLatex: string) {
    if (onTryExample) {
      onTryExample(exampleLatex);
    } else {
      onInsertSymbol(exampleLatex);
    }
    onClose();
  }

  async function handleCopyFormula(item: FormulaItem) {
    let ok = false;
    try {
      if (
        typeof navigator !== "undefined" &&
        navigator.clipboard &&
        typeof navigator.clipboard.writeText === "function"
      ) {
        await navigator.clipboard.writeText(item.display_latex);
        ok = true;
      }
    } catch {
      ok = false;
    }

    if (!ok && typeof document !== "undefined") {
      try {
        const el = document.createElement("textarea");
        el.value = item.display_latex;
        el.setAttribute("readonly", "");
        el.style.position = "fixed";
        el.style.opacity = "0";
        document.body.appendChild(el);
        el.select();
        ok = document.execCommand("copy");
        document.body.removeChild(el);
      } catch {
        ok = false;
      }
    }

    if (ok) {
      setCopiedId(item.id);
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = window.setTimeout(() => {
        setCopiedId(null);
        copyTimerRef.current = null;
      }, 1400);
    }
  }

  function handleResetFilters() {
    setSearchQuery("");
    setActiveFilter("all");
  }

  // Touch & pointer drag on the bottom-sheet handle / header (< lg).
  // Supports expanding 55dvh -> 85dvh, stepping 85dvh -> 55dvh, and pull/flick dismissal.
  function handleSheetPointerDown(event: ReactPointerEvent<HTMLDivElement>) {
    if (isGradeMenuOpen) return;
    if (typeof window !== "undefined" && window.innerWidth >= 1024) return;
    if (event.pointerType === "mouse" && event.button !== 0) return;
    const target = event.target as HTMLElement | null;
    if (target?.closest("button, input, select, a")) return;

    dragStartYRef.current = event.clientY;
    dragStartTimeRef.current = performance.now();
    setDragDeltaY(0);
    setIsDragging(true);
    try {
      event.currentTarget.setPointerCapture(event.pointerId);
    } catch {
      // Ignore if pointer capture is unavailable
    }
  }

  function handleSheetPointerMove(event: ReactPointerEvent<HTMLDivElement>) {
    if (dragStartYRef.current === null) return;
    const delta = event.clientY - dragStartYRef.current;
    setDragDeltaY(delta);
  }

  function handleSheetPointerEnd(event: ReactPointerEvent<HTMLDivElement>) {
    if (dragStartYRef.current === null) return;
    const finalDelta = event.clientY - dragStartYRef.current;
    const elapsedMs = Math.max(1, performance.now() - dragStartTimeRef.current);
    const velocityY = finalDelta / elapsedMs; // px/ms (+ down, - up)

    dragStartYRef.current = null;
    setIsDragging(false);
    setDragDeltaY(0);

    try {
      if (event.currentTarget.hasPointerCapture(event.pointerId)) {
        event.currentTarget.releasePointerCapture(event.pointerId);
      }
    } catch {
      // Ignore release errors
    }

    // Dragging UP -> expand to 85dvh
    if (finalDelta < -55 || (velocityY < -0.5 && finalDelta < -24)) {
      setSheetSnap("full");
      return;
    }

    // Dragging DOWN from 85dvh -> dismiss on strong flick/long drag, else step back to 55dvh
    if (sheetSnap === "full") {
      if (finalDelta > 220 || (velocityY > 0.9 && finalDelta > 95)) {
        onClose();
      } else if (finalDelta > 65 || (velocityY > 0.45 && finalDelta > 30)) {
        setSheetSnap("half");
      }
      return;
    }

    // Dragging DOWN from 55dvh -> dismiss past ~95px or fast downward flick
    if (finalDelta > 95 || (velocityY > 0.55 && finalDelta > 35)) {
      onClose();
    }
  }

  // Precompute visible card indices for capped staggered reveal (first 6 cards only).
  const chaptersWithIndices = useMemo(() => {
    let idx = 0;
    return filteredChapters.map((ch) => {
      const unitCircleCardIndex = ch.showUnitCircle ? idx++ : -1;
      const sectionsWithIndex = ch.sections.map((sec) => ({
        ...sec,
        cardIndex: idx++,
      }));
      return {
        ...ch,
        unitCircleCardIndex,
        sections: sectionsWithIndex,
      };
    });
  }, [filteredChapters]);

  if (!isMounted) return null;

  const dragDownPx = isDragging && dragDeltaY > 0 ? dragDeltaY : 0;
  const dragUpPx = isDragging && dragDeltaY < 0 ? -dragDeltaY : 0;

  const dragBackdropOpacity =
    dragDownPx > 0 ? Math.max(0.12, 1 - dragDownPx / 320) : undefined;

  const sheetDragStyle: CSSProperties | undefined = isDragging
    ? dragDownPx > 0
      ? { transform: `translate3d(0, ${dragDownPx}px, 0)` }
      : sheetSnap === "half" && dragUpPx > 0
        ? { height: `min(88dvh, calc(55dvh + ${dragUpPx}px))` }
        : dragUpPx > 0
          ? { transform: `translate3d(0, ${-Math.min(dragUpPx * 0.15, 16)}px, 0)` }
          : undefined
    : undefined;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center lg:items-stretch lg:justify-end"
      role="dialog"
      aria-modal="true"
      aria-label={t.formulasTitle}
    >
      {/* Subtle Backdrop (lighter on < lg so math input stays clearly visible above 55dvh sheet) */}
      <button
        type="button"
        aria-label={t.formulaCloseLabel}
        onClick={onClose}
        style={
          dragBackdropOpacity !== undefined
            ? { opacity: dragBackdropOpacity }
            : undefined
        }
        className={`fh-backdrop fixed inset-0 bg-black/25 lg:bg-black/50 ${
          isVisible ? "fh-backdrop-open" : ""
        }`}
      />

      {/* Responsive Sheet: Mobile/Tablet bottom sheet (55dvh -> 85dvh) / Desktop right slide-over (460px) */}
      <div
        style={sheetDragStyle}
        className={`fh-sheet relative z-10 flex w-full max-w-full flex-col overflow-hidden rounded-t-2xl border-t border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-text)] lg:h-full lg:w-[460px] lg:rounded-none lg:border-t-0 lg:border-l ${
          sheetSnap === "full" ? "h-[85dvh]" : "h-[55dvh]"
        } ${isVisible ? "fh-sheet-open" : ""} ${
          isDragging ? "fh-sheet-dragging" : ""
        }`}
      >
        {/* Drag Handle + Header Bar (touch-none on handle only so formula list scrolls smoothly) */}
        <div
          onPointerDown={handleSheetPointerDown}
          onPointerMove={handleSheetPointerMove}
          onPointerUp={handleSheetPointerEnd}
          onPointerCancel={handleSheetPointerEnd}
          className="shrink-0 bg-[var(--fh-surface)]"
        >
          {/* Centered Drag Handle Pill (< lg only, touch-action: none) */}
          <div className="flex cursor-grab justify-center pt-2.5 pb-1.5 touch-none active:cursor-grabbing lg:hidden">
            <span
              aria-hidden="true"
              className="h-1 w-10 rounded-full bg-[var(--fh-border)]"
            />
          </div>

          {/* Drawer Header: Title + Option 1 Grade Dropdown + Keep Open & Close */}
          <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] px-4 py-2.5">
            <div className="flex min-w-0 items-center gap-2">
              <h2 className="khmer-safe shrink-0 text-base font-bold text-[var(--fh-text)]">
                {t.formulasButton}
              </h2>

              {/* Header Grade Dropdown Trigger & Popover */}
              <div ref={gradeMenuRef} className="relative min-w-0">
                <button
                  type="button"
                  onClick={() => setIsGradeMenuOpen((v) => !v)}
                  aria-haspopup="listbox"
                  aria-expanded={isGradeMenuOpen}
                  aria-label={t.formulaGradeSelectLabel}
                  className="khmer-safe inline-flex min-h-[36px] max-w-full items-center gap-1 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-xs font-semibold text-[var(--fh-text)] transition-colors hover:border-[var(--fh-cta-bg)] active:scale-95"
                >
                  <span className="truncate">
                    {formatGradeLabel(selectedGrade, true)}
                  </span>
                  <span
                    aria-hidden="true"
                    className="shrink-0 text-[10px] text-[var(--fh-muted)]"
                  >
                    {isGradeMenuOpen ? "▴" : "▾"}
                  </span>
                </button>

                {isGradeMenuOpen && (
                  <div
                    role="listbox"
                    aria-label={t.formulaGradeSelectLabel}
                    className="fh-scrollbar absolute left-0 top-full z-30 mt-1.5 max-h-[min(320px,calc(50dvh-2rem))] w-56 overflow-y-auto rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] p-1 shadow-lg"
                  >
                    {GRADE_OPTIONS.map((gradeOpt) => {
                      const isActive = selectedGrade === gradeOpt;
                      const count = gradeCounts.get(gradeOpt) ?? 0;
                      return (
                        <button
                          key={String(gradeOpt)}
                          type="button"
                          role="option"
                          aria-selected={isActive}
                          onClick={() => handleSelectGrade(gradeOpt)}
                          className={`khmer-safe flex min-h-[44px] w-full items-center justify-between gap-2 rounded-lg px-3 py-1.5 text-left text-xs font-semibold transition-colors ${
                            isActive
                              ? "bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                              : "text-[var(--fh-text)] hover:bg-[var(--fh-elevated)]"
                          }`}
                        >
                          <span className="truncate">
                            {formatGradeLabel(gradeOpt, false)}
                          </span>
                          <span
                            className={`shrink-0 rounded-md px-1.5 py-0.5 text-[11px] font-semibold ${
                              isActive
                                ? "bg-white/20 text-[var(--fh-cta-fg)] dark:bg-black/20"
                                : "border border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)]"
                            }`}
                          >
                            {count}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-1.5">
              {/* Compact Keep Open Toggle */}
              <button
                type="button"
                role="switch"
                aria-checked={keepOpen}
                onClick={() => setKeepOpen((prev) => !prev)}
                className={`khmer-safe inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold transition-all active:scale-95 ${
                  keepOpen
                    ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                    : "border-[var(--fh-border)] bg-[var(--fh-surface)] text-[var(--fh-muted)] hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)]"
                }`}
              >
                <span
                  aria-hidden="true"
                  className={`h-1.5 w-1.5 rounded-full transition-colors ${
                    keepOpen ? "bg-current" : "bg-[var(--fh-muted)]"
                  }`}
                />
                <span>{t.formulaKeepOpen}</span>
              </button>

              {/* Quiet Close Button */}
              <button
                type="button"
                onClick={onClose}
                aria-label={t.formulaCloseLabel}
                className="flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-[var(--fh-muted)] transition-all hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--fh-cta-bg)]"
              >
                <svg
                  className="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M18 6 6 18" />
                  <path d="m6 6 12 12" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        {/* Sticky Search & Chapter Pill Filter Bar */}
        <div className="shrink-0 space-y-2.5 border-b border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-3">
          {/* Search Input */}
          <div className="relative flex items-center">
            <svg
              className="pointer-events-none absolute left-3 h-4 w-4 text-[var(--fh-muted)]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.3-4.3" />
            </svg>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t.formulaSearchPlaceholder}
              aria-label={t.formulaSearchPlaceholder}
              className="khmer-safe w-full rounded-lg border border-[var(--fh-border)] bg-[var(--fh-canvas)] py-2 pr-9 pl-9 text-base text-[var(--fh-text)] placeholder:text-[var(--fh-muted)] focus:border-[var(--fh-cta-bg)] focus:outline-none sm:text-sm"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label={t.clearButton}
                className="absolute right-1.5 flex h-7 w-7 items-center justify-center rounded-md text-[var(--fh-muted)] hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)]"
              >
                ×
              </button>
            )}
          </div>

          {/* Single Clean Horizontal Scrollable Chapter Pill Row + Sleek 4px Scrollbar */}
          <div
            ref={pillBarRef}
            className="flex items-center gap-1.5 overflow-x-auto pb-1.5 fh-pill-scrollbar"
          >
            <button
              type="button"
              onClick={() => setActiveFilter("all")}
              className={`khmer-safe shrink-0 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-all active:scale-95 ${
                activeFilter === "all"
                  ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)] hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)]"
              }`}
            >
              {t.formulaAllTab}
            </button>

            <button
              type="button"
              onClick={() => setActiveFilter("pinned")}
              className={`khmer-safe shrink-0 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-all active:scale-95 ${
                activeFilter === "pinned"
                  ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                  : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)] hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)]"
              }`}
            >
              ★ {t.formulaPinnedTab} ({pinnedIds.length})
            </button>

            {gradeChapters.map((ch, idx) => {
              const active = activeFilter === ch.id;
              const numLabel =
                language === "km" ? toKhmerNumber(idx + 1) : String(idx + 1);
              return (
                <button
                  key={ch.id}
                  type="button"
                  onClick={() => setActiveFilter(ch.id)}
                  title={language === "km" ? ch.title_km : ch.title_en}
                  className={`khmer-safe shrink-0 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-all active:scale-95 ${
                    active
                      ? "border-[var(--fh-cta-bg)] bg-[var(--fh-cta-bg)] text-[var(--fh-cta-fg)]"
                      : "border-[var(--fh-border)] bg-[var(--fh-canvas)] text-[var(--fh-muted)] hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)]"
                  }`}
                >
                  {language === "km"
                    ? `${numLabel}. ${ch.title_km}`
                    : `${numLabel}. ${ch.title_en}`}
                </button>
              );
            })}
          </div>
        </div>

        {/* Scrollable Formula Body (overscroll-contain prevents iOS background bounce) */}
        <div className="relative flex-1 overflow-y-auto overscroll-contain px-4 py-4 fh-scrollbar">
          {/* Recent Quick-Insert Row (shown on All tab with empty search) */}
          {activeFilter === "all" &&
            !searchQuery.trim() &&
            recentFormulas.length > 0 && (
              <div className="mb-4">
                <p className="khmer-safe mb-1.5 text-xs font-semibold text-[var(--fh-muted)]">
                  {t.formulaRecentLabel}
                </p>
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1 no-scrollbar">
                  {recentFormulas.map((item) => {
                    const recentLabel =
                      language === "km" ? item.label_km : item.label_en;
                    return (
                      <button
                        key={`recent-${item.id}`}
                        type="button"
                        onClick={() => handleInsertFormula(item)}
                        aria-label={`${t.formulaInsert}: ${recentLabel}`}
                        title={recentLabel}
                        className="shrink-0 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 py-1.5 text-xs text-[var(--fh-text)] transition-all hover:bg-[var(--fh-elevated)] active:scale-95"
                      >
                        <MathDisplay
                          latex={item.display_latex}
                          className="text-xs text-[var(--fh-text)]"
                        />
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

          {/* Empty State */}
          {chaptersWithIndices.length === 0 ? (
            <div className="fh-card-reveal flex flex-col items-center justify-center rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] px-5 py-10 text-center">
              <p className="khmer-safe text-sm font-semibold text-[var(--fh-text)]">
                {t.formulaEmptyTitle}
              </p>
              <button
                type="button"
                onClick={handleResetFilters}
                className="khmer-safe mt-3 inline-flex min-h-[36px] items-center justify-center rounded-lg bg-[var(--fh-cta-bg)] px-3.5 text-xs font-semibold text-[var(--fh-cta-fg)] transition-all hover:opacity-90 active:scale-95"
              >
                {t.formulaEmptyReset}
              </button>
            </div>
          ) : (
            <div key={`${selectedGrade}-${activeFilter}`} className="space-y-5">
              {chaptersWithIndices.map((chapter) => (
                <section key={chapter.id} className="space-y-2.5">
                  {/* Chapter Heading (Clean Textbook Style) */}
                  <h3 className="khmer-safe text-xs font-bold text-[var(--fh-muted)]">
                    {language === "km"
                      ? `ជំពូកទី ${chapter.displayNumKm} — ${chapter.title_km}`
                      : `Chapter ${chapter.displayNumEn} — ${chapter.title_en}`}
                  </h3>

                  {/* Chapter 11 Interactive 16-Angle Unit Circle & Table */}
                  {chapter.showUnitCircle && (
                    <InteractiveUnitCircleCard
                      language={language}
                      cardIndex={chapter.unitCircleCardIndex}
                    />
                  )}

                  {/* Flattened Single-Border Section Cards with 1px Horizontal Dividers */}
                  {chapter.sections.map((section) => {
                    const shouldStagger = section.cardIndex < 6;
                    return (
                      <div
                        key={section.id}
                        style={
                          shouldStagger
                            ? { animationDelay: `${section.cardIndex * 30}ms` }
                            : undefined
                        }
                        className={`overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-surface)] ${
                          shouldStagger ? "fh-card-reveal" : ""
                        }`}
                      >
                        {/* Section Header Bar */}
                        <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] px-3.5 py-2.5">
                          <h4 className="khmer-safe min-w-0 text-sm font-bold text-[var(--fh-text)]">
                            {language === "km"
                              ? section.title_km
                              : section.title_en}
                          </h4>

                          {chapter.solver_supported && section.try_example && (
                            <button
                              type="button"
                              onClick={() =>
                                handleTrySectionExample(section.try_example!)
                              }
                              className="khmer-safe inline-flex min-h-[32px] shrink-0 items-center gap-1 rounded-lg bg-[var(--fh-cta-bg)] px-2.5 text-xs font-semibold text-[var(--fh-cta-fg)] transition-all hover:opacity-90 active:scale-95"
                            >
                              <span aria-hidden="true" className="text-[10px]">
                                ▶
                              </span>
                              <span>{t.formulaTryExample}</span>
                            </button>
                          )}
                        </div>

                        {/* Optional Theme-Aware Conics Mini SVG */}
                        {section.svg_diagram && (
                          <ConicMiniSvg type={section.svg_diagram} />
                        )}

                        {/* Formulas Separated by 1px Dividers (Single Compact Horizontal Rows) */}
                        <div className="divide-y divide-[var(--fh-border)]">
                          {section.formulas.map((formula) => {
                            const isPinned = pinnedSet.has(formula.id);
                            const isCopied = copiedId === formula.id;
                            const isPinPopping = poppingPinId === formula.id;
                            const formulaLabel =
                              language === "km"
                                ? formula.label_km
                                : formula.label_en;
                            const microNote =
                              language === "km"
                                ? formula.noteKm
                                : formula.noteEn;

                            return (
                              <div
                                key={formula.id}
                                aria-label={formulaLabel}
                                className="flex items-center gap-2 px-3.5 py-2.5 transition-colors hover:bg-[var(--fh-canvas)]/60"
                              >
                                {/* Left: Optional Quiet Micro-Label + Horizontally Scrollable KaTeX */}
                                <div className="min-w-0 flex-1">
                                  {microNote && (
                                    <p className="khmer-safe mb-1 text-[11px] font-normal leading-snug text-[var(--fh-muted)]">
                                      {microNote}
                                    </p>
                                  )}
                                  <div className="overflow-x-auto overflow-y-hidden py-1 no-scrollbar">
                                    <MathDisplay
                                      latex={formula.display_latex}
                                      className="text-sm text-[var(--fh-text)]"
                                    />
                                  </div>
                                </div>

                                {/* Right: Quiet Ghost Pin & Copy + Subtly Bordered Insert */}
                                <div className="flex shrink-0 items-center gap-1">
                                  <button
                                    type="button"
                                    onClick={() => togglePin(formula.id)}
                                    aria-label={`${
                                      isPinned
                                        ? t.formulaUnpinLabel
                                        : t.formulaPinLabel
                                    }: ${formulaLabel}`}
                                    title={
                                      isPinned
                                        ? t.formulaUnpinLabel
                                        : t.formulaPinLabel
                                    }
                                    aria-pressed={isPinned}
                                    className={`flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-sm transition-all hover:bg-[var(--fh-elevated)] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--fh-cta-bg)] ${
                                      isPinned
                                        ? "text-[var(--fh-cta-bg)]"
                                        : "text-[var(--fh-muted)] hover:text-[var(--fh-text)]"
                                    }`}
                                  >
                                    <span
                                      className={
                                        isPinPopping
                                          ? "fh-pin-pop inline-block"
                                          : "inline-block"
                                      }
                                    >
                                      {isPinned ? "★" : "☆"}
                                    </span>
                                  </button>

                                  <button
                                    type="button"
                                    onClick={() =>
                                      void handleCopyFormula(formula)
                                    }
                                    aria-label={`${
                                      isCopied
                                        ? t.copiedLabel
                                        : t.copyLatexLabel
                                    }: ${formulaLabel}`}
                                    title={
                                      isCopied
                                        ? t.copiedLabel
                                        : t.copyLatexLabel
                                    }
                                    className="flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-[var(--fh-muted)] transition-all hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--fh-cta-bg)]"
                                  >
                                    {isCopied ? (
                                      <svg
                                        key="check"
                                        className="fh-icon-pop h-3.5 w-3.5 text-[#059669] dark:text-[#10B981]"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2.4"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        aria-hidden="true"
                                      >
                                        <path d="M20 6 9 17l-5-5" />
                                      </svg>
                                    ) : (
                                      <svg
                                        key="copy"
                                        className="h-3.5 w-3.5"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="2"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        aria-hidden="true"
                                      >
                                        <rect
                                          width="14"
                                          height="14"
                                          x="8"
                                          y="8"
                                          rx="2"
                                          ry="2"
                                        />
                                        <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
                                      </svg>
                                    )}
                                  </button>

                                  <button
                                    type="button"
                                    onMouseDown={(e) => e.preventDefault()}
                                    onClick={() => handleInsertFormula(formula)}
                                    aria-label={`${t.formulaInsert}: ${formulaLabel}`}
                                    className="khmer-safe inline-flex min-h-[36px] items-center justify-center rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-2.5 text-xs font-semibold text-[var(--fh-text)] transition-all hover:border-[var(--fh-cta-bg)] hover:bg-[var(--fh-cta-bg)] hover:text-[var(--fh-cta-fg)] active:scale-95"
                                  >
                                    {t.formulaInsert}
                                  </button>
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })}
                </section>
              ))}
            </div>
          )}
        </div>

        {/* Brief Non-Intrusive Toast Notification */}
        {toastMessage && (
          <div
            role="status"
            aria-live="polite"
            className="khmer-safe pointer-events-none absolute right-4 bottom-4 left-4 z-20 flex items-center justify-center"
          >
            <span className="fh-toast rounded-lg border border-[var(--fh-border)] bg-[var(--fh-cta-bg)] px-3.5 py-2 text-xs font-semibold text-[var(--fh-cta-fg)]">
              ✓ {toastMessage}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
