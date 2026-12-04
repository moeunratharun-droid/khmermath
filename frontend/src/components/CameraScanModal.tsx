"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type PointerEvent as ReactPointerEvent,
} from "react";
import type { Language } from "@/types/solver";
import { scanMathImage } from "@/lib/api";

interface CameraScanModalProps {
  isOpen: boolean;
  language: Language;
  onClose: () => void;
  onScanned: (latex: string) => void;
}

interface CropRect {
  x: number; // 0..1 relative to displayed image width
  y: number; // 0..1 relative to displayed image height
  w: number; // 0..1
  h: number; // 0..1
}

type DragHandle = "move" | "nw" | "ne" | "sw" | "se";

interface DragState {
  handle: DragHandle;
  startClientX: number;
  startClientY: number;
  startCrop: CropRect;
  boxWidth: number;
  boxHeight: number;
}

const DEFAULT_CROP: CropRect = {
  x: 0.08,
  y: 0.32,
  w: 0.84,
  h: 0.36,
};

const MIN_CROP_SIZE = 0.12;
const MAX_UPLOAD_EDGE_PX = 1024;
const JPEG_QUALITY = 0.82;

function clamp(val: number, min: number, max: number): number {
  return Math.min(Math.max(val, min), max);
}

/**
 * Load a File into an HTMLImageElement, draw it onto an offscreen canvas
 * rotated by `degrees` (0, 90, 180, 270), and return a clean JPEG data URL.
 */
function renderRotatedDataUrl(
  img: HTMLImageElement,
  degrees: number
): string {
  const naturalW = img.naturalWidth || img.width;
  const naturalH = img.naturalHeight || img.height;
  const swap = degrees === 90 || degrees === 270;

  // Keep preview canvas reasonably sized for fast mobile interaction
  const maxPreviewEdge = 1600;
  const longest = Math.max(naturalW, naturalH, 1);
  const scale = longest > maxPreviewEdge ? maxPreviewEdge / longest : 1;

  const drawW = Math.max(1, Math.round(naturalW * scale));
  const drawH = Math.max(1, Math.round(naturalH * scale));

  const canvas = document.createElement("canvas");
  canvas.width = swap ? drawH : drawW;
  canvas.height = swap ? drawW : drawH;

  const ctx = canvas.getContext("2d");
  if (!ctx) {
    throw new Error("Canvas 2D context unavailable");
  }

  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.translate(canvas.width / 2, canvas.height / 2);
  ctx.rotate((degrees * Math.PI) / 180);
  ctx.drawImage(img, -drawW / 2, -drawH / 2, drawW, drawH);

  return canvas.toDataURL("image/jpeg", 0.92);
}

