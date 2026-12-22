"""
Dedicated Grade 12 Conics (`កោនិក`) API Routes:
  - `POST /api/conics/solve`
  - `POST /api/conics/scan`

Matches existing `/api/vectors/*` and `/api/function-study` FastAPI router conventions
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
from app.services.conics_ocr_service import scan_conic_problem_from_image
from app.services.ocr_service import OcrServiceError
from app.solvers.conics.conics_solver import (
    ConicInputError,
    construct_conic_request,
    solve_conics_request,
)
from app.solvers.conics.schemas import (
    ConicConstructRequest,
    ConicScanRequest,
    ConicScanResponse,
    ConicSolveRequest,
    ConicSolveResponse,
)

router = APIRouter(prefix="/api/conics", tags=["conics"])

CONICS_SCAN_RATE_LIMIT_MAX_REQUESTS = 10
CONICS_SCAN_RATE_LIMIT_WINDOW_SECONDS = 60.0

_conics_scan_rate_limiter = _SlidingWindowRateLimiter(
    max_requests=CONICS_SCAN_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=CONICS_SCAN_RATE_LIMIT_WINDOW_SECONDS,
)


def reset_conics_scan_rate_limiter() -> None:
    """Reset the Conics scan rate limiter (used by automated tests)."""
    _conics_scan_rate_limiter.reset()


@router.post("/solve", response_model=ConicSolveResponse)
def solve_conics(request: ConicSolveRequest):
    """Solve a Grade 12 Conics problem (Equation or Conditions Mode) via SymPy."""
    try:
        return solve_conics_request(request)
    except ConicInputError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "verified": False,
                "parameters": {},
                "blocks": [],
                "graph": None,
                "message_km": exc.message_km,
                "message_en": exc.message_en,
            },
        )


@router.post("/construct", response_model=ConicSolveResponse)
def construct_conic(request: ConicConstructRequest):
    """Derive a Grade 12 Conic equation & properties from geometric conditions via SymPy."""
    try:
        return construct_conic_request(request)
    except ConicInputError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "verified": False,
                "parameters": {},
                "blocks": [],
                "graph": None,
                "message_km": exc.message_km,
                "message_en": exc.message_en,
            },
        )


@router.post("/scan", response_model=ConicScanResponse)
async def scan_conic_problem(payload: ConicScanRequest, request: Request):
    """Read-only Gemini Vision OCR for photographed Grade 12 Conics problems."""
    client_ip = _extract_client_ip(request)
    if not _conics_scan_rate_limiter.allow(client_ip):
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
        return await scan_conic_problem_from_image(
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
