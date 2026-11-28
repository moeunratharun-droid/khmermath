"""
Advanced MoEYS Grade 11–12 Limit Solvers — KhmerMath

Extends Topic #17 (Limits) to 100% MoEYS curriculum coverage without touching
the 8 existing working solvers:
  1. `EulerLimitsSolver`: 1^∞ forms `(1 + a/x)^(bx)` as x -> ±∞ and `(1 + ax)^(b/x)` as x -> 0.
  2. `ExpLogFactorSolver`: `e^x - x`, `x - ln(x)`, and `(c1*e^x + a)/(c2*e^x + b)` as x -> +∞.
  3. `TwoSidedCZeroSolver`: two-sided `c/0` limits (constant sign -> ±∞; opposite signs -> DNE `គ្មានលីមីត`).
  4. `ZeroTimesInfTrigSolver`: `0 · ∞` forms `x * cot(ax)` as x -> 0 and `x * sin(a/x)` as x -> ±∞.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _const_coeff_of_var(expr: sp.Expr, x: sp.Symbol, power: int) -> Optional[sp.Expr]:
    """If `expr == c * x**power` with non-zero real constant `c`, return `c`."""
    try:
        coeff = sp.simplify(expr / (x**power))
    except Exception:
        return None
    if coeff.has(x) or coeff == 0 or not coeff.is_real:
        return None
    return coeff


class EulerLimitsSolver:
    """Handles Euler's 1^∞ limits: `(1 + a/x)^(bx)` (x -> ±∞) and `(1 + ax)^(b/x)` (x -> 0)."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        expr = parsed.expr
        if not isinstance(expr, sp.Pow):
            return None

        base, exponent = expr.base, expr.exp
        var_tex = sp.latex(x)

        # Case 1: x -> ±∞, base = 1 + a/x, exp = b*x
        if parsed.point in (sp.oo, -sp.oo):
            a = _const_coeff_of_var(sp.simplify(base - 1), x, -1)
            b = _const_coeff_of_var(exponent, x, 1)
            if a is None or b is None:
                return None

            ab = sp.simplify(a * b)
            answer = sp.simplify(sp.exp(ab))
            inf_tex = r"+\infty" if parsed.point is sp.oo else r"-\infty"
            answer_tex = sp.latex(answer)
            inner_exp_tex = f"\\frac{{{var_tex}}}{{{sp.latex(a)}}}" if a != 1 else var_tex
            rewrite_expr = (base ** (x / a)) ** ab
            rewrite_tex = (
                f"\\left[\\left({sp.latex(base)}\\right)^{{{inner_exp_tex}}}\\right]^{{{sp.latex(ab)}}}"
            )
            return self._build_euler_draft(
                parsed, inf_tex, rewrite_tex, rewrite_expr, answer, answer_tex,
                rule_km="ប្រើរូបមន្តអឺលែរ lim (u → ±∞) នៃ (1 + 1/u)ᵘ = e។",
                rule_en="Apply Euler's limit lim (u → ±∞) (1 + 1/u)ᵘ = e.",
            )

        # Case 2: x -> 0 (two-sided), base = 1 + a*x, exp = b/x
        if parsed.direction == "+-" and parsed.point == 0:
            a = _const_coeff_of_var(sp.simplify(base - 1), x, 1)
            b = _const_coeff_of_var(exponent, x, -1)
            if a is None or b is None:
                return None

            ab = sp.simplify(a * b)
            answer = sp.simplify(sp.exp(ab))
            answer_tex = sp.latex(answer)
            inner_exp_tex = f"\\frac{{1}}{{{sp.latex(a * x)}}}"
            rewrite_expr = (base ** (1 / (a * x))) ** ab
            rewrite_tex = (
                f"\\left[\\left({sp.latex(base)}\\right)^{{{inner_exp_tex}}}\\right]^{{{sp.latex(ab)}}}"
            )
            return self._build_euler_draft(
                parsed, "0", rewrite_tex, rewrite_expr, answer, answer_tex,
                rule_km="ប្រើរូបមន្តអឺលែរ lim (u → 0) នៃ (1 + u)^(1/u) = e។",
                rule_en="Apply Euler's limit lim (u → 0) (1 + u)^(1/u) = e.",
            )

        return None

    def _build_euler_draft(
        self,
        parsed: ParsedLimit,
        point_tex: str,
        rewrite_tex: str,
        rewrite_expr: sp.Expr,
        answer: sp.Expr,
        answer_tex: str,
        rule_km: str,
        rule_en: str,
    ) -> SolverDraft:
        var_tex = sp.latex(parsed.var)
        orig_tex = sp.latex(parsed.expr)
        exp1_km, exp1_en = kp.exp_log_step1_explanation("1^∞")
        exp2_km, exp2_en = kp.exp_log_rewrite_explanation(rule_km, rule_en)
        exp3_km, exp3_en = kp.exp_log_eval_explanation(answer_tex)

        steps = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"L = \\lim_{{{var_tex} \\to {point_tex}}} {orig_tex}{kp.FORMAL_INDETERMINATE_ONE_INF_LATEX}",
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=parsed.expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"= \\lim_{{{var_tex} \\to {point_tex}}} {rewrite_tex}",
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=rewrite_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {answer_tex}",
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
            final_answer_latex=f"\\lim_{{{var_tex} \\to {point_tex}}} {orig_tex} = {answer_tex}",
            allow_infinity=False,
        )