export function CameraScanModal({
  isOpen,
  language,
  onClose,
  onScanned,
}: CameraScanModalProps) {
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const galleryInputRef = useRef<HTMLInputElement | null>(null);
  const sourceImageRef = useRef<HTMLImageElement | null>(null);
  const previewImgRef = useRef<HTMLImageElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const dragRef = useRef<DragState | null>(null);

  const [previewSrc, setPreviewSrc] = useState<string | null>(null);
  const [rotation, setRotation] = useState<number>(0);
  const [crop, setCrop] = useState<CropRect>(DEFAULT_CROP);
  const [isScanning, setIsScanning] = useState<boolean>(false);
  const [scanError, setScanError] = useState<string | null>(null);

  const isKm = language === "km";

  const resetState = useCallback(() => {
    sourceImageRef.current = null;
    dragRef.current = null;
    setPreviewSrc(null);
    setRotation(0);
    setCrop(DEFAULT_CROP);
    setIsScanning(false);
    setScanError(null);
    if (cameraInputRef.current) cameraInputRef.current.value = "";
    if (galleryInputRef.current) galleryInputRef.current.value = "";
  }, []);

  const handleClose = useCallback(() => {
    if (isScanning) return;
    resetState();
    onClose();
  }, [isScanning, onClose, resetState]);

  // Close modal on Escape key
  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        handleClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, handleClose]);

  const handleFileSelected = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0];
      if (!file) return;

      setScanError(null);

      const objectUrl = URL.createObjectURL(file);
      const img = new Image();
      img.onload = () => {
        URL.revokeObjectURL(objectUrl);
        sourceImageRef.current = img;
        try {
          const dataUrl = renderRotatedDataUrl(img, 0);
          setRotation(0);
          setCrop(DEFAULT_CROP);
          setPreviewSrc(dataUrl);
        } catch {
          setScanError(
            isKm
              ? "មិនអាចផ្ទុករូបភាពនេះបានទេ។ សូមជ្រើសរើសរូបភាពផ្សេង។"
              : "Could not load this image. Please choose another photo."
          );
        }
      };
      img.onerror = () => {
        URL.revokeObjectURL(objectUrl);
        setScanError(
          isKm
            ? "ឯកសារនេះមិនមែនជារូបភាពត្រឹមត្រូវទេ។"
            : "This file could not be read as an image."
        );
      };
      img.src = objectUrl;
    },
    [isKm]
  );

  const handleRotate90 = useCallback(() => {
    const img = sourceImageRef.current;
    if (!img || isScanning) return;
    const nextRotation = (rotation + 90) % 360;
    try {
      const dataUrl = renderRotatedDataUrl(img, nextRotation);
      setRotation(nextRotation);
      setCrop(DEFAULT_CROP);
      setPreviewSrc(dataUrl);
      setScanError(null);
    } catch {
      setScanError(
        isKm ? "មិនអាចបង្វិលរូបភាពបានទេ។" : "Could not rotate image."
      );
    }
  }, [isKm, isScanning, rotation]);

  // -------------------------------------------------------------------------
  // Touch + Mouse Pointer Drag & Resize Handlers
  // -------------------------------------------------------------------------
  const startDrag = useCallback(
    (handle: DragHandle, event: ReactPointerEvent<HTMLElement>) => {
      if (isScanning) return;
      const stage = stageRef.current;
      if (!stage) return;

      event.preventDefault();
      event.stopPropagation();

      const rect = stage.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;

      dragRef.current = {
        handle,
        startClientX: event.clientX,
        startClientY: event.clientY,
        startCrop: { ...crop },
        boxWidth: rect.width,
        boxHeight: rect.height,
      };

      try {
        event.currentTarget.setPointerCapture(event.pointerId);
      } catch {
        // Ignore if pointer capture is unsupported
      }
    },
    [crop, isScanning]
  );

  const onPointerMove = useCallback((event: ReactPointerEvent<HTMLElement>) => {
    const drag = dragRef.current;
    if (!drag) return;

    event.preventDefault();
    const dx = (event.clientX - drag.startClientX) / drag.boxWidth;
    const dy = (event.clientY - drag.startClientY) / drag.boxHeight;
    const s = drag.startCrop;

    if (drag.handle === "move") {
      const nextX = clamp(s.x + dx, 0, 1 - s.w);
      const nextY = clamp(s.y + dy, 0, 1 - s.h);
      setCrop({ x: nextX, y: nextY, w: s.w, h: s.h });
      return;
    }

    let left = s.x;
    let right = s.x + s.w;
    let top = s.y;
    let bottom = s.y + s.h;

    if (drag.handle === "nw" || drag.handle === "sw") {
      left = clamp(s.x + dx, 0, right - MIN_CROP_SIZE);
    }
    if (drag.handle === "ne" || drag.handle === "se") {
      right = clamp(s.x + s.w + dx, left + MIN_CROP_SIZE, 1);
    }
    if (drag.handle === "nw" || drag.handle === "ne") {
      top = clamp(s.y + dy, 0, bottom - MIN_CROP_SIZE);
    }
    if (drag.handle === "sw" || drag.handle === "se") {
      bottom = clamp(s.y + s.h + dy, top + MIN_CROP_SIZE, 1);
    }

    setCrop({
      x: left,
      y: top,
      w: right - left,
      h: bottom - top,
    });
  }, []);

  const endDrag = useCallback((event: ReactPointerEvent<HTMLElement>) => {
    if (!dragRef.current) return;
    dragRef.current = null;
    try {
      if (event.currentTarget.hasPointerCapture(event.pointerId)) {
        event.currentTarget.releasePointerCapture(event.pointerId);
      }
    } catch {
      // Ignore release errors
    }
  }, []);

  // -------------------------------------------------------------------------
  // Crop to Offscreen Canvas (<= 1024px, JPEG 0.82) & Call POST /api/ocr
  // -------------------------------------------------------------------------
  const handleScanCrop = useCallback(async () => {
    const previewEl = previewImgRef.current;
    if (!previewEl || !previewSrc || isScanning) return;

    setIsScanning(true);
    setScanError(null);

    try {
      const natW = previewEl.naturalWidth || previewEl.width;
      const natH = previewEl.naturalHeight || previewEl.height;

      const sx = Math.round(crop.x * natW);
      const sy = Math.round(crop.y * natH);
      const sw = Math.max(16, Math.round(crop.w * natW));
      const sh = Math.max(16, Math.round(crop.h * natH));

      const longest = Math.max(sw, sh, 1);
      const scale = longest > MAX_UPLOAD_EDGE_PX ? MAX_UPLOAD_EDGE_PX / longest : 1;
      const outW = Math.max(1, Math.round(sw * scale));
      const outH = Math.max(1, Math.round(sh * scale));

      const canvas = document.createElement("canvas");
      canvas.width = outW;
      canvas.height = outH;

      const ctx = canvas.getContext("2d");
      if (!ctx) {
        throw new Error("Canvas context unavailable");
      }

      // White backdrop ensures transparent PNG regions export cleanly to JPEG
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, outW, outH);
      ctx.drawImage(previewEl, sx, sy, sw, sh, 0, 0, outW, outH);

      const dataUrl = canvas.toDataURL("image/jpeg", JPEG_QUALITY);
      const base64 = dataUrl.replace(/^data:image\/jpeg;base64,/, "");

      const res = await scanMathImage(base64, "image/jpeg");

      if (res.status === "ok") {
        resetState();
        onScanned(res.latex);
        return;
      }

      setScanError(isKm ? res.messageKm : res.messageEn);
    } catch {
      setScanError(
        isKm
          ? "មិនអាចកាត់ ឬស្កេនរូបភាពបានទេ។ សូមសាកល្បងម្តងទៀត។"
          : "Could not process the cropped image. Please try again."
      );
    } finally {
      setIsScanning(false);
    }
  }, [crop, isKm, isScanning, onScanned, previewSrc, resetState]);

  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={isKm ? "ស្កេនលំហាត់" : "Scan Math"}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-3.5 backdrop-blur-[2px]"
      onClick={handleClose}
    >
      <div
        className="flex max-h-[92vh] w-full max-w-[440px] flex-col overflow-hidden rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] shadow-xl dark:border-[#232327] dark:bg-[#111113] dark:shadow-none"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-[#E2E8F0] px-4 py-3 dark:border-[#232327]">
          <h2 className="khmer-safe text-sm font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {isKm ? "ស្កេនលំហាត់ពីរូបភាព" : "Scan Math from Photo"}
          </h2>
          <button
            type="button"
            onClick={handleClose}
            disabled={isScanning}
            aria-label={isKm ? "បិទ" : "Close"}
            className="flex h-8 w-8 items-center justify-center rounded-xl border border-transparent text-[#64748B] transition-colors hover:border-[#E2E8F0] hover:bg-[#F8FAFC] hover:text-[#0F172A] disabled:opacity-40 dark:text-[#71717A] dark:hover:border-[#27272A] dark:hover:bg-[#18181B] dark:hover:text-[#FAFAFA]"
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

        {/* Hidden Native File Inputs */}
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="hidden"
          onChange={handleFileSelected}
        />
        <input
          ref={galleryInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={handleFileSelected}
        />

        {/* Modal Body */}
        <div className="flex flex-1 flex-col gap-3.5 overflow-y-auto p-4">
          {!previewSrc ? (
            /* Step A — Pick Source */
            <div className="flex flex-col gap-3">
              <button
                type="button"
                onClick={() => cameraInputRef.current?.click()}
                className="khmer-safe flex w-full items-center justify-center gap-2.5 rounded-2xl bg-[#0A84FF] px-4 py-3.5 text-sm font-bold text-[#FFFFFF] transition-colors hover:bg-[#0070E0] active:scale-[0.99] dark:bg-[#F4F4F5] dark:text-[#09090B] dark:hover:bg-[#FFFFFF]"
              >
                <svg
                  className="h-4 w-4 shrink-0"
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
                <span>{isKm ? "ថតរូប" : "Take Photo"}</span>
              </button>

              <button
                type="button"
                onClick={() => galleryInputRef.current?.click()}
                className="khmer-safe flex w-full items-center justify-center gap-2.5 rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] px-4 py-3.5 text-sm font-semibold text-[#0F172A] transition-colors hover:border-[#CBD5E1] hover:bg-[#F1F5F9] active:scale-[0.99] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA] dark:hover:bg-[#222226]"
              >
                <svg
                  className="h-4 w-4 shrink-0"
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
                <span>{isKm ? "ជ្រើសរើសរូបភាព" : "Choose Image"}</span>
              </button>

              <p className="khmer-safe rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2.5 text-center text-xs leading-relaxed text-[#64748B] dark:border-[#232327] dark:bg-[#0C0C0E] dark:text-[#A1A1AA]">
                {isKm
                  ? "កាត់រូបឱ្យចំលំហាត់តែមួយ ដើម្បីឱ្យលទ្ធផលត្រឹមត្រូវបំផុត"
                  : "Crop tightly around a single problem for best accuracy"}
              </p>

              {scanError && (
                <p className="khmer-safe rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs font-medium text-[#DC2626] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171]">
                  {scanError}
                </p>
              )}
            </div>
          ) : (
            /* Step B — Interactive Drag-to-Crop & 90° Rotate */
            <div className="flex flex-col gap-3">
              <div className="flex items-center justify-center rounded-xl border border-[#E2E8F0] bg-[#09090B] p-2 dark:border-[#232327]">
                <div
                  ref={stageRef}
                  className="relative inline-block max-h-[48vh] max-w-full select-none overflow-hidden touch-none"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    ref={previewImgRef}
                    src={previewSrc}
                    alt={isKm ? "រូបភាពលំហាត់" : "Math problem preview"}
                    draggable={false}
                    className="block max-h-[48vh] max-w-full object-contain pointer-events-none select-none"
                  />

                  {/* Dimmed Outside Overlay Regions */}
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute top-0 right-0 left-0 bg-black/55"
                    style={{ height: `${crop.y * 100}%` }}
                  />
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute right-0 bottom-0 left-0 bg-black/55"
                    style={{ height: `${(1 - crop.y - crop.h) * 100}%` }}
                  />
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute left-0 bg-black/55"
                    style={{
                      top: `${crop.y * 100}%`,
                      height: `${crop.h * 100}%`,
                      width: `${crop.x * 100}%`,
                    }}
                  />
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute right-0 bg-black/55"
                    style={{
                      top: `${crop.y * 100}%`,
                      height: `${crop.h * 100}%`,
                      width: `${(1 - crop.x - crop.w) * 100}%`,
                    }}
                  />

                  {/* Draggable & Resizable Crop Frame */}
                  <div
                    role="region"
                    aria-label={isKm ? "ប្រអប់កាត់រូបភាព" : "Crop area"}
                    onPointerDown={(e) => startDrag("move", e)}
                    onPointerMove={onPointerMove}
                    onPointerUp={endDrag}
                    onPointerCancel={endDrag}
                    className="absolute cursor-move border-2 border-[#0A84FF] touch-none dark:border-[#FAFAFA]"
                    style={{
                      left: `${crop.x * 100}%`,
                      top: `${crop.y * 100}%`,
                      width: `${crop.w * 100}%`,
                      height: `${crop.h * 100}%`,
                    }}
                  >
                    {/* Subtle alignment guides */}
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-x-0 top-1/2 border-t border-white/25"
                    />
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-y-0 left-1/2 border-l border-white/25"
                    />

                    {/* 4 Touch-Friendly Corner Resize Handles */}
                    {(
                      [
                        ["nw", "-top-3 -left-3 cursor-nwse-resize"],
                        ["ne", "-top-3 -right-3 cursor-nesw-resize"],
                        ["sw", "-bottom-3 -left-3 cursor-nesw-resize"],
                        ["se", "-bottom-3 -right-3 cursor-nwse-resize"],
                      ] as [DragHandle, string][]
                    ).map(([handle, posClass]) => (
                      <div
                        key={handle}
                        onPointerDown={(e) => startDrag(handle, e)}
                        onPointerMove={onPointerMove}
                        onPointerUp={endDrag}
                        onPointerCancel={endDrag}
                        className={`absolute flex h-7 w-7 items-center justify-center touch-none ${posClass}`}
                      >
                        <span className="h-3.5 w-3.5 rounded-full border-2 border-[#0A84FF] bg-[#FFFFFF] shadow dark:border-[#09090B] dark:bg-[#FAFAFA]" />
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Rotate 90° & Retake Toolbar */}
              <div className="flex items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={handleRotate90}
                  disabled={isScanning}
                  className="khmer-safe inline-flex items-center gap-1.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1.5 text-xs font-semibold text-[#0F172A] transition-colors hover:bg-[#F1F5F9] disabled:opacity-40 dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA] dark:hover:bg-[#222226]"
                >
                  <svg
                    className="h-3.5 w-3.5"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" />
                    <path d="M21 3v5h-5" />
                  </svg>
                  <span>{isKm ? "បង្វិល 90°" : "Rotate 90°"}</span>
                </button>

                <button
                  type="button"
                  onClick={resetState}
                  disabled={isScanning}
                  className="khmer-safe inline-flex items-center gap-1.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1.5 text-xs font-semibold text-[#64748B] transition-colors hover:text-[#0F172A] disabled:opacity-40 dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#A1A1AA] dark:hover:text-[#FAFAFA]"
                >
                  <span>{isKm ? "ថតឡើងវិញ" : "Retake"}</span>
                </button>
              </div>

              {scanError && (
                <p className="khmer-safe rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs font-medium text-[#DC2626] dark:border-[#3F2024] dark:bg-[#26181A] dark:text-[#F87171]">
                  {scanError}
                </p>
              )}

              {/* Primary Scan Expression Button */}
              <button
                type="button"
                disabled={isScanning}
                onClick={() => void handleScanCrop()}
                className="khmer-safe flex w-full items-center justify-center gap-2 rounded-2xl bg-[#0A84FF] px-4 py-3 text-sm font-bold text-[#FFFFFF] transition-colors hover:bg-[#0070E0] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-70 dark:bg-[#F4F4F5] dark:text-[#09090B] dark:hover:bg-[#FFFFFF]"
              >
                {isScanning ? (
                  <>
                    <span
                      aria-hidden="true"
                      className="h-4 w-4 animate-spin rounded-full border-2 border-[#FFFFFF]/35 border-t-[#FFFFFF] dark:border-[#09090B]/30 dark:border-t-[#09090B]"
                    />
                    <span>{isKm ? "កំពុងស្កេន..." : "Scanning..."}</span>
                  </>
                ) : (
                  <span>{isKm ? "ស្កេនលំហាត់" : "Scan Expression"}</span>
                )}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
