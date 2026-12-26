/**
 * Pure helper utilities for smart exponent insertion (`□²` and `□^□`).
 *
 * Keeps exponent attachment logic decoupled from DOM / MathLive so it can be
 * shared across all tabs (`MathInputPad` and `VisualMathField`) and tested
 * directly with `node --test`.
 */

export const SQUARE_TEMPLATE = "#0^2";
export const POWER_TEMPLATE = "#0^{#?}";

export type SmartInsertSelectionMode = "after" | "placeholder";

export interface SmartExponentResolution {
  latex: string;
  selectionMode: SmartInsertSelectionMode;
  isSmartExponent: boolean;
}

/**
 * LaTeX control sequences that represent atomic constants / symbols which can
 * serve as an exponent base (e.g. `\pi^2`, `\theta^2`, `\infty^2`).
 * Operators and functions (`\times`, `\div`, `\le`, `\sin`, `\lim`, etc.) are
 * intentionally excluded.
 */
const ATTACHABLE_LATEX_COMMANDS = new Set([
  "pi",
  "infty",
  "alpha",
  "beta",
  "gamma",
  "delta",
  "epsilon",
  "varepsilon",
  "zeta",
  "eta",
  "theta",
  "vartheta",
  "iota",
  "kappa",
  "lambda",
  "mu",
  "nu",
  "xi",
  "rho",
  "sigma",
  "tau",
  "upsilon",
  "phi",
  "varphi",
  "chi",
  "psi",
  "omega",
  "Gamma",
  "Delta",
  "Theta",
  "Lambda",
  "Xi",
  "Pi",
  "Sigma",
  "Upsilon",
  "Phi",
  "Psi",
  "Omega",
  "ell",
  "hbar",
]);

/**
 * Count consecutive backslashes immediately preceding `index`.
 */
function countPrecedingBackslashes(text: string, index: number): number {
  let count = 0;
  let i = index - 1;
  while (i >= 0 && text[i] === "\\") {
    count += 1;
    i -= 1;
  }
  return count;
}

/**
 * Returns `true` when `latexBeforeCursor` ends immediately with an attachable
 * base token (variable, digit, constant, or closing group delimiter), and
 * `false` when empty or immediately after an operator, opening delimiter,
 * empty placeholder, or non-base command.
 */
export function hasAttachableBaseBeforeCursor(
  latexBeforeCursor: string
): boolean {
  const trimmed = latexBeforeCursor.trimEnd();
  if (!trimmed) return false;

  // Never attach to an empty placeholder box (`\placeholder{}` or `\placeholder[id]{}`)
  if (/\\placeholder(?:\[[^\]]*\])?\{\s*\}$/.test(trimmed)) {
    return false;
  }

  // Never attach directly to environment openings like `\begin{cases}` or `\begin{pmatrix}`
  if (/\\begin\{[a-zA-Z*]+\}$/.test(trimmed)) {
    return false;
  }

  // Never attach to a bare `\lim_{...}` subscript before any limit expression is entered
  if (/\\lim_\{[^{}]*\}$/.test(trimmed)) {
    return false;
  }

  // Check if the string ends with a LaTeX control sequence `\command`
  const cmdMatch = trimmed.match(/\\([a-zA-Z]+)$/);
  if (cmdMatch) {
    const slashIndex = trimmed.length - cmdMatch[0].length;
    const isRealCommand = countPrecedingBackslashes(trimmed, slashIndex) % 2 === 0;
    if (isRealCommand) {
      return ATTACHABLE_LATEX_COMMANDS.has(cmdMatch[1]);
    }
    // Even number of backslashes before letters (e.g. `\\x` after a matrix/cases line break)
    return true;
  }

  // Check escaped single-character commands (e.g. `\\`, `\{`, `\}`, `\,`, `\;`, `\!`, `\:`)
  if (trimmed.length >= 2 && trimmed[trimmed.length - 2] === "\\") {
    const slashIndex = trimmed.length - 2;
    const isEscaped = countPrecedingBackslashes(trimmed, slashIndex) % 2 === 0;
    if (isEscaped) {
      const escapedChar = trimmed[trimmed.length - 1];
      return escapedChar === "}";
    }
  }

  const lastChar = trimmed[trimmed.length - 1];

  // Variables, digits, or common Unicode math constants
  if (/[a-zA-Z0-9πθ∞]/.test(lastChar)) {
    return true;
  }

  // Closing group delimiters
  if (lastChar === ")" || lastChar === "]") {
    return true;
  }

  if (lastChar === "}") {
    // Reject empty brace groups `{}`
    if (trimmed.length >= 2 && trimmed[trimmed.length - 2] === "{") {
      return false;
    }
    return true;
  }

  // Closing vertical bar `|` (e.g. `|x|`, `\left|z\right|`), excluding `\left|`
  if (lastChar === "|") {
    return !/\\left\|$/.test(trimmed);
  }

  return false;
}

