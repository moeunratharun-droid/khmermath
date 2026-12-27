"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type ClipboardEvent as ReactClipboardEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import type { MathfieldElement } from "mathlive";
import type { Language } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import {
  applySmartExponentToText,
  insertTemplateIntoMathfield,
} from "@/lib/smartExponent";
import { useSwipeTabs } from "@/lib/useSwipeNavigation";
import { MathDisplay } from "@/components/MathDisplay";
import { UnderlineTabBar } from "@/components/UnderlineTabBar";

export interface MathInputPadHandle {
  insertLatex: (latex: string) => void;
  setLatexAndFocus: (latex: string) => void;
}

interface MathInputPadProps {
  language: Language;
  value: string;
  onChange: (latex: string) => void;
  onSolve: (latex: string) => void;
  onOpenCameraScan?: () => void;
  isSolving?: boolean;
  errorMessage?: string | null;
  scanNotice?: string | null;
  onDismissScanNotice?: () => void;
  highlightPulse?: boolean;
}

type KeypadTab = "numbers" | "functions" | "calculus";

interface KeyButton {
  id: string;
  label?: string;
  latexLabel?: string;
  insert?: string;
  isClear?: boolean;
  ariaLabel: string;
  compact?: boolean;
}

/**
 * 3-tab, 4-column × 5-row keypad (20 keys per tab).
 * Every existing LaTeX command is preserved intact.
 * Clicking `=` strictly inserts `=` into MathLive (never triggers solve).
 */
