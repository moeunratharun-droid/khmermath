"use client";

import type { Language } from "@/types/solver";

interface ScanUploadCardProps {
  language: Language;
  onSelectPhoto: () => void;
  isDragOver?: boolean;
  disabled?: boolean;
}

export function ScanUploadCard({
  language,
  onSelectPhoto,
  isDragOver = false,
  disabled = false,
}: ScanUploadCardProps) {
  const isKm = language === "km";

  return (
    <div
      className={`flex flex-col items-center gap-3 rounded-2xl border border-dashed bg-[var(--fh-surface)] px-4 py-8 text-center transition-colors ${
        isDragOver
          ? "border-[#0075ff] dark:border-[#ffffff]"
          : "border-[var(--fh-border)]"
      }`}
    >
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
      <h2 className="khmer-safe text-sm font-bold leading-normal text-[var(--fh-text)]">
        {isKm ? "ស្កេនលំហាត់" : "Scan Exercise"}
      </h2>
      <button
        type="button"
        disabled={disabled}
        onClick={onSelectPhoto}
        className="khmer-safe flex min-h-[48px] w-full max-w-[280px] items-center justify-center gap-2 rounded-xl bg-[#0075ff] px-4 py-2 text-sm font-bold leading-normal text-[#ffffff] transition-opacity hover:opacity-90 active:scale-[0.99] disabled:opacity-50 dark:bg-[#ffffff] dark:text-[#000000]"
      >
        <span>
          {isKm ? "ថតរូប ឬ ជ្រើសរូបភាព" : "Take Photo or Choose Image"}
        </span>
      </button>
    </div>
  );
}
