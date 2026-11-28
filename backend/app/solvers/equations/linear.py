"""
Linear Equations Solver (Topic #5 — MoEYS Grades 7–9) — KhmerMath

Handles:
  - Standard linear equations: `ax + b = cx + d`
  - Equations with parentheses: `2(x - 3) + 4 = 5x - 8`
  - Equations with numeric fractions: `(x + 1)/2 - (x - 3)/3 = 1`
  - Special cases:
      * `0x = 0` -> infinite solutions (`x ∈ ℝ`)
      * `0x = c` (`c ≠ 0`) -> no solution (`S = ∅`)
"""

from functools import reduce
from math import gcd as math_gcd
from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedEquation
from app.solvers.base import LinearEquationDraft
from app.templates import khmer_phrases as kp


def _lcm_int(a: int, b: int) -> int:
    return abs(a * b) // math_gcd(a, b) if a and b else max(abs(a), abs(b), 1)


def _numeric_lcm_denominator(expr: sp.Expr) -> int:
    """Return LCM of all integer denominators appearing in rational numbers inside `expr`."""
    dens: list[int] = [1]
    for rat in expr.atoms(sp.Rational):
        if rat.q != 1:
            dens.append(int(rat.q))
    return reduce(_lcm_int, dens, 1)


def _format_linear_side(coeff_x: sp.Expr, const: sp.Expr, x: sp.Symbol) -> str:
    return sp.latex(sp.expand(coeff_x * x + const))


class LinearEquationSolver:
    """Builds step-by-step MoEYS solutions for 1st-degree single-variable equations."""

    def try_solve(self, parsed: ParsedEquation) -> Optional[LinearEquationDraft]:
        x = parsed.var

        # Defer equations with `x` in any denominator to RationalEquationSolver
        _, den_l = sp.fraction(sp.together(parsed.lhs))
        _, den_r = sp.fraction(sp.together(parsed.rhs))
        if den_l.has(x) or den_r.has(x):
            return None

        # Ensure both sides are polynomials in `x` with finite real coefficients
        try:
            poly_l = sp.Poly(sp.expand(parsed.lhs), x)
            poly_r = sp.Poly(sp.expand(parsed.rhs), x)
            poly_diff = sp.Poly(sp.expand(parsed.lhs - parsed.rhs), x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        if poly_l.degree() > 1 or poly_r.degree() > 1 or poly_diff.degree() > 1:
            return None

        for coeff in poly_l.all_coeffs() + poly_r.all_coeffs():
            if coeff.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or coeff.is_finite is not True:
                return None

        steps: list[SolutionStep] = []
        step_num = 1
        var_tex = sp.latex(x)

        # Step 1: State original equation
        km_st, en_st = kp.linear_eq_state_explanation()
        orig_tex = f"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_EQUATION,
                formal_latex=orig_tex,
                explanation_km=km_st,
                explanation_en=en_st,
            )
        )
        step_num += 1

        work_lhs = parsed.lhs
        work_rhs = parsed.rhs

        # Step 2 (optional): Clear numeric fractions using LCM of denominators
        lcm_den = _lcm_int(
            _numeric_lcm_denominator(sp.expand(work_lhs)),
            _numeric_lcm_denominator(sp.expand(work_rhs)),
        )
        if lcm_den > 1:
            work_lhs = sp.expand(work_lhs * lcm_den)
            work_rhs = sp.expand(work_rhs * lcm_den)
            km_cd, en_cd = kp.linear_eq_clear_denominators_explanation(str(lcm_den))
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {sp.latex(work_lhs)} = {sp.latex(work_rhs)}",
                    explanation_km=km_cd,
                    explanation_en=en_cd,
                )
            )
            step_num += 1
        else:
            # Step 2b (optional): Expand parentheses / collect like terms if raw form wasn't expanded
            exp_lhs = sp.expand(work_lhs)
            exp_rhs = sp.expand(work_rhs)
            exp_tex = f"{sp.latex(exp_lhs)} = {sp.latex(exp_rhs)}"
            if exp_tex != orig_tex:
                work_lhs, work_rhs = exp_lhs, exp_rhs
                km_ex, en_ex = kp.linear_eq_expand_explanation()
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {exp_tex}",
                        explanation_km=km_ex,
                        explanation_en=en_ex,
                    )
                )
                step_num += 1
            else:
                work_lhs, work_rhs = exp_lhs, exp_rhs

        # Step 3: Group x terms on LHS and constants on RHS: A*x = B
        la = sp.simplify(sp.Poly(work_lhs, x).nth(1))
        lb = sp.simplify(sp.Poly(work_lhs, x).nth(0))
        ra = sp.simplify(sp.Poly(work_rhs, x).nth(1))
        rb = sp.simplify(sp.Poly(work_rhs, x).nth(0))

        A = sp.simplify(la - ra)
        B = sp.simplify(rb - lb)

        # Normalize negative A to positive if helpful cleanly via keeping A*x = B explicit
        grouped_lhs_tex = f"0{var_tex}" if A == 0 else sp.latex(A * x)
        grouped_tex = f"{grouped_lhs_tex} = {sp.latex(B)}"
        if f"{sp.latex(work_lhs)} = {sp.latex(work_rhs)}" != grouped_tex:
            km_grp, en_grp = kp.linear_eq_group_explanation(x.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {grouped_tex}",
                    explanation_km=km_grp,
                    explanation_en=en_grp,
                )
            )
            step_num += 1

        # Step 4: Solve A*x = B (unique, infinite, or no solution)
        if A == 0:
            if B == 0:
                km_inf, en_inf = kp.linear_eq_infinite_explanation()
                ans_tex = f"{var_tex} \\in \\mathbb{{R}} \\; \\text{{(មានឫសរាប់មិនអស់)}}"
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=ans_tex,
                        explanation_km=km_inf,
                        explanation_en=en_inf,
                    )
                )
                return LinearEquationDraft(
                    steps=steps,
                    kind="infinite",
                    root=None,
                    final_answer_latex=ans_tex,
                )
            km_no, en_no = kp.linear_eq_no_solution_explanation()
            ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=km_no,
                    explanation_en=en_no,
                )
            )
            return LinearEquationDraft(
                steps=steps,
                kind="none",
                root=None,
                final_answer_latex=ans_tex,
            )

        root = sp.simplify(B / A)
        km_div, en_div = kp.linear_eq_divide_explanation(x.name)
        if A == 1:
            final_step_tex = f"{var_tex} = {sp.latex(root)}"
        elif root.is_Integer and B != root:
            final_step_tex = f"{var_tex} = \\frac{{{sp.latex(B)}}}{{{sp.latex(A)}}} = {sp.latex(root)}"
        else:
            final_step_tex = f"{var_tex} = {sp.latex(root)}"

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=final_step_tex,
                explanation_km=km_div,
                explanation_en=en_div,
            )
        )
        return LinearEquationDraft(
            steps=steps,
            kind="unique",
            root=root,
            final_answer_latex=f"{var_tex} = {sp.latex(root)}",
        )
