"use client";

import { useMemo } from "react";
import katex from "katex";

interface MathDisplayProps {
  latex: string;
  displayMode?: boolean;
  className?: string;
}

/**
 * Renders a LaTeX string cleanly using KaTeX.
 * Falls back gracefully (`throwOnError: false`) so malformed input never crashes the UI.
 */
export function MathDisplay({
  latex,
  displayMode = false,
  className = "",
}: MathDisplayProps) {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode,
        throwOnError: false,
        strict: "ignore",
      });
    } catch {
      return latex;
    }
  }, [latex, displayMode]);

  return (
    <span
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
