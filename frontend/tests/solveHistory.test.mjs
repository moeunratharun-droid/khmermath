import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  HISTORY_STORAGE_KEY,
  MAX_HISTORY_ENTRIES,
  clearSolveHistory,
  formatHistoryTimestamp,
  groupHistoryByMode,
  loadSolveHistory,
  prependHistoryEntry,
  removeHistoryEntry,
  saveSolveHistory,
} from "../src/lib/solveHistory.ts";

function makeMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, v),
    removeItem: (k) => map.delete(k),
  };
}

describe("solveHistory helpers", () => {
  it("prepends, deduplicates same problem, and caps at MAX_HISTORY_ENTRIES", () => {
    let entries = [];
    for (let i = 0; i < MAX_HISTORY_ENTRIES + 5; i++) {
      entries = prependHistoryEntry(
        entries,
        {
          mode: "solve",
          titleLatex: `x + ${i} = 0`,
          titleText: `x + ${i} = 0`,
          subtitleKm: "សមីការ",
          subtitleEn: "Equations",
          payload: { latex: `x + ${i} = 0` },
        },
        { now: 1000 + i * 1000, id: `h-${i}` }
      );
    }
    assert.equal(entries.length, MAX_HISTORY_ENTRIES);
    assert.equal(entries[0].id, `h-${MAX_HISTORY_ENTRIES + 4}`);

    // Re-solving an existing problem bubbles it to top without duplicating
    const reSolved = prependHistoryEntry(
      entries,
      {
        mode: "solve",
        titleLatex: `x + ${MAX_HISTORY_ENTRIES + 2} = 0`,
        titleText: `x + ${MAX_HISTORY_ENTRIES + 2} = 0`,
        subtitleKm: "សមីការ",
        subtitleEn: "Equations",
        payload: { latex: `x + ${MAX_HISTORY_ENTRIES + 2} = 0` },
      },
      { now: 999999, id: "h-re" }
    );
    assert.equal(reSolved.length, MAX_HISTORY_ENTRIES);
    assert.equal(reSolved[0].id, "h-re");
  });

  it("groups entries in canonical tab order and removes single entries cleanly", () => {
    let entries = [];
    entries = prependHistoryEntry(
      entries,
      {
        mode: "complex",
        titleText: "z = 1 + i",
        subtitleKm: "ចំនួនកុំផ្លិច",
        subtitleEn: "Complex",
        payload: {},
      },
      { now: 1000, id: "c1" }
    );
    entries = prependHistoryEntry(
      entries,
      {
        mode: "solve",
        titleText: "2x = 4",
        subtitleKm: "សមីការ",
        subtitleEn: "Equation",
        payload: {},
      },
      { now: 2000, id: "s1" }
    );

    const grouped = groupHistoryByMode(entries);
    assert.deepEqual(
      grouped.map((g) => g.mode),
      ["solve", "complex"]
    );

    const afterDelete = removeHistoryEntry(entries, "s1");
    assert.equal(afterDelete.length, 1);
    assert.equal(afterDelete[0].id, "c1");
  });

  it("loads, saves, handles corrupt JSON, and clears cleanly", () => {
    const storage = makeMemoryStorage();
    storage.setItem(HISTORY_STORAGE_KEY, "{broken-json");
    assert.deepEqual(loadSolveHistory(storage), []);

    const list = prependHistoryEntry(
      [],
      {
        mode: "conics",
        titleText: "y^2 = 8x",
        subtitleKm: "ប៉ារ៉ាបូល",
        subtitleEn: "Parabola",
        payload: { equationLatex: "y^2 = 8x" },
      },
      { now: 5000, id: "con-1" }
    );
    saveSolveHistory(storage, list);
    const loaded = loadSolveHistory(storage);
    assert.equal(loaded.length, 1);
    assert.equal(loaded[0].id, "con-1");

    clearSolveHistory(storage);
    assert.deepEqual(loadSolveHistory(storage), []);
  });

  it("formats compact Khmer and English timestamps", () => {
    const now = 1_700_000_000_000;
    assert.equal(formatHistoryTimestamp(now - 20_000, now, "km"), "មុននេះបន្តិច");
    assert.equal(formatHistoryTimestamp(now - 20_000, now, "en"), "Just now");
    assert.equal(formatHistoryTimestamp(now - 5 * 60_000, now, "km"), "5 នាទីមុន");
    assert.equal(formatHistoryTimestamp(now - 2 * 3600_000, now, "en"), "2h ago");
  });
});
