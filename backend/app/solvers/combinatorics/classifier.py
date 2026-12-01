"""
Combinatorics Classifier — KhmerMath (Batch 4 — MoEYS Grade 11–12 & BacII)

Implements `BaseSolver` for Combinatorics (`domain = "combinatorics"`),
independently verified by `verify_combinatorics_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_combinatorics_latex, parse_combinatorics_latex
from app.core.verifier import verify_combinatorics_solution
from app.solvers.base import BaseSolver
from app.solvers.combinatorics.comb_solver import CombinatoricsSolver
from app.templates import khmer_phrases as kp


class CombinatoricsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Combinatorics."""

    domain = "combinatorics"

    def __init__(self) -> None:
        self._solver = CombinatoricsSolver()

    def can_solve(self, latex: str) -> bool:
        return is_combinatorics_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_combinatorics_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_COMBINATORICS_KM,
                unsupported_reason_en=kp.UNSUPPORTED_COMBINATORICS_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_COMBINATORICS_KM,
                unsupported_reason_en=kp.UNSUPPORTED_COMBINATORICS_EN,
            )

        if verify_combinatorics_solution(parsed, draft):
            return SolveResponse(
                status="solved",
                domain=self.domain,
                problem_latex=latex,
                steps=draft.steps,
                final_answer_latex=draft.final_answer_latex,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
