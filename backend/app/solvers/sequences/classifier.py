"""
Sequences & Finite Sums Classifier — KhmerMath (Batch 4 — MoEYS Grade 11–12)

Implements `BaseSolver` for Sequences & Finite Sums (`domain = "sequences"`),
independently verified by `verify_sequence_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_sequence_latex, parse_sequence_latex
from app.core.verifier import verify_sequence_solution
from app.solvers.base import BaseSolver
from app.solvers.sequences.seq_solver import SequenceSolver
from app.templates import khmer_phrases as kp


class SequencesClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Sequences & Finite Sigma Sums."""

    domain = "sequences"

    def __init__(self) -> None:
        self._solver = SequenceSolver()

    def can_solve(self, latex: str) -> bool:
        return is_sequence_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_sequence_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_SEQUENCE_KM,
                unsupported_reason_en=kp.UNSUPPORTED_SEQUENCE_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_SEQUENCE_KM,
                unsupported_reason_en=kp.UNSUPPORTED_SEQUENCE_EN,
            )

        if verify_sequence_solution(parsed, draft):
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
