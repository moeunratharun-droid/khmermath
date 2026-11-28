"""
Equations Classifier — KhmerMath (Topic #5 — MoEYS Grades 7–12)

Implements `BaseSolver` for single-variable MoEYS Equations:
  1. Fractional / Rational Equations (`RationalEquationSolver`, x in denominator)
  2. Linear Equations (`LinearEquationSolver`, degree <= 1)
  3. Quadratic Equations (`QuadraticDeltaSolver` — untouched)
  4. Biquadratic Equations (`BiquadraticSolver` — untouched)

Every draft is independently verified against SymPy before returning.
"""

from app.core.models import SolveResponse
from app.core.parser import is_equation_latex, parse_equation_latex
from app.core.verifier import (
    verify_biquadratic_solution,
    verify_linear_equation_solution,
    verify_quadratic_solution,
    verify_rational_equation_solution,
)
from app.solvers.base import BaseSolver
from app.solvers.equations.biquadratic import BiquadraticSolver
from app.solvers.equations.linear import LinearEquationSolver
from app.solvers.equations.quadratic import QuadraticDeltaSolver
from app.solvers.equations.rational_eq import RationalEquationSolver
from app.templates import khmer_phrases as kp


class EquationsClassifier(BaseSolver):
    """Domain plugin for MoEYS Linear, Rational, Quadratic & Biquadratic Equations."""

    domain = "equations"

    def __init__(self) -> None:
        self._rational_solver = RationalEquationSolver()
        self._linear_solver = LinearEquationSolver()
        self._quadratic_solver = QuadraticDeltaSolver()
        self._biquadratic_solver = BiquadraticSolver()

    def can_solve(self, latex: str) -> bool:
        return is_equation_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_equation_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_EQUATION_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_EQUATION_FORM_EN,
            )

        # 1. Fractional / Rational equations with variable in denominator
        rat_draft = self._rational_solver.try_solve(parsed)
        if rat_draft is not None:
            if verify_rational_equation_solution(parsed, rat_draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=rat_draft.steps,
                    final_answer_latex=rat_draft.final_answer_latex,
                )
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        # 2. Linear equations (degree <= 1)
        lin_draft = self._linear_solver.try_solve(parsed)
        if lin_draft is not None:
            if verify_linear_equation_solution(parsed, lin_draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=lin_draft.steps,
                    final_answer_latex=lin_draft.final_answer_latex,
                )
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        # 3. Quadratic equations (untouched existing solver)
        quad_draft = self._quadratic_solver.try_solve(parsed)
        if quad_draft is not None:
            if verify_quadratic_solution(parsed, quad_draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=[item.step for item in quad_draft.steps],
                    final_answer_latex=quad_draft.final_answer_latex,
                )
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        # 4. Biquadratic equations (untouched existing solver)
        biquad_draft = self._biquadratic_solver.try_solve(parsed)
        if biquad_draft is not None:
            if verify_biquadratic_solution(parsed, biquad_draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=[item.step for item in biquad_draft.steps],
                    final_answer_latex=biquad_draft.final_answer_latex,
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
            unsupported_reason_km=kp.UNSUPPORTED_EQUATION_FORM_KM,
            unsupported_reason_en=kp.UNSUPPORTED_EQUATION_FORM_EN,
        )
