"""
Differential Equations Classifier — KhmerMath (Topic #20)

Implements `BaseSolver` for MoEYS Grade 12 linear ODEs (`domain = "diff_eq"`).
Registered BEFORE `EquationsClassifier` in `router.py` so `y'`, `y''`, `dy/dx`
equations never fall into the algebraic quadratic solver.
"""

from app.core.models import SolveResponse
from app.core.parser import is_ode_latex, parse_ode_latex
from app.core.verifier import verify_ode_solution
from app.solvers.base import BaseSolver
from app.solvers.diff_eq.ode_solver import ODESolver
from app.templates import khmer_phrases as kp


class DiffEqClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 Differential Equations."""

    domain = "diff_eq"

    def __init__(self) -> None:
        self._ode_solver = ODESolver()

    def can_solve(self, latex: str) -> bool:
        return is_ode_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_ode_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_ODE_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_ODE_FORM_EN,
            )

        draft = self._ode_solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_ODE_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_ODE_FORM_EN,
            )

        if verify_ode_solution(parsed, draft):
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
