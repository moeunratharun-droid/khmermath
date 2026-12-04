"""
Integrals Classifier — KhmerMath (Topic #19 — MoEYS Grade 12)

Implements `BaseSolver` for indefinite and definite integrals (`domain = "integrals"`):
  - Pre-simplifies removable algebraic & trig cancellations cleanly.
  - Indefinite: Basic -> Trig Identity -> u-Substitution & Rational -> Integration by Parts
    -> Term-by-Term Linearity across all sub-solvers.
  - Definite: Pre-simplify -> Pole Check -> Newton-Leibniz `[F(x)]_a^b = F(b) - F(a)`.
  - Independently verified via `verify_integral_solution()` (SymPy diff + integrate oracle).
"""

from app.core.models import SolutionStep, SolveResponse
from app.core.parser import is_integral_latex, parse_integral_latex
from app.core.verifier import verify_integral_solution
from app.solvers.base import BaseSolver, IntegralDraft
from app.solvers.integrals.basic_integrals import BasicIntegralsSolver, tex_int
from app.solvers.integrals.by_parts import ByPartsIntegralsSolver
from app.solvers.integrals.definite import (
    DefiniteIntegralsSolver,
    find_any_antiderivative,
)
from app.solvers.integrals.simplify_helpers import (
    find_trig_identity_antiderivative,
    pre_simplify_integrand,
)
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

        # Indefinite: pre-simplify removable algebraic/trig cancellations first
        working_integrand, pre_note = pre_simplify_integrand(parsed.integrand, parsed.var)

        # 1. Try existing single-method solvers first (preserves exact existing steps)
        draft: IntegralDraft | None = None
        if pre_note is None:
            for solver in self._indef_solvers:
                draft = solver.try_solve_indefinite(parsed.integrand, parsed.var)
                if draft is not None:
                    break

        # 2. Try trig-identity single term OR term-by-term linearity across all solvers
        if draft is None:
            found = (
                find_trig_identity_antiderivative(working_integrand, parsed.var)
                or find_any_antiderivative(working_integrand, parsed.var)
            )
            if found is not None:
                steps, antideriv = found
                var_tex = tex_int(parsed.var)
                if pre_note is not None:
                    km_st, en_st = kp.integral_state_explanation(is_definite=False)
                    prefixed: list[SolutionStep] = [
                        SolutionStep(
                            step_number=1,
                            formal_khmer_prefix=kp.FORMAL_WE_GET,
                            formal_latex=f"I = \\int {tex_int(parsed.integrand)} \\, d{var_tex}",
                            explanation_km=km_st,
                            explanation_en=en_st,
                        ),
                        SolutionStep(
                            step_number=2,
                            formal_khmer_prefix="",
                            is_continuation=True,
                            formal_latex=f"= \\int {tex_int(working_integrand)} \\, d{var_tex}",
                            explanation_km=pre_note[0],
                            explanation_en=pre_note[1],
                        ),
                    ]
                    next_n = 3
                    for st in steps[1:]:
                        prefixed.append(
                            SolutionStep(
                                step_number=next_n,
                                formal_khmer_prefix=st.formal_khmer_prefix,
                                formal_latex=st.formal_latex,
                                connector_km=st.connector_km,
                                connector_en=st.connector_en,
                                inline_note_km=st.inline_note_km,
                                inline_note_en=st.inline_note_en,
                                is_continuation=st.is_continuation or not st.formal_khmer_prefix,
                                explanation_km=st.explanation_km,
                                explanation_en=st.explanation_en,
                            )
                        )
                        next_n += 1
                    steps = prefixed

                draft = IntegralDraft(
                    steps=steps,
                    antiderivative_expr=antideriv,
                    final_sympy_expr=antideriv,
                    final_answer_latex=f"\\int {tex_int(parsed.integrand)} \\, d{var_tex} = {tex_int(antideriv)} + C",
                    is_definite=False,
                )

        if draft is not None:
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
