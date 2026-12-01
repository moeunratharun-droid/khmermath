"""
Trigonometric Equations Classifier — KhmerMath (Batch 4 — MoEYS Grade 11–12)

Implements `BaseSolver` for Trigonometric Equations (`domain = "trig_eq"`),
independently verified by `verify_trig_eq_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_trig_eq_latex, parse_trig_eq_latex
from app.core.verifier import verify_trig_eq_solution
from app.solvers.base import BaseSolver
from app.solvers.trig_eq.trig_eq_solver import TrigEqSolver
from app.templates import khmer_phrases as kp


class TrigEqClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Trigonometric Equations."""

    domain = "trig_eq"

    def __init__(self) -> None:
        self._solver = TrigEqSolver()

    def can_solve(self, latex: str) -> bool:
        return is_trig_eq_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_trig_eq_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_TRIG_EQ_KM,
                unsupported_reason_en=kp.UNSUPPORTED_TRIG_EQ_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_TRIG_EQ_KM,
                unsupported_reason_en=kp.UNSUPPORTED_TRIG_EQ_EN,
            )

        if verify_trig_eq_solution(parsed, draft):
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
