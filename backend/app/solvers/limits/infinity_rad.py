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


def _parse_rad_linear_side(
    expr: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr, sp.Expr]], sp.Expr, sp.Expr]]:
    """
    Parse a sum of optional `alpha * sqrt(a*x^2 + b*x + c)` terms (`a > 0`) plus
    an optional linear polynomial `p*x + q`.
    Returns `(list_of_(alpha, radicand, a, b, c), p, q)` or `None`.
    """
    rad_items: list[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr, sp.Expr]] = []
    poly_terms: list[sp.Expr] = []

    for term in sp.Add.make_args(expr):
        coeff, rest = term.as_independent(x, as_Add=False)
        if coeff == 0 or not coeff.is_real:
            return None
        q_info = _extract_quadratic_sqrt(rest, x)
        if q_info is not None:
            radicand, a, b, c = q_info
            rad_items.append((sp.simplify(coeff), radicand, a, b, c))
        else:
            poly_terms.append(term)

    poly_sum = sp.expand(sp.Add(*poly_terms)) if poly_terms else sp.Integer(0)
    if poly_sum == 0:
        p, q = sp.Integer(0), sp.Integer(0)
    else:
        try:
            poly = sp.Poly(poly_sum, x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None
        if poly.degree() > 1:
            return None
        p = sp.simplify(poly.nth(1))
        q = sp.simplify(poly.nth(0))
        if not (p.is_real and q.is_real):
            return None

    return rad_items, p, q


def _format_rad_side_over_x(
    rad_items: list[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr, sp.Expr]],
    p: sp.Expr,
    q: sp.Expr,
    x: sp.Symbol,
    is_pos: bool,
) -> tuple[sp.Expr, str, sp.Expr]:
    """
    Given a `rad_linear_side`, return `(expr_over_x, latex_over_x, limit_val)` where
    `sqrt(x^2) = |x| = +x` (for `x -> +∞`) or `-x` (for `x -> -∞`).
    """
    sign_val = sp.Integer(1) if is_pos else sp.Integer(-1)
    parts_expr: list[sp.Expr] = []
    parts_tex: list[str] = []
    lim_val = sp.Integer(0)

    for idx, (alpha, radicand, a, _b, _c) in enumerate(rad_items):
        rad_inner = sp.expand(radicand / x**2)
        signed_alpha = sp.simplify(alpha * sign_val)
        parts_expr.append(signed_alpha * sp.sqrt(rad_inner))
        lim_val += signed_alpha * sp.sqrt(a)

        is_neg = signed_alpha.could_extract_minus_sign()
        mag = sp.simplify(-signed_alpha if is_neg else signed_alpha)
        mag_tex = "" if mag == 1 else sp.latex(mag)
        if not parts_tex:
            prefix = "-" if is_neg else ""
        else:
            prefix = " - " if is_neg else " + "
        parts_tex.append(f"{prefix}{mag_tex}\\sqrt{{{sp.latex(rad_inner)}}}")

    if p != 0:
        parts_expr.append(p)
        lim_val += p
        is_neg = p.could_extract_minus_sign()
        mag_tex = sp.latex(sp.simplify(-p if is_neg else p))
        prefix = ("-" if is_neg else "") if not parts_tex else (" - " if is_neg else " + ")
        parts_tex.append(f"{prefix}{mag_tex}")

    if q != 0:
        q_term = q / x
        parts_expr.append(q_term)
        is_neg = q.could_extract_minus_sign()
        mag_tex = sp.latex(sp.simplify((-q if is_neg else q) / x))
        prefix = ("-" if is_neg else "") if not parts_tex else (" - " if is_neg else " + ")
        parts_tex.append(f"{prefix}{mag_tex}")

    return sp.Add(*parts_expr), "".join(parts_tex) or "0", sp.simplify(lim_val)


