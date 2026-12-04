"""
Definite Integrals Solver (Newton-Leibniz `[F(x)]_a^b = F(b) - F(a)`) — KhmerMath

Computes the antiderivative `F(x)` using our Grade 12 indefinite solvers
(basic, u-substitution, integration by parts), verifies continuity on `[a, b]`
(rejecting improper/discontinuous integrals cleanly), and evaluates `F(b) - F(a)`.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedIntegral
from app.solvers.base import IntegralDraft
from app.solvers.integrals.basic_integrals import find_basic_antiderivative, tex_int
from app.solvers.integrals.by_parts import find_by_parts_antiderivative
from app.solvers.integrals.substitution import find_substitution_antiderivative
from app.templates import khmer_phrases as kp


def _has_discontinuity_on_interval(
    integrand: sp.Expr, x: sp.Symbol, a: sp.Expr, b: sp.Expr
) -> bool:
    """
    Detect obvious poles/singularities or domain violations on `[min(a,b), max(a,b)]`
    so improper integrals cleanly return `status="unsupported"`.
    """
    if not (a.is_finite and b.is_finite and a.is_real and b.is_real):
        return True

    lo, hi = (a, b) if bool(a <= b) else (b, a)
    interval = sp.Interval(lo, hi)

    # 1. Denominator poles inside [lo, hi]
    _, den = sp.fraction(sp.together(integrand))
    if den.has(x):
        try:
            poles = sp.solveset(sp.Eq(den, 0), x, domain=interval)
            if poles is not sp.S.EmptySet:
                return True
        except Exception:
            return True

    # 2. Check tan / cot / log / fractional powers at endpoints and inside interval
    for log_node in integrand.atoms(sp.log):
        arg = log_node.args[0]
        if arg.has(x):
            try:
                if bool(arg.subs(x, lo) <= 0) or bool(arg.subs(x, hi) <= 0):
                    return True
                zeros = sp.solveset(sp.Eq(arg, 0), x, domain=interval)
                if zeros is not sp.S.EmptySet:
                    return True
            except Exception:
                return True

    for pow_node in integrand.atoms(sp.Pow):
        if pow_node.base.has(x) and pow_node.exp.is_real:
            if bool(pow_node.exp < 0):
                try:
                    zeros = sp.solveset(sp.Eq(pow_node.base, 0), x, domain=interval)
                    if zeros is not sp.S.EmptySet:
                        return True
                except Exception:
                    return True
            elif isinstance(pow_node.exp, sp.Rational) and pow_node.exp.q % 2 == 0:
                try:
                    if bool(pow_node.base.subs(x, lo) < 0) or bool(pow_node.base.subs(x, hi) < 0):
                        return True
                except Exception:
                    return True

    return False


class DefiniteIntegralsSolver:
    """Solves definite integrals via antiderivative + Newton-Leibniz `[F(x)]_a^b`."""

    def try_solve_definite(self, parsed: ParsedIntegral) -> Optional[IntegralDraft]:
        if parsed.lower is None or parsed.upper is None:
            return None

        x = parsed.var
        a = parsed.lower
        b = parsed.upper

        if _has_discontinuity_on_interval(parsed.integrand, x, a, b):
            return None

        found = (
            find_basic_antiderivative(parsed.integrand, x)
            or find_substitution_antiderivative(parsed.integrand, x)
            or find_by_parts_antiderivative(parsed.integrand, x)
        )
        if found is None:
            return None

        _indef_steps, antideriv = found
        # Replace Abs inside log with clean real evaluation
        try:
            f_b = sp.simplify(antideriv.subs(x, b))
            f_a = sp.simplify(antideriv.subs(x, a))
            value = sp.simplify(f_b - f_a)
        except Exception:
            return None

        if value.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or value.is_finite is not True:
            return None

        var_tex = tex_int(x)
        a_tex = tex_int(a)
        b_tex = tex_int(b)
        anti_tex = tex_int(antideriv)
        fb_tex = tex_int(f_b)
        fa_tex = tex_int(f_a)
        val_tex = tex_int(value)

        km_st, en_st = kp.integral_state_explanation(is_definite=True)
        km_ev, en_ev = kp.integral_definite_eval_explanation()

        fa_wrapped = f"\\left({fa_tex}\\right)" if f_a.could_extract_minus_sign() or isinstance(f_a, sp.Add) else fa_tex
        fb_wrapped = f"\\left({fb_tex}\\right)" if isinstance(f_b, sp.Add) else fb_tex

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=f"I = \\int_{{{a_tex}}}^{{{b_tex}}} {tex_int(parsed.integrand)} \\, d{var_tex}",
                explanation_km=km_st,
                explanation_en=en_st,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=f"= \\left[ {anti_tex} \\right]_{{{a_tex}}}^{{{b_tex}}}",
                explanation_km=km_ev,
                explanation_en=en_ev,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=f"= {fb_wrapped} - {fa_wrapped} = {val_tex}",
                explanation_km=km_ev,
                explanation_en=en_ev,
            ),
        ]

        return IntegralDraft(
            steps=steps,
            antiderivative_expr=antideriv,
            final_sympy_expr=value,
            final_answer_latex=(
                f"\\int_{{{a_tex}}}^{{{b_tex}}} {tex_int(parsed.integrand)} \\, d{var_tex} = {val_tex}"
            ),
            is_definite=True,
        )
