"""
Rational Limits at Infinity Solver (∞/∞) — KhmerMath

Handles limits of rational functions `P(x) / Q(x)` as `x -> +∞` or `x -> -∞`
where `deg(P) >= 1` and `deg(Q) >= 1` (indeterminate form ∞/∞):
  1. State indeterminate form ∞/∞
  2. Factor out the highest power of x from numerator and denominator
  3. Simplify the powers of x
  4. Evaluate using `lim_{x -> ±∞} c / x^n = 0` (yielding finite ratio, 0, +∞, or -∞)
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _power_latex(var_latex: str, deg: int) -> str:
    """Format `x^deg` cleanly (`x` when deg == 1, `x^{deg}` otherwise)."""
    return var_latex if deg == 1 else f"{var_latex}^{{{deg}}}"


class InfinityRatSolver:
    """Sub-solver for rational ∞/∞ limits as x approaches +∞ or -∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.point not in (sp.oo, -sp.oo):
            return None

        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        try:
            num_poly = sp.Poly(num, x)
            den_poly = sp.Poly(den, x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        m = num_poly.degree()
        n = den_poly.degree()
        if m < 1 or n < 1:
            return None

        a_m = sp.simplify(num_poly.LC())
        b_n = sp.simplify(den_poly.LC())
        if a_m == 0 or b_n == 0:
            return None

        var_latex = sp.latex(x)
        inf_latex = r"+\infty" if parsed.point is sp.oo else r"-\infty"
        inf_text = "+∞" if parsed.point is sp.oo else "-∞"

        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"

        # Step 2: Factor out highest power x^m from numerator and x^n from denominator
        num_inner = sp.expand(num / x**m)
        den_inner = sp.expand(den / x**n)
        step2_expr = (x**m * num_inner) / (x**n * den_inner)
        step2_latex = (
            f"\\frac{{{_power_latex(var_latex, m)}\\left({sp.latex(num_inner)}\\right)}}"
            f"{{{_power_latex(var_latex, n)}\\left({sp.latex(den_inner)}\\right)}}"
        )

        # Step 3 & Step 4: Simplify x^m / x^n and evaluate using lim c/x^k = 0
        lead_ratio = sp.simplify(a_m / b_n)
        if m == n:
            step3_expr = num_inner / den_inner
            step3_latex = (
                f"\\frac{{{sp.latex(num_inner)}}}{{{sp.latex(den_inner)}}}"
            )
            answer = lead_ratio
            answer_latex = sp.latex(answer)
            ratio_raw_latex = f"\\frac{{{sp.latex(a_m)}}}{{{sp.latex(b_n)}}}"
            step4_latex = (
                f"= {ratio_raw_latex} = {answer_latex}"
                if ratio_raw_latex != answer_latex
                else f"= {answer_latex}"
            )
        elif m < n:
            diff_deg = n - m
            step3_expr = (1 / x**diff_deg) * (num_inner / den_inner)
            step3_latex = (
                f"\\frac{{1}}{{{_power_latex(var_latex, diff_deg)}}} \\cdot "
                f"\\frac{{{sp.latex(num_inner)}}}{{{sp.latex(den_inner)}}}"
            )
            answer = sp.Integer(0)
            answer_latex = "0"
            step4_latex = f"= 0 \\cdot \\frac{{{sp.latex(a_m)}}}{{{sp.latex(b_n)}}} = 0"
        else:
            diff_deg = m - n
            step3_expr = x**diff_deg * (num_inner / den_inner)
            step3_latex = (
                f"{_power_latex(var_latex, diff_deg)} \\cdot "
                f"\\frac{{{sp.latex(num_inner)}}}{{{sp.latex(den_inner)}}}"
            )
            if not lead_ratio.is_real:
                return None
            lead_sign = 1 if bool(lead_ratio > 0) else -1
            power_sign = 1 if (parsed.point is sp.oo or diff_deg % 2 == 0) else -1
            answer = sp.oo if (lead_sign * power_sign > 0) else -sp.oo
            answer_latex = r"+\infty" if answer is sp.oo else r"-\infty"
            step4_latex = f"= {answer_latex}"

        exp1_km, exp1_en = kp.infinity_rat_step1_explanation(var_latex, inf_text)
        exp2_km, exp2_en = kp.infinity_rat_step2_explanation(var_latex)
        exp3_km, exp3_en = kp.infinity_rat_step3_explanation(var_latex)
        exp4_km, exp4_en = kp.infinity_rat_step4_explanation(
            var_latex, inf_text, answer_latex
        )

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=(
                        f"L = \\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex}"
                        f"{kp.FORMAL_INDETERMINATE_INF_INF_LATEX}"
                    ),
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=together_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"= \\lim_{{{var_latex} \\to {inf_latex}}} {step2_latex}",
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=step2_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= \\lim_{{{var_latex} \\to {inf_latex}}} {step3_latex}",
                    explanation_km=exp3_km,
                    explanation_en=exp3_en,
                ),
                sympy_expr=step3_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    formal_latex=step4_latex,
                    explanation_km=exp4_km,
                    explanation_en=exp4_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            ),
        ]

        final_answer_latex = (
            f"\\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex} = {answer_latex}"
        )

        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=final_answer_latex,
            allow_infinity=True,
        )
