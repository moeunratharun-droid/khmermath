"""
Formula Probability Classifier — KhmerMath (Batch 5B — MoEYS Grade 11–12 & BacII)

Implements `BaseSolver` for Formula Probability (`domain = "probability"`),
independently verified by `verify_probability_solution()`.
"""

from app.core.models import SolveResponse
from app.core.verifier import verify_probability_solution
from app.solvers.base import BaseSolver, ProbabilityDraft
from app.solvers.probability.prob_solver import (
    ProbabilityRejection,
    ProbabilitySolver,
    is_probability_latex,
    parse_probability_latex,
)
from app.templates import khmer_phrases as kp


class ProbabilityClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Formula Probability."""

    domain = "probability"

    def __init__(self) -> None:
        self._solver = ProbabilitySolver()

    def can_solve(self, latex: str) -> bool:
        return is_probability_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_probability_latex(latex)
        if isinstance(parsed, ProbabilityRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=parsed.reason_km,
                unsupported_reason_en=parsed.reason_en,
            )

        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PROBABILITY_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PROBABILITY_EN,
            )

        result = self._solver.try_solve(parsed)
        if isinstance(result, ProbabilityRejection):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=result.reason_km,
                unsupported_reason_en=result.reason_en,
            )

        if not isinstance(result, ProbabilityDraft):
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PROBABILITY_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PROBABILITY_EN,
            )

        if verify_probability_solution(result):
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
