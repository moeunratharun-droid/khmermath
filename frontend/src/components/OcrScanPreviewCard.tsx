"use client";

import type { Language } from "@/types/solver";

interface OcrScanPreviewCardProps {
  language: Language;
  previewUrl: string;
  altText: string;
  isScanning?: boolean;
  compact?: boolean;
  onRetake?: () => void;
  onReplace?: () => void;
  onRemove: () => void;
}

/**
 * Shared mobile-first OCR image preview card with safe aspect-ratio scaling
 * (`max-h-[176px]`), Retake/Replace actions, and Remove button.
 * Preserves both Light (`#ffffff` + `#0075ff`) and Dark (`#000000` monochrome) themes.
 */
export function OcrScanPreviewCard({
  language,
  previewUrl,
  altText,
  isScanning = false,
  compact = false,
  onRetake,
  onReplace,
  onRemove,
}: OcrScanPreviewCardProps) {
  const isKm = language === "km";
  const labelTitle = isKm ? "រូបភាពដែលបានស្កេន" : "Scanned Image";
  const retakeLabel = isKm ? "ថតរូបថ្មី" : "Retake";
  const replaceLabel = isKm ? "ប្ដូររូបភាព" : "Replace";
  const removeLabel = isKm ? "លុបរូប" : "Remove";

  return (
    <div className="overflow-hidden rounded-xl border border-[var(--fh-border)] bg-[var(--fh-canvas)]">
      {/* Compact Header Strip */}
      <div className="flex items-center justify-between gap-2 border-b border-[var(--fh-border)] bg-[var(--fh-surface)] px-3 py-1.5">
        <span className="khmer-safe min-w-0 truncate text-xs font-semibold leading-normal text-[var(--fh-muted)]">
          {labelTitle}
        </span>
        <button
          type="button"
          disabled={isScanning}
          onClick={onRemove}
          aria-label={removeLabel}
          className="khmer-safe inline-flex min-h-[36px] shrink-0 items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold leading-normal text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 disabled:opacity-40 dark:hover:text-red-400"
        >
          <span aria-hidden="true">✕</span>
          <span>{removeLabel}</span>
        </button>
      </div>

      {/* Bounded Aspect-Safe Image Preview */}
      <div className="p-2">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={previewUrl}
          alt={altText}
          className={`mx-auto w-full rounded-lg object-contain ${
            compact ? "max-h-[136px]" : "max-h-[176px]"
          }`}
        />
      </div>

      {/* Quick Retake / Replace Action Bar */}
      {!isScanning && (onRetake || onReplace) && (
        <div className="flex flex-wrap items-center gap-2 border-t border-[var(--fh-border)] bg-[var(--fh-surface)] px-2.5 py-2">
          {onRetake && (
            <button
              type="button"
              onClick={onRetake}
              className="khmer-safe inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-1.5 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
            >
              <svg
                className="h-3.5 w-3.5 shrink-0"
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
              <span>{retakeLabel}</span>
            </button>
          )}
          {onReplace && (
            <button
              type="button"
              onClick={onReplace}
              className="khmer-safe inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-lg border border-[var(--fh-border)] bg-[var(--fh-elevated)] px-3 py-1.5 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:border-[#0075ff] dark:hover:border-[#ffffff]"
            >
              <svg
                className="h-3.5 w-3.5 shrink-0"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <rect width="18" height="18" x="3" y="3" rx="2" ry="2" />
                <circle cx="9" cy="9" r="2" />
                <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />
              </svg>
              <span>{replaceLabel}</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
