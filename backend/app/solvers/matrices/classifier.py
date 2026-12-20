"""
Matrices Classifier — KhmerMath (Batch 5B — MoEYS Grade 11–12 / Foundation)

Implements `BaseSolver` for Matrix Algebra (`domain = "matrices"`),
independently verified by `verify_matrix_solution()`.
"""

from app.core.models import SolveResponse
from app.core.verifier import verify_matrix_solution
from app.solvers.base import BaseSolver, MatrixDraft
from app.solvers.matrices.matrix_solver import (
    MatricesSolver,
    MatrixRejection,
    is_matrices_latex,
    parse_matrices_latex,
)
from app.templates import khmer_phrases as kp


class MatricesClassifier(BaseSolver):
    """Domain plugin for MoEYS Matrix Algebra (1×1 to 3×3)."""

    domain = "matrices"

    def __init__(self) -> None:
        self._solver = MatricesSolver()

    def can_solve(self, latex: str) -> bool:
        return is_matrices_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_matrices_latex(latex)
        if isinstance(parsed, MatrixRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=parsed.reason_km,
                unsupported_reason_en=parsed.reason_en,
            )

        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_MATRIX_KM,
                unsupported_reason_en=kp.UNSUPPORTED_MATRIX_EN,
            )

        result = self._solver.try_solve(parsed)
        if isinstance(result, MatrixRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=result.reason_km,
                unsupported_reason_en=result.reason_en,
            )

        if not isinstance(result, MatrixDraft):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_MATRIX_KM,
                unsupported_reason_en=kp.UNSUPPORTED_MATRIX_EN,
            )

        if verify_matrix_solution(result):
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
