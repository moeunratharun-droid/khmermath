import type { AppMode } from "@/types/functionStudy";

export const HISTORY_STORAGE_KEY = "khcalc_solve_history_v1";
export const MAX_HISTORY_ENTRIES = 40;

export const MODE_ORDER: readonly AppMode[] = [
  "solve",
  "function-study",
  "vectors",
  "conics",
  "complex",
];

export interface SolveHistoryEntry {
  id: string;
  mode: AppMode;
  timestamp: number;
  titleLatex?: string;
  titleText: string;
  subtitleKm: string;
  subtitleEn: string;
  payload: Record<string, unknown>;
}

export type NewHistoryEntryInput = Omit<SolveHistoryEntry, "id" | "timestamp">;

export interface StorageLike {
  getItem: (key: string) => string | null;
  setItem: (key: string, value: string) => void;
  removeItem: (key: string) => void;
}

const VALID_MODES = new Set<string>(MODE_ORDER);

function isValidEntry(raw: unknown): raw is SolveHistoryEntry {
  if (!raw || typeof raw !== "object") return false;
  const r = raw as Record<string, unknown>;
  return (
    typeof r.id === "string" &&
    r.id.length > 0 &&
    typeof r.mode === "string" &&
    VALID_MODES.has(r.mode) &&
    typeof r.timestamp === "number" &&
    Number.isFinite(r.timestamp) &&
    typeof r.titleText === "string" &&
    typeof r.subtitleKm === "string" &&
    typeof r.subtitleEn === "string" &&
    Boolean(r.payload) &&
    typeof r.payload === "object"
  );
}

/** Safely load solve history entries from a Web Storage-like backend. */
export function loadSolveHistory(
  storage: StorageLike | null | undefined
): SolveHistoryEntry[] {
  if (!storage) return [];
  try {
    const raw = storage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isValidEntry).slice(0, MAX_HISTORY_ENTRIES);
  } catch {
    return [];
  }
}

/** Safely persist solve history, trimming oldest items if storage quota is exceeded. */
export function saveSolveHistory(
  storage: StorageLike | null | undefined,
  entries: ReadonlyArray<SolveHistoryEntry>
): void {
  if (!storage) return;
  const capped = entries.slice(0, MAX_HISTORY_ENTRIES);
  try {
    storage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(capped));
  } catch {
    // QuotaExceededError fallback: keep the most recent half
    try {
      const trimmed = capped.slice(0, Math.max(1, Math.floor(capped.length / 2)));
      storage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(trimmed));
    } catch {
      // Storage unavailable / full — fail silently without breaking solver UX
    }
  }
}

/** Clear all stored solve history entries. */
export function clearSolveHistory(
  storage: StorageLike | null | undefined
): void {
  if (!storage) return;
  try {
    storage.removeItem(HISTORY_STORAGE_KEY);
  } catch {
    // ignore
  }
}

/**
 * Prepend a newly solved problem to history:
 * - Deduplicates identical `(mode, titleText)` if already at the top or recent
 * - Caps total list length at `maxEntries` (default 40)
 */
export function prependHistoryEntry(
  existing: ReadonlyArray<SolveHistoryEntry>,
  input: NewHistoryEntryInput,
  options: { now?: number; id?: string; maxEntries?: number } = {}
): SolveHistoryEntry[] {
  const now = options.now ?? Date.now();
  const maxEntries = options.maxEntries ?? MAX_HISTORY_ENTRIES;
  const id =
    options.id ??
    `hist-${now}-${Math.random().toString(36).slice(2, 8)}`;

  const nextEntry: SolveHistoryEntry = {
    id,
    mode: input.mode,
    timestamp: now,
    titleLatex: input.titleLatex,
    titleText: input.titleText.trim() || input.subtitleKm,
    subtitleKm: input.subtitleKm,
    subtitleEn: input.subtitleEn,
    payload: input.payload,
  };

  // Drop previous identical `(mode, titleText)` so re-solving bubbles it cleanly to top
  const deduped = existing.filter(
    (item) =>
      !(item.mode === nextEntry.mode && item.titleText === nextEntry.titleText)
  );

  return [nextEntry, ...deduped].slice(0, maxEntries);
}

/** Remove a single history entry by id. */
export function removeHistoryEntry(
  existing: ReadonlyArray<SolveHistoryEntry>,
  id: string
): SolveHistoryEntry[] {
  return existing.filter((item) => item.id !== id);
}

/** Group entries by workspace mode in canonical tab order, omitting empty groups. */
export function groupHistoryByMode(
  entries: ReadonlyArray<SolveHistoryEntry>
): Array<{ mode: AppMode; items: SolveHistoryEntry[] }> {
  const buckets = new Map<AppMode, SolveHistoryEntry[]>();
  for (const mode of MODE_ORDER) {
    buckets.set(mode, []);
  }
  for (const item of entries) {
    buckets.get(item.mode)?.push(item);
  }
  const result: Array<{ mode: AppMode; items: SolveHistoryEntry[] }> = [];
  for (const mode of MODE_ORDER) {
    const items = buckets.get(mode) ?? [];
    if (items.length > 0) {
      result.push({ mode, items });
    }
  }
  return result;
}

/** Format a compact, bilingual relative timestamp for history items. */
export function formatHistoryTimestamp(
  timestamp: number,
  now: number,
  language: "km" | "en"
): string {
  const diffSec = Math.max(0, Math.floor((now - timestamp) / 1000));
  if (diffSec < 60) {
    return language === "km" ? "មុននេះបន្តិច" : "Just now";
  }
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) {
    return language === "km" ? `${diffMin} នាទីមុន` : `${diffMin}m ago`;
  }
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) {
    return language === "km" ? `${diffHr} ម៉ោងមុន` : `${diffHr}h ago`;
  }
  const diffDays = Math.floor(diffHr / 24);
  if (diffDays < 7) {
    return language === "km" ? `${diffDays} ថ្ងៃមុន` : `${diffDays}d ago`;
  }
  const d = new Date(timestamp);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}`;
}
