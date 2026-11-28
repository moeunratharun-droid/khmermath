"""
Biquadratic Equation Solver (`ax^4 + bx^2 + c = 0`) — KhmerMath

Solves Grade 10–12 biquadratic equations (`សមីការដឺក្រេទី ៤`) via substitution:
  1. Rearrange/expand to `ax^4 + bx^2 + c = 0` if needed.
  2. Substitute `t = x^2` (`t >= 0`) to form `at^2 + bt + c = 0`.
  3. Solve for `t`, keeping `t >= 0` and rejecting `t < 0`.
  4. Back-substitute `x = ±√t` to obtain all real roots (verified by SymPy).
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedEquation
from app.solvers.base import BiquadraticDraft, EquationDraftStep
from app.templates import khmer_phrases as kp


class BiquadraticSolver:
    """Sub-solver for biquadratic equations `ax^4 + bx^2 + c = 0`."""

    def try_solve(self, parsed: ParsedEquation) -> Optional[BiquadraticDraft]:
        x = parsed.var
        standard_poly = sp.expand(parsed.lhs - parsed.rhs)

        try:
            poly = sp.Poly(standard_poly, x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        if poly.degree() != 4:
            return None

        c4, c3, c2, c1, c0 = [sp.simplify(v) for v in poly.all_coeffs()]
        # Must have zero odd-power terms (c3 == 0 and c1 == 0)
        if c3 != 0 or c1 != 0 or c4 == 0:
            return None

        a, b, c = c4, c2, c0
        for coeff in (a, b, c):
            if coeff.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or coeff.is_finite is not True:
                return None

        var_tex = sp.latex(x)
        t = sp.Symbol("t") if x.name != "t" else sp.Symbol("u")
        t_tex = sp.latex(t)
        quad_t = a * t**2 + b * t + c
        delta_t = sp.simplify(b**2 - 4 * a * c)

        steps: list[EquationDraftStep] = []
        step_num = 1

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

        # Step: Substitute t = x^2 >= 0
        km_sub, en_sub = kp.biquadratic_sub_explanation()
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_CHANGE_VAR,
                    formal_latex=f"{t_tex} = {var_tex}^2 \\; ({t_tex} \\ge 0) \\Rightarrow {sp.latex(quad_t)} = 0",
                    explanation_km=km_sub,
                    explanation_en=en_sub,
                ),
                sympy_expr=standard_poly,
                check_kind="equation",
            )
        )
        step_num += 1

        # Solve quadratic in t
        if delta_t < 0:
            km_nr, en_nr = kp.quadratic_no_real_roots_explanation()
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Delta = {sp.latex(delta_t)} < 0 {kp.FORMAL_NO_REAL_ROOTS_LATEX}",
                        explanation_km=km_nr,
                        explanation_en=en_nr,
                    ),
                    sympy_expr=delta_t,
                    check_kind="discriminant",
                )
            )
            return BiquadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, roots=[],
                final_answer_latex=f"S = \\emptyset {kp.FORMAL_NO_REAL_ROOTS_LATEX}",
            )

        sq = sp.simplify(sp.sqrt(delta_t))
        t1 = sp.simplify((-b - sq) / (2 * a))
        t2 = sp.simplify((-b + sq) / (2 * a))
        t_candidates = [t1] if t1 == t2 else [t1, t2]

        t_notes: list[str] = []
        valid_t: list[sp.Expr] = []
        for idx, tv in enumerate(t_candidates, start=1):
            if bool(tv >= 0):
                valid_t.append(tv)
                t_notes.append(f"{t_tex}_{idx} = {sp.latex(tv)} \\; (\\text{{យក}})")
            else:
                t_notes.append(f"{t_tex}_{idx} = {sp.latex(tv)} < 0 \\; (\\text{{មិនយក}})")

        km_dt, en_dt = kp.quadratic_delta_explanation(sp.latex(delta_t))
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = {sp.latex(delta_t)} \\Rightarrow " + ",\\; ".join(t_notes),
                    explanation_km=km_dt,
                    explanation_en=en_dt,
                ),
                sympy_expr=delta_t,
                check_kind="discriminant",
            )
        )
        step_num += 1

        # Back-substitute valid t >= 0 -> x = ±√t
        real_roots: list[sp.Expr] = []
        for tv in valid_t:
            if tv == 0:
                real_roots.append(sp.Integer(0))
            else:
                r = sp.simplify(sp.sqrt(tv))
                real_roots.extend([-r, r])

        # Sort roots cleanly
        try:
            real_roots = sorted(real_roots, key=lambda v: float(v.evalf()))
        except Exception:
            pass

        km_back, en_back = kp.biquadratic_back_sub_explanation()
        if not real_roots:
            steps.append(
                EquationDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"S = \\emptyset {kp.FORMAL_NO_REAL_ROOTS_LATEX}",
                        explanation_km=km_back,
                        explanation_en=en_back,
                    ),
                    sympy_expr=standard_poly,
                    check_kind="equation",
                )
            )
            return BiquadraticDraft(
                steps=steps, standard_poly=standard_poly,
                a=a, b=b, c=c, roots=[],
                final_answer_latex=f"S = \\emptyset {kp.FORMAL_NO_REAL_ROOTS_LATEX}",
            )

        roots_tex = ",\\; ".join(sp.latex(r) for r in real_roots)
        steps.append(
            EquationDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"{var_tex}^2 = {t_tex} \\Rightarrow {var_tex} \\in \\left\\{{{roots_tex}\\right\\}}",
                    explanation_km=km_back,
                    explanation_en=en_back,
                ),
                sympy_expr=real_roots[0],
                check_kind="root",
            )
        )

        return BiquadraticDraft(
            steps=steps, standard_poly=standard_poly,
            a=a, b=b, c=c, roots=real_roots,
            final_answer_latex=f"S = \\left\\{{{roots_tex}\\right\\}}",
        )
