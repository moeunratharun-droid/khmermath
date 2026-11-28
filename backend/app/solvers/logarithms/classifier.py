"""
Logarithms Classifier — KhmerMath (Topic #14 — MoEYS Grade 12)

Implements `BaseSolver` for numeric log simplification, log equations,
and log inequalities (`domain = "logarithms"`), verified via SymPy.
"""

from app.core.models import SolveResponse
from app.core.parser import is_logarithm_latex, parse_logarithm_latex
from app.core.verifier import verify_logarithm_solution
from app.solvers.base import BaseSolver
from app.solvers.logarithms.log_solver import LogarithmSolver
from app.templates import khmer_phrases as kp


class LogarithmsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 Logarithms."""

    domain = "logarithms"

    def __init__(self) -> None:
        self._solver = LogarithmSolver()

    def can_solve(self, latex: str) -> bool:
        return is_logarithm_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_logarithm_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_LOG_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_LOG_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_LOG_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_LOG_FORM_EN,
            )

        if verify_logarithm_solution(parsed, draft):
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