const KEYPAD_KEYS: Record<KeypadTab, KeyButton[]> = {
  numbers: [
    // Row 1
    { id: "n-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "n-paren", label: "( )", insert: "(#0)", ariaLabel: "Parentheses", compact: true },
    { id: "n-frac", latexLabel: "\\frac{\\square}{\\square}", insert: "\\frac{#0}{#?}", ariaLabel: "Fraction" },
    { id: "n-div", label: "÷", insert: "\\div ", ariaLabel: "Divide" },
    // Row 2
    { id: "n-7", label: "7", insert: "7", ariaLabel: "7" },
    { id: "n-8", label: "8", insert: "8", ariaLabel: "8" },
    { id: "n-9", label: "9", insert: "9", ariaLabel: "9" },
    { id: "n-mul", label: "×", insert: "\\times ", ariaLabel: "Multiply" },
    // Row 3
    { id: "n-4", label: "4", insert: "4", ariaLabel: "4" },
    { id: "n-5", label: "5", insert: "5", ariaLabel: "5" },
    { id: "n-6", label: "6", insert: "6", ariaLabel: "6" },
    { id: "n-sub", label: "−", insert: "-", ariaLabel: "Minus" },
    // Row 4
    { id: "n-1", label: "1", insert: "1", ariaLabel: "1" },
    { id: "n-2", label: "2", insert: "2", ariaLabel: "2" },
    { id: "n-3", label: "3", insert: "3", ariaLabel: "3" },
    { id: "n-add", label: "+", insert: "+", ariaLabel: "Plus" },
    // Row 5
    { id: "n-x", latexLabel: "x", insert: "x", ariaLabel: "Variable x" },
    { id: "n-0", label: "0", insert: "0", ariaLabel: "0" },
    { id: "n-dot", label: ".", insert: ".", ariaLabel: "Decimal point" },
    { id: "n-eq", label: "=", insert: "=", ariaLabel: "Equals" },
  ],
  functions: [
    // Row 1
    { id: "f-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "f-tan", label: "tan", insert: "\\tan(#0)", ariaLabel: "Tangent", compact: true },
    { id: "f-sin", label: "sin", insert: "\\sin(#0)", ariaLabel: "Sine", compact: true },
    { id: "f-cos", label: "cos", insert: "\\cos(#0)", ariaLabel: "Cosine", compact: true },
    // Row 2
    { id: "f-sqrt", latexLabel: "\\sqrt{\\square}", insert: "\\sqrt{#0}", ariaLabel: "Square root" },
    { id: "f-sq", latexLabel: "\\square^2", insert: "#0^2", ariaLabel: "Squared" },
    { id: "f-pow", latexLabel: "\\square^{\\square}", insert: "#0^{#?}", ariaLabel: "Power" },
    { id: "f-ln", label: "ln", insert: "\\ln(#0)", ariaLabel: "Natural log", compact: true },
    // Row 3
    { id: "f-ex", latexLabel: "e^{\\square}", insert: "e^{#0}", ariaLabel: "Exponential e to the power" },
    { id: "f-y", latexLabel: "y", insert: "y", ariaLabel: "Variable y" },
    { id: "f-i", latexLabel: "i", insert: "i", ariaLabel: "Imaginary unit i" },
    { id: "f-log", latexLabel: "\\log_{\\square}", insert: "\\log_{#0}(#?)", ariaLabel: "Logarithm base a", compact: true },
    // Row 4
    { id: "f-lt", label: "<", insert: "<", ariaLabel: "Less than" },
    { id: "f-gt", label: ">", insert: ">", ariaLabel: "Greater than" },
    { id: "f-le", latexLabel: "\\le", insert: "\\le ", ariaLabel: "Less than or equal" },
    { id: "f-ge", latexLabel: "\\ge", insert: "\\ge ", ariaLabel: "Greater than or equal" },
    // Row 5
    { id: "f-cases", latexLabel: "\\begin{cases}\\square\\\\\\square\\end{cases}", insert: "\\begin{cases} #0 \\\\ #? \\end{cases}", ariaLabel: "System of 2 equations", compact: true },
    { id: "f-gcd", label: "gcd", insert: "\\gcd(#0, #?)", ariaLabel: "Greatest common divisor", compact: true },
    { id: "f-lcm", label: "lcm", insert: "\\text{lcm}(#0, #?)", ariaLabel: "Least common multiple", compact: true },
    { id: "f-eq", label: "=", insert: "=", ariaLabel: "Equals" },
    // Row 6 (Batch 4: cot, nth root, factorial, n)
    { id: "f-cot", label: "cot", insert: "\\cot(#0)", ariaLabel: "Cotangent", compact: true },
    { id: "f-nroot", latexLabel: "\\sqrt[\\square]{\\square}", insert: "\\sqrt[#0]{#?}", ariaLabel: "nth root" },
    { id: "f-fact", latexLabel: "n!", insert: "#0!", ariaLabel: "Factorial" },
    { id: "f-n", latexLabel: "n", insert: "n", ariaLabel: "Variable n" },
  ],
  calculus: [
    // Row 1
    { id: "c-clear", label: "C", isClear: true, ariaLabel: "Clear all" },
    { id: "c-lim", latexLabel: "\\lim_{x\\to\\square}", insert: "\\lim_{x \\to #0} #?", ariaLabel: "Limit as x approaches" },
    { id: "c-limp-inf", latexLabel: "\\lim_{x\\to+\\infty}", insert: "\\lim_{x \\to +\\infty} #0", ariaLabel: "Limit to positive infinity" },
    { id: "c-limn-inf", latexLabel: "\\lim_{x\\to-\\infty}", insert: "\\lim_{x \\to -\\infty} #0", ariaLabel: "Limit to negative infinity" },
    // Row 2
    { id: "c-lim-r", latexLabel: "\\lim_{x\\to\\square^+}", insert: "\\lim_{x \\to #0^+} #?", ariaLabel: "Right-hand limit" },
    { id: "c-lim-l", latexLabel: "\\lim_{x\\to\\square^-}", insert: "\\lim_{x \\to #0^-} #?", ariaLabel: "Left-hand limit" },
    { id: "c-pinf", latexLabel: "+\\infty", insert: "+\\infty", ariaLabel: "Positive infinity" },
    { id: "c-ninf", latexLabel: "-\\infty", insert: "-\\infty", ariaLabel: "Negative infinity" },
    // Row 3
    { id: "c-ddx", latexLabel: "\\frac{d}{dx}", insert: "\\frac{d}{dx}(#0)", ariaLabel: "Derivative d/dx" },
    { id: "c-int", latexLabel: "\\int\\square\\,dx", insert: "\\int #0 \\, dx", ariaLabel: "Indefinite integral" },
    { id: "c-defint", latexLabel: "\\int_{\\square}^{\\square}", insert: "\\int_{#0}^{#?} #? \\, dx", ariaLabel: "Definite integral" },
    { id: "c-pi", latexLabel: "\\pi", insert: "\\pi", ariaLabel: "Pi" },
    // Row 4
    { id: "c-yp", latexLabel: "y'", insert: "y'", ariaLabel: "First derivative y prime" },
    { id: "c-ypp", latexLabel: "y''", insert: "y''", ariaLabel: "Second derivative y double prime" },
    { id: "c-z", latexLabel: "z", insert: "z", ariaLabel: "Complex variable z" },
    { id: "c-dx", latexLabel: "dx", insert: "dx", ariaLabel: "dx" },
    // Row 5
    { id: "c-abs", latexLabel: "|\\square|", insert: "|#0|", ariaLabel: "Absolute value or modulus" },
    { id: "c-d2dx2", latexLabel: "\\frac{d^2}{dx^2}", insert: "\\frac{d^2}{dx^2}(#0)", ariaLabel: "Second derivative" },
    { id: "c-comma", label: ",", insert: ",", ariaLabel: "Comma" },
    { id: "c-eq", label: "=", insert: "=", ariaLabel: "Equals" },
    // Row 6 (Batch 4: Arrangements A_n^k, Combinations C_n^k, Sigma Sum, k)
    { id: "c-ank", latexLabel: "A_{\\square}^{\\square}", insert: "A_{#0}^{#?}", ariaLabel: "Arrangement A n k" },
    { id: "c-cnk", latexLabel: "C_{\\square}^{\\square}", insert: "C_{#0}^{#?}", ariaLabel: "Combination C n k" },
    { id: "c-sum", latexLabel: "\\sum_{k=1}^{\\square}", insert: "\\sum_{k=1}^{#0} #?", ariaLabel: "Finite sigma sum" },
    { id: "c-k", latexLabel: "k", insert: "k", ariaLabel: "Index variable k" },
    // Row 7 (Wave 2: Complex conjugate bar, arg, ODE initial conditions)
    { id: "c-zbar", latexLabel: "\\bar{z}", insert: "\\overline{#0}", ariaLabel: "Complex conjugate bar" },
    { id: "c-arg", label: "arg", insert: "\\arg(#0)", ariaLabel: "Complex argument", compact: true },
    { id: "c-y0", label: "y(0)=", insert: "y(0)=", ariaLabel: "Initial condition y(0)", compact: true },
    { id: "c-yp0", label: "y'(0)=", insert: "y'(0)=", ariaLabel: "Initial condition y'(0)", compact: true },
    // Row 8 (Batch 5A: 3D Vectors & Space Geometry templates)
    { id: "c-vecu", latexLabel: "\\vec{u}", insert: "\\vec{u}=(#0,#?,#?)", ariaLabel: "3D vector template", compact: true },
    { id: "c-vecdot", latexLabel: "\\vec{u}\\cdot\\vec{v}", insert: "\\vec{u}\\cdot\\vec{v}", ariaLabel: "3D dot product", compact: true },
    { id: "c-veccross", latexLabel: "\\vec{u}\\times\\vec{v}", insert: "\\vec{u}\\times\\vec{v}", ariaLabel: "3D cross product", compact: true },
    { id: "c-distmp", latexLabel: "d(M,P)", insert: "d(M(#0,#?,#?), #?)", ariaLabel: "Point to plane distance", compact: true },
    // Row 9 (Batch 5B: Formula Probability templates)
    { id: "c-prob-union", latexLabel: "P(A\\cup B)", insert: "P(A \\cup B)", ariaLabel: "Probability union P(A or B)", compact: true },
    { id: "c-prob-inter", latexLabel: "P(A\\cap B)", insert: "P(A \\cap B)", ariaLabel: "Probability intersection P(A and B)", compact: true },
    { id: "c-prob-cond", latexLabel: "P(A|B)", insert: "P(A|B)", ariaLabel: "Conditional probability P(A given B)", compact: true },
    { id: "c-prob-binom", latexLabel: "X\\!\\sim\\!B(\\square,\\square)", insert: "X \\sim B(#0,#?)", ariaLabel: "Binomial distribution X ~ B(n, p)", compact: true },
    // Row 10 (Batch 5B: Matrices templates)
    { id: "c-mat-2x2", latexLabel: "\\bigl(\\begin{smallmatrix}\\square&\\square\\\\\\square&\\square\\end{smallmatrix}\\bigr)", insert: "\\begin{pmatrix}#0 & #? \\\\ #? & #?\\end{pmatrix}", ariaLabel: "2 by 2 matrix", compact: true },
    { id: "c-mat-3x3", latexLabel: "(3\\times 3)", insert: "\\begin{pmatrix}#0 & #? & #? \\\\ #? & #? & #? \\\\ #? & #? & #?\\end{pmatrix}", ariaLabel: "3 by 3 matrix", compact: true },
    { id: "c-mat-det", latexLabel: "\\det(\\square)", insert: "\\det(#0)", ariaLabel: "Matrix determinant", compact: true },
    { id: "c-mat-inv", latexLabel: "\\square^{-1}", insert: "#0^{-1}", ariaLabel: "Matrix inverse", compact: true },
  ],
};

/**
 * Clean pasted math text (from chat, notes, or PDFs) into clean LaTeX for MathLive:
 * - trims outer whitespace and optional markdown backticks/code fences
 * - strips outer `$...$`, `$$...$$`, `\(...\)`, `\[...\]` math delimiters
 * - collapses line breaks into single spaces without dropping any variables (e.g. `x`)
 */
function cleanPastedMath(raw: string): string {
  let text = raw.replace(/\u200B|\uFEFF/g, "").trim();
  if (!text) return "";

  // Strip fenced markdown blocks like ```latex ... ```
  const fenceMatch = text.match(/^```(?:latex|tex|math)?\s*([\s\S]*?)\s*```$/i);
  if (fenceMatch) {
    text = fenceMatch[1].trim();
  }

  // Strip wrapping single/double backticks
  if (text.length >= 2 && text.startsWith("`") && text.endsWith("`")) {
    text = text.slice(1, -1).trim();
  }

  // Iteratively strip outer math delimiters ($$, $, \[...\], \(...\))
  let changed = true;
  while (changed && text.length >= 2) {
    changed = false;
    if (text.length >= 4 && text.startsWith("$$") && text.endsWith("$$")) {
      text = text.slice(2, -2).trim();
      changed = true;
    } else if (
      text.length >= 2 &&
      text.startsWith("$") &&
      text.endsWith("$") &&
      !text.slice(1, -1).includes("$")
    ) {
      text = text.slice(1, -1).trim();
      changed = true;
    } else if (
      text.length >= 4 &&
      text.startsWith("\\[") &&
      text.endsWith("\\]")
    ) {
      text = text.slice(2, -2).trim();
      changed = true;
    } else if (
      text.length >= 4 &&
      text.startsWith("\\(") &&
      text.endsWith("\\)")
    ) {
      text = text.slice(2, -2).trim();
      changed = true;
    }
  }

  // Normalize Unicode minus sign and collapse line breaks without dropping any characters
  text = text
    .replace(/\u2212/g, "-")
    .replace(/\r\n|\r|\n/g, " ")
    .replace(/[ \t]{2,}/g, " ")
    .trim();

  return text;
}

export const MathInputPad = forwardRef<MathInputPadHandle, MathInputPadProps>(
  function MathInputPad(
    {
      language,
      value,
      onChange,
      onSolve,
      onOpenCameraScan,
      isSolving = false,
      errorMessage,
      scanNotice,
      onDismissScanNotice,
      highlightPulse = false,
    },
    ref
  ) {
    const t = UI_STRINGS[language];
    const mathFieldRef = useRef<MathfieldElement | null>(null);
    const fallbackInputRef = useRef<HTMLInputElement | null>(null);
    const copyTimerRef = useRef<number | null>(null);
    const pasteTimerRef = useRef<number | null>(null);
    const lastExternalValueRef = useRef<string>(value);
    const [activeTab, setActiveTab] = useState<KeypadTab>("numbers");
    const [isMathLiveReady, setIsMathLiveReady] = useState(false);
    const [isFocused, setIsFocused] = useState(false);
    const [copied, setCopied] = useState(false);
    const [pasted, setPasted] = useState(false);
    const [showPasteFallback, setShowPasteFallback] = useState(false);
    const [fallbackText, setFallbackText] = useState("");

    const flashPasted = useCallback(() => {
      setPasted(true);
      if (pasteTimerRef.current !== null) {
        window.clearTimeout(pasteTimerRef.current);
      }
      pasteTimerRef.current = window.setTimeout(() => {
        setPasted(false);
        pasteTimerRef.current = null;
      }, 1500);
    }, []);

    const commitPastedLatex = useCallback(
      (raw: string, mode: "replace" | "insert" = "replace"): boolean => {
        const cleaned = cleanPastedMath(raw);
        if (!cleaned) return false;

        const mf = mathFieldRef.current;
        if (mf) {
          if (mode === "insert" && mf.value.trim().length > 0) {
            mf.focus();
            mf.insert(cleaned, {
              format: "latex",
              selectionMode: "after",
              focus: true,
              feedback: false,
            });
            const next = mf.value;
            lastExternalValueRef.current = next;
            onChange(next);
          } else {
            lastExternalValueRef.current = cleaned;
            mf.setValue(cleaned, { silenceNotifications: true });
            mf.focus();
            onChange(cleaned);
          }
        } else {
          const current = lastExternalValueRef.current;
          const next =
            mode === "insert" && current.trim().length > 0
              ? `${current}${cleaned}`
              : cleaned;
          lastExternalValueRef.current = next;
          onChange(next);
        }

        flashPasted();
        return true;
      },
      [flashPasted, onChange]
    );

    // Clean up confirmation timers on unmount.
    useEffect(() => {
      return () => {
        if (copyTimerRef.current !== null) {
          window.clearTimeout(copyTimerRef.current);
        }
        if (pasteTimerRef.current !== null) {
          window.clearTimeout(pasteTimerRef.current);
        }
      };
    }, []);

    // Auto-focus inline fallback input whenever it opens.
    useEffect(() => {
      if (showPasteFallback) {
        fallbackInputRef.current?.focus();
      }
    }, [showPasteFallback]);

    // Load MathLive web component on client only (avoids SSR window errors).
    useEffect(() => {
      let active = true;
      void import("mathlive").then(() => {
        if (active) {
          setIsMathLiveReady(true);
        }
      });
      return () => {
        active = false;
      };
    }, []);

    // Configure MathLive: disable built-in virtual keyboard & popup menu completely.
    useEffect(() => {
      const mf = mathFieldRef.current;
      if (!mf || !isMathLiveReady) return;

      mf.mathVirtualKeyboardPolicy = "manual";
      mf.menuItems = [];
      mf.smartFence = true;

      if (
        lastExternalValueRef.current &&
        mf.value !== lastExternalValueRef.current
      ) {
        mf.setValue(lastExternalValueRef.current, {
          silenceNotifications: true,
        });
      }

      const handleInput = () => {
        const next = mf.value;
        lastExternalValueRef.current = next;
        onChange(next);
      };

      const handleKeyDown = (event: KeyboardEvent) => {
        if (event.key === "Enter") {
          event.preventDefault();
          onSolve(mf.value);
        }
      };

      // Intercept native paste events so MathLive never strips variables (e.g. `x`)
      // or leaves `$`/`$$`/`\(...\)` delimiters behind.
      const handleNativePaste = (event: ClipboardEvent) => {
        const raw = event.clipboardData?.getData("text/plain") ?? "";
        if (!raw) return;
        const cleaned = cleanPastedMath(raw);
        if (!cleaned) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        commitPastedLatex(cleaned, mf.value.trim() ? "insert" : "replace");
      };

      const handleFocus = () => {
        setIsFocused(true);
      };

      const handleBlur = () => {
        setIsFocused(false);
      };

      mf.addEventListener("input", handleInput);
      mf.addEventListener("focus", handleFocus);
      mf.addEventListener("blur", handleBlur);
      mf.addEventListener("keydown", handleKeyDown);
      mf.addEventListener("paste", handleNativePaste, true);

      return () => {
        mf.removeEventListener("input", handleInput);
        mf.removeEventListener("focus", handleFocus);
        mf.removeEventListener("blur", handleBlur);
        mf.removeEventListener("keydown", handleKeyDown);
        mf.removeEventListener("paste", handleNativePaste, true);
      };
    }, [commitPastedLatex, isMathLiveReady, onChange, onSolve]);

    // Sync MathLive ONLY when `value` changes externally.
    useEffect(() => {
      const mf = mathFieldRef.current;
      if (!mf || !isMathLiveReady) return;

      if (value !== lastExternalValueRef.current) {
        lastExternalValueRef.current = value;
        mf.setValue(value, { silenceNotifications: true });
      }
    }, [value, isMathLiveReady]);

    function handleInsert(latexTemplate: string) {
      const mf = mathFieldRef.current;
      if (!mf) {
        const next = applySmartExponentToText(value, latexTemplate);
        lastExternalValueRef.current = next;
        onChange(next);
        return;
      }

      const next = insertTemplateIntoMathfield(mf, latexTemplate);
      lastExternalValueRef.current = next;
      onChange(next);
    }

    // Expose direct insertion and scanned-expression injection + focus.
    useImperativeHandle(ref, () => ({
      insertLatex: (latex: string) => {
        handleInsert(latex);
      },
      setLatexAndFocus: (latex: string) => {
        lastExternalValueRef.current = latex;
        const mf = mathFieldRef.current;
        if (mf) {
          mf.setValue(latex, { silenceNotifications: true });
          mf.focus();
        }
        onChange(latex);
      },
    }));

    function handleCommand(
      command: "moveToPreviousChar" | "moveToNextChar" | "deleteBackward"
    ) {
      const mf = mathFieldRef.current;
      if (!mf) return;

      mf.focus();
      mf.executeCommand(command);
      const next = mf.value;
      lastExternalValueRef.current = next;
      onChange(next);
    }

    function handleClearAll() {
      const mf = mathFieldRef.current;
      if (mf) {
        mf.setValue("", { silenceNotifications: true });
        mf.focus();
      }
      lastExternalValueRef.current = "";
      onChange("");
    }

    async function handleCopyLatex() {
      const trimmed = value.trim();
      if (!trimmed) return;
      let ok = false;
      try {
        if (
          typeof navigator !== "undefined" &&
          navigator.clipboard &&
          typeof navigator.clipboard.writeText === "function"
        ) {
          await navigator.clipboard.writeText(trimmed);
          ok = true;
        }
      } catch {
        ok = false;
      }

      if (!ok && typeof document !== "undefined") {
        try {
          const el = document.createElement("textarea");
          el.value = trimmed;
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
        setCopied(true);
        if (copyTimerRef.current !== null) {
          window.clearTimeout(copyTimerRef.current);
        }
        copyTimerRef.current = window.setTimeout(() => {
          setCopied(false);
          copyTimerRef.current = null;
        }, 1500);
      }
    }

    // Call navigator.clipboard.readText() directly inside the click gesture
    // (required on iOS Safari to trigger the native Paste bubble).
    async function handlePasteClick() {
      if (
        typeof navigator !== "undefined" &&
        navigator.clipboard &&
        typeof navigator.clipboard.readText === "function"
      ) {
        try {
          const text = await navigator.clipboard.readText();
          if (commitPastedLatex(text, "replace")) {
            setShowPasteFallback(false);
            setFallbackText("");
            return;
          }
        } catch {
          // Permission denied, non-HTTPS, or iOS restriction -> show inline fallback
        }
      }
      setShowPasteFallback((prev) => !prev);
    }

    function handleFallbackPaste(event: ReactClipboardEvent<HTMLInputElement>) {
      const raw = event.clipboardData?.getData("text/plain") ?? "";
      if (!raw) return;
      if (commitPastedLatex(raw, "replace")) {
        event.preventDefault();
        setFallbackText("");
        setShowPasteFallback(false);
      }
    }

    function handleFallbackApply() {
      if (commitPastedLatex(fallbackText, "replace")) {
        setFallbackText("");
        setShowPasteFallback(false);
      }
    }

    function handleFallbackKeyDown(event: ReactKeyboardEvent<HTMLInputElement>) {
      if (event.key === "Enter") {
        event.preventDefault();
        handleFallbackApply();
      } else if (event.key === "Escape") {
        setShowPasteFallback(false);
        setFallbackText("");
      }
    }

    const [entryTab, setEntryTab] = useState<"manual" | "scan">("manual");
    const hasContent = value.trim().length > 0;
    const activeEntryTab = scanNotice ? "manual" : entryTab;

    const entrySwipeHandlers = useSwipeTabs({
      currentIndex: activeEntryTab === "manual" ? 0 : 1,
      totalTabs: 2,
      disabled: !onOpenCameraScan,
      onSelectIndex: (idx) => setEntryTab(idx === 0 ? "manual" : "scan"),
    });

    return (
      <div
        {...(onOpenCameraScan ? entrySwipeHandlers : {})}
        className="flex flex-col gap-3"
      >
        {onOpenCameraScan && (
          <UnderlineTabBar
            ariaLabel={language === "km" ? "វិធីបញ្ចូលលំហាត់" : "Input method"}
            activeId={activeEntryTab}
            onSelect={(tab) => setEntryTab(tab)}
            tabs={[
              { id: "manual", label: t.vecManualTab },
              { id: "scan", label: t.vecScanTab },
            ]}
          />
        )}

        {activeEntryTab === "scan" && onOpenCameraScan ? (
          <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-[var(--fh-border)] bg-[var(--fh-surface)] px-4 py-8 text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[var(--fh-border)] bg-[var(--fh-elevated)] text-[#0075ff] dark:text-[#ffffff]">
              <svg
                className="h-6 w-6"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
                <circle cx="12" cy="13" r="3" />
              </svg>
            </div>
            <p className="khmer-safe text-sm font-bold leading-normal text-[var(--fh-text)]">
              {t.scanMathLabel}
            </p>
            <button
              type="button"
              onClick={onOpenCameraScan}
              className="khmer-safe flex min-h-[48px] w-full max-w-[260px] items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] dark:bg-[#ffffff] dark:text-[#000000]"
            >
              <span>{t.vecScanTab}</span>
            </button>
          </div>
        ) : (
        <>
        {/* 1. Clutter-Free MathLive Input Card */}
        <div
          className={`rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] px-3.5 py-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors focus-within:border-[#0A84FF] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none dark:focus-within:border-[#71717A] ${
            highlightPulse ? "fh-input-pulse" : ""
          }`}
        >
          <div className="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:gap-2">
            <div className="relative flex min-h-[52px] min-w-0 flex-1 items-center sm:min-h-[56px]">
              {isMathLiveReady ? (
                <math-field
                  ref={mathFieldRef}
                  math-virtual-keyboard-policy="manual"
                  aria-label={t.inputLabel}
                  className="block w-full bg-transparent focus:outline-none"
                />
              ) : (
                <div
                  aria-label={t.inputLabel}
                  className="flex min-h-[52px] w-full items-center overflow-x-auto px-1 py-1.5"
                >
                  {hasContent && (
                    <MathDisplay
                      latex={value}
                      className="text-xl text-[#0F172A] dark:text-[#FAFAFA]"
                    />
                  )}
                </div>
              )}
              {!hasContent && !isFocused && (
                <span
                  aria-hidden="true"
                  className="khmer-safe pointer-events-none absolute top-1/2 left-1 right-1 -translate-y-1/2 truncate text-sm text-[#64748B] dark:text-[#71717A]"
                >
                  {t.inputPlaceholder}
                </span>
              )}
            </div>

            {/* Subtle Camera Scan, 1-Tap Paste, Copy & Clear (×) Actions */}
            <div className="flex shrink-0 items-center justify-end gap-1 border-t border-[#F1F5F9] pt-1.5 sm:border-t-0 sm:pt-0 dark:border-[#1E1E22]">
              {onOpenCameraScan && (
                <button
                  type="button"
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={onOpenCameraScan}
                  aria-label={t.scanMathLabel}
                  title={t.scanMathLabel}
                  className="flex h-11 w-11 items-center justify-center rounded-xl border border-transparent text-[#64748B] transition-all hover:border-[#E2E8F0] hover:bg-[#F8FAFC] hover:text-[#0A84FF] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0A84FF] sm:h-9 sm:w-9 dark:text-[#71717A] dark:hover:border-[#27272A] dark:hover:bg-[#18181B] dark:hover:text-[#FAFAFA] dark:focus-visible:ring-[#FAFAFA]"
                >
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
                    <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
                    <circle cx="12" cy="13" r="3" />
                  </svg>
                </button>
              )}

              <button
                type="button"
                onClick={() => void handlePasteClick()}
                aria-label={pasted ? t.pastedLabel : t.pasteLatexLabel}
                title={pasted ? t.pastedLabel : t.pasteLatexLabel}
                aria-expanded={showPasteFallback}
                className={`flex h-11 w-11 items-center justify-center rounded-xl border transition-all active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0A84FF] sm:h-9 sm:w-9 dark:focus-visible:ring-[#FAFAFA] ${
                  showPasteFallback
                    ? "border-[#DBEAFE] bg-[#EFF6FF] text-[#0A84FF] dark:border-[#323238] dark:bg-[#25252A] dark:text-[#FAFAFA]"
                    : "border-transparent text-[#64748B] hover:border-[#E2E8F0] hover:bg-[#F8FAFC] hover:text-[#0A84FF] dark:text-[#71717A] dark:hover:border-[#27272A] dark:hover:bg-[#18181B] dark:hover:text-[#FAFAFA]"
                }`}
              >
                {pasted ? (
                  <svg
                    className="h-4 w-4 text-[#059669] dark:text-[#10B981]"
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
                    className="h-4 w-4"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <rect width="8" height="4" x="8" y="2" rx="1" ry="1" />
                    <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
                  </svg>
                )}
              </button>

              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => void handleCopyLatex()}
                disabled={!hasContent}
                aria-label={copied ? t.copiedLabel : t.copyLatexLabel}
                title={copied ? t.copiedLabel : t.copyLatexLabel}
                className="flex h-11 w-11 items-center justify-center rounded-xl border border-transparent text-[#64748B] transition-all hover:border-[#E2E8F0] hover:bg-[#F8FAFC] hover:text-[#0A84FF] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0A84FF] disabled:opacity-35 sm:h-9 sm:w-9 dark:text-[#71717A] dark:hover:border-[#27272A] dark:hover:bg-[#18181B] dark:hover:text-[#FAFAFA] dark:focus-visible:ring-[#FAFAFA]"
              >
                {copied ? (
                  <svg
                    className="h-4 w-4 text-[#059669] dark:text-[#10B981]"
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
                    className="h-4 w-4"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
                    <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
                  </svg>
                )}
              </button>

              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={handleClearAll}
                disabled={!hasContent}
                aria-label={t.clearButton}
                title={t.clearButton}
                className="flex h-11 w-11 items-center justify-center rounded-xl border border-transparent text-[#64748B] transition-all hover:border-[#FECACA] hover:bg-[#FEF2F2] hover:text-[#DC2626] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#DC2626] disabled:opacity-35 sm:h-9 sm:w-9 dark:text-[#71717A] dark:hover:border-[#3F2024] dark:hover:bg-[#26181A] dark:hover:text-[#F87171] dark:focus-visible:ring-[#F87171]"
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

          {/* Inline iOS / HTTP Fallback Paste Input (only visible if clipboard API is unavailable/blocked) */}
          {showPasteFallback && (
            <div className="mt-2 flex items-center gap-1.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-1.5 dark:border-[#27272A] dark:bg-[#18181B]">
              <input
                ref={fallbackInputRef}
                type="text"
                inputMode="text"
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="off"
                spellCheck={false}
                value={fallbackText}
                onChange={(e) => setFallbackText(e.target.value)}
                onPaste={handleFallbackPaste}
                onKeyDown={handleFallbackKeyDown}
                placeholder={t.pasteFallbackPlaceholder}
                aria-label={t.pasteFallbackPlaceholder}
                className="khmer-safe min-h-[44px] min-w-0 flex-1 bg-transparent px-2 text-base text-[#0F172A] placeholder:text-[#64748B] focus:outline-none sm:min-h-[36px] sm:text-sm dark:text-[#FAFAFA] dark:placeholder:text-[#71717A]"
              />
              <button
                type="button"
                onClick={handleFallbackApply}
                disabled={!fallbackText.trim()}
                aria-label={t.pasteApplyLabel}
                className="khmer-safe flex h-11 shrink-0 items-center justify-center rounded-lg bg-[#0A84FF] px-3 text-xs font-semibold text-[#FFFFFF] transition-colors hover:bg-[#0070E0] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0A84FF] disabled:opacity-40 sm:h-9 dark:bg-[#F4F4F5] dark:text-[#09090B] dark:hover:bg-[#FFFFFF] dark:focus-visible:ring-[#FAFAFA]"
              >
                {t.pasteApplyLabel}
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowPasteFallback(false);
                  setFallbackText("");
                }}
                aria-label={language === "km" ? "បិទ" : "Close"}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-[#64748B] transition-colors hover:bg-[#E2E8F0]/60 hover:text-[#0F172A] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0A84FF] sm:h-9 sm:w-9 dark:text-[#71717A] dark:hover:bg-[#27272A] dark:hover:text-[#FAFAFA] dark:focus-visible:ring-[#FAFAFA]"
              >
                ×
              </button>
            </div>
          )}

          {errorMessage && (
            <p className="khmer-safe mt-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs font-medium text-[#DC2626] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171]">
              {errorMessage}
            </p>
          )}

          {scanNotice && !errorMessage && (
            <div className="mt-2 flex items-center justify-between gap-2 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1.5 text-xs font-medium text-[#475569] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#A1A1AA]">
              <span className="khmer-safe">{scanNotice}</span>
              {onDismissScanNotice && (
                <button
                  type="button"
                  onClick={onDismissScanNotice}
                  aria-label={language === "km" ? "បិទសារ" : "Dismiss notice"}
                  className="shrink-0 rounded p-0.5 text-[#64748B] transition-colors hover:text-[#0F172A] dark:text-[#71717A] dark:hover:text-[#FAFAFA]"
                >
                  ×
                </button>
              )}
            </div>
          )}
        </div>

        {/* 2. Dedicated Flat Primary Solve Button (Directly Between Input Card & Keypad) */}
        <button
          type="button"
          disabled={isSolving}
          onClick={() => onSolve(value)}
          className="khmer-safe flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 dark:bg-[#ffffff] dark:text-[#000000]"
        >
          {isSolving ? (
            <>
              <span
                aria-hidden="true"
                className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent"
              />
              <span>{t.solvingButton}</span>
            </>
          ) : (
            <span>{t.solveButton}</span>
          )}
        </button>

        {/* 3. Flat Calculator Keypad Card */}
        <div
          data-swipe-ignore="true"
          className="flex flex-col gap-3 rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-3 shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none"
        >
          {/* Top Keypad Toolbar */}
          <div className="flex items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5 dark:border-[#232327]">
            {/* Left: Segmented Mode Pill Tabs */}
            <div
              role="tablist"
              aria-label="Math keypad tabs"
              className="inline-flex rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-0.5 dark:border-[#232327] dark:bg-[#0C0C0E]"
            >
              {(
                [
                  ["numbers", t.tabs.numbers],
                  ["functions", t.tabs.functions],
                  ["calculus", t.tabs.calculus],
                ] as [KeypadTab, string][]
              ).map(([tabKey, tabLabel]) => {
                const isActive = activeTab === tabKey;
                return (
                  <button
                    key={tabKey}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    onClick={() => setActiveTab(tabKey)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-bold transition-colors ${
                      isActive
                        ? "bg-[#0A84FF] text-[#FFFFFF] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                        : "text-[#64748B] hover:text-[#0F172A] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
                    }`}
                  >
                    {tabLabel}
                  </button>
                );
              })}
            </div>

            {/* Right: Borderless Bare Utility Icons (←, →, ⌫) */}
            <div className="flex items-center gap-0.5">
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handleCommand("moveToPreviousChar")}
                aria-label="Move cursor left"
                className="flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                ←
              </button>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handleCommand("moveToNextChar")}
                aria-label="Move cursor right"
                className="flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                →
              </button>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handleCommand("deleteBackward")}
                aria-label="Backspace"
                className="flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-base font-semibold text-[#0075ff] transition-opacity hover:opacity-75 active:scale-90 dark:text-[#FFFFFF]"
              >
                ⌫
              </button>
            </div>
          </div>

          {/* 4-Column × 5-Row Responsive Flat Key Grid */}
          <div className="grid grid-cols-4 gap-2">
            {KEYPAD_KEYS[activeTab].map((key, index) => {
              const isClearKey = Boolean(key.isClear);
              const isOperatorOrFunc =
                activeTab !== "numbers" || index < 4 || index % 4 === 3;
              const isNumKey =
                activeTab === "numbers" && !isClearKey && !isOperatorOrFunc;

              let keyStyle: string;
              if (isClearKey) {
                keyStyle =
                  "border border-[#FECACA] bg-[#FEF2F2] text-[#DC2626] font-bold hover:bg-[#FEE2E2] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171] dark:hover:bg-[#331C1F]";
              } else if (isNumKey) {
                keyStyle =
                  "border border-[#E2E8F0] bg-[#F8FAFC] text-[#0F172A] font-medium hover:border-[#CBD5E1] hover:bg-[#F1F5F9] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#F4F4F5] dark:hover:bg-[#222226]";
              } else {
                // Operator & Function keys (includes `=`, `÷`, `×`, `−`, `+`, `()`, fraction, f(x), lim/∫)
                keyStyle =
                  "border border-[#DBEAFE] bg-[#EFF6FF] text-[#0A84FF] font-semibold hover:bg-[#DBEAFE] dark:border-[#323238] dark:bg-[#25252A] dark:text-[#FFFFFF] dark:hover:bg-[#323238]";
              }

              const textStyle = key.compact
                ? "text-xs sm:text-sm font-semibold"
                : "text-base sm:text-lg";

              return (
                <button
                  key={key.id}
                  type="button"
                  aria-label={key.ariaLabel}
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => {
                    if (key.isClear) {
                      handleClearAll();
                    } else if (key.insert !== undefined) {
                      handleInsert(key.insert);
                    }
                  }}
                  className={`${keyStyle} ${textStyle} keypad-katex flex h-12 w-full items-center justify-center overflow-hidden rounded-xl transition-colors active:scale-95 select-none`}
                >
                  {key.latexLabel ? (
                    <MathDisplay latex={key.latexLabel} />
                  ) : (
                    <span>{key.label}</span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
        </>
        )}
      </div>
    );
  }
);
