"""
Derivatives Classifier — KhmerMath

Implements `BaseSolver` for Topic #18 (MoEYS Grade 11–12 Derivatives, `domain = "derivatives"`):
  1. Detects Leibniz (`\\frac{d}{dx}(...)`, `\\frac{d}{dx}[...]`) and prime (`(...)'`) notation.
  2. Parses the target function and variable via `parse_derivative_latex()`.
  3. Generates explicit MoEYS step-by-step solutions via `DerivativeRulesSolver`.
  4. Independently verifies every step and final derivative against `sympy.diff()`
     via `verify_derivative_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_derivative_latex, parse_derivative_latex
from app.core.verifier import verify_derivative_solution
from app.solvers.base import BaseSolver
from app.solvers.derivatives.rules import DerivativeRulesSolver
from app.templates import khmer_phrases as kp


class DerivativesClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Derivatives."""

    domain = "derivatives"

    def __init__(self) -> None:
        self._rules_solver = DerivativeRulesSolver()

    def can_solve(self, latex: str) -> bool:
        return is_derivative_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_derivative_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_DERIVATIVE_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_DERIVATIVE_FORM_EN,
            )

        draft = self._rules_solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_DERIVATIVE_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_DERIVATIVE_FORM_EN,
            )

        # Mandatory independent SymPy diff() verification before returning
        if verify_derivative_solution(parsed, draft):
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
