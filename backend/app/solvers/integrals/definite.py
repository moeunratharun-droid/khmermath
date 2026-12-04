"""
Definite Integrals Solver (Newton-Leibniz `[F(x)]_a^b = F(b) - F(a)`) — KhmerMath

1. Pre-simplifies removable algebraic/trig cancellations BEFORE checking poles
   (e.g., `cos(x)(1 - cos(2x))/sin(x) = 2 sin(x) cos(x)` and
   `ln(x)/(1 - ln(x)) + 1/(ln(x) - 1) = -1`).
2. Strictly rejects TRUE non-removable poles/discontinuities on `[a, b]`.
3. Finds antiderivative `F(x)` via whole-integrand or term-by-term linearity across
   Basic, Trig Identity, u-Substitution, Rational, and Integration by Parts solvers.
4. Evaluates `[F(x)]_a^b = F(b) - F(a)`.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedIntegral
from app.solvers.base import IntegralDraft
from app.solvers.integrals.basic_integrals import find_basic_antiderivative, tex_int
from app.solvers.integrals.by_parts import find_by_parts_antiderivative
from app.solvers.integrals.simplify_helpers import (
    find_trig_identity_antiderivative,
    pre_simplify_integrand,
)
from app.solvers.integrals.substitution import find_substitution_antiderivative
from app.templates import khmer_phrases as kp


def _has_discontinuity_on_interval(
    integrand: sp.Expr, x: sp.Symbol, a: sp.Expr, b: sp.Expr
) -> bool:
    """
    Detect true poles/singularities or domain violations on `[min(a,b), max(a,b)]`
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

    # 2. Check tan / cot poles inside [lo, hi]
    for tan_node in integrand.atoms(sp.tan):
        arg = tan_node.args[0]
        if arg.has(x):
            try:
                poles = sp.solveset(sp.Eq(sp.cos(arg), 0), x, domain=interval)
                if poles is not sp.S.EmptySet:
                    return True
            except Exception:
                return True

    for cot_node in integrand.atoms(sp.cot):
        arg = cot_node.args[0]
        if arg.has(x):
            try:
                poles = sp.solveset(sp.Eq(sp.sin(arg), 0), x, domain=interval)
                if poles is not sp.S.EmptySet:
                    return True
            except Exception:
                return True

    # 3. Check log domain violations inside [lo, hi]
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

    # 4. Negative or even-root powers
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


def find_single_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """Try whole-integrand solvers: Basic -> TrigIdentity -> Substitution -> ByParts."""
    return (
        find_basic_antiderivative(integrand, x)
        or find_trig_identity_antiderivative(integrand, x)
        or find_substitution_antiderivative(integrand, x)
        or find_by_parts_antiderivative(integrand, x)
    )


def find_any_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """
    Find an antiderivative for `integrand` using either a single whole-integrand
    method OR term-by-term linearity across all MoEYS Grade 12 integral methods.
    """
    direct = find_single_antiderivative(integrand, x)
    if direct is not None:
        return direct

    if not isinstance(integrand, sp.Add):
        return None

    terms = list(integrand.args)
    antideriv_parts: list[sp.Expr] = []
    split_parts_latex: list[str] = []
    var_tex = tex_int(x)

    for idx, term in enumerate(terms):
        found_t = find_single_antiderivative(term, x)
        if found_t is None:
            return None
        _t_steps, t_anti = found_t
        antideriv_parts.append(t_anti)

        is_neg = term.could_extract_minus_sign()
        pos_t = -term if is_neg else term
        sign = " - " if is_neg else (" + " if idx > 0 else "")
        if idx == 0 and is_neg:
            sign = "-"
        split_parts_latex.append(f"{sign}\\int {tex_int(pos_t)} \\, d{var_tex}")

    total_anti = sp.Add(*antideriv_parts)
    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    km_lin = "បំបែកតាមលីនេអ៊ែរភាពនៃអាំងតេក្រាល រួចគណនាព្រីមីទីវនៃតួនីមួយៗ។"
    en_lin = "Split by linearity of integration and find the antiderivative of each term."

    steps = [
        SolutionStep(
            step_number=1,
            formal_khmer_prefix=kp.FORMAL_WE_GET,
            formal_latex=f"I = \\int \\left({tex_int(integrand)}\\right) \\, d{var_tex}",
            explanation_km=km_st,
            explanation_en=en_st,
        ),
        SolutionStep(
            step_number=2,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {''.join(split_parts_latex)}",
            explanation_km=km_lin,
            explanation_en=en_lin,
        ),
        SolutionStep(
            step_number=3,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {tex_int(total_anti)} + C",
            explanation_km=km_lin,
            explanation_en=en_lin,
        ),
    ]
    return steps, total_anti


class DefiniteIntegralsSolver:
    """Solves definite integrals via pre-simplification + antiderivative + Newton-Leibniz `[F(x)]_a^b`."""

    def try_solve_definite(self, parsed: ParsedIntegral) -> Optional[IntegralDraft]:
        if parsed.lower is None or parsed.upper is None:
            return None

        x = parsed.var
        a = parsed.lower
        b = parsed.upper

        # 1. Pre-simplify removable algebraic/trig cancellations BEFORE pole checks
        working_integrand, pre_note = pre_simplify_integrand(parsed.integrand, x)

        # 2. Strictly reject true non-removable discontinuities on [a, b]
        if _has_discontinuity_on_interval(working_integrand, x, a, b):
            return None

        # 3. Find antiderivative (whole-integrand OR term-by-term linearity)
        found = find_any_antiderivative(working_integrand, x)
        if found is None:
            return None

        _indef_steps, antideriv = found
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

        fa_wrapped = (
            f"\\left({fa_tex}\\right)"
            if f_a.could_extract_minus_sign() or isinstance(f_a, sp.Add)
            else fa_tex
        )
        fb_wrapped = f"\\left({fb_tex}\\right)" if isinstance(f_b, sp.Add) else fb_tex

        orig_body = tex_int(parsed.integrand)
        if isinstance(parsed.integrand, sp.Add):
            orig_body = f"\\left({orig_body}\\right)"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=f"I = \\int_{{{a_tex}}}^{{{b_tex}}} {orig_body} \\, d{var_tex}",
                explanation_km=km_st,
                explanation_en=en_st,
            )
        ]

        step_num = 2
        if pre_note is not None:
            simp_body = tex_int(working_integrand)
            if isinstance(working_integrand, sp.Add):
                simp_body = f"\\left({simp_body}\\right)"
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= \\int_{{{a_tex}}}^{{{b_tex}}} {simp_body} \\, d{var_tex}",
                    explanation_km=pre_note[0],
                    explanation_en=pre_note[1],
                )
            )
            step_num += 1

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=f"= \\left[ {anti_tex} \\right]_{{{a_tex}}}^{{{b_tex}}}",
                explanation_km=km_ev,
                explanation_en=en_ev,
            )
        )
        step_num += 1

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=f"= {fb_wrapped} - {fa_wrapped} = {val_tex}",
                explanation_km=km_ev,
                explanation_en=en_ev,
            )
        )

        return IntegralDraft(
            steps=steps,
            antiderivative_expr=antideriv,
            final_sympy_expr=value,
            final_answer_latex=f"\\int_{{{a_tex}}}^{{{b_tex}}} {tex_int(parsed.integrand)} \\, d{var_tex} = {val_tex}",
            is_definite=True,
        )
