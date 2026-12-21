"""
Dedicated Structured Vector API Route (`POST /api/vectors/solve`) — KhmerMath

Follows the same clean companion-endpoint pattern as `/api/function-study`,
allowing upcoming frontend Vector UIs to submit structured 2D/3D points, vectors,
and operations without fragile string building while keeping `/api/solve` intact.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.solvers.vectors_3d.mof_vector_engine import (
    VectorInputError,
    run_vector_solve,
)
from app.solvers.vectors_3d.schemas import (
    VectorSolveRequest,
    VectorSolveResponse,
)

router = APIRouter(prefix="/api/vectors", tags=["vectors"])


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