class ExpLogFactorSolver:
    """Handles exp/log ∞ - ∞ (`e^x - x`, `x - ln x`) and ∞/∞ (`(e^x + a)/(e^x + b)`) as x -> +∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.point is not sp.oo:
            return None

        x = parsed.var
        expr = parsed.expr
        var_tex = sp.latex(x)

        # Case 1: Quotient `(c1 * e^{kx} + a) / (c2 * e^{kx} + b)`
        num, den = sp.fraction(sp.together(expr))
        if den != 1:
            exp_atoms = list(expr.atoms(sp.exp))
            if len(exp_atoms) == 1:
                e_node = exp_atoms[0]
                k = _const_coeff_of_var(e_node.args[0], x, 1)
                if k is not None and bool(k > 0):
                    c1 = sp.simplify(sp.expand(num).coeff(e_node))
                    a_const = sp.simplify(sp.expand(num) - c1 * e_node)
                    c2 = sp.simplify(sp.expand(den).coeff(e_node))
                    b_const = sp.simplify(sp.expand(den) - c2 * e_node)
                    if (
                        c1 != 0
                        and c2 != 0
                        and not any(v.has(x) for v in (c1, c2, a_const, b_const))
                    ):
                        n_div = sp.expand(num / e_node)
                        d_div = sp.expand(den / e_node)
                        rewrite_expr = n_div / d_div
                        answer = sp.simplify(c1 / c2)
                        answer_tex = sp.latex(answer)
                        exp1_km, exp1_en = kp.exp_log_step1_explanation("∞/∞")
                        exp2_km, exp2_en = kp.exp_log_rewrite_explanation(
                            f"ចែកភាគយក និងភាគបែងនឹង {sp.latex(e_node)} រួចប្រើ lim (x → +∞) 1/{sp.latex(e_node)} = 0។",
                            f"Divide numerator and denominator by {sp.latex(e_node)} and use lim (x → +∞) 1/{sp.latex(e_node)} = 0.",
                        )
                        exp3_km, exp3_en = kp.exp_log_eval_explanation(answer_tex)
                        steps = [
                            DraftStep(
                                step=SolutionStep(
                                    step_number=1,
                                    formal_khmer_prefix=kp.FORMAL_LET,
                                    formal_latex=f"L = \\lim_{{{var_tex} \\to +\\infty}} {sp.latex(expr)}{kp.FORMAL_INDETERMINATE_INF_INF_LATEX}",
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
                                    formal_latex=f"= \\lim_{{{var_tex} \\to +\\infty}} \\frac{{{sp.latex(n_div)}}}{{{sp.latex(d_div)}}}",
                                    explanation_km=exp2_km,
                                    explanation_en=exp2_en,
                                ),
                                sympy_expr=rewrite_expr,
                                check_kind="symbolic",
                            ),
                            DraftStep(
                                step=SolutionStep(
                                    step_number=3,
                                    formal_khmer_prefix="",
                                    formal_latex=f"= {answer_tex}",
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
                            final_answer_latex=f"\\lim_{{{var_tex} \\to +\\infty}} {sp.latex(expr)} = {answer_tex}",
                            allow_infinity=False,
                        )

        # Case 2: Sum `c * e^{kx} + poly(x)` -> factor out `e^{kx}`
        if isinstance(expr, sp.Add):
            exp_atoms = list(expr.atoms(sp.exp))
            if len(exp_atoms) == 1 and not expr.atoms(sp.log):
                e_node = exp_atoms[0]
                k = _const_coeff_of_var(e_node.args[0], x, 1)
                if k is not None and bool(k > 0):
                    c = sp.simplify(expr.coeff(e_node))
                    rest = sp.expand(expr - c * e_node)
                    if c != 0 and not c.has(x) and rest.has(x):
                        try:
                            sp.Poly(rest, x)
                        except (sp.PolynomialError, sp.GeneratorsNeeded):
                            return None
                        inner = c + rest / e_node
                        rewrite_expr = e_node * inner
                        answer = sp.oo if bool(c > 0) else -sp.oo
                        answer_tex = r"+\infty" if answer is sp.oo else r"-\infty"
                        exp1_km, exp1_en = kp.exp_log_step1_explanation("∞ - ∞")
                        exp2_km, exp2_en = kp.exp_log_rewrite_explanation(
                            f"ទាញ {sp.latex(e_node)} ជាកត្តារួម រួចប្រើ lim (x → +∞) xⁿ/{sp.latex(e_node)} = 0។",
                            f"Factor out {sp.latex(e_node)} and apply lim (x → +∞) xⁿ/{sp.latex(e_node)} = 0.",
                        )
                        exp3_km, exp3_en = kp.exp_log_eval_explanation(answer_tex)
                        steps = [
                            DraftStep(
                                step=SolutionStep(
                                    step_number=1,
                                    formal_khmer_prefix=kp.FORMAL_LET,
                                    formal_latex=f"L = \\lim_{{{var_tex} \\to +\\infty}} \\left({sp.latex(expr)}\\right){kp.FORMAL_INDETERMINATE_INF_MINUS_INF_LATEX}",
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
                                    formal_latex=f"= \\lim_{{{var_tex} \\to +\\infty}} {sp.latex(e_node)}\\left({sp.latex(inner)}\\right)",
                                    explanation_km=exp2_km,
                                    explanation_en=exp2_en,
                                ),
                                sympy_expr=rewrite_expr,
                                check_kind="symbolic",
                            ),
                            DraftStep(
                                step=SolutionStep(
                                    step_number=3,
                                    formal_khmer_prefix="",
                                    formal_latex=f"= {answer_tex}",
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
                            final_answer_latex=f"\\lim_{{{var_tex} \\to +\\infty}} \\left({sp.latex(expr)}\\right) = {answer_tex}",
                            allow_infinity=True,
                        )

            # Case 3: Sum `c * x + d * ln(kx) + q` -> factor out `x`
            log_atoms = list(expr.atoms(sp.log))
            if len(log_atoms) == 1 and not expr.atoms(sp.exp):
                log_node = log_atoms[0]
                k = _const_coeff_of_var(log_node.args[0], x, 1)
                if k is not None and bool(k > 0):
                    d = sp.simplify(expr.coeff(log_node))
                    rest = sp.expand(expr - d * log_node)
                    if d != 0 and not d.has(x) and rest.has(x):
                        try:
                            poly = sp.Poly(rest, x)
                        except (sp.PolynomialError, sp.GeneratorsNeeded):
                            return None
                        if poly.degree() >= 1:
                            lead_c = sp.simplify(poly.LC())
                            deg = poly.degree()
                            inner = sp.expand(rest / x**deg) + d * log_node / x**deg
                            rewrite_expr = x**deg * inner
                            answer = sp.oo if bool(lead_c > 0) else -sp.oo
                            answer_tex = r"+\infty" if answer is sp.oo else r"-\infty"
                            x_pow_tex = var_tex if deg == 1 else f"{var_tex}^{{{deg}}}"
                            exp1_km, exp1_en = kp.exp_log_step1_explanation("∞ - ∞")
                            exp2_km, exp2_en = kp.exp_log_rewrite_explanation(
                                f"ទាញ {x_pow_tex} ជាកត្តារួម រួចប្រើ lim (x → +∞) ln(x)/{x_pow_tex} = 0។",
                                f"Factor out {x_pow_tex} and apply lim (x → +∞) ln(x)/{x_pow_tex} = 0.",
                            )
                            exp3_km, exp3_en = kp.exp_log_eval_explanation(answer_tex)
                            steps = [
                                DraftStep(
                                    step=SolutionStep(
                                        step_number=1,
                                        formal_khmer_prefix=kp.FORMAL_LET,
                                        formal_latex=f"L = \\lim_{{{var_tex} \\to +\\infty}} \\left({sp.latex(expr)}\\right){kp.FORMAL_INDETERMINATE_INF_MINUS_INF_LATEX}",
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
                                        formal_latex=f"= \\lim_{{{var_tex} \\to +\\infty}} {x_pow_tex}\\left({sp.latex(inner)}\\right)",
                                        explanation_km=exp2_km,
                                        explanation_en=exp2_en,
                                    ),
                                    sympy_expr=rewrite_expr,
                                    check_kind="symbolic",
                                ),
                                DraftStep(
                                    step=SolutionStep(
                                        step_number=3,
                                        formal_khmer_prefix="",
                                        formal_latex=f"= {answer_tex}",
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
                                final_answer_latex=f"\\lim_{{{var_tex} \\to +\\infty}} \\left({sp.latex(expr)}\\right) = {answer_tex}",
                                allow_infinity=True,
                            )

        return None


class TwoSidedCZeroSolver:
    """Handles two-sided `c/0` (c ≠ 0) limits: constant sign -> ±∞, opposite signs -> DNE."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return None

        x = parsed.var
        a = parsed.point
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        try:
            num_val = sp.simplify(num.subs(x, a))
            den_val = sp.simplify(den.subs(x, a))
        except Exception:
            return None

        if den_val != 0 or num_val == 0:
            return None
        if num_val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or num_val.is_real is not True:
            return None

        try:
            s_pos = sp.limit(sp.sign(den), x, a, dir="+")
            s_neg = sp.limit(sp.sign(den), x, a, dir="-")
        except Exception:
            return None

        if s_pos not in (1, -1) or s_neg not in (1, -1):
            return None

        var_tex = sp.latex(x)
        pt_tex = sp.latex(a)
        orig_tex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        num_sign = 1 if bool(num_val > 0) else -1

        # Case 1: Constant sign around a (e.g. (x - a)^2 -> 0^+)
        if s_pos == s_neg:
            den_sign = int(s_pos)
            answer = sp.oo if (num_sign * den_sign > 0) else -sp.oo
            ans_tex = r"+\infty" if answer is sp.oo else r"-\infty"
            zero_tex = "0^{+}" if den_sign > 0 else "0^{-}"
            zero_txt = "0⁺" if den_sign > 0 else "0⁻"

            exp1_km, exp1_en = kp.one_sided_step1_explanation(var_tex, pt_tex)
            exp2_km, exp2_en = kp.one_sided_step2_explanation(sp.latex(num_val), zero_txt)
            exp3_km, exp3_en = kp.one_sided_step3_explanation(ans_tex)
            num_body = f"\\left({sp.latex(num)}\\right)" if isinstance(num, sp.Add) else sp.latex(num)
            den_body = f"\\left({sp.latex(den)}\\right)" if isinstance(den, sp.Add) else sp.latex(den)

            steps = [
                DraftStep(
                    step=SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_LET,
                        formal_latex=f"L = \\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex}",
                        explanation_km=exp1_km,
                        explanation_en=exp1_en,
                    ),
                    sympy_expr=together_expr,
                    check_kind="symbolic",
                ),
                DraftStep(
                    step=SolutionStep(
                        step_number=2,
                        formal_khmer_prefix=kp.FORMAL_BECAUSE,
                        formal_latex=(
                            f"\\lim_{{{var_tex} \\to {pt_tex}}} {num_body} = {sp.latex(num_val)} \\neq 0"
                            f"\\text{{ និង }} \\lim_{{{var_tex} \\to {pt_tex}}} {den_body} = {zero_tex}"
                        ),
                        explanation_km=exp2_km,
                        explanation_en=exp2_en,
                    ),
                    sympy_expr=together_expr,
                    check_kind="symbolic",
                ),
                DraftStep(
                    step=SolutionStep(
                        step_number=3,
                        formal_khmer_prefix="",
                        formal_latex=f"= {ans_tex}",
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
                final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} = {ans_tex}",
                allow_infinity=True,
            )

        # Case 2: Opposite signs on left and right -> DNE (គ្មានលីមីត)
        right_ans = r"+\infty" if (num_sign * int(s_pos) > 0) else r"-\infty"
        left_ans = r"+\infty" if (num_sign * int(s_neg) > 0) else r"-\infty"
        exp1_km, exp1_en = kp.one_sided_step1_explanation(var_tex, pt_tex)
        exp_dne_km, exp_dne_en = kp.limit_two_sided_dne_explanation(var_tex, pt_tex)

        steps = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"L = \\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex}",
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
                        f"\\lim_{{{var_tex} \\to {pt_tex}^{{+}}}} {orig_tex} = {right_ans},\\; "
                        f"\\lim_{{{var_tex} \\to {pt_tex}^{{-}}}} {orig_tex} = {left_ans}"
                    ),
                    explanation_km=exp_dne_km,
                    explanation_en=exp_dne_en,
                ),
                sympy_expr=together_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_BECAUSE,
                    formal_latex=(
                        f"\\lim_{{{var_tex} \\to {pt_tex}^{{+}}}} f({var_tex}) \\neq "
                        f"\\lim_{{{var_tex} \\to {pt_tex}^{{-}}}} f({var_tex}) \\Rightarrow {kp.FORMAL_DNE_LATEX}"
                    ),
                    explanation_km=exp_dne_km,
                    explanation_en=exp_dne_en,
                ),
                sympy_expr=together_expr,
                check_kind="symbolic",
            ),
        ]
        return SolverDraft(
            steps=steps,
            final_sympy_expr=sp.nan,
            final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} \\; {kp.FORMAL_DNE_LATEX}",
            allow_infinity=False,
            is_dne=True,
        )


