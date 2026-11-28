"""
Complex Numbers Classifier — KhmerMath (Topic #16 — MoEYS Grade 12 BacII)

Implements `BaseSolver` for Complex Numbers (`domain = "complex_nums"`),
verified independently by `verify_complex_solution()`.
"""

from app.core.models import SolveResponse
from app.core.parser import is_complex_latex, parse_complex_latex
from app.core.verifier import verify_complex_solution
from app.solvers.base import BaseSolver
from app.solvers.complex_nums.complex_solver import ComplexSolver
from app.templates import khmer_phrases as kp


class ComplexNumbersClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 Complex Numbers."""

    domain = "complex_nums"

    def __init__(self) -> None:
        self._solver = ComplexSolver()

    def can_solve(self, latex: str) -> bool:
        return is_complex_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_complex_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_COMPLEX_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_COMPLEX_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_COMPLEX_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_COMPLEX_FORM_EN,
            )

        if verify_complex_solution(parsed, draft):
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
