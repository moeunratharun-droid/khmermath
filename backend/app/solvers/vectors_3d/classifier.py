"""
3D Vectors & Space Geometry Classifier — KhmerMath (Batch 5A — MoEYS Grade 12 & BacII)

Implements `BaseSolver` for 3D Vectors & Space Geometry (`domain = "vectors_3d"`),
independently verified by `verify_vectors_3d_solution()`.
"""

from app.core.models import SolveResponse
from app.core.verifier import verify_vectors_3d_solution
from app.solvers.base import BaseSolver, Vector3DDraft
from app.solvers.vectors_3d.vec3d_solver import (
    Vector3DRejection,
    Vectors3DSolver,
    is_vectors_3d_latex,
    parse_vectors_3d_latex,
)
from app.templates import khmer_phrases as kp


class Vectors3DClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 3D Vectors & Space Geometry."""

    domain = "vectors_3d"

    def __init__(self) -> None:
        self._solver = Vectors3DSolver()

    def can_solve(self, latex: str) -> bool:
        return is_vectors_3d_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_vectors_3d_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VEC3D_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VEC3D_EN,
            )

        result = self._solver.try_solve(parsed)
        if isinstance(result, Vector3DRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=result.reason_km,
                unsupported_reason_en=result.reason_en,
            )

        if not isinstance(result, Vector3DDraft):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VEC3D_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VEC3D_EN,
            )

        if verify_vectors_3d_solution(result):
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
