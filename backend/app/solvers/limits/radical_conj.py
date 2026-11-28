"""
Radical Conjugate Limit Solver (0/0 — Square Roots & Cube Roots) — KhmerMath

Handles indeterminate `0/0` two-sided finite limits containing:
  - Square root binomials (`√A ± B`, `√A ± √B`) via `(a - b)(a + b) = a² - b²`
  - Cube root binomials (`∛A ± B`, `∛A ± ∛B`) via `(a - b)(a² + ab + b²) = a³ - b³`

Formal MoEYS exam steps:
  1. State the limit and identify indeterminate form 0/0
  2. Multiply numerator and denominator by the conjugate
  3. Apply difference of squares or cubes identity to clear the radical
  4. Cancel the common factor (x - a)
  5. Substitute x = a to obtain the final answer
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _has_root_power(expr: sp.Expr, denom: int) -> bool:
    """Return True if `expr` contains a radical `Pow(_, 1/denom)`."""
    target = sp.Rational(1, denom)
    return any(
        isinstance(node, sp.Pow) and node.exp == target
        for node in sp.preorder_traversal(expr)
    )


def _has_any_radical(expr: sp.Expr) -> bool:
    """Return True if `expr` contains square or cube roots."""
    return _has_root_power(expr, 2) or _has_root_power(expr, 3)


def _split_radical_binomial(
    expr: sp.Expr,
) -> Optional[tuple[int, sp.Expr, sp.Expr, sp.Expr, sp.Expr]]:
    """
    If `expr` is a 2-term sum `A + B` containing square roots or cube roots,
    return `(root_order, A, B, conjugate, rationalized_poly)`.
    """
    terms = sp.Add.make_args(expr)
    if len(terms) != 2:
        return None

    t1, t2 = terms[0], terms[1]
    has_sq = _has_root_power(t1, 2) or _has_root_power(t2, 2)
    has_cb = _has_root_power(t1, 3) or _has_root_power(t2, 3)

    if has_sq and has_cb:
        return None
    if not (has_sq or has_cb):
        return None

    root_order = 2 if has_sq else 3

    # Place the radical (or positive) term first for clean exam notation
    if _has_root_power(t2, root_order) and not _has_root_power(t1, root_order):
        t1, t2 = t2, t1
    elif t1.could_extract_minus_sign() and not t2.could_extract_minus_sign():
        t1, t2 = t2, t1

    if root_order == 2:
        conjugate = t1 - t2
        rationalized = sp.expand(t1**2 - t2**2)
    else:
        # (t1 + t2)(t1^2 - t1*t2 + t2^2) = t1^3 + t2^3
        conjugate = t1**2 - t1 * t2 + t2**2
        rationalized = sp.expand(t1**3 + t2**3)

    if _has_any_radical(rationalized):
        return None

    return root_order, t1, t2, conjugate, rationalized


def _format_substituted_latex(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> str:
    """Render `expr` with `var` visibly substituted by `point`."""
    try:
        return sp.latex(expr.xreplace({var: sp.UnevaluatedExpr(point)}))
    except Exception:
        return sp.latex(expr.subs(var, point))


def _wrap_factor_latex(expr: sp.Expr) -> str:
    """Wrap additive expressions in parentheses when shown as a product factor."""
    tex = sp.latex(expr)
    if isinstance(expr, sp.Add):
        return f"\\left({tex}\\right)"
    return tex


class RadicalConjSolver:
    """Sub-solver for 0/0 limits resolved by multiplying by a square/cube root conjugate."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return None

        x = parsed.var
        a = parsed.point
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        # Must be 0/0 indeterminate form
        try:
            if sp.simplify(num.subs(x, a)) != 0 or sp.simplify(den.subs(x, a)) != 0:
                return None
        except Exception:
            return None

        num_split = _split_radical_binomial(num)
        den_split = _split_radical_binomial(den)

        if num_split is not None and not _has_any_radical(den):
            return self._solve_with_radical_side(
                parsed, together_expr, num, den, num_split, radical_in_num=True
            )
        if den_split is not None and not _has_any_radical(num):
            return self._solve_with_radical_side(
                parsed, together_expr, num, den, den_split, radical_in_num=False
            )

        return None

    def _solve_with_radical_side(
        self,
        parsed: ParsedLimit,
        together_expr: sp.Expr,
        num: sp.Expr,
        den: sp.Expr,
        split: tuple[int, sp.Expr, sp.Expr, sp.Expr, sp.Expr],
        radical_in_num: bool,
    ) -> Optional[SolverDraft]:
        x = parsed.var
        a = parsed.point
        root_order, _a_term, _b_term, conj, rationalized_poly = split

        # Conjugate must not vanish at x = a
        try:
            conj_at_a = sp.simplify(conj.subs(x, a))
            if conj_at_a == 0 or not conj_at_a.is_finite:
                return None
        except Exception:
            return None

        if radical_in_num:
            step2_expr = (num * conj) / (den * conj)
            step3_expr = rationalized_poly / (den * conj)
            red_num, red_den = sp.fraction(sp.cancel(rationalized_poly / den))
            simplified_expr = red_num / (red_den * conj)
            step2_latex = (
                f"\\frac{{{_wrap_factor_latex(num)}{_wrap_factor_latex(conj)}}}"
                f"{{{_wrap_factor_latex(den)}{_wrap_factor_latex(conj)}}}"
            )
            step3_latex = (
                f"\\frac{{{sp.latex(rationalized_poly)}}}"
                f"{{{_wrap_factor_latex(den)}{_wrap_factor_latex(conj)}}}"
            )
        else:
            step2_expr = (num * conj) / (den * conj)
            step3_expr = (num * conj) / rationalized_poly
            red_num, red_den = sp.fraction(sp.cancel(num / rationalized_poly))
            simplified_expr = (red_num * conj) / red_den
            step2_latex = (
                f"\\frac{{{_wrap_factor_latex(num)}{_wrap_factor_latex(conj)}}}"
                f"{{{_wrap_factor_latex(den)}{_wrap_factor_latex(conj)}}}"
            )
            step3_latex = (
                f"\\frac{{{_wrap_factor_latex(num)}{_wrap_factor_latex(conj)}}}"
                f"{{{sp.latex(rationalized_poly)}}}"
            )

        # Ensure cancellation removed the zero in the denominator
        _, simp_den = sp.fraction(sp.together(simplified_expr))
        try:
            if sp.simplify(simp_den.subs(x, a)) == 0:
                return None
            evaluated = sp.simplify(simplified_expr.subs(x, a))
        except Exception:
            return None

        if (
            evaluated.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I)
            or evaluated.is_finite is not True
        ):
            return None

        var_latex = sp.latex(x)
        point_latex = sp.latex(a)
        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        simp_latex = sp.latex(simplified_expr)
        sub_latex = _format_substituted_latex(simplified_expr, x, a)
        answer_latex = sp.latex(evaluated)

        exp1_km, exp1_en = kp.radical_conj_step1_explanation(var_latex, point_latex)
        exp2_km, exp2_en = kp.radical_conj_step2_explanation()
        exp3_km, exp3_en = (
            kp.radical_conj_cube_step3_explanation()
            if root_order == 3
            else kp.radical_conj_step3_explanation()
        )
        exp4_km, exp4_en = kp.radical_conj_step4_explanation(var_latex, point_latex)
        exp5_km, exp5_en = kp.radical_conj_step5_explanation(
            var_latex, point_latex, answer_latex
        )

        step5_latex = (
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
                    formal_latex=f"= \\lim_{{{var_latex} \\to {point_latex}}} {step2_latex}",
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
                    formal_latex=f"= \\lim_{{{var_latex} \\to {point_latex}}} {step3_latex}",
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
                    formal_latex=f"= \\lim_{{{var_latex} \\to {point_latex}}} {simp_latex}",
                    explanation_km=exp4_km,
                    explanation_en=exp4_en,
                ),
                sympy_expr=simplified_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=5,
                    formal_khmer_prefix="",
                    formal_latex=step5_latex,
                    explanation_km=exp5_km,
                    explanation_en=exp5_en,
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
            allow_infinity=False,
        )
