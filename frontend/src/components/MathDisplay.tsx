"use client";

import { memo, useMemo } from "react";
import katex from "katex";

interface MathDisplayProps {
  latex: string;
  displayMode?: boolean;
  className?: string;
}

const KATEX_HTML_CACHE = new Map<string, string>();
const MAX_KATEX_CACHE_SIZE = 2000;

function renderCachedKatex(latex: string, displayMode: boolean): string {
  const key = `${displayMode ? "1" : "0"}:${latex}`;
  const cached = KATEX_HTML_CACHE.get(key);
  if (cached !== undefined) {
    return cached;
  }

  let rendered: string;
  try {
    rendered = katex.renderToString(latex, {
      displayMode,
      throwOnError: false,
      strict: "ignore",
    });
  } catch {
    rendered = latex;
  }

  if (KATEX_HTML_CACHE.size >= MAX_KATEX_CACHE_SIZE) {
    const oldestKey = KATEX_HTML_CACHE.keys().next().value;
    if (oldestKey !== undefined) {
      KATEX_HTML_CACHE.delete(oldestKey);
    }
  }
  KATEX_HTML_CACHE.set(key, rendered);
  return rendered;
}

/**
 * Renders a LaTeX string cleanly using KaTeX with a module-level HTML cache.
 * Falls back gracefully (`throwOnError: false`) so malformed input never crashes the UI.
 */
export const MathDisplay = memo(function MathDisplay({
  latex,
  displayMode = false,
  className = "",
}: MathDisplayProps) {
  const html = useMemo(
    () => renderCachedKatex(latex, displayMode),
    [latex, displayMode]
  );

  return (
    <span
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
});
