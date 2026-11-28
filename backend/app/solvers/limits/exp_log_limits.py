"""
Grade 12 Exponential & Logarithmic Limits Solver — KhmerMath

Supports:
  1. Standard 0/0 forms as `x -> 0`:
     - `lim_{x -> 0} (e^{kx} - 1) / (bx) = k / b`
     - `lim_{x -> 0} (a^{kx} - 1) / (bx) = (k * ln a) / b`
     - `lim_{x -> 0} ln(1 + kx) / (bx) = k / b`
  2. Standard comparative growth forms:
     - `lim_{x -> +∞} ln(x) / x^n = 0` (`n > 0`)
     - `lim_{x -> +∞} e^{kx} / x^n = +∞` (`k > 0, n > 0`)
     - `lim_{x -> -∞} x^n * e^{kx} = 0` (`k > 0, n > 0`)
     - `lim_{x -> 0^+} x^n * ln(x) = 0` (`n > 0`)
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _match_const_times_var_power(
    expr: sp.Expr, var: sp.Symbol, power: int
) -> Optional[sp.Expr]:
    """If `expr == c * var**power` with non-zero real constant `c`, return `c`."""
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


def _match_positive_power(expr: sp.Expr, var: sp.Symbol) -> Optional[tuple[sp.Expr, int]]:
    """If `expr == c * var**n` for integer `n >= 1` and real `c != 0`, return `(c, n)`."""
    try:
        poly = sp.Poly(sp.expand(expr), var)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    n = poly.degree()
    if n < 1:
        return None
    coeffs = poly.all_coeffs()
    if any(k != 0 for k in coeffs[1:]):
        return None
    c = sp.simplify(coeffs[0])
    if c == 0 or not c.is_real:
        return None
    return c, n


def _match_exp_minus_one(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """
    Match `c * (base**(k * var) - 1)` where `base > 0, base != 1`, `c != 0`, `k != 0`.
    Returns `(c, base, k)` where `base == sp.E` for `e^(k*var)`.
    """
    expanded = sp.expand(expr)
    terms = list(sp.Add.make_args(expanded))
    if len(terms) != 2:
        return None

    exp_term = None
    const_term = None
    for t in terms:
        if t.has(var):
            exp_term = t
        else:
            const_term = t

    if exp_term is None or const_term is None:
        return None

    coeff, rest = exp_term.as_coeff_Mul()
    if coeff == 0 or sp.simplify(coeff + const_term) != 0:
        return None

    if isinstance(rest, sp.exp):
        base = sp.E
        arg = rest.args[0]
    elif isinstance(rest, sp.Pow) and not rest.base.has(var) and rest.exp.has(var):
        base = sp.simplify(rest.base)
        arg = rest.exp
        if not (base.is_real and bool(base > 0) and base != 1):
            return None
    else:
        return None

    k = _match_const_times_var_power(arg, var, 1)
    if k is None:
        return None

    return sp.simplify(coeff), base, k


def _match_ln_one_plus_kx(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """Match `c * ln(1 + k * var)` with real non-zero `c, k`. Returns `(c, k)`."""
    coeff, rest = expr.as_coeff_Mul()
    if coeff == 0 or not coeff.is_real or not isinstance(rest, sp.log):
        return None
    arg = sp.expand(rest.args[0])
    try:
        poly = sp.Poly(arg, var)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 1:
        return None
    k, const = [sp.simplify(v) for v in poly.all_coeffs()]
    if const != 1 or k == 0 or not k.is_real:
        return None
    return sp.simplify(coeff), k


def _match_exp_term(expr: sp.Expr, var: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """Match `c * exp(k * var)` with real `c != 0, k > 0`. Returns `(c, k)`."""
    coeff, rest = expr.as_coeff_Mul()
    if coeff == 0 or not coeff.is_real or not isinstance(rest, sp.exp):
        return None
    k = _match_const_times_var_power(rest.args[0], var, 1)
    if k is None or not bool(k > 0):
        return None
    return sp.simplify(coeff), k


def _match_ln_kx(expr: sp.Expr, var: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """Match `c * ln(k * var)` with real `c != 0, k > 0`. Returns `(c, k)`."""
    coeff, rest = expr.as_coeff_Mul()
    if coeff == 0 or not coeff.is_real or not isinstance(rest, sp.log):
        return None
    k = _match_const_times_var_power(rest.args[0], var, 1)
    if k is None or not bool(k > 0):
        return None
    return sp.simplify(coeff), k


class ExpLogLimitsSolver:
    """Sub-solver for Grade 12 exponential and logarithmic limits."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction == "+-" and parsed.point == 0:
            return self._try_zero_over_zero(parsed)
        if parsed.point is sp.oo:
            return self._try_pos_infinity(parsed)
        if parsed.point == -sp.oo:
            return self._try_neg_infinity(parsed)
        if parsed.point == 0 and parsed.direction == "+":
            return self._try_zero_plus(parsed)
        return None

    def _try_zero_over_zero(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)
        b = _match_const_times_var_power(den, x, 1)
        if b is None:
            return None

        var_tex = sp.latex(x)

        # 1. (e^{kx} - 1)/(bx) or (a^{kx} - 1)/(bx)
        exp_match = _match_exp_minus_one(num, x)
        if exp_match is not None:
            c, base, k = exp_match
            ratio = sp.simplify(c * k / b)
            kx_tex = sp.latex(k * x)

            if base == sp.E:
                answer = ratio
                rewrite_expr = ratio * (sp.exp(k * x) - 1) / (k * x)
                rewrite_tex = (
                    f"{sp.latex(ratio)} \\cdot \\frac{{e^{{{kx_tex}}} - 1}}{{{kx_tex}}}"
                    if ratio != 1
                    else f"\\frac{{e^{{{kx_tex}}} - 1}}{{{kx_tex}}}"
                )
                rule_km = "បម្លែងដើម្បីប្រើរូបមន្តគោល lim (u → 0) នៃ (eᵘ - 1)/u = 1។"
                rule_en = "Rewrite to apply the standard identity lim (u → 0) (eᵘ − 1)/u = 1."
            else:
                answer = sp.simplify(ratio * sp.log(base))
                rewrite_expr = ratio * (base ** (k * x) - 1) / (k * x)
                base_tex = sp.latex(base)
                rewrite_tex = (
                    f"{sp.latex(ratio)} \\cdot \\frac{{{base_tex}^{{{kx_tex}}} - 1}}{{{kx_tex}}}"
                    if ratio != 1
                    else f"\\frac{{{base_tex}^{{{kx_tex}}} - 1}}{{{kx_tex}}}"
                )
                rule_km = f"បម្លែងដើម្បីប្រើរូបមន្តគោល lim (u → 0) នៃ (aᵘ - 1)/u = ln a (a = {base_tex})។"
                rule_en = f"Rewrite to apply the standard identity lim (u → 0) (aᵘ − 1)/u = ln(a) with a = {base_tex}."

            return self._build_3step_draft(
                parsed=parsed,
                point_tex="0",
                indet_tex=kp.FORMAL_INDETERMINATE_0_0_LATEX,
                form_label="0/0",
                orig_expr=together_expr,
                rewrite_tex=rewrite_tex,
                rewrite_expr=rewrite_expr,
                answer=answer,
                rule_km=rule_km,
                rule_en=rule_en,
                allow_infinity=False,
            )

        # 2. ln(1 + kx) / (bx)
        ln_match = _match_ln_one_plus_kx(num, x)
        if ln_match is not None:
            c, k = ln_match
            ratio = sp.simplify(c * k / b)
            answer = ratio
            kx_tex = sp.latex(k * x)
            rewrite_expr = ratio * sp.log(1 + k * x) / (k * x)
            rewrite_tex = (
                f"{sp.latex(ratio)} \\cdot \\frac{{\\ln(1 + {kx_tex})}}{{{kx_tex}}}"
                if ratio != 1
                else f"\\frac{{\\ln(1 + {kx_tex})}}{{{kx_tex}}}"
            )
            rule_km = "បម្លែងដើម្បីប្រើរូបមន្តគោល lim (u → 0) នៃ ln(1 + u)/u = 1។"
            rule_en = "Rewrite to apply the standard identity lim (u → 0) ln(1 + u)/u = 1."
            return self._build_3step_draft(
                parsed=parsed,
                point_tex="0",
                indet_tex=kp.FORMAL_INDETERMINATE_0_0_LATEX,
                form_label="0/0",
                orig_expr=together_expr,
                rewrite_tex=rewrite_tex,
                rewrite_expr=rewrite_expr,
                answer=answer,
                rule_km=rule_km,
                rule_en=rule_en,
                allow_infinity=False,
            )

        return None

    def _try_pos_infinity(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)
        den_pow = _match_positive_power(den, x)
        if den_pow is None:
            return None
        b, n = den_pow
        var_tex = sp.latex(x)
        x_n_tex = var_tex if n == 1 else f"{var_tex}^{{{n}}}"

        # 1. c * ln(kx) / (b * x^n) -> 0
        ln_num = _match_ln_kx(num, x)
        if ln_num is not None:
            c, k = ln_num
            coeff = sp.simplify(c / b)
            rewrite_expr = coeff * (sp.log(k * x) / x**n)
            rewrite_tex = (
                f"{sp.latex(coeff)} \\cdot \\frac{{\\ln({sp.latex(k * x)})}}{{{x_n_tex}}}"
                if coeff != 1
                else f"\\frac{{\\ln({sp.latex(k * x)})}}{{{x_n_tex}}}"
            )
            return self._build_3step_draft(
                parsed=parsed,
                point_tex=r"+\infty",
                indet_tex=kp.FORMAL_INDETERMINATE_INF_INF_LATEX,
                form_label="∞/∞",
                orig_expr=together_expr,
                rewrite_tex=rewrite_tex,
                rewrite_expr=rewrite_expr,
                answer=sp.Integer(0),
                rule_km=f"ប្រើលីមីតប្រៀបធៀប lim (x → +∞) នៃ ln(x)/xⁿ = 0 (n = {n} > 0)។",
                rule_en=f"Apply the comparative growth limit lim (x → +∞) ln(x)/xⁿ = 0 (n = {n} > 0).",
                allow_infinity=True,
            )

        # 2. c * e^{kx} / (b * x^n) -> ±∞
        exp_num = _match_exp_term(num, x)
        if exp_num is not None:
            c, k = exp_num
            coeff = sp.simplify(c / b)
            answer = sp.oo if bool(coeff > 0) else -sp.oo
            rewrite_expr = coeff * (sp.exp(k * x) / x**n)
            rewrite_tex = (
                f"{sp.latex(coeff)} \\cdot \\frac{{e^{{{sp.latex(k * x)}}}}}{{{x_n_tex}}}"
                if coeff != 1
                else f"\\frac{{e^{{{sp.latex(k * x)}}}}}{{{x_n_tex}}}"
            )
            return self._build_3step_draft(
                parsed=parsed,
                point_tex=r"+\infty",
                indet_tex=kp.FORMAL_INDETERMINATE_INF_INF_LATEX,
                form_label="∞/∞",
                orig_expr=together_expr,
                rewrite_tex=rewrite_tex,
                rewrite_expr=rewrite_expr,
                answer=answer,
                rule_km=f"ប្រើលីមីតប្រៀបធៀប lim (x → +∞) នៃ eˣ/xⁿ = +∞ (អនុគមន៍អ៊ិចស្ប៉ូណង់ស្យែលកើនលឿនជាងពហុធា)។",
                rule_en=f"Apply the comparative growth limit lim (x → +∞) eˣ/xⁿ = +∞ (exponentials grow faster than powers).",
                allow_infinity=True,
            )

        return None

    def _try_neg_infinity(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """Match `c * x^n * e^{kx}` as `x -> -∞` -> `0`."""
        x = parsed.var
        expr = parsed.expr
        exp_atoms = list(expr.atoms(sp.exp))
        if len(exp_atoms) != 1:
            return None
        exp_node = exp_atoms[0]
        k = _match_const_times_var_power(exp_node.args[0], x, 1)
        if k is None or not bool(k > 0):
            return None

        poly_factor = sp.simplify(expr / exp_node)
        pow_info = _match_positive_power(poly_factor, x)
        if pow_info is None:
            return None
        c, n = pow_info
        var_tex = sp.latex(x)
        x_n_tex = var_tex if n == 1 else f"{var_tex}^{{{n}}}"
        rewrite_tex = (
            f"{sp.latex(c)} \\cdot {x_n_tex} e^{{{sp.latex(k * x)}}}"
            if c != 1
            else f"{x_n_tex} e^{{{sp.latex(k * x)}}}"
        )
        return self._build_3step_draft(
            parsed=parsed,
            point_tex=r"-\infty",
            indet_tex=kp.FORMAL_INDETERMINATE_ZERO_INF_LATEX,
            form_label="∞ · 0",
            orig_expr=expr,
            rewrite_tex=rewrite_tex,
            rewrite_expr=expr,
            answer=sp.Integer(0),
            rule_km=f"ប្រើលីមីតគោល lim (x → -∞) នៃ xⁿ·eˣ = 0 (n = {n} > 0)។",
            rule_en=f"Apply the standard Grade 12 limit lim (x → −∞) xⁿ·eˣ = 0 (n = {n} > 0).",
            allow_infinity=False,
        )

    def _try_zero_plus(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """Match `c * x^n * ln(kx)` as `x -> 0^+` -> `0`."""
        x = parsed.var
        expr = parsed.expr
        log_atoms = list(expr.atoms(sp.log))
        if len(log_atoms) != 1:
            return None
        log_node = log_atoms[0]
        k = _match_const_times_var_power(log_node.args[0], x, 1)
        if k is None or not bool(k > 0):
            return None

        poly_factor = sp.simplify(expr / log_node)
        pow_info = _match_positive_power(poly_factor, x)
        if pow_info is None:
            return None
        c, n = pow_info
        var_tex = sp.latex(x)
        x_n_tex = var_tex if n == 1 else f"{var_tex}^{{{n}}}"
        rewrite_tex = (
            f"{sp.latex(c)} \\cdot {x_n_tex} \\ln({sp.latex(k * x)})"
            if c != 1
            else f"{x_n_tex} \\ln({sp.latex(k * x)})"
        )
        return self._build_3step_draft(
            parsed=parsed,
            point_tex=r"0^{+}",
            indet_tex=kp.FORMAL_INDETERMINATE_ZERO_INF_LATEX,
            form_label="0 · (-∞)",
            orig_expr=expr,
            rewrite_tex=rewrite_tex,
            rewrite_expr=expr,
            answer=sp.Integer(0),
            rule_km=f"ប្រើលីមីតគោល lim (x → 0⁺) នៃ xⁿ·ln(x) = 0 (n = {n} > 0)។",
            rule_en=f"Apply the standard Grade 12 limit lim (x → 0⁺) xⁿ·ln(x) = 0 (n = {n} > 0).",
            allow_infinity=False,
        )

    def _build_3step_draft(
        self,
        parsed: ParsedLimit,
        point_tex: str,
        indet_tex: str,
        form_label: str,
        orig_expr: sp.Expr,
        rewrite_tex: str,
        rewrite_expr: sp.Expr,
        answer: sp.Expr,
        rule_km: str,
        rule_en: str,
        allow_infinity: bool,
    ) -> SolverDraft:
        var_tex = sp.latex(parsed.var)
        orig_tex = sp.latex(orig_expr)
        answer_tex = (
            r"+\infty"
            if answer is sp.oo
            else (r"-\infty" if answer == -sp.oo else sp.latex(answer))
        )

        exp1_km, exp1_en = kp.exp_log_step1_explanation(form_label)
        exp2_km, exp2_en = kp.exp_log_rewrite_explanation(rule_km, rule_en)
        exp3_km, exp3_en = kp.exp_log_eval_explanation(answer_tex)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=(
                        f"L = \\lim_{{{var_tex} \\to {point_tex}}} {orig_tex}{indet_tex}"
                    ),
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=orig_expr,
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
            final_answer_latex=(
                f"\\lim_{{{var_tex} \\to {point_tex}}} {orig_tex} = {answer_tex}"
            ),
            allow_infinity=allow_infinity,
        )
