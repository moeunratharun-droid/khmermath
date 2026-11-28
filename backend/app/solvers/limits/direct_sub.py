"""
Direct Substitution Limit Solver — KhmerMath

Handles finite two-sided limits `lim_{x -> a} f(x)` where direct substitution
`f(a)` is defined and yields a finite real value (no division by zero or
indeterminate form).
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _has_zero_denominator_at_point(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> bool:
    """Return True if any denominator in `expr` vanishes at `var = point`."""
    try:
        _, den = sp.fraction(sp.together(expr))
        if sp.simplify(den.subs(var, point)) == 0:
            return True
    except Exception:
        return True
    return False


def _format_substituted_latex(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> str:
    """
    Render the expression with `var` visibly replaced by `point` (unevaluated)
    so students see the substitution step on the exam sheet.
    """
    try:
        sub_expr = expr.xreplace({var: sp.UnevaluatedExpr(point)})
        return sp.latex(sub_expr)
    except Exception:
        return sp.latex(expr.subs(var, point))


class DirectSubSolver:
    """Sub-solver for finite limits solvable by direct substitution."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        # Phase 2 supports two-sided finite limits only
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return None

        if _has_zero_denominator_at_point(parsed.expr, parsed.var, parsed.point):
            return None

        try:
            evaluated = sp.simplify(parsed.expr.subs(parsed.var, parsed.point))
        except Exception:
            return None

        if (
            evaluated.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I)
            or evaluated.is_finite is not True
        ):
            return None

        var_latex = sp.latex(parsed.var)
        point_latex = sp.latex(parsed.point)
        expr_latex = sp.latex(parsed.expr)
        answer_latex = sp.latex(evaluated)
        sub_latex = _format_substituted_latex(parsed.expr, parsed.var, parsed.point)

        # Wrap multi-term expressions in parentheses after \lim
        needs_parens = isinstance(parsed.expr, sp.Add)
        lim_body_latex = f"\\left({expr_latex}\\right)" if needs_parens else expr_latex

        exp1_km, exp1_en = kp.direct_sub_step1_explanation(var_latex, point_latex)
        exp2_km, exp2_en = kp.direct_sub_step2_explanation(var_latex, point_latex)
        exp3_km, exp3_en = kp.direct_sub_step3_explanation(answer_latex)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"L = \\lim_{{{var_latex} \\to {point_latex}}} {lim_body_latex}",
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=parsed.expr,
                check_kind="symbolic",
            )
        ]

        # Only include a separate substitution line if it adds clarity beyond the final value
        if sub_latex != answer_latex:
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="",
                        formal_latex=f"= {sub_latex}",
                        explanation_km=exp2_km,
                        explanation_en=exp2_en,
                    ),
                    sympy_expr=evaluated,
                    check_kind="evaluated",
                )
            )
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=3,
                        formal_khmer_prefix="",
                        formal_latex=f"= {answer_latex}",
                        explanation_km=exp3_km,
                        explanation_en=exp3_en,
                    ),
                    sympy_expr=evaluated,
                    check_kind="evaluated",
                )
            )
        else:
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="",
                        formal_latex=f"= {answer_latex}",
                        explanation_km=exp3_km,
                        explanation_en=exp3_en,
                    ),
                    sympy_expr=evaluated,
                    check_kind="evaluated",
                )
            )

        final_answer_latex = (
            f"\\lim_{{{var_latex} \\to {point_latex}}} {lim_body_latex} = {answer_latex}"
        )

        return SolverDraft(
            steps=steps,
            final_sympy_expr=evaluated,
            final_answer_latex=final_answer_latex,
        )
