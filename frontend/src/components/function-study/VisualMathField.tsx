"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import type { MathfieldElement } from "mathlive";
import { MathDisplay } from "@/components/MathDisplay";
import {
  applySmartExponentToText,
  insertTemplateIntoMathfield,
} from "@/lib/smartExponent";

export type MathEditCommand =
  | "moveToPreviousChar"
  | "moveToNextChar"
  | "deleteBackward";

export interface VisualMathFieldHandle {
  insert: (latexTemplate: string) => void;
  executeCommand: (cmd: MathEditCommand) => void;
  clear: () => void;
  focus: () => void;
  blur: () => void;
}

interface VisualMathFieldProps {
  id?: string;
  prefixLatex?: string;
  value: string;
  placeholder: string;
  ariaLabel: string;
  isActive?: boolean;
  showClearButton?: boolean;
  clearAriaLabel?: string;
  onChange: (latex: string) => void;
  onActivate?: () => void;
  onSubmit?: () => void;
}

/**
 * Clean pasted math text (from notes, chat, or PDFs) into plain LaTeX for MathLive.
 */
function cleanPastedMath(raw: string): string {
  let text = raw.replace(/\u200B|\uFEFF/g, "").trim();
  if (!text) return "";

  const fenceMatch = text.match(/^```(?:latex|tex|math)?\s*([\s\S]*?)\s*```$/i);
  if (fenceMatch) {
    text = fenceMatch[1].trim();
  }

  if (text.length >= 2 && text.startsWith("`") && text.endsWith("`")) {
    text = text.slice(1, -1).trim();
  }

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

  // Strip optional leading `f(x) =` or `g(x) =` when pasting a full definition
  text = text.replace(/^[fg]\s*\(\s*x\s*\)\s*=\s*/i, "");

  return text
    .replace(/\u2212/g, "-")
    .replace(/\r\n|\r|\n/g, " ")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
}

export const VisualMathField = forwardRef<
  VisualMathFieldHandle,
  VisualMathFieldProps
