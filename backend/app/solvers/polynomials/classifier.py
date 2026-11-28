"""
Polynomials Classifier — KhmerMath (Topic #4 — MoEYS Grades 7–9)

Implements `BaseSolver` for standalone single-variable polynomials and
rational polynomial fractions (`domain = "polynomials"`).
Independently verified by `verify_polynomial_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_polynomial_latex, parse_polynomial_latex
from app.core.verifier import verify_polynomial_solution
from app.solvers.base import BaseSolver
from app.solvers.polynomials.poly_solver import PolynomialSolver
from app.templates import khmer_phrases as kp


class PolynomialsClassifier(BaseSolver):
    """Domain plugin for MoEYS Polynomials (Expand, Factor, Rational Simplify)."""

    domain = "polynomials"

    def __init__(self) -> None:
        self._solver = PolynomialSolver()

    def can_solve(self, latex: str) -> bool:
        return is_polynomial_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_polynomial_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_POLY_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_POLY_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_POLY_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_POLY_FORM_EN,
            )

        if verify_polynomial_solution(parsed, draft):
            return SolveResponse(
                status="solved",
                domain=self.domain,
                problem_latex=latex,
                steps=[item.step for item in draft.steps],
                final_answer_latex=draft.final_answer_latex,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
