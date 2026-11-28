"""
Radical Limits at Infinity Solver (∞ - ∞ and ∞/∞ — Classic BacII Forms) — KhmerMath

Supports two classic Cambodian BacII exam limit families as `x -> +∞` or `x -> -∞`:
  1. Conjugate / Factoring form: `lim_{x -> ±∞} (√(ax² + bx + c) + dx + e)`
     - When `√a * sign(x) + d = 0` (indeterminate ∞ - ∞): multiply & divide by conjugate,
       factor `√(x²) = |x| = ±x`, cancel `x`, and evaluate.
     - When `√a * sign(x) + d ≠ 0`: factor out `x` using `√(x²) = |x| = ±x` and evaluate to ±∞.
  2. Radical quotient form: `lim_{x -> ±∞} √(ax² + bx + c) / (dx + e)`
     - Explicitly shows `√(x²) = |x|`, converting `|x| = x` for `x -> +∞`
       and `|x| = -x` for `x -> -∞`.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _extract_quadratic_sqrt(
    expr: sp.Expr, x: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]]:
    """
    If `expr` is `sqrt(a*x^2 + b*x + c)` with `a > 0`,
    return `(radicand, a, b, c)`.
    """
    if not (isinstance(expr, sp.Pow) and expr.exp == sp.Rational(1, 2)):
        return None
    radicand = sp.expand(expr.base)
    try:
        poly = sp.Poly(radicand, x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 2:
        return None
    a, b, c = [sp.simplify(k) for k in poly.all_coeffs()]
    if not (a.is_real and b.is_real and c.is_real and bool(a > 0)):
        return None
    return radicand, a, b, c


def _extract_linear_poly(expr: sp.Expr, x: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """If `expr` is `d*x + e` with `d != 0`, return `(d, e)`."""
    try:
        poly = sp.Poly(sp.expand(expr), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 1:
        return None
    d, e = [sp.simplify(k) for k in poly.all_coeffs()]
    if not (d.is_real and e.is_real and d != 0):
        return None
    return d, e


class InfinityRadSolver:
    """Sub-solver for BacII radical limits at +∞ and -∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.point not in (sp.oo, -sp.oo):
            return None

        # Form 1: Radical quotient `sqrt(ax^2 + bx + c) / (dx + e)`
        quotient_draft = self._try_radical_quotient(parsed)
        if quotient_draft is not None:
            return quotient_draft

        # Form 2: `sqrt(ax^2 + bx + c) + dx + e` (conjugate or factor-out-x)
        return self._try_radical_difference(parsed)

    def _try_radical_quotient(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        quad_info = _extract_quadratic_sqrt(num, x)
        lin_info = _extract_linear_poly(den, x)
        if quad_info is None or lin_info is None:
            return None

        radicand, a, b, c = quad_info
        d, e = lin_info

        is_pos = parsed.point is sp.oo
        sign_val = sp.Integer(1) if is_pos else sp.Integer(-1)
        var_latex = sp.latex(x)
        inf_latex = r"+\infty" if is_pos else r"-\infty"
        inf_text = "+∞" if is_pos else "-∞"

        rad_inner = sp.expand(radicand / x**2)
        den_inner = sp.expand(den / x)

        step2_expr = (sp.Abs(x) * sp.sqrt(rad_inner)) / (x * den_inner)
        step3_expr = (sign_val * sp.sqrt(rad_inner)) / den_inner

        answer = sp.simplify((sign_val * sp.sqrt(a)) / d)
        answer_latex = sp.latex(answer)

        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        step2_latex = (
            f"\\frac{{|{var_latex}|\\sqrt{{{sp.latex(rad_inner)}}}}}"
            f"{{{var_latex}\\left({sp.latex(den_inner)}\\right)}}"
        )
        sign_prefix = "" if is_pos else "-"
        step3_latex = (
            f"\\frac{{{sign_prefix}\\sqrt{{{sp.latex(rad_inner)}}}}}"
            f"{{{sp.latex(den_inner)}}}"
        )

        exp1_km, exp1_en = kp.infinity_rat_step1_explanation(var_latex, inf_text)
        exp2_km, exp2_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp3_km, exp3_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp4_km, exp4_en = kp.infinity_rad_eval_explanation(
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
                    formal_latex=f"= \\frac{{{sign_prefix}\\sqrt{{{sp.latex(a)}}}}}{{{sp.latex(d)}}} = {answer_latex}"
                    if f"\\frac{{{sign_prefix}\\sqrt{{{sp.latex(a)}}}}}{{{sp.latex(d)}}}" != answer_latex
                    else f"= {answer_latex}",
                    explanation_km=exp4_km,
                    explanation_en=exp4_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            ),
        ]

        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=(
                f"\\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex} = {answer_latex}"
            ),
            allow_infinity=True,
        )

    def _try_radical_difference(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        expr = parsed.expr

        # Must be a sum containing exactly one quadratic sqrt term + polynomial remainder
        terms = list(sp.Add.make_args(expr))
        sqrt_terms = [t for t in terms if _extract_quadratic_sqrt(t, x) is not None]
        if len(sqrt_terms) != 1:
            return None

        sqrt_term = sqrt_terms[0]
        quad_info = _extract_quadratic_sqrt(sqrt_term, x)
        if quad_info is None:
            return None
        radicand, a, b, c = quad_info

        remainder = sp.expand(expr - sqrt_term)
        lin_info = _extract_linear_poly(remainder, x)
        if lin_info is None:
            return None
        d, e = lin_info

        is_pos = parsed.point is sp.oo
        sign_val = sp.Integer(1) if is_pos else sp.Integer(-1)
        var_latex = sp.latex(x)
        inf_latex = r"+\infty" if is_pos else r"-\infty"
        inf_text = "+∞" if is_pos else "-∞"
        expr_latex = sp.latex(expr)
        rad_inner = sp.expand(radicand / x**2)

        # Check if leading terms cancel: sqrt(a) * sign_val + d == 0 -> ∞ - ∞ conjugate!
        leading_sum = sp.simplify(sp.sqrt(a) * sign_val + d)
        if leading_sum == 0:
            # Conjugate: (sqrt(rad) + remainder) * (sqrt(rad) - remainder) / (sqrt(rad) - remainder)
            conj = sqrt_term - remainder
            num_expanded = sp.expand(radicand - remainder**2)
            # Since a == d^2, num_expanded is linear: (b - 2de)x + (c - e^2)
            num_over_x = sp.expand(num_expanded / x)
            rem_over_x = sp.expand(remainder / x)

            step2_expr = num_expanded / conj
            # Divide top & bottom by x (using sqrt(x^2) = |x| = sign_val * x)
            den_over_x = sign_val * sp.sqrt(rad_inner) - rem_over_x
            step3_expr = num_over_x / den_over_x

            den_limit = sp.simplify(sign_val * sp.sqrt(a) - d)
            if den_limit == 0:
                return None
            num_limit = sp.simplify(b - 2 * d * e)
            answer = sp.simplify(num_limit / den_limit)
            answer_latex = sp.latex(answer)

            exp1_km, exp1_en = kp.infinity_rad_conj_step1_explanation(var_latex, inf_text)
            exp2_km, exp2_en = kp.infinity_rad_conj_step2_explanation()
            exp3_km, exp3_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
            exp4_km, exp4_en = kp.infinity_rad_eval_explanation(
                var_latex, inf_text, answer_latex
            )

            sign_prefix = "" if is_pos else "-"
            step3_den_latex = (
                f"{sign_prefix}\\sqrt{{{sp.latex(rad_inner)}}} - \\left({sp.latex(rem_over_x)}\\right)"
                if isinstance(rem_over_x, sp.Add)
                else f"{sign_prefix}\\sqrt{{{sp.latex(rad_inner)}}} - ({sp.latex(rem_over_x)})"
            )

            steps: list[DraftStep] = [
                DraftStep(
                    step=SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_LET,
                        formal_latex=(
                            f"L = \\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right)"
                            f"{kp.FORMAL_INDETERMINATE_INF_MINUS_INF_LATEX}"
                        ),
                        explanation_km=exp1_km,
                        explanation_en=exp1_en,
                    ),
                    sympy_expr=expr,
                    check_kind="symbolic",
                ),
                DraftStep(
                    step=SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="",
                        formal_latex=(
                            f"= \\lim_{{{var_latex} \\to {inf_latex}}} "
                            f"\\frac{{{sp.latex(num_expanded)}}}{{{sp.latex(conj)}}}"
                        ),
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
                        formal_latex=(
                            f"= \\lim_{{{var_latex} \\to {inf_latex}}} "
                            f"\\frac{{{sp.latex(num_over_x)}}}{{{step3_den_latex}}}"
                        ),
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
                        formal_latex=f"= {answer_latex}",
                        explanation_km=exp4_km,
                        explanation_en=exp4_en,
                    ),
                    sympy_expr=answer,
                    check_kind="evaluated",
                ),
            ]

            return SolverDraft(
                steps=steps,
                final_sympy_expr=answer,
                final_answer_latex=(
                    f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right) = {answer_latex}"
                ),
                allow_infinity=True,
            )

        # Case A2: a != d^2 (or non-canceling signs) -> factor out x using |x| = ±x
        rem_over_x = sp.expand(remainder / x)
        step2_expr = sp.Abs(x) * sp.sqrt(rad_inner) + x * rem_over_x
        step3_expr = x * (sign_val * sp.sqrt(rad_inner) + rem_over_x)

        coeff_limit = sp.simplify(sign_val * sp.sqrt(a) + d)
        final_sign = (1 if bool(coeff_limit > 0) else -1) * (1 if is_pos else -1)
        answer = sp.oo if final_sign > 0 else -sp.oo
        answer_latex = r"+\infty" if answer is sp.oo else r"-\infty"

        exp1_km, exp1_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp2_km, exp2_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp3_km, exp3_en = kp.infinity_rad_eval_explanation(
            var_latex, inf_text, answer_latex
        )

        sign_prefix = "" if is_pos else "-"
        steps = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"L = \\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right)",
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"= \\lim_{{{var_latex} \\to {inf_latex}}} "
                        f"\\left(|{var_latex}|\\sqrt{{{sp.latex(rad_inner)}}} + {sp.latex(remainder)}\\right)"
                    ),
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
                    formal_latex=(
                        f"= \\lim_{{{var_latex} \\to {inf_latex}}} "
                        f"{var_latex}\\left({sign_prefix}\\sqrt{{{sp.latex(rad_inner)}}} + {sp.latex(rem_over_x)}\\right)"
                    ),
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=step3_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    formal_latex=f"= {answer_latex}",
                    explanation_km=exp3_km,
                    explanation_en=exp3_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            ),
        ]

        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=(
                f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right) = {answer_latex}"
            ),
            allow_infinity=True,
        )