>(function VisualMathField(
  {
    id,
    prefixLatex,
    value,
    placeholder,
    ariaLabel,
    isActive = false,
    showClearButton = false,
    clearAriaLabel = "Clear",
    onChange,
    onActivate,
    onSubmit,
  },
  ref
) {
  const mathFieldRef = useRef<MathfieldElement | null>(null);
  const lastExternalValueRef = useRef<string>(value);
  const onChangeRef = useRef(onChange);
  const onActivateRef = useRef(onActivate);
  const onSubmitRef = useRef(onSubmit);
  const [isMathLiveReady, setIsMathLiveReady] = useState(false);
  const [isFocused, setIsFocused] = useState(false);

  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  useEffect(() => {
    onActivateRef.current = onActivate;
  }, [onActivate]);

  useEffect(() => {
    onSubmitRef.current = onSubmit;
  }, [onSubmit]);

  // Client-only MathLive import for strict Next.js hydration safety
  useEffect(() => {
    let active = true;
    void import("mathlive").then(() => {
      if (active) setIsMathLiveReady(true);
    });
    return () => {
      active = false;
    };
  }, []);

  const commitPaste = useCallback((raw: string) => {
    const cleaned = cleanPastedMath(raw);
    if (!cleaned) return;
    const mf = mathFieldRef.current;
    if (mf) {
      if (mf.value.trim().length > 0) {
        mf.focus();
        mf.insert(cleaned, {
          format: "latex",
          selectionMode: "after",
          focus: true,
          feedback: false,
        });
        const next = mf.value;
        lastExternalValueRef.current = next;
        onChangeRef.current(next);
      } else {
        lastExternalValueRef.current = cleaned;
        mf.setValue(cleaned, { silenceNotifications: true });
        mf.focus();
        onChangeRef.current(cleaned);
      }
    } else {
      lastExternalValueRef.current = cleaned;
      onChangeRef.current(cleaned);
    }
  }, []);

  // Configure MathLive instance without built-in virtual keyboard or menu icon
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
      mf.setValue(lastExternalValueRef.current, { silenceNotifications: true });
    }

    const handleInput = () => {
      const next = mf.value;
      lastExternalValueRef.current = next;
      onChangeRef.current(next);
    };

    const handleFocus = () => {
      setIsFocused(true);
      onActivateRef.current?.();
    };

    const handleBlur = () => {
      setIsFocused(false);
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Enter") {
        event.preventDefault();
        onSubmitRef.current?.();
      }
    };

    const handleNativePaste = (event: ClipboardEvent) => {
      const raw = event.clipboardData?.getData("text/plain") ?? "";
      if (!raw) return;
      const cleaned = cleanPastedMath(raw);
      if (!cleaned) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      commitPaste(cleaned);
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
  }, [commitPaste, isMathLiveReady]);

  // Sync external value changes (e.g., OCR scan or Formula Hub insert)
  useEffect(() => {
    const mf = mathFieldRef.current;
    if (!mf || !isMathLiveReady) return;

    if (value !== lastExternalValueRef.current) {
      lastExternalValueRef.current = value;
      mf.setValue(value, { silenceNotifications: true });
    }
  }, [value, isMathLiveReady]);

  useImperativeHandle(ref, () => ({
    insert(latexTemplate: string) {
      const mf = mathFieldRef.current;
      if (!mf) {
        const next = applySmartExponentToText(
          lastExternalValueRef.current,
          latexTemplate
        );
        lastExternalValueRef.current = next;
        onChangeRef.current(next);
        return;
      }
      const next = insertTemplateIntoMathfield(mf, latexTemplate);
      lastExternalValueRef.current = next;
      onChangeRef.current(next);
    },
    executeCommand(cmd: MathEditCommand) {
      const mf = mathFieldRef.current;
      if (!mf) return;
      mf.focus();
      mf.executeCommand(cmd);
      const next = mf.value;
      lastExternalValueRef.current = next;
      onChangeRef.current(next);
    },
    clear() {
      const mf = mathFieldRef.current;
      if (mf) {
        mf.setValue("", { silenceNotifications: true });
        mf.focus();
      }
      lastExternalValueRef.current = "";
      onChangeRef.current("");
    },
    focus() {
      setIsFocused(true);
      mathFieldRef.current?.focus();
    },
    blur() {
      setIsFocused(false);
      mathFieldRef.current?.blur();
    },
  }));

  const hasContent = value.trim().length > 0;

  return (
    <div
      onClick={() => {
        mathFieldRef.current?.focus();
        onActivate?.();
      }}
      className={`flex min-h-[48px] w-full cursor-text items-center gap-2 rounded-xl border bg-[var(--fh-canvas)] px-3 py-1 transition-colors ${
        isActive
          ? "border-[#0075ff] dark:border-[#FAFAFA]"
          : "border-[var(--fh-border)] focus-within:border-[#0075ff] dark:focus-within:border-[#FAFAFA]"
      }`}
    >
      {prefixLatex && (
        <span className="shrink-0 select-none text-sm font-semibold text-[var(--fh-muted)]">
          <MathDisplay latex={prefixLatex} />
        </span>
      )}

      <div className="relative flex min-h-[44px] min-w-0 flex-1 items-center overflow-x-auto no-scrollbar">
        {isMathLiveReady ? (
          <math-field
            id={id}
            ref={mathFieldRef}
            math-virtual-keyboard-policy="manual"
            aria-label={ariaLabel}
            className="fs-math-field block w-full bg-transparent focus:outline-none"
          />
        ) : (
          <div
            aria-label={ariaLabel}
            className="flex min-h-[44px] w-full items-center overflow-x-auto no-scrollbar py-1 text-base text-[var(--fh-text)]"
          >
            {hasContent && (
              <MathDisplay latex={value} className="whitespace-nowrap" />
            )}
          </div>
        )}

        {!hasContent && !isFocused && (
          <span
            aria-hidden="true"
            className="khmer-safe pointer-events-none absolute top-1/2 left-0.5 right-1 -translate-y-1/2 truncate text-xs text-[var(--fh-muted)]/75"
          >
            {placeholder}
          </span>
        )}
      </div>

      {showClearButton && hasContent && (
        <button
          type="button"
          onMouseDown={(e) => e.preventDefault()}
          onClick={(e) => {
            e.stopPropagation();
            const mf = mathFieldRef.current;
            if (mf) {
              mf.setValue("", { silenceNotifications: true });
              mf.focus();
            }
            lastExternalValueRef.current = "";
            onChangeRef.current("");
          }}
          aria-label={clearAriaLabel}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-base text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-[var(--fh-text)] active:scale-95"
        >
          ×
        </button>
      )}
    </div>
  );
});
