"""
Inequalities Classifier — KhmerMath (Topic #6 — MoEYS Grades 8–12)

Implements `BaseSolver` for linear, quadratic, and rational inequalities (`domain = "inequalities"`),
independently verified against `sympy.solveset(..., S.Reals)` in `verifier.py`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_inequality_latex, parse_inequality_latex
from app.core.verifier import verify_inequality_solution
from app.solvers.base import BaseSolver
from app.solvers.inequalities.inequality_solver import InequalitySolver
from app.templates import khmer_phrases as kp


class InequalitiesClassifier(BaseSolver):
    """Domain plugin for MoEYS Linear, Quadratic, and Rational Inequalities."""

    domain = "inequalities"

    def __init__(self) -> None:
        self._solver = InequalitySolver()

    def can_solve(self, latex: str) -> bool:
        return is_inequality_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_inequality_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_INEQUALITY_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_INEQUALITY_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_INEQUALITY_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_INEQUALITY_FORM_EN,
            )

        if verify_inequality_solution(parsed, draft):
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
