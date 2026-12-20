"""
Dedicated Function Study API Route (`POST /api/function-study`) — KhmerMath (Batch 6A)

Isolated from `POST /api/solve` and `POST /api/ocr` so all existing contracts
remain 100% backwards-compatible.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.solvers.function_study.engine import FunctionStudyInputError, run_function_study
from app.solvers.function_study.schemas import (
    FunctionStudyRequest,
    FunctionStudyResponse,
)

router = APIRouter(prefix="/api", tags=["function-study"])


@router.post("/function-study", response_model=FunctionStudyResponse)
def solve_function_study(request: FunctionStudyRequest):
    """Run a SymPy-verified MoEYS Grade 12 Function Study (`សិក្សាអនុគមន៍`)."""
    try:
        return run_function_study(request)
    except FunctionStudyInputError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message_km": exc.message_km,
                "message_en": exc.message_en,
                "detail": exc.message_en,
            },
        )
