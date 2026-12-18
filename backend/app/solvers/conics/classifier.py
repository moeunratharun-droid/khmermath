"""
Conic Sections Classifier — KhmerMath (Batch 5A — MoEYS Grade 12 & BacII)

Implements `BaseSolver` for Conic Sections (`domain = "conics"`),
independently verified by `verify_conic_solution()`.
"""

from app.core.models import SolveResponse
from app.core.verifier import verify_conic_solution
from app.solvers.base import BaseSolver, ConicDraft
from app.solvers.conics.conic_solver import (
    ConicRejection,
    ConicSolver,
    is_conic_latex,
    parse_conic_latex,
)
from app.templates import khmer_phrases as kp


class ConicsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 axis-aligned Conic Sections."""

    domain = "conics"

    def __init__(self) -> None:
        self._solver = ConicSolver()

    def can_solve(self, latex: str) -> bool:
        return is_conic_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_conic_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_CONIC_KM,
                unsupported_reason_en=kp.UNSUPPORTED_CONIC_EN,
            )

        result = self._solver.try_solve(parsed)
        if isinstance(result, ConicRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=result.reason_km,
                unsupported_reason_en=result.reason_en,
            )

        if not isinstance(result, ConicDraft):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_CONIC_KM,
                unsupported_reason_en=kp.UNSUPPORTED_CONIC_EN,
            )

        if verify_conic_solution(result):
            return SolveResponse(
                status="solved",
                domain=self.domain,
                problem_latex=latex,
                steps=result.steps,
                final_answer_latex=result.final_answer_latex,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
