"""
Fractional / Rational Equations Solver (Topic #5 — MoEYS Grades 8–9) — KhmerMath

Handles equations with the unknown variable `x` in one or more denominators, e.g.:
  - `(2x + 1) / (x - 3) = 5`
  - `1/(x - 1) + 2/(x + 1) = 3/(x^2 - 1)`

MoEYS Exam Presentation:
  1. State equation + explicit domain condition (`លក្ខខណ្ឌ: x ≠ ...`)
  2. Clear common denominator / cross-multiply to form a polynomial equation
  3. Solve the resulting linear or quadratic equation
  4. Verify candidate roots against the domain condition and reject extraneous roots
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedEquation
from app.solvers.base import RationalEquationDraft
from app.templates import khmer_phrases as kp


def _expr_eq(a: sp.Expr, b: sp.Expr) -> bool:
    try:
        return sp.simplify(a - b) == 0
    except Exception:
        return False


def _collect_denominators(expr: sp.Expr, x: sp.Symbol) -> list[sp.Expr]:
    """Extract all non-trivial polynomial denominators containing `x` from terms of `expr`."""
    dens: list[sp.Expr] = []
    for term in sp.Add.make_args(expr):
        _, d = sp.fraction(sp.together(term))
        if d.has(x):
            dens.append(sp.expand(d))
    _, total_d = sp.fraction(sp.together(expr))
    if total_d.has(x):
        dens.append(sp.expand(total_d))
    return dens


class RationalEquationSolver:
    """Solves rational equations with `x` in the denominator, enforcing domain restrictions."""

    def try_solve(self, parsed: ParsedEquation) -> Optional[RationalEquationDraft]:
        x = parsed.var
        var_tex = sp.latex(x)

        dens = _collect_denominators(parsed.lhs, x) + _collect_denominators(parsed.rhs, x)
        if not dens:
            return None

        # Ensure all numerators & denominators are polynomials in x with finite real coeffs
        try:
            poly_dens = [sp.Poly(d, x) for d in dens]
            lcd = sp.Integer(1)
            for p_den in poly_dens:
                for c in p_den.all_coeffs():
                    if c.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or c.is_finite is not True:
                        return None
                lcd = sp.lcm(lcd, p_den.as_expr())
            lcd = sp.factor(lcd)

            cleared_lhs = sp.expand(sp.cancel(parsed.lhs * lcd))
            cleared_rhs = sp.expand(sp.cancel(parsed.rhs * lcd))
            poly_lhs = sp.Poly(cleared_lhs, x)
            poly_rhs = sp.Poly(cleared_rhs, x)
            diff_poly = sp.Poly(sp.expand(cleared_lhs - cleared_rhs), x)
        except (sp.PolynomialError, sp.GeneratorsNeeded, Exception):
            return None

        for c in poly_lhs.all_coeffs() + poly_rhs.all_coeffs():
            if c.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or c.is_finite is not True:
                return None

        if diff_poly.degree() > 2:
            return None

        # Find all real poles from denominators
        excluded_poles: list[sp.Expr] = []
        for p_den in poly_dens:
            try:
                p_set = sp.solveset(sp.Eq(p_den.as_expr(), 0), x, domain=sp.S.Reals)
            except Exception:
                return None
            if isinstance(p_set, sp.FiniteSet):
                for p in p_set:
                    p_s = sp.simplify(p)
                    if not any(_expr_eq(p_s, ex) for ex in excluded_poles):
                        excluded_poles.append(p_s)
        excluded_poles.sort(key=lambda v: float(v.evalf()))

        steps: list[SolutionStep] = []
        step_num = 1

        # Step 1: State given equation + explicit domain condition `លក្ខខណ្ឌ`
        km_cond, en_cond = kp.rational_eq_condition_explanation()
        if excluded_poles:
            cond_items = ",\\; ".join(f"{var_tex} \\neq {sp.latex(p)}" for p in excluded_poles)
        else:
            cond_items = f"{sp.latex(lcd)} \\neq 0 \\; (\\forall {var_tex} \\in \\mathbb{{R}})"

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=f"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)},\\quad {cond_items}",
                explanation_km=km_cond,
                explanation_en=en_cond,
            )
        )
        step_num += 1

        # Step 2: Clear common denominator / cross-multiply
        km_cd, en_cd = kp.rational_eq_clear_den_explanation()
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix="",
                formal_latex=f"\\Rightarrow {sp.latex(cleared_lhs)} = {sp.latex(cleared_rhs)}",
                explanation_km=km_cd,
                explanation_en=en_cd,
            )
        )
        step_num += 1

        deg = diff_poly.degree()

        # Case A: Degree 0
        if deg <= 0:
            if diff_poly.is_zero:
                km_inf, en_inf = kp.linear_eq_infinite_explanation()
                if excluded_poles:
                    excl_tex = ",\\; ".join(sp.latex(p) for p in excluded_poles)
                    ans_tex = f"{var_tex} \\in \\mathbb{{R}} \\setminus \\left\\{{{excl_tex}\\right\\}}"
                else:
                    ans_tex = f"{var_tex} \\in \\mathbb{{R}}"
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=ans_tex,
                        explanation_km=km_inf,
                        explanation_en=en_inf,
                    )
                )
                return RationalEquationDraft(
                    steps=steps,
                    excluded_poles=excluded_poles,
                    valid_roots=[],
                    kind="infinite",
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
            return RationalEquationDraft(
                steps=steps,
                excluded_poles=excluded_poles,
                valid_roots=[],
                kind="none",
                final_answer_latex=ans_tex,
            )

        # Case B: Degree 1 (Linear)
        candidates: list[sp.Expr] = []
        if deg == 1:
            a = sp.simplify(diff_poly.nth(1))
            b = sp.simplify(diff_poly.nth(0))
            root = sp.simplify(-b / a)
            candidates = [root]
            km_lin, en_lin = kp.linear_eq_divide_explanation(x.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {sp.latex(a * x)} = {sp.latex(-b)} \\Leftrightarrow {var_tex} = {sp.latex(root)}",
                    explanation_km=km_lin,
                    explanation_en=en_lin,
                )
            )
            step_num += 1

        # Case C: Degree 2 (Quadratic)
        elif deg == 2:
            a = sp.simplify(diff_poly.nth(2))
            b = sp.simplify(diff_poly.nth(1))
            c = sp.simplify(diff_poly.nth(0))
            if a.could_extract_minus_sign():
                a, b, c = sp.simplify(-a), sp.simplify(-b), sp.simplify(-c)
            std_poly = sp.expand(a * x**2 + b * x + c)
            disc = sp.simplify(b**2 - 4 * a * c)
            km_d, en_d = kp.quadratic_delta_explanation(sp.latex(disc))

            if disc < 0:
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {sp.latex(std_poly)} = 0,\\; \\Delta = {sp.latex(disc)} < 0",
                        explanation_km=km_d,
                        explanation_en=en_d,
                    )
                )
                step_num += 1
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
                km_no, en_no = kp.linear_eq_no_solution_explanation()
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=ans_tex,
                        explanation_km=km_no,
                        explanation_en=en_no,
                    )
                )
                return RationalEquationDraft(
                    steps=steps,
                    excluded_poles=excluded_poles,
                    valid_roots=[],
                    kind="none",
                    final_answer_latex=ans_tex,
                )

            if disc == 0:
                r0 = sp.simplify(-b / (2 * a))
                candidates = [r0]
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {sp.latex(std_poly)} = 0,\\; \\Delta = 0 \\Rightarrow {var_tex} = {sp.latex(r0)}",
                        explanation_km=km_d,
                        explanation_en=en_d,
                    )
                )
                step_num += 1
            else:
                sq = sp.simplify(sp.sqrt(disc))
                r1 = sp.simplify((-b - sq) / (2 * a))
                r2 = sp.simplify((-b + sq) / (2 * a))
                if float(r1.evalf()) > float(r2.evalf()):
                    r1, r2 = r2, r1
                candidates = [r1, r2]
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=(
                            f"\\Leftrightarrow {sp.latex(std_poly)} = 0,\\; \\Delta = {sp.latex(disc)} > 0 "
                            f"\\Rightarrow {var_tex}_1 = {sp.latex(r1)},\\; {var_tex}_2 = {sp.latex(r2)}"
                        ),
                        explanation_km=km_d,
                        explanation_en=en_d,
                    )
                )
                step_num += 1

        # Step 4: Verify candidates against domain condition and reject extraneous roots
        valid_roots: list[sp.Expr] = []
        rejected_roots: list[sp.Expr] = []
        for cand in candidates:
            if any(_expr_eq(cand, p) for p in excluded_poles):
                rejected_roots.append(cand)
            else:
                valid_roots.append(cand)

        km_chk, en_chk = kp.rational_eq_check_condition_explanation(bool(rejected_roots))
        check_parts: list[str] = []
        for r in rejected_roots:
            check_parts.append(f"{var_tex} = {sp.latex(r)} \\; \\text{{(មិនយក ព្រោះខុសលក្ខខណ្ឌ)}}")
        for r in valid_roots:
            check_parts.append(f"{var_tex} = {sp.latex(r)} \\; \\text{{(យក)}}")

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=",\\quad ".join(check_parts),
                explanation_km=km_chk,
                explanation_en=en_chk,
            )
        )

        if not valid_roots:
            return RationalEquationDraft(
                steps=steps,
                excluded_poles=excluded_poles,
                valid_roots=[],
                kind="none",
                final_answer_latex=r"S = \emptyset \; \text{(គ្មានឫស)}",
            )

        if len(valid_roots) == 1:
            ans_tex = f"{var_tex} = {sp.latex(valid_roots[0])}"
        else:
            ans_tex = f"{var_tex}_1 = {sp.latex(valid_roots[0])},\\; {var_tex}_2 = {sp.latex(valid_roots[1])}"

        return RationalEquationDraft(
            steps=steps,
            excluded_poles=excluded_poles,
            valid_roots=valid_roots,
            kind="finite",
            final_answer_latex=ans_tex,
        )