class ZeroTimesInfTrigSolver:
    """Handles 0·∞ trig forms: `x * cot(ax)` as x -> 0 and `x * sin(a/x)` as x -> ±∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        expr = parsed.expr
        var_tex = sp.latex(x)

        # Case 1: c * x * cot(a*x) as x -> 0
        if parsed.direction == "+-" and parsed.point == 0:
            cot_atoms = list(expr.atoms(sp.cot))
            if len(cot_atoms) == 1:
                cot_node = cot_atoms[0]
                a = _const_coeff_of_var(cot_node.args[0], x, 1)
                c = _const_coeff_of_var(sp.simplify(expr / cot_node), x, 1)
                if a is not None and c is not None:
                    answer = sp.simplify(c / a)
                    ans_tex = sp.latex(answer)
                    ax_tex = sp.latex(a * x)
                    rewrite_expr = answer * ((a * x) / sp.sin(a * x)) * sp.cos(a * x)
                    rewrite_tex = (
                        f"{ans_tex} \\cdot \\frac{{{ax_tex}}}{{\\sin({ax_tex})}} \\cdot \\cos({ax_tex})"
                        if answer != 1
                        else f"\\frac{{{ax_tex}}}{{\\sin({ax_tex})}} \\cdot \\cos({ax_tex})"
                    )
                    exp1_km, exp1_en = kp.exp_log_step1_explanation("0 · ∞")
                    exp2_km, exp2_en = kp.trig_limit_identity_explanation(
                        "Rewrite cot(ax) = cos(ax)/sin(ax) and use lim (u → 0) u/sin(u) = 1.",
                        "បម្លែង cot(ax) = cos(ax)/sin(ax) រួចប្រើរូបមន្ត lim (u → 0) u/sin(u) = 1។",
                    )
                    exp3_km, exp3_en = kp.trig_limit_eval_explanation(ans_tex)
                    steps = [
                        DraftStep(
                            step=SolutionStep(
                                step_number=1,
                                formal_khmer_prefix=kp.FORMAL_LET,
                                formal_latex=f"L = \\lim_{{{var_tex} \\to 0}} {sp.latex(expr)}{kp.FORMAL_INDETERMINATE_ZERO_INF_LATEX}",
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
                                formal_latex=f"= \\lim_{{{var_tex} \\to 0}} {rewrite_tex}",
                                explanation_km=exp2_km,
                                explanation_en=exp2_en,
                            ),
                            sympy_expr=rewrite_expr,
                            check_kind="symbolic",
                        ),
                        DraftStep(
                            step=SolutionStep(
                                step_number=3,
                                formal_khmer_prefix="",
                                formal_latex=f"= {ans_tex}",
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
                        final_answer_latex=f"\\lim_{{{var_tex} \\to 0}} {sp.latex(expr)} = {ans_tex}",
                    )

        # Case 2: c * x * sin(a/x) or c * x * tan(a/x) as x -> ±∞
        if parsed.point in (sp.oo, -sp.oo):
            trig_atoms = list(expr.atoms(sp.sin, sp.tan))
            if len(trig_atoms) == 1:
                t_node = trig_atoms[0]
                a = _const_coeff_of_var(t_node.args[0], x, -1)
                c = _const_coeff_of_var(sp.simplify(expr / t_node), x, 1)
                if a is not None and c is not None:
                    answer = sp.simplify(c * a)
                    ans_tex = sp.latex(answer)
                    inf_tex = r"+\infty" if parsed.point is sp.oo else r"-\infty"
                    u_expr = a / x
                    u_tex = sp.latex(u_expr)
                    fn_tex = r"\sin" if isinstance(t_node, sp.sin) else r"\tan"
                    rewrite_expr = answer * (t_node / u_expr)
                    rewrite_tex = (
                        f"{ans_tex} \\cdot \\frac{{{fn_tex}\\left({u_tex}\\right)}}{{{u_tex}}}"
                        if answer != 1
                        else f"\\frac{{{fn_tex}\\left({u_tex}\\right)}}{{{u_tex}}}"
                    )
                    exp1_km, exp1_en = kp.exp_log_step1_explanation("∞ · 0")
                    exp2_km, exp2_en = kp.trig_limit_identity_explanation(
                        "Rewrite as a 0/0 fraction with u = a/x → 0 and apply lim (u → 0) sin(u)/u = 1.",
                        "បម្លែងទៅជាប្រភាគ 0/0 ដោយ u = a/x → 0 រួចប្រើរូបមន្តលីមីតត្រីកោណមាត្រគោលស្មើ 1។",
                    )
                    exp3_km, exp3_en = kp.trig_limit_eval_explanation(ans_tex)
                    steps = [
                        DraftStep(
                            step=SolutionStep(
                                step_number=1,
                                formal_khmer_prefix=kp.FORMAL_LET,
                                formal_latex=f"L = \\lim_{{{var_tex} \\to {inf_tex}}} {sp.latex(expr)}{kp.FORMAL_INDETERMINATE_ZERO_INF_LATEX}",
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
                                formal_latex=f"= \\lim_{{{var_tex} \\to {inf_tex}}} {rewrite_tex}",
                                explanation_km=exp2_km,
                                explanation_en=exp2_en,
                            ),
                            sympy_expr=rewrite_expr,
                            check_kind="symbolic",
                        ),
                        DraftStep(
                            step=SolutionStep(
                                step_number=3,
                                formal_khmer_prefix="",
                                formal_latex=f"= {ans_tex}",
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
                        final_answer_latex=f"\\lim_{{{var_tex} \\to {inf_tex}}} {sp.latex(expr)} = {ans_tex}",
                    )

        return None