class InfinityRadSolver:
    """Sub-solver for BacII radical limits at +∞ and -∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.point not in (sp.oo, -sp.oo):
            return None

        # Form 1: Radical quotient `sqrt(ax^2 + bx + c) / (dx + e)` (preserve exact existing steps)
        quotient_draft = self._try_radical_quotient(parsed)
        if quotient_draft is not None:
            return quotient_draft

        # Form 1b: General radical quotient `(α√(ax²+bx+c) + px + q) / (β√(...) + rx + s)`
        gen_quot_draft = self._try_general_radical_quotient(parsed)
        if gen_quot_draft is not None:
            return gen_quot_draft

        # Form 2a: Two-radical difference `√(ax²+bx+c) - √(ax²+dx+e)`
        two_rad_draft = self._try_two_radical_difference(parsed)
        if two_rad_draft is not None:
            return two_rad_draft

        # Form 2b: `sqrt(ax^2 + bx + c) + dx + e` (conjugate or factor-out-x)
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
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        f"\\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex}"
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

    def _try_general_radical_quotient(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """
        Handle `(α√(ax²+bx+c) + px + q) / (β√(...) + rx + s)` as `x -> ±∞`,
        explicitly factoring `√(x²) = |x| = ±x` and dividing numerator & denominator by `x`.
        """
        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)
        if den == 1:
            return None

        num_parsed = _parse_rad_linear_side(num, x)
        den_parsed = _parse_rad_linear_side(den, x)
        if num_parsed is None or den_parsed is None:
            return None

        n_rads, n_p, n_q = num_parsed
        d_rads, d_p, d_q = den_parsed
        if not n_rads and not d_rads:
            return None

        is_pos = parsed.point is sp.oo
        num_over_x, num_over_x_tex, num_lim = _format_rad_side_over_x(n_rads, n_p, n_q, x, is_pos)
        den_over_x, den_over_x_tex, den_lim = _format_rad_side_over_x(d_rads, d_p, d_q, x, is_pos)
        if den_lim == 0:
            return None

        answer = sp.simplify(num_lim / den_lim)
        if answer.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or answer.is_finite is not True:
            return None

        var_latex = sp.latex(x)
        inf_latex = r"+\infty" if is_pos else r"-\infty"
        inf_text = "+∞" if is_pos else "-∞"
        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        answer_latex = sp.latex(answer)
        abs_note_km = f"ព្រោះ {var_latex} → {inf_text} ⇒ |{var_latex}| = {'-' if not is_pos else ''}{var_latex}"
        abs_note_en = f"since {var_latex} → {inf_text} ⇒ |{var_latex}| = {'-' if not is_pos else ''}{var_latex}"

        step2_expr = num_over_x / den_over_x

        exp1_km, exp1_en = kp.infinity_rat_step1_explanation(var_latex, inf_text)
        exp2_km, exp2_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp3_km, exp3_en = kp.infinity_rad_eval_explanation(var_latex, inf_text, answer_latex)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        f"\\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex}"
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
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_latex} \\to {inf_latex}}} \\frac{{{num_over_x_tex}}}{{{den_over_x_tex}}}",
                    inline_note_km=abs_note_km,
                    inline_note_en=abs_note_en,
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
                    is_continuation=True,
                    formal_latex=f"= \\frac{{{sp.latex(num_lim)}}}{{{sp.latex(den_lim)}}} = {answer_latex}"
                    if f"\\frac{{{sp.latex(num_lim)}}}{{{sp.latex(den_lim)}}}" != answer_latex
                    else f"= {answer_latex}",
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
            final_answer_latex=f"\\lim_{{{var_latex} \\to {inf_latex}}} {orig_frac_latex} = {answer_latex}",
            allow_infinity=True,
        )

    def _try_two_radical_difference(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """
        Handle `√(ax²+bx+c) - √(ax²+dx+e)` (equal leading coefficient `a > 0`)
        as `x -> ±∞` by multiplying by the conjugate `√A + √B` and dividing by `x`.
        """
        x = parsed.var
        expr = parsed.expr
        side = _parse_rad_linear_side(expr, x)
        if side is None:
            return None
        rad_items, p, q = side
        if len(rad_items) != 2 or p != 0 or q != 0:
            return None

        (c1, rad1, a1, b1, k1), (c2, rad2, a2, b2, k2) = rad_items
        # Expect opposite signs with equal magnitudes (`c1*sqrt(a1) + c2*sqrt(a2) == 0`)
        if sp.simplify(c1 * sp.sqrt(a1) + c2 * sp.sqrt(a2)) != 0:
            return None
        # Put positive term first for clean exam notation
        if c1.could_extract_minus_sign() and not c2.could_extract_minus_sign():
            (c1, rad1, a1, b1, k1), (c2, rad2, a2, b2, k2) = (
                (c2, rad2, a2, b2, k2),
                (c1, rad1, a1, b1, k1),
            )

        term1 = c1 * sp.sqrt(rad1)
        term2 = -c2 * sp.sqrt(rad2)  # positive magnitude term
        conj = term1 + term2
        num_expanded = sp.expand((c1**2) * rad1 - (c2**2) * rad2)

        is_pos = parsed.point is sp.oo
        sign_val = sp.Integer(1) if is_pos else sp.Integer(-1)
        num_over_x = sp.expand(num_expanded / x)
        rad1_in = sp.expand(rad1 / x**2)
        rad2_in = sp.expand(rad2 / x**2)
        den_over_x = sign_val * c1 * sp.sqrt(rad1_in) + sign_val * (-c2) * sp.sqrt(rad2_in)

        num_lim = sp.simplify((c1**2) * b1 - (c2**2) * b2)
        den_lim = sp.simplify(sign_val * (c1 * sp.sqrt(a1) + (-c2) * sp.sqrt(a2)))
        if den_lim == 0:
            return None

        answer = sp.simplify(num_lim / den_lim)
        if answer.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or answer.is_finite is not True:
            return None

        var_latex = sp.latex(x)
        inf_latex = r"+\infty" if is_pos else r"-\infty"
        inf_text = "+∞" if is_pos else "-∞"
        expr_latex = sp.latex(expr)
        answer_latex = sp.latex(answer)

        step2_expr = num_expanded / conj
        step3_expr = num_over_x / den_over_x
        sign_prefix = "" if is_pos else "-"
        c1_tex = "" if c1 == 1 else sp.latex(c1)
        c2_mag = sp.simplify(-c2)
        c2_tex = "" if c2_mag == 1 else sp.latex(c2_mag)
        step3_den_tex = (
            f"{sign_prefix}{c1_tex}\\sqrt{{{sp.latex(rad1_in)}}} "
            f"{'+' if is_pos else '-'} {c2_tex}\\sqrt{{{sp.latex(rad2_in)}}}"
        )

        exp1_km, exp1_en = kp.infinity_rad_conj_step1_explanation(var_latex, inf_text)
        exp2_km, exp2_en = kp.infinity_rad_conj_step2_explanation()
        exp3_km, exp3_en = kp.infinity_rad_abs_step_explanation(var_latex, is_pos)
        exp4_km, exp4_en = kp.infinity_rad_eval_explanation(var_latex, inf_text, answer_latex)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right)"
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
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_latex} \\to {inf_latex}}} \\frac{{{sp.latex(num_expanded)}}}{{{sp.latex(conj)}}}",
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
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_latex} \\to {inf_latex}}} \\frac{{{sp.latex(num_over_x)}}}{{{step3_den_tex}}}",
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
                    is_continuation=True,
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
            final_answer_latex=f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right) = {answer_latex}",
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
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=(
                            f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right)"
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
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"\\lim_{{{var_latex} \\to {inf_latex}}} \\left({expr_latex}\\right)",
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
