"""
Dedicated Structured Vector API Routes (`POST /api/vectors/solve` & `POST /api/vectors/ocr`)

Follows the same clean companion-endpoint pattern as `/api/function-study`,
allowing the frontend Vector Workspace to submit structured 2D/3D points and
operations or scan photographed vector exercises via Gemini Vision without
touching `/api/solve`.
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
from app.services.ocr_service import OcrServiceError
from app.services.vector_ocr_service import extract_vector_problem_from_image
from app.solvers.vectors_3d.mof_vector_engine import (
    VectorInputError,
    run_vector_solve,
)
from app.solvers.vectors_3d.schemas import (
    VectorOCRRequest,
    VectorOCRResponse,
    VectorSolveRequest,
    VectorSolveResponse,
)

router = APIRouter(prefix="/api/vectors", tags=["vectors"])

VECTOR_OCR_RATE_LIMIT_MAX_REQUESTS = 10
VECTOR_OCR_RATE_LIMIT_WINDOW_SECONDS = 60.0

_vector_ocr_rate_limiter = _SlidingWindowRateLimiter(
    max_requests=VECTOR_OCR_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=VECTOR_OCR_RATE_LIMIT_WINDOW_SECONDS,
)


def reset_vector_ocr_rate_limiter() -> None:
    """Reset the Vector OCR rate limiter (used by automated tests)."""
    _vector_ocr_rate_limiter.reset()


@router.post("/solve", response_model=VectorSolveResponse)
def solve_vectors(request: VectorSolveRequest):
    """Solve structured 2D/3D Grade 12 vector operations with SymPy verification."""
    try:
        return run_vector_solve(request)
    except VectorInputError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "verified": False,
                "steps": [],
                "results": {},
                "message_km": exc.message_km,
                "message_en": exc.message_en,
            },
        )


@router.post("/ocr", response_model=VectorOCRResponse)
async def scan_vector_problem(payload: VectorOCRRequest, request: Request):
    """
    Scan a photographed Grade 12 Vector (`វ៉ិចទ័រក្នុងលំហ`) exercise via Gemini Vision
    and return validated points, tasks, and optional unsupported sub-questions.
    """
    client_ip = _extract_client_ip(request)
    if not _vector_ocr_rate_limiter.allow(client_ip):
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
        return await extract_vector_problem_from_image(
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
