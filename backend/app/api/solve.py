"""
Solve API Route (`POST /api/solve`) — KhmerMath

Accepts a LaTeX math expression, routes it through the auto-router + SymPy
verifier, and returns a structured `SolveResponse`.
"""

from fastapi import APIRouter

from app.core.models import SolveRequest, SolveResponse
from app.core.router import route_and_solve

router = APIRouter(prefix="/api", tags=["solver"])


@router.post("/solve", response_model=SolveResponse)
def solve_problem(payload: SolveRequest) -> SolveResponse:
    """Solve a math problem in LaTeX format and return verified Khmer steps."""
    return route_and_solve(payload.latex, action=payload.action)
