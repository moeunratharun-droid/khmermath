"""
Trigonometric Limits Solver (MoEYS Grade 11–12) — KhmerMath

Supports:
  1. Standard `x -> 0` forms using:
     - `lim_{u -> 0} sin(u) / u = 1`
     - `lim_{u -> 0} tan(u) / u = 1`
     - `lim_{u -> 0} (1 - cos(u)) / u² = 1/2`
     Covers `sin(ax)/(bx)`, `tan(ax)/(bx)`, `sin(ax)/sin(bx)`, `tan(ax)/tan(bx)`,
     `sin(ax)/tan(bx)`, `tan(ax)/sin(bx)`, and `(1 - cos(ax)) / (bx²)`.
  2. Non-zero approach `x -> a` (`a ≠ 0`):
     - Change of variable `t = x - a ⇒ x = a + t` as `t -> 0`, simplify via trig
       identities, then solve the resulting `t -> 0` trigonometric limit.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _has_trig(expr: sp.Expr) -> bool:
    return bool(expr.atoms(sp.sin, sp.cos, sp.tan))


def _match_const_times_var_power(
    expr: sp.Expr, var: sp.Symbol, power: int
) -> Optional[sp.Expr]:
    """If `expr == c * var**power` with constant non-zero `c`, return `c`."""
    try:
        poly = sp.Poly(sp.expand(expr), var)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != power:
        return None
    coeffs = poly.all_coeffs()
    if any(c != 0 for c in coeffs[1:]):
        return None
    lead = sp.simplify(coeffs[0])
    if lead == 0 or not lead.is_real:
        return None
    return lead


def _match_trig_monomial(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, str, sp.Expr]]:
    """
    Match `c * sin(a * var)` or `c * tan(a * var)` with non-zero real constants `c, a`.
    Returns `(c, fn_name, a)`.
    """
    coeff, rest = expr.as_coeff_Mul()
    if coeff == 0 or not coeff.is_real:
        return None
    if isinstance(rest, sp.sin):
        fn_name = "sin"
    elif isinstance(rest, sp.tan):
        fn_name = "tan"
    else:
        return None
    a = _match_const_times_var_power(rest.args[0], var, 1)
    if a is None:
        return None
    return sp.simplify(coeff), fn_name, a


def _match_one_minus_cos(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """
    Match `c * (1 - cos(a * var))` (including `cos(a*var) - 1` with `c = -1`).
    Returns `(c, a)`.
    """
    expanded = sp.expand(expr)
    cos_atoms = list(expanded.atoms(sp.cos))
    if len(cos_atoms) != 1:
        return None
    cos_term = cos_atoms[0]
    a = _match_const_times_var_power(cos_term.args[0], var, 1)
    if a is None:
        return None
    coeff_cos = sp.simplify(expanded.coeff(cos_term))
    const_part = sp.simplify(expanded - coeff_cos * cos_term)
    if coeff_cos == 0 or sp.simplify(const_part + coeff_cos) != 0:
        return None
    # expanded == const_part * (1 - cos(a * var))
    return const_part, a


class TrigLimitsSolver:
    """Sub-solver for Grade 11–12 trigonometric limits (at 0 and at a ≠ 0)."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return None
        if not _has_trig(parsed.expr):
            return None

        if parsed.point == 0:
            return self._solve_at_zero(
                expr=parsed.expr,
                var=parsed.var,
                orig_parsed=parsed,
                prefix_steps=[],
            )

        return self._solve_nonzero_point(parsed)

    def _solve_at_zero(
        self,
        expr: sp.Expr,
        var: sp.Symbol,
        orig_parsed: ParsedLimit,
        prefix_steps: list[DraftStep],
    ) -> Optional[SolverDraft]:
        """Solve a standard `var -> 0` trigonometric limit."""
        together_expr = sp.together(expr)
        num, den = sp.fraction(together_expr)

        # Must be 0/0 at var = 0
        try:
            if sp.simplify(num.subs(var, 0)) != 0 or sp.simplify(den.subs(var, 0)) != 0:
                return None
        except Exception:
            return None

        var_latex = sp.latex(var)
        orig_x = orig_parsed.var
        orig_a = orig_parsed.point
        to_orig = lambda e: e if var == orig_x else e.subs(var, orig_x - orig_a)

        # Pattern 1: c * sin(a*var)/(b*var) or c * tan(a*var)/(b*var)
        trig_num = _match_trig_monomial(num, var)
        lin_den = _match_const_times_var_power(den, var, 1)
        if trig_num is not None and lin_den is not None:
            c, fn_name, a = trig_num
            b = lin_den
            ratio = sp.simplify(c * a / b)
            answer = ratio
            fn_tex = r"\sin" if fn_name == "sin" else r"\tan"
            arg_tex = sp.latex(a * var)

            rewrite_expr = ratio * (
                (sp.sin(a * var) if fn_name == "sin" else sp.tan(a * var)) / (a * var)
            )
            rewrite_latex = (
                f"{sp.latex(ratio)} \\cdot \\frac{{{fn_tex}({arg_tex})}}{{{arg_tex}}}"
                if ratio != 1
                else f"\\frac{{{fn_tex}({arg_tex})}}{{{arg_tex}}}"
            )
            rule_km = f"បម្លែងដើម្បីប្រើរូបមន្តគោល lim (u → 0) នៃ {fn_name}(u)/u = 1។"
            rule_en = f"Rewrite to apply the standard identity lim (u → 0) {fn_name}(u)/u = 1."
            return self._build_draft(
                orig_parsed,
                prefix_steps,
                var_latex,
                together_expr,
                to_orig(together_expr),
                rewrite_latex,
                to_orig(rewrite_expr),
                answer,
                rule_km,
                rule_en,
            )

        # Pattern 2: c1 * trig1(a*var) / (c2 * trig2(b*var))
        trig_den = _match_trig_monomial(den, var)
        if trig_num is not None and trig_den is not None:
            c1, fn1, a = trig_num
            c2, fn2, b = trig_den
            ratio = sp.simplify((c1 * a) / (c2 * b))
            answer = ratio
            fn1_tex = r"\sin" if fn1 == "sin" else r"\tan"
            fn2_tex = r"\sin" if fn2 == "sin" else r"\tan"
            arg1_tex = sp.latex(a * var)
            arg2_tex = sp.latex(b * var)

            f1_expr = (sp.sin(a * var) if fn1 == "sin" else sp.tan(a * var)) / (a * var)
            f2_expr = (b * var) / (sp.sin(b * var) if fn2 == "sin" else sp.tan(b * var))
            rewrite_expr = ratio * f1_expr * f2_expr
            rewrite_latex = (
                f"{sp.latex(ratio)} \\cdot \\frac{{{fn1_tex}({arg1_tex})}}{{{arg1_tex}}} "
                f"\\cdot \\frac{{{arg2_tex}}}{{{fn2_tex}({arg2_tex})}}"
            )
            rule_km = f"គុណ និងចែកនឹង {arg1_tex}, {arg2_tex} ដើម្បីប្រើលីមីតត្រីកោណមាត្រគោលស្មើ 1។"
            rule_en = f"Introduce {arg1_tex} and {arg2_tex} to isolate standard trig limits equal to 1."
            return self._build_draft(
                orig_parsed,
                prefix_steps,
                var_latex,
                together_expr,
                to_orig(together_expr),
                rewrite_latex,
                to_orig(rewrite_expr),
                answer,
                rule_km,
                rule_en,
            )

        # Pattern 3: c * (1 - cos(a*var)) / (b * var^2)
        cos_num = _match_one_minus_cos(num, var)
        quad_den = _match_const_times_var_power(den, var, 2)
        if cos_num is not None and quad_den is not None:
            c, a = cos_num
            b = quad_den
            factor_coeff = sp.simplify((c * a**2) / b)
            answer = sp.simplify(factor_coeff / 2)
            arg_tex = sp.latex(a * var)
            arg_sq_tex = f"({arg_tex})^2" if a != 1 else f"{var_latex}^2"

            rewrite_expr = factor_coeff * (1 - sp.cos(a * var)) / ((a * var) ** 2)
            rewrite_latex = (
                f"{sp.latex(factor_coeff)} \\cdot \\frac{{1 - \\cos({arg_tex})}}{{{arg_sq_tex}}}"
                if factor_coeff != 1
                else f"\\frac{{1 - \\cos({arg_tex})}}{{{arg_sq_tex}}}"
            )
            rule_km = "បម្លែងដើម្បីប្រើរូបមន្តគោល lim (u → 0) នៃ (1 - cos u)/u² = 1/2។"
            rule_en = "Rewrite to apply the standard identity lim (u → 0) (1 − cos u)/u² = 1/2."
            return self._build_draft(
                orig_parsed,
                prefix_steps,
                var_latex,
                together_expr,
                to_orig(together_expr),
                rewrite_latex,
                to_orig(rewrite_expr),
                answer,
                rule_km,
                rule_en,
            )

        return None

    def _solve_nonzero_point(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """Apply change of variable t = x - a (so x = a + t, t -> 0) and simplify."""
        x = parsed.var
        a = parsed.point
        t = sp.Symbol("t") if x.name != "t" else sp.Symbol("u")

        # Must be 0/0 at x = a
        together_orig = sp.together(parsed.expr)
        orig_num, orig_den = sp.fraction(together_orig)
        try:
            if sp.simplify(orig_num.subs(x, a)) != 0 or sp.simplify(orig_den.subs(x, a)) != 0:
                return None
        except Exception:
            return None

        shifted = sp.trigsimp(sp.expand_trig(parsed.expr.subs(x, a + t)))

        var_latex = sp.latex(x)
        point_latex = sp.latex(a)
        t_latex = sp.latex(t)

        exp1_km, exp1_en = kp.trig_limit_step1_explanation(var_latex, point_latex)
        exp2_km, exp2_en = kp.trig_limit_change_var_explanation(var_latex, point_latex)

        prefix_steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=(
                        f"L = \\lim_{{{var_latex} \\to {point_latex}}} {sp.latex(parsed.expr)}"
                        f"{kp.FORMAL_INDETERMINATE_0_0_LATEX}"
                    ),
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=parsed.expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_CHANGE_VAR,
                    formal_latex=(
                        f"{t_latex} = {var_latex} - {point_latex} \\Rightarrow "
                        f"{var_latex} = {point_latex} + {t_latex},\\; "
                        f"({var_latex} \\to {point_latex} \\Rightarrow {t_latex} \\to 0)"
                    ),
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=parsed.expr,
                check_kind="symbolic",
            ),
        ]

        return self._solve_at_zero(
            expr=shifted,
            var=t,
            orig_parsed=parsed,
            prefix_steps=prefix_steps,
        )

    def _build_draft(
        self,
        orig_parsed: ParsedLimit,
        prefix_steps: list[DraftStep],
        var_latex: str,
        step_expr_in_var: sp.Expr,
        step_expr_in_orig: sp.Expr,
        rewrite_latex: str,
        rewrite_expr_in_orig: sp.Expr,
        answer: sp.Expr,
        rule_km: str,
        rule_en: str,
    ) -> SolverDraft:
        steps = list(prefix_steps)
        step_num = len(steps) + 1
        answer_latex = sp.latex(answer)

        if not prefix_steps:
            exp1_km, exp1_en = kp.trig_limit_step1_explanation(var_latex, "0")
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=(
                            f"\\lim_{{{var_latex} \\to 0}} {sp.latex(step_expr_in_var)}"
                            f"{kp.FORMAL_INDETERMINATE_0_0_LATEX}"
                        ),
                        explanation_km=exp1_km,
                        explanation_en=exp1_en,
                    ),
                    sympy_expr=step_expr_in_orig,
                    check_kind="symbolic",
                )
            )
            step_num += 1
        else:
            exp_sub_km, exp_sub_en = kp.trig_limit_identity_explanation(
                "Simplify the substituted trigonometric expression as the new variable approaches 0.",
                "ជំនួសអថេរថ្មី និងសម្រួលកន្សោមត្រីកោណមាត្រពេលអថេរថ្មីខិតទៅរក 0។",
            )
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=f"L = \\lim_{{{var_latex} \\to 0}} {sp.latex(step_expr_in_var)}",
                        explanation_km=exp_sub_km,
                        explanation_en=exp_sub_en,
                    ),
                    sympy_expr=step_expr_in_orig,
                    check_kind="symbolic",
                )
            )
            step_num += 1

        # Rewrite step isolating the standard identity
        exp_id_km, exp_id_en = kp.trig_limit_identity_explanation(rule_en, rule_km)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"= \\lim_{{{var_latex} \\to 0}} {rewrite_latex}",
                    explanation_km=exp_id_km,
                    explanation_en=exp_id_en,
                ),
                sympy_expr=rewrite_expr_in_orig,
                check_kind="symbolic",
            )
        )
        step_num += 1

        # Final evaluated step
        exp_eval_km, exp_eval_en = kp.trig_limit_eval_explanation(answer_latex)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"= {answer_latex}",
                    explanation_km=exp_eval_km,
                    explanation_en=exp_eval_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            )
        )

        orig_var_tex = sp.latex(orig_parsed.var)
        orig_pt_tex = sp.latex(orig_parsed.point)
        final_answer_latex = (
            f"\\lim_{{{orig_var_tex} \\to {orig_pt_tex}}} {sp.latex(orig_parsed.expr)} = {answer_latex}"
        )

        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=final_answer_latex,
            allow_infinity=False,
        )
