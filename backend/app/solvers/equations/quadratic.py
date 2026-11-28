"""
Quadratic Equation Solver — Full MoEYS Curriculum Coverage — KhmerMath

Solves single-variable quadratic equations (including unarranged & factored inputs
like `(x + 1)(x - 3) = 5` or `2x^2 + 3x = 5`) using Cambodian MoEYS priority order:
  1. Normalize to standard form `ax^2 + bx + c = 0` when needed.
  2. Incomplete Quadratics: `ax^2 + bx = 0` (factor x) and `ax^2 + c = 0` (isolate x²).
  3. Special Cases (`ករណីពិសេស`): `a + b + c = 0` and `a - b + c = 0`.
  4. Reduced Discriminant Δ' (`ដែលតាព្រីម`) when `b` is an even integer (`b = 2b'`).
  5. Standard Discriminant Δ = `b^2 - 4ac` otherwise.
  6. Grade 12 Complex Conjugate Roots in ℂ whenever Δ < 0 (after stating no real roots in ℝ).
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedEquation
from app.solvers.base import EquationDraftStep, QuadraticDraft
from app.templates import khmer_phrases as kp


def _wrap_neg_latex(val: sp.Expr) -> str:
    """Wrap negative or compound values in parentheses for clean substitution display."""
    tex = sp.latex(val)
    if val.is_negative or (isinstance(val, (sp.Add, sp.Mul)) and not val.is_Integer):
        return f"\\left({tex}\\right)"
    return tex


def _order_real_roots(r1: sp.Expr, r2: sp.Expr) -> tuple[sp.Expr, sp.Expr]:
    try:
        if bool(r1 > r2):
            return r2, r1
    except TypeError:
        pass
    return r1, r2


class QuadraticDeltaSolver:
    """Full MoEYS quadratic solver (Incomplete, Special Cases, Δ', Δ, Complex Roots)."""

    def try_solve(self, parsed: ParsedEquation) -> Optional[QuadraticDraft]:
        x = parsed.var
        standard_poly = sp.expand(parsed.lhs - parsed.rhs)

        try:
            poly = sp.Poly(standard_poly, x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        if poly.degree() != 2:
            return None

        a, b, c = [sp.simplify(coeff) for coeff in poly.all_coeffs()]
        for coeff in (a, b, c):
            if coeff.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or coeff.is_finite is not True:
                return None
        if a == 0:
            return None

        var_tex = sp.latex(x)
        delta = sp.simplify(b**2 - 4 * a * c)

        steps: list[EquationDraftStep] = []
        step_num = 1

        # Step 1: State original equation
        km_st, en_st = kp.quadratic_state_equation_explanation()
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_EQUATION,
                    formal_latex=f"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                    explanation_km=km_st,
                    explanation_en=en_st,
                ),
                sympy_expr=standard_poly,
                check_kind="equation",
            )
        )
        step_num += 1

        # Rearrange / expand to standard form ax^2 + bx + c = 0 if RHS != 0 or LHS unexpanded
        if sp.simplify(parsed.rhs) != 0 or sp.latex(parsed.lhs) != sp.latex(standard_poly):
            km_re, en_re = kp.quadratic_rearrange_explanation()
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {sp.latex(standard_poly)} = 0",
                        explanation_km=km_re,
                        explanation_en=en_re,
                    ),
                    sympy_expr=standard_poly,
                    check_kind="equation",
                )
            )
            step_num += 1

        # ------------------------------------------------------------------
        # Priority 1: Incomplete Quadratics (c == 0 or b == 0)
        # ------------------------------------------------------------------
        if c == 0:
            r1 = sp.Integer(0)
            r2 = sp.simplify(-b / a)
            r1, r2 = _order_real_roots(r1, r2)
            linear_factor = sp.expand(a * x + b)
            km_inc, en_inc = kp.quadratic_incomplete_factor_explanation()
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {var_tex}\\left({sp.latex(linear_factor)}\\right) = 0",
                        explanation_km=km_inc,
                        explanation_en=en_inc,
                    ),
                    sympy_expr=standard_poly,
                    check_kind="equation",
                )
            )
            step_num += 1
            if r1 == r2:
                steps.append(
                    EquationDraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix="",
                            formal_latex=f"\\Leftrightarrow {var_tex}_1 = {var_tex}_2 = {sp.latex(r1)}",
                            explanation_km=km_inc,
                            explanation_en=en_inc,
                        ),
                        sympy_expr=r1,
                        check_kind="root",
                    )
                )
                return QuadraticDraft(
                    steps=steps,
                    standard_poly=standard_poly,
                    a=a, b=b, c=c, discriminant=delta,
                    roots=[r1],
                    final_answer_latex=f"{var_tex}_1 = {var_tex}_2 = {sp.latex(r1)}",
                )

            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {var_tex}_1 = {sp.latex(r1)},\\; {var_tex}_2 = {sp.latex(r2)}",
                        explanation_km=km_inc,
                        explanation_en=en_inc,
                    ),
                    sympy_expr=r1,
                    check_kind="root",
                )
            )
            return QuadraticDraft(
                steps=steps,
                standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta,
                roots=[r1, r2],
                final_answer_latex=f"S = \\left\\{{{sp.latex(r1)},\\; {sp.latex(r2)}\\right\\}}",
            )

        if b == 0:
            rhs_val = sp.simplify(-c / a)
            km_iso, en_iso = kp.quadratic_incomplete_isolate_explanation()
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {var_tex}^2 = {sp.latex(rhs_val)}",
                        explanation_km=km_iso,
                        explanation_en=en_iso,
                    ),
                    sympy_expr=standard_poly,
                    check_kind="equation",
                )
            )
            step_num += 1

            if bool(rhs_val > 0):
                sq = sp.simplify(sp.sqrt(rhs_val))
                r1, r2 = -sq, sq
                steps.append(
                    EquationDraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix="",
                            formal_latex=f"\\Leftrightarrow {var_tex}_1 = {sp.latex(r1)},\\; {var_tex}_2 = {sp.latex(r2)}",
                            explanation_km=km_iso,
                            explanation_en=en_iso,
                        ),
                        sympy_expr=r2,
                        check_kind="root",
                    )
                )
                return QuadraticDraft(
                    steps=steps,
                    standard_poly=standard_poly,
                    a=a, b=b, c=c, discriminant=delta,
                    roots=[r1, r2],
                    final_answer_latex=f"S = \\left\\{{{sp.latex(r1)},\\; {sp.latex(r2)}\\right\\}}",
                )

            # rhs_val < 0: No real roots in R, plus Grade 12 complex conjugate roots in C
            im_part = sp.simplify(sp.sqrt(-rhs_val))
            c1, c2 = -im_part * sp.I, im_part * sp.I
            km_nr, en_nr = kp.quadratic_no_real_roots_explanation()
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=(
                            f"{sp.latex(rhs_val)} < 0 {kp.FORMAL_NO_REAL_ROOTS_LATEX}"
                            f"\\;\\text{{ (ក្នុង }}\\mathbb{{C}}\\text{{: }} {var_tex}_{{1,2}} = \\pm {sp.latex(im_part)}i\\text{{)}}"
                        ),
                        explanation_km=km_nr,
                        explanation_en=en_nr,
                    ),
                    sympy_expr=delta,
                    check_kind="discriminant",
                )
            )
            return QuadraticDraft(
                steps=steps,
                standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta,
                roots=[],
                complex_roots=[c1, c2],
                final_answer_latex=(
                    f"S_{{\\mathbb{{R}}}} = \\emptyset,\\; "
                    f"S_{{\\mathbb{{C}}}} = \\left\\{{{sp.latex(c1)},\\; {sp.latex(c2)}\\right\\}}"
                ),
            )

        # Identify coefficients a, b, c
        a_tex, b_tex, c_tex = sp.latex(a), sp.latex(b), sp.latex(c)
        km_co, en_co = kp.quadratic_coefficients_explanation(a_tex, b_tex, c_tex)
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_WITH,
                    formal_latex=f"a = {a_tex}, \\; b = {b_tex}, \\; c = {c_tex}",
                    explanation_km=km_co,
                    explanation_en=en_co,
                ),
                sympy_expr=standard_poly,
                check_kind="equation",
            )
        )
        step_num += 1

        # ------------------------------------------------------------------
        # Priority 2: Special Cases (a + b + c == 0 or a - b + c == 0)
        # ------------------------------------------------------------------
        if sp.simplify(a + b + c) == 0:
            r1 = sp.Integer(1)
            r2 = sp.simplify(c / a)
            km_sp, en_sp = kp.quadratic_special_case_explanation("a + b + c = 0")
            if r1 == r2:
                steps.append(
                    EquationDraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix=kp.FORMAL_BECAUSE,
                            formal_latex=f"a + b + c = 0 \\Rightarrow {var_tex}_1 = {var_tex}_2 = 1",
                            explanation_km=km_sp,
                            explanation_en=en_sp,
                        ),
                        sympy_expr=r1,
                        check_kind="root",
                    )
                )
                return QuadraticDraft(
                    steps=steps, standard_poly=standard_poly,
                    a=a, b=b, c=c, discriminant=delta, roots=[r1],
                    final_answer_latex=f"{var_tex}_1 = {var_tex}_2 = 1",
                )
            r1_ord, r2_ord = _order_real_roots(r1, r2)
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_BECAUSE,
                        formal_latex=f"a + b + c = 0 \\Rightarrow {var_tex}_1 = 1,\\; {var_tex}_2 = \\frac{{c}}{{a}} = {sp.latex(r2)}",
                        explanation_km=km_sp,
                        explanation_en=en_sp,
                    ),
                    sympy_expr=r2,
                    check_kind="root",
                )
            )
            return QuadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta, roots=[r1_ord, r2_ord],
                final_answer_latex=f"S = \\left\\{{{sp.latex(r1_ord)},\\; {sp.latex(r2_ord)}\\right\\}}",
            )

        if sp.simplify(a - b + c) == 0:
            r1 = sp.Integer(-1)
            r2 = sp.simplify(-c / a)
            km_sp, en_sp = kp.quadratic_special_case_explanation("a - b + c = 0")
            if r1 == r2:
                steps.append(
                    EquationDraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix=kp.FORMAL_BECAUSE,
                            formal_latex=f"a - b + c = 0 \\Rightarrow {var_tex}_1 = {var_tex}_2 = -1",
                            explanation_km=km_sp,
                            explanation_en=en_sp,
                        ),
                        sympy_expr=r1,
                        check_kind="root",
                    )
                )
                return QuadraticDraft(
                    steps=steps, standard_poly=standard_poly,
                    a=a, b=b, c=c, discriminant=delta, roots=[r1],
                    final_answer_latex=f"{var_tex}_1 = {var_tex}_2 = -1",
                )
            r1_ord, r2_ord = _order_real_roots(r1, r2)
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_BECAUSE,
                        formal_latex=f"a - b + c = 0 \\Rightarrow {var_tex}_1 = -1,\\; {var_tex}_2 = -\\frac{{c}}{{a}} = {sp.latex(r2)}",
                        explanation_km=km_sp,
                        explanation_en=en_sp,
                    ),
                    sympy_expr=r2,
                    check_kind="root",
                )
            )
            return QuadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta, roots=[r1_ord, r2_ord],
                final_answer_latex=f"S = \\left\\{{{sp.latex(r1_ord)},\\; {sp.latex(r2_ord)}\\right\\}}",
            )

        # ------------------------------------------------------------------
        # Priority 3: Reduced Discriminant Δ' (even integer b = 2b')
        # ------------------------------------------------------------------
        use_delta_prime = b.is_Integer and (int(b) % 2 == 0)
        if use_delta_prime:
            b_prime = sp.Integer(int(b) // 2)
            delta_prime = sp.simplify(b_prime**2 - a * c)
            bp_tex = sp.latex(b_prime)
            dp_tex = sp.latex(delta_prime)
            km_dp, en_dp = kp.quadratic_delta_prime_explanation(bp_tex, dp_tex)
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_COMPUTE_DELTA,
                        formal_latex=(
                            f"b' = {bp_tex},\\; \\Delta' = (b')^2 - ac = "
                            f"{_wrap_neg_latex(b_prime)}^2 - ({_wrap_neg_latex(a)})({_wrap_neg_latex(c)}) = {dp_tex}"
                        ),
                        explanation_km=km_dp,
                        explanation_en=en_dp,
                    ),
                    sympy_expr=delta,
                    check_kind="discriminant",
                )
            )
            step_num += 1
            return self._finish_discriminant(
                steps, step_num, standard_poly, var_tex, a, b, c, delta,
                disc_val=delta_prime, use_prime=True, b_prime=b_prime,
            )

        # ------------------------------------------------------------------
        # Priority 4: Standard Discriminant Δ = b^2 - 4ac
        # ------------------------------------------------------------------
        delta_tex = sp.latex(delta)
        km_d, en_d = kp.quadratic_delta_explanation(delta_tex)
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_COMPUTE_DELTA,
                    formal_latex=(
                        f"\\Delta = b^2 - 4ac = {_wrap_neg_latex(b)}^2 - "
                        f"4({_wrap_neg_latex(a)})({_wrap_neg_latex(c)}) = {delta_tex}"
                    ),
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
                sympy_expr=delta,
                check_kind="discriminant",
            )
        )
        step_num += 1
        return self._finish_discriminant(
            steps, step_num, standard_poly, var_tex, a, b, c, delta,
            disc_val=delta, use_prime=False, b_prime=None,
        )

    def _finish_discriminant(
        self,
        steps: list[EquationDraftStep],
        step_num: int,
        standard_poly: sp.Expr,
        var_tex: str,
        a: sp.Expr,
        b: sp.Expr,
        c: sp.Expr,
        delta: sp.Expr,
        disc_val: sp.Expr,
        use_prime: bool,
        b_prime: Optional[sp.Expr],
    ) -> QuadraticDraft:
        if disc_val > 0:
            sq = sp.simplify(sp.sqrt(disc_val))
            if use_prime and b_prime is not None:
                r1 = sp.simplify((-b_prime - sq) / a)
                r2 = sp.simplify((-b_prime + sq) / a)
                f1 = f"\\frac{{-b' - \\sqrt{{\\Delta'}}}}{{a}} = \\frac{{{sp.latex(-b_prime)} - {sp.latex(sq)}}}{{{sp.latex(a)}}}"
                f2 = f"\\frac{{-b' + \\sqrt{{\\Delta'}}}}{{a}} = \\frac{{{sp.latex(-b_prime)} + {sp.latex(sq)}}}{{{sp.latex(a)}}}"
            else:
                r1 = sp.simplify((-b - sq) / (2 * a))
                r2 = sp.simplify((-b + sq) / (2 * a))
                f1 = f"\\frac{{-b - \\sqrt{{\\Delta}}}}{{2a}} = \\frac{{{sp.latex(-b)} - {sp.latex(sq)}}}{{{sp.latex(2 * a)}}}"
                f2 = f"\\frac{{-b + \\sqrt{{\\Delta}}}}{{2a}} = \\frac{{{sp.latex(-b)} + {sp.latex(sq)}}}{{{sp.latex(2 * a)}}}"

            r1, r2 = _order_real_roots(r1, r2)
            r1_tex, r2_tex = sp.latex(r1), sp.latex(r2)
            km_r, en_r = kp.quadratic_two_roots_explanation(var_tex, r1_tex, r2_tex)
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"{var_tex}_1 = {f1} = {r1_tex}",
                        explanation_km=km_r,
                        explanation_en=en_r,
                    ),
                    sympy_expr=r1,
                    check_kind="root",
                )
            )
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num + 1,
                        formal_khmer_prefix="",
                        formal_latex=f"{var_tex}_2 = {f2} = {r2_tex}",
                        explanation_km=km_r,
                        explanation_en=en_r,
                    ),
                    sympy_expr=r2,
                    check_kind="root",
                )
            )
            return QuadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta,
                roots=[r1, r2],
                final_answer_latex=f"S = \\left\\{{{r1_tex},\\; {r2_tex}\\right\\}}",
            )

        if disc_val == 0:
            if use_prime and b_prime is not None:
                root = sp.simplify(-b_prime / a)
                formula = f"\\frac{{-b'}}{{a}} = \\frac{{{sp.latex(-b_prime)}}}{{{sp.latex(a)}}}"
            else:
                root = sp.simplify(-b / (2 * a))
                formula = f"\\frac{{-b}}{{2a}} = \\frac{{{sp.latex(-b)}}}{{{sp.latex(2 * a)}}}"
            root_tex = sp.latex(root)
            km_dbl, en_dbl = kp.quadratic_double_root_explanation(var_tex, root_tex)
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"{var_tex}_1 = {var_tex}_2 = {formula} = {root_tex}",
                        explanation_km=km_dbl,
                        explanation_en=en_dbl,
                    ),
                    sympy_expr=root,
                    check_kind="root",
                )
            )
            return QuadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, discriminant=delta,
                roots=[root],
                final_answer_latex=f"{var_tex}_1 = {var_tex}_2 = {root_tex}",
            )

        # disc_val < 0: No real roots in R + Grade 12 complex conjugate roots in C
        sq_abs = sp.simplify(sp.sqrt(-disc_val))
        if use_prime and b_prime is not None:
            c1 = sp.simplify((-b_prime - sq_abs * sp.I) / a)
            c2 = sp.simplify((-b_prime + sq_abs * sp.I) / a)
            sym_d = r"\Delta'"
            c_formula = f"\\frac{{-b' \\pm i\\sqrt{{|\\Delta'|}}}}{{a}}"
        else:
            c1 = sp.simplify((-b - sq_abs * sp.I) / (2 * a))
            c2 = sp.simplify((-b + sq_abs * sp.I) / (2 * a))
            sym_d = r"\Delta"
            c_formula = f"\\frac{{-b \\pm i\\sqrt{{|\\Delta|}}}}{{2a}}"

        km_nr, en_nr = kp.quadratic_no_real_roots_explanation()
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"{sym_d} = {sp.latex(disc_val)} < 0 {kp.FORMAL_NO_REAL_ROOTS_LATEX}",
                    explanation_km=km_nr,
                    explanation_en=en_nr,
                ),
                sympy_expr=delta,
                check_kind="discriminant",
            )
        )
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num + 1,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"\\text{{ក្នុង }}\\mathbb{{C}}:\\; {var_tex}_{{1,2}} = {c_formula} "
                        f"\\Rightarrow {var_tex}_1 = {sp.latex(c1)},\\; {var_tex}_2 = {sp.latex(c2)}"
                    ),
                    explanation_km=km_nr,
                    explanation_en=en_nr,
                ),
                sympy_expr=delta,
                check_kind="discriminant",
            )
        )
        return QuadraticDraft(
            steps=steps, standard_poly=standard_poly,
            a=a, b=b, c=c, discriminant=delta,
            roots=[],
            complex_roots=[c1, c2],
            final_answer_latex=(
                f"S_{{\\mathbb{{R}}}} = \\emptyset,\\; "
                f"S_{{\\mathbb{{C}}}} = \\left\\{{{sp.latex(c1)},\\; {sp.latex(c2)}\\right\\}}"
            ),
        )
