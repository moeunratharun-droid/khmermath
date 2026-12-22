"""
Dedicated Grade 12 Complex Numbers (`ចំនួនកុំផ្លិច`) API Routes:
  - `POST /api/complex/solve`
  - `POST /api/complex/scan`

Matches existing `/api/conics/*` and `/api/vectors/*` FastAPI router conventions
and bilingual (`km`/`en`) error responses.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api.ocr import (
    MSG_RATE_LIMIT_EN,
    MSG_RATE_LIMIT_KM,
    _SlidingWindowRateLimiter,
    _extract_client_ip,
)
from app.services.complex_ocr_service import scan_complex_problem_from_image
from app.services.ocr_service import OcrServiceError
from app.solvers.complex.complex_solver import ComplexInputError, solve_complex_request
from app.solvers.complex.schemas import (
    ComplexScanRequest,
    ComplexScanResponse,
    ComplexSolveRequest,
    ComplexSolveResponse,
)

router = APIRouter(prefix="/api/complex", tags=["complex"])

COMPLEX_SCAN_RATE_LIMIT_MAX_REQUESTS = 10
COMPLEX_SCAN_RATE_LIMIT_WINDOW_SECONDS = 60.0

_complex_scan_rate_limiter = _SlidingWindowRateLimiter(
    max_requests=COMPLEX_SCAN_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=COMPLEX_SCAN_RATE_LIMIT_WINDOW_SECONDS,
)


def reset_complex_scan_rate_limiter() -> None:
    """Reset the Complex Numbers scan rate limiter (used by automated tests)."""
    _complex_scan_rate_limiter.reset()


@router.post("/solve", response_model=ComplexSolveResponse)
def solve_complex(request: ComplexSolveRequest):
    """Solve a Grade 12 Complex Numbers problem (expression, equation, or chained) via SymPy."""
    try:
        return solve_complex_request(request)
    except ComplexInputError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "input_mode": request.input_mode,
                "verified": False,
                "variables": {},
                "blocks": [],
                "argand_graph": None,
                "message_km": exc.message_km,
                "message_en": exc.message_en,
            },
        )


@router.post("/scan", response_model=ComplexScanResponse)
async def scan_complex_problem(payload: ComplexScanRequest, request: Request):
    """Read-only Gemini Vision OCR for photographed Grade 12 Complex Numbers problems."""
    client_ip = _extract_client_ip(request)
    if not _complex_scan_rate_limiter.allow(client_ip):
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
        return await scan_complex_problem_from_image(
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
