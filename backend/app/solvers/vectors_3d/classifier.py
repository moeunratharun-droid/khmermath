"""
3D & 2D Vectors / Space Geometry Classifier — KhmerMath (MoEYS Grade 12 & BacII)

Implements `BaseSolver` for Vectors & Space Geometry (`domain = "vectors_3d"`),
supporting both legacy Batch 5A space geometry (`vec3d_solver.py`, verified by
`verify_vectors_3d_solution()`) and extended MOF 2026 2D/3D vector operations
(`mof_vector_engine.py`, verified independently via `sympy.Matrix`).
"""

from app.core.models import SolveResponse
from app.core.verifier import verify_vectors_3d_solution
from app.solvers.base import BaseSolver, Vector3DDraft
from app.solvers.vectors_3d.mof_vector_engine import (
    VectorInputError,
    parse_mof_vector_query,
    run_vector_solve,
)
from app.solvers.vectors_3d.vec3d_solver import (
    Vector3DRejection,
    Vectors3DSolver,
    is_vectors_3d_latex,
    parse_vectors_3d_latex,
)
from app.templates import khmer_phrases as kp


class Vectors3DClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 2D/3D Vectors & Space Geometry."""

    domain = "vectors_3d"

    def __init__(self) -> None:
        self._solver = Vectors3DSolver()

    def can_solve(self, latex: str) -> bool:
        if is_vectors_3d_latex(latex):
            return True
        parsed_mof = parse_mof_vector_query(latex)
        return parsed_mof.request is not None or parsed_mof.error is not None

    def solve(self, latex: str) -> SolveResponse:
        # 1. Preserve 100% of existing Batch 5A 3D vector & plane geometry behavior first
        parsed = parse_vectors_3d_latex(latex)
        if parsed is not None:
            result = self._solver.try_solve(parsed)
            if isinstance(result, Vector3DRejection):
                return SolveResponse(
                    status="unsupported",
                    domain=self.domain,
                    problem_latex=latex,
                    unsupported_reason_km=result.reason_km,
                    unsupported_reason_en=result.reason_en,
                )

            if isinstance(result, Vector3DDraft):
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

        # 2. Extended MOF 2026 2D/3D Vector Engine (point-to-vector, batch queries,
        #    right-triangle proofs, collinearity, linear combinations, midpoint, etc.)
        mof_parsed = parse_mof_vector_query(latex)
        if mof_parsed.error is not None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=mof_parsed.error.message_km,
                unsupported_reason_en=mof_parsed.error.message_en,
            )

        if mof_parsed.request is not None:
            try:
                resp = run_vector_solve(mof_parsed.request)
            except VectorInputError as exc:
                return SolveResponse(
                    status="unsupported",
                    domain=self.domain,
                    problem_latex=latex,
                    unsupported_reason_km=exc.message_km,
                    unsupported_reason_en=exc.message_en,
                )

            if resp.status == "solved" and resp.verified:
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=resp.steps,
                    final_answer_latex=resp.final_answer_latex,
                )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VEC3D_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VEC3D_EN,
        )
