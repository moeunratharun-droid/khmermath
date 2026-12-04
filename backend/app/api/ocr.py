"""
Camera Scan OCR API Route (`POST /api/ocr`) — KhmerMath

Accepts a base64-encoded cropped photo of a math expression, enforces a
lightweight per-IP sliding-window rate limit (15 requests / 60 seconds), and
returns clean sanitized LaTeX for MathLive review.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Literal, Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services.ocr_service import (
    MSG_NO_MATH_EN,
    MSG_NO_MATH_KM,
    OcrServiceError,
    extract_latex_from_image,
)

router = APIRouter(prefix="/api", tags=["ocr"])

# ---------------------------------------------------------------------------
# Lightweight Per-IP Sliding-Window Rate Limiter (15 req / 60s)
# ---------------------------------------------------------------------------
OCR_RATE_LIMIT_MAX_REQUESTS = 15
OCR_RATE_LIMIT_WINDOW_SECONDS = 60.0

# TODO: Needs MoEYS verification (UI rate-limit message)
MSG_RATE_LIMIT_KM = "អ្នកបានស្កេនញឹកញាប់ពេក សូមរង់ចាំបន្តិចមុននឹងសាកល្បងម្តងទៀត"
MSG_RATE_LIMIT_EN = "Too many scans. Please wait a moment and try again."


class _SlidingWindowRateLimiter:
    """In-memory thread-safe per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def allow(self, client_ip: str, now: Optional[float] = None) -> bool:
        timestamp = time.monotonic() if now is None else now
        cutoff = timestamp - self._window_seconds

        with self._lock:
            bucket = self._hits.get(client_ip)
            if bucket is None:
                bucket = deque()
                self._hits[client_ip] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                return False

            bucket.append(timestamp)

            # Opportunistically clean empty IP keys if map grows large
            if len(self._hits) > 512:
                stale_keys = [
                    ip
                    for ip, q in self._hits.items()
                    if not q or q[-1] <= cutoff
                ]
                for ip in stale_keys:
                    del self._hits[ip]

            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_ocr_rate_limiter = _SlidingWindowRateLimiter(
    max_requests=OCR_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=OCR_RATE_LIMIT_WINDOW_SECONDS,
)


def reset_ocr_rate_limiter() -> None:
    """Reset the in-memory OCR rate limiter (used by automated tests)."""
    _ocr_rate_limiter.reset()


def _extract_client_ip(request: Request) -> str:
    """Respect Vercel/proxy `X-Forwarded-For` header, falling back to socket IP."""
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


# ---------------------------------------------------------------------------
# Request / Response Schemas
# ---------------------------------------------------------------------------
class OcrRequest(BaseModel):
    """JSON body sent to `POST /api/ocr`."""

    image_base64: str = Field(..., description="Base64-encoded image bytes.")
    mime_type: str = Field(
        default="image/jpeg",
        description="Image MIME type (image/jpeg, image/png, image/webp).",
    )


class OcrSuccessResponse(BaseModel):
    """Successful OCR response (either extracted LaTeX or clean no_math)."""

    status: Literal["ok", "no_math"]
    latex: str
    confidence: Optional[Literal["high", "medium", "low"]] = None
    message_km: Optional[str] = None
    message_en: Optional[str] = None


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@router.post("/ocr", response_model=OcrSuccessResponse, response_model_exclude_none=True)
async def scan_math_image(payload: OcrRequest, request: Request):
    """Transcribe a cropped math image into clean LaTeX for MathLive review."""
    client_ip = _extract_client_ip(request)
    if not _ocr_rate_limiter.allow(client_ip):
        return JSONResponse(
            status_code=429,
            content={
                "status": "error",
                "message_km": MSG_RATE_LIMIT_KM,
                "message_en": MSG_RATE_LIMIT_EN,
                "detail": MSG_RATE_LIMIT_EN,
            },
        )

    try:
        result = await extract_latex_from_image(
            image_base64=payload.image_base64,
            mime_type=payload.mime_type,
        )
    except OcrServiceError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": "error",
                "message_km": exc.message_km,
                "message_en": exc.message_en,
                "detail": exc.message_en,
            },
        )

    if result.status == "no_math":
        return OcrSuccessResponse(
            status="no_math",
            latex="",
            message_km=MSG_NO_MATH_KM,
            message_en=MSG_NO_MATH_EN,
        )

    return OcrSuccessResponse(
        status="ok",
        latex=result.latex,
        confidence=result.confidence,
    )