/**
 * Resolves the exact LaTeX snippet and MathLive `selectionMode` for a keypad
 * template insertion. Non-exponent templates are returned unchanged.
 */
export function resolveSmartExponentInsert(
  template: string,
  latexBeforeCursor: string,
  hasSelection = false
): SmartExponentResolution {
  if (template === SQUARE_TEMPLATE) {
    if (hasSelection) {
      return {
        latex: SQUARE_TEMPLATE,
        selectionMode: "after",
        isSmartExponent: true,
      };
    }
    if (hasAttachableBaseBeforeCursor(latexBeforeCursor)) {
      return {
        latex: "^2",
        selectionMode: "after",
        isSmartExponent: true,
      };
    }
    return {
      latex: SQUARE_TEMPLATE,
      selectionMode: "placeholder",
      isSmartExponent: true,
    };
  }

  if (template === POWER_TEMPLATE) {
    if (hasSelection) {
      return {
        latex: POWER_TEMPLATE,
        selectionMode: "placeholder",
        isSmartExponent: true,
      };
    }
    if (hasAttachableBaseBeforeCursor(latexBeforeCursor)) {
      return {
        latex: "^{#?}",
        selectionMode: "placeholder",
        isSmartExponent: true,
      };
    }
    return {
      latex: POWER_TEMPLATE,
      selectionMode: "placeholder",
      isSmartExponent: true,
    };
  }

  return {
    latex: template,
    selectionMode: "placeholder",
    isSmartExponent: false,
  };
}

/**
 * Fallback plain-LaTeX text insertion when a MathLive element is unavailable
 * (e.g. during initial client hydration or plain-text fallback paths).
 */
export function applySmartExponentToText(
  currentLatex: string,
  template: string
): string {
  if (template === SQUARE_TEMPLATE) {
    return hasAttachableBaseBeforeCursor(currentLatex)
      ? `${currentLatex}^2`
      : `${currentLatex}\\placeholder{}^{2}`;
  }

  if (template === POWER_TEMPLATE) {
    return hasAttachableBaseBeforeCursor(currentLatex)
      ? `${currentLatex}^{\\placeholder{}}`
      : `${currentLatex}\\placeholder{}^{\\placeholder{}}`;
  }

  return `${currentLatex}${template}`;
}

/**
 * Minimal structural subset of MathLive's `MathfieldElement` needed for smart
 * template insertion. Keeps this module DOM-free and directly testable in Node.
 */
export interface MathfieldInsertTarget {
  readonly value: string;
  readonly position: number;
  readonly selectionIsCollapsed: boolean;
  focus: () => void;
  getValue: (start: number, end: number, format?: "latex") => string;
  insert: (
    s: string,
    options?: {
      selectionMode?: "placeholder" | "after" | "before" | "item";
      focus?: boolean;
      feedback?: boolean;
    }
  ) => boolean;
}

/**
 * Reads the single atom/token immediately before the MathLive caret so being
 * inside an open group like `(x+|)` or `\frac{x+|}{2}` does not get misread
 * as a closed delimiter.
 */
export function getLatexBeforeMathfieldCursor(
  mf: Pick<MathfieldInsertTarget, "position" | "getValue">
): string {
  const pos = mf.position;
  if (!Number.isFinite(pos) || pos <= 0) {
    return "";
  }
  return mf.getValue(pos - 1, pos, "latex");
}

/**
 * Inserts a keypad template into a MathLive field using smart exponent rules
 * for `□²` (`#0^2`) and `□^□` (`#0^{#?}`), returning the updated field value.
 */
export function insertTemplateIntoMathfield(
  mf: MathfieldInsertTarget,
  latexTemplate: string
): string {
  mf.focus();
  const hasSelection = !mf.selectionIsCollapsed;
  const beforeCursor = hasSelection ? "" : getLatexBeforeMathfieldCursor(mf);
  const resolved = resolveSmartExponentInsert(
    latexTemplate,
    beforeCursor,
    hasSelection
  );
  mf.insert(resolved.latex, {
    selectionMode: resolved.selectionMode,
    focus: true,
    feedback: false,
  });
  return mf.value;
}
