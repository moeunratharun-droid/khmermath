"use client";

import type { Language } from "@/types/solver";
import { MathDisplay } from "@/components/MathDisplay";

interface OcrScanPreviewCardProps {
  language: Language;
  previewUrl: string;
  altText: string;
  isScanning?: boolean;
  compact?: boolean;
  parsedLatex?: string | null;
  detectedCount?: number | null;
  onRetake?: () => void;
  onReplace?: () => void;
  onEdit?: () => void;
  onRemove: () => void;
}

/**
 * Flat, clutter-free mobile-first OCR image preview strip matching the Conics /
 * Function Study hairline layout:
 * - Zero heavy outer box chrome
 * - Bounded aspect-safe preview (`max-h-[124px]` compact / `max-h-[168px]` default)
 * - Optional parsed expression & detected-items summary
 * - Direct 40px+ touch-target actions: `ថតឡើងវិញ` (Retake), `កែប្រែ` (Edit), `លុប` (Delete)
 * - Preserves Light (`#ffffff` + `#0075ff`) and Dark (`#000000` monochrome) themes.
 */
export function OcrScanPreviewCard({
  language,
  previewUrl,
  altText,
  isScanning = false,
  compact = false,
  parsedLatex,
  detectedCount,
  onRetake,
  onReplace,
  onEdit,
  onRemove,
}: OcrScanPreviewCardProps) {
  const isKm = language === "km";
  const labelTitle = isKm ? "រូបភាពដែលបានស្កេន" : "Scanned Image";
  const retakeLabel = isKm ? "ថតឡើងវិញ" : "Retake";
  const editLabel = isKm ? "កែប្រែ" : "Edit";
  const removeLabel = isKm ? "លុប" : "Delete";

  const retakeHandler = onRetake ?? onReplace;
  const cleanLatex = (parsedLatex ?? "").trim();

  return (
    <div className="flex flex-col gap-2 border-y border-[var(--fh-border)] py-2.5">
      {/* Flat Header + Inline Actions */}
      <div className="flex flex-wrap items-center justify-between gap-1.5">
        <span className="khmer-safe min-w-0 truncate text-xs font-bold leading-normal text-[var(--fh-muted)]">
          {labelTitle}
        </span>

        <div className="flex shrink-0 items-center gap-1">
          {!isScanning && retakeHandler && (
            <button
              type="button"
              onClick={retakeHandler}
              className="khmer-safe inline-flex min-h-[40px] items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold leading-normal text-[#0075ff] transition-colors hover:bg-[#0075ff]/5 active:scale-[0.98] dark:text-[#ffffff] dark:hover:bg-[#ffffff]/10"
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

          {!isScanning && onEdit && (
            <button
              type="button"
              onClick={onEdit}
              className="khmer-safe inline-flex min-h-[40px] items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold leading-normal text-[var(--fh-text)] transition-colors hover:bg-[var(--fh-elevated)] active:scale-[0.98]"
            >
              <span>{editLabel}</span>
            </button>
          )}

          <button
            type="button"
            disabled={isScanning}
            onClick={onRemove}
            aria-label={removeLabel}
            className="khmer-safe inline-flex min-h-[40px] items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold leading-normal text-[var(--fh-muted)] transition-colors hover:bg-[var(--fh-elevated)] hover:text-red-600 active:scale-[0.98] disabled:opacity-40 dark:hover:text-red-400"
          >
            <span aria-hidden="true">×</span>
            <span>{removeLabel}</span>
          </button>
        </div>
      </div>

      {/* Bounded Aspect-Safe Image Preview */}
      <div className="overflow-hidden rounded-lg border border-[var(--fh-border)] bg-[var(--fh-surface)] p-1.5">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={previewUrl}
          alt={altText}
          className={`mx-auto w-full rounded object-contain ${
            compact ? "max-h-[124px]" : "max-h-[168px]"
          }`}
        />
      </div>

      {/* Optional Compact Parsed Summary (expression + detected count) */}
      {(cleanLatex || (typeof detectedCount === "number" && detectedCount > 0)) && (
        <div className="flex flex-wrap items-center justify-between gap-2 px-0.5 text-xs">
          {cleanLatex && (
            <div className="min-w-0 flex-1 overflow-x-auto overflow-y-hidden no-scrollbar py-0.5 text-[var(--fh-text)]">
              <MathDisplay
                latex={cleanLatex}
                className="inline-block whitespace-nowrap text-xs sm:text-sm"
              />
            </div>
          )}
          {typeof detectedCount === "number" && detectedCount > 0 && (
            <span className="khmer-safe shrink-0 text-[11px] font-semibold leading-normal text-[var(--fh-muted)]">
              {isKm ? `${detectedCount} សំណួរ` : `${detectedCount} detected`}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
