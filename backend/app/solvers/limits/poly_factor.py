"""
0/0 Polynomial Factoring Limit Solver — KhmerMath

Handles rational limits `lim_{x -> a} P(x) / Q(x)` where:
  - `a` is finite (two-sided),
  - `P(x)` and `Q(x)` are polynomials in `x`,
  - `P(a) = 0` and `Q(a) = 0` (indeterminate `0/0` form),
  - Factoring and canceling common factors removes the `0/0` discontinuity.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _format_substituted_latex(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> str:
    """Render `expr` with `var` visibly substituted by `point`."""
    try:
        return sp.latex(expr.xreplace({var: sp.UnevaluatedExpr(point)}))
    except Exception:
        return sp.latex(expr.subs(var, point))


class PolyFactorSolver:
    """Sub-solver for 0/0 indeterminate rational limits solved by factoring."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return None

        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        # Both numerator and denominator must be polynomials in `parsed.var`
        try:
            num_poly = sp.Poly(num, parsed.var)
            den_poly = sp.Poly(den, parsed.var)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        if den_poly.degree() < 1 or num_poly.degree() < 1:
            return None

        # Verify 0/0 indeterminate form
        num_at_point = sp.simplify(num.subs(parsed.var, parsed.point))
        den_at_point = sp.simplify(den.subs(parsed.var, parsed.point))
        if num_at_point != 0 or den_at_point != 0:
            return None

        # Factor numerator & denominator, then cancel common factor(s)
        factored_num = sp.factor(num)
        factored_den = sp.factor(den)
        factored_expr = factored_num / factored_den
        simplified_expr = sp.cancel(together_expr)

        # Ensure cancellation actually removed the zero in the denominator
        _, simp_den = sp.fraction(sp.together(simplified_expr))
        if sp.simplify(simp_den.subs(parsed.var, parsed.point)) == 0:
            return None

        evaluated = sp.simplify(simplified_expr.subs(parsed.var, parsed.point))
        if (
            evaluated.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I)
            or evaluated.is_finite is not True
        ):
            return None

        var_latex = sp.latex(parsed.var)
        point_latex = sp.latex(parsed.point)
        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        factored_frac_latex = (
            f"\\frac{{{sp.latex(factored_num)}}}{{{sp.latex(factored_den)}}}"
        )

        simp_latex = sp.latex(simplified_expr)
        simp_needs_parens = isinstance(simplified_expr, sp.Add)
        simp_lim_body = f"\\left({simp_latex}\\right)" if simp_needs_parens else simp_latex

        sub_latex = _format_substituted_latex(simplified_expr, parsed.var, parsed.point)
        answer_latex = sp.latex(evaluated)

        exp1_km, exp1_en = kp.poly_factor_step1_explanation(var_latex, point_latex)
        exp2_km, exp2_en = kp.poly_factor_step2_explanation()
        exp3_km, exp3_en = kp.poly_factor_step3_explanation(var_latex, point_latex)
        exp4_km, exp4_en = kp.poly_factor_step4_explanation(
            var_latex, point_latex, answer_latex
        )

        step4_latex = (
            f"= {sub_latex} = {answer_latex}"
            if sub_latex != answer_latex
            else f"= {answer_latex}"
        )

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=(
                        f"L = \\lim_{{{var_latex} \\to {point_latex}}} {orig_frac_latex}"
                        f"{kp.FORMAL_INDETERMINATE_0_0_LATEX}"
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
                    formal_latex=(
                        f"= \\lim_{{{var_latex} \\to {point_latex}}} {factored_frac_latex}"
                    ),
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=factored_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= \\lim_{{{var_latex} \\to {point_latex}}} {simp_lim_body}",
                    explanation_km=exp3_km,
                    explanation_en=exp3_en,
                ),
                sympy_expr=simplified_expr,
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
                sympy_expr=evaluated,
                check_kind="evaluated",
            ),
        ]

        final_answer_latex = (
            f"\\lim_{{{var_latex} \\to {point_latex}}} {orig_frac_latex} = {answer_latex}"
        )

        return SolverDraft(
            steps=steps,
            final_sympy_expr=evaluated,
            final_answer_latex=final_answer_latex,
        )
