"""
Basic Integrals Solver — KhmerMath (Topic #19)

Handles linearity (`∫(f ± g)dx = ∫f dx ± ∫g dx`) over standard Grade 12 primitive forms:
  - Constants: ∫ c dx = c·x
  - Power rule & radicals: ∫ x^n dx = x^(n+1)/(n+1) (n ≠ -1)
  - Reciprocal: ∫ (1/x) dx = ln|x|
  - Trigonometric: sin x, cos x, 1/cos²(x) -> tan x, 1/sin²(x) -> -cot x
  - Exponentials: e^x -> e^x, a^x -> a^x / ln(a)
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.solvers.base import IntegralDraft
from app.templates import khmer_phrases as kp


def tex_int(expr: sp.Expr) -> str:
    """Format expression in clean MoEYS LaTeX (using \\ln for natural logs)."""
    return sp.latex(expr, ln_notation=True)


def _integrate_single_basic_term(term: sp.Expr, x: sp.Symbol) -> Optional[sp.Expr]:
    """Return exact antiderivative for a single basic MoEYS term, or None if not basic."""
    if not term.has(x):
        return term * x

    coeff, core = term.as_coeff_Mul()
    if coeff.has(x):
        return None

    # x -> x^2 / 2
    if core == x:
        return sp.simplify(coeff * x**2 / 2)

    # x^n (including 1/x, 1/x^2, sqrt(x), cbrt(x))
    if isinstance(core, sp.Pow) and core.base == x and not core.exp.has(x):
        n = sp.simplify(core.exp)
        if not n.is_real:
            return None
        if n == -1:
            return coeff * sp.log(sp.Abs(x))
        return sp.simplify(coeff * x ** (n + 1) / (n + 1))

    # 1 / cos^2(x) -> tan(x), 1 / sin^2(x) -> -cot(x)
    if isinstance(core, sp.Pow) and core.exp == -2:
        if isinstance(core.base, sp.cos) and core.base.args[0] == x:
            return coeff * sp.tan(x)
        if isinstance(core.base, sp.sin) and core.base.args[0] == x:
            return -coeff * sp.cot(x)

    # sin(x) -> -cos(x), cos(x) -> sin(x)
    if isinstance(core, sp.sin) and core.args[0] == x:
        return -coeff * sp.cos(x)
    if isinstance(core, sp.cos) and core.args[0] == x:
        return coeff * sp.sin(x)

    # e^x -> e^x
    if isinstance(core, sp.exp) and core.args[0] == x:
        return coeff * sp.exp(x)

    # a^x -> a^x / ln(a)
    if isinstance(core, sp.Pow) and not core.base.has(x) and core.exp == x:
        base = sp.simplify(core.base)
        if base.is_real and bool(base > 0) and base != 1:
            return coeff * base**x / sp.log(base)

    return None


def find_basic_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """
    Attempt to integrate `integrand` by linearity + basic primitive formulas.
    Returns `(steps_without_final_C, antiderivative_expr)` or `None`.
    """
    # Defer composite powers like `(2x + 1)^3` or `x(x^2 + 1)^3` to u-Substitution
    # rather than blindly expanding them into long polynomials.
    for pow_node in integrand.atoms(sp.Pow):
        if (
            isinstance(pow_node.base, sp.Add)
            and pow_node.base.has(x)
            and pow_node.exp.is_Integer
            and int(pow_node.exp) >= 2
        ):
            return None

    # Expand pure polynomial/radical sums first (e.g. (x^2+1)/x)
    candidate = integrand
    if not candidate.atoms(sp.sin, sp.cos, sp.tan, sp.cot, sp.exp, sp.log):
        expanded = sp.expand(candidate)
        terms_to_try = list(sp.Add.make_args(expanded))
    else:
        terms_to_try = list(sp.Add.make_args(candidate))

    antideriv_terms: list[sp.Expr] = []
    for t in terms_to_try:
        anti = _integrate_single_basic_term(t, x)
        if anti is None:
            return None
        antideriv_terms.append(anti)

    antideriv = sp.Add(*antideriv_terms)
    var_tex = tex_int(x)
    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    km_rule, en_rule = kp.integral_basic_rule_explanation()

    steps = [
        SolutionStep(
            step_number=1,
            formal_khmer_prefix=kp.FORMAL_WE_GET,
            formal_latex=f"I = \\int {tex_int(integrand)} \\, d{var_tex}",
            explanation_km=km_st,
            explanation_en=en_st,
        )
    ]

    # Show term-by-term linearity split when there are multiple terms
    if len(terms_to_try) > 1:
        split_parts: list[str] = []
        for idx, t in enumerate(terms_to_try):
            is_neg = t.could_extract_minus_sign()
            pos_t = -t if is_neg else t
            sign = " - " if is_neg else (" + " if idx > 0 else "")
            split_parts.append(f"{sign}\\int {tex_int(pos_t)} \\, d{var_tex}")
        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=f"= {''.join(split_parts)}",
                explanation_km=km_rule,
                explanation_en=en_rule,
            )
        )

    steps.append(
        SolutionStep(
            step_number=len(steps) + 1,
            formal_khmer_prefix="",
            formal_latex=f"= {tex_int(antideriv)} + C",
            explanation_km=km_rule,
            explanation_en=en_rule,
        )
    )
    return steps, antideriv


class BasicIntegralsSolver:
    """Sub-solver for basic indefinite integrals using linearity & standard primitives."""

    def try_solve_indefinite(self, integrand: sp.Expr, x: sp.Symbol) -> Optional[IntegralDraft]:
        found = find_basic_antiderivative(integrand, x)
        if found is None:
            return None
        steps, antideriv = found
        var_tex = tex_int(x)
        return IntegralDraft(
            steps=steps,
            antiderivative_expr=antideriv,
            final_sympy_expr=antideriv,
            final_answer_latex=f"\\int {tex_int(integrand)} \\, d{var_tex} = {tex_int(antideriv)} + C",
            is_definite=False,
        )
