"""
Integrals Classifier — KhmerMath (Topic #19 — MoEYS Grade 12)

Implements `BaseSolver` for indefinite and definite integrals (`domain = "integrals"`):
  - Indefinite: Basic -> u-Substitution -> Integration by Parts
  - Definite: Newton-Leibniz `[F(x)]_a^b = F(b) - F(a)` (rejecting improper/discontinuous integrals)
  - Independently verified via `verify_integral_solution()` (SymPy diff + integrate oracle).
"""

from app.core.models import SolveResponse
from app.core.parser import is_integral_latex, parse_integral_latex
from app.core.verifier import verify_integral_solution
from app.solvers.base import BaseSolver
from app.solvers.integrals.basic_integrals import BasicIntegralsSolver
from app.solvers.integrals.by_parts import ByPartsIntegralsSolver
from app.solvers.integrals.definite import DefiniteIntegralsSolver
from app.solvers.integrals.substitution import SubstitutionIntegralsSolver
from app.templates import khmer_phrases as kp


class IntegralsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 12 Integrals."""

    domain = "integrals"

    def __init__(self) -> None:
        self._indef_solvers = [
            BasicIntegralsSolver(),
            SubstitutionIntegralsSolver(),
            ByPartsIntegralsSolver(),
        ]
        self._definite_solver = DefiniteIntegralsSolver()

    def can_solve(self, latex: str) -> bool:
        return is_integral_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_integral_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_INTEGRAL_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_INTEGRAL_FORM_EN,
            )

        if parsed.lower is not None and parsed.upper is not None:
            draft = self._definite_solver.try_solve_definite(parsed)
            if draft is not None and verify_integral_solution(parsed, draft):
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
                unsupported_reason_km=kp.UNSUPPORTED_INTEGRAL_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_INTEGRAL_FORM_EN,
            )

        for solver in self._indef_solvers:
            draft = solver.try_solve_indefinite(parsed.integrand, parsed.var)
            if draft is None:
                continue
            if verify_integral_solution(parsed, draft):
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

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_INTEGRAL_FORM_KM,
            unsupported_reason_en=kp.UNSUPPORTED_INTEGRAL_FORM_EN,
        )
