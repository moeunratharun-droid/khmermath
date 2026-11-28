"""
Number Theory Classifier — KhmerMath (Topic #23 — MoEYS Grades 7–8)

Implements `BaseSolver` for Prime Factorization, GCD (PGCD), and LCM (PPCM)
(`domain = "number_theory"`), verified independently via SymPy.
"""

from app.core.models import SolveResponse
from app.core.parser import is_number_theory_latex, parse_number_theory_latex
from app.core.verifier import verify_number_theory_solution
from app.solvers.base import BaseSolver
from app.solvers.number_theory.nt_solver import NumberTheorySolver
from app.templates import khmer_phrases as kp


class NumberTheoryClassifier(BaseSolver):
    """Domain plugin for MoEYS Prime Factorization, GCD & LCM."""

    domain = "number_theory"

    def __init__(self) -> None:
        self._solver = NumberTheorySolver()

    def can_solve(self, latex: str) -> bool:
        return is_number_theory_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_number_theory_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_NT_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_NT_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_NT_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_NT_FORM_EN,
            )

        if verify_number_theory_solution(parsed, draft):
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
