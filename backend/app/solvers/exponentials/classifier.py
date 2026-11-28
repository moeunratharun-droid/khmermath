"""
Exponentials Classifier — KhmerMath (Topic #13 — MoEYS Grade 12)

Implements `BaseSolver` for exponential equations and inequalities (`domain = "exponentials"`).
Independently verified by `verify_exponential_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_exponential_latex, parse_exponential_latex
from app.core.verifier import verify_exponential_solution
from app.solvers.base import BaseSolver
from app.solvers.exponentials.exp_solver import ExponentialSolver
from app.templates import khmer_phrases as kp


class ExponentialsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 Exponential Equations & Inequalities."""

    domain = "exponentials"

    def __init__(self) -> None:
        self._solver = ExponentialSolver()

    def can_solve(self, latex: str) -> bool:
        return is_exponential_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_exponential_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_EXP_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_EXP_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_EXP_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_EXP_FORM_EN,
            )

        if verify_exponential_solution(parsed, draft):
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
