"""
Pure MoEYS Grade 12 Integral Pre-Simplification & Trig Identity Helpers — KhmerMath

Handles authentic Cambodian BacII integrand transformations BEFORE integration
and BEFORE definite-integral pole checks:
  1. Combining rational/log fractions & cancelling removable common factors
     (e.g., `ln(x)/(1 - ln(x)) + 1/(ln(x) - 1) = -1`).
  2. Standard Grade 12 trig identity simplification & removable cancellation
     (e.g., `cos(x)(1 - cos(2x))/sin(x) = 2 sin(x) cos(x)`).
  3. Single-term trig identity antiderivatives:
     - `tan^2(ax + b) = 1/cos^2(ax + b) - 1`
     - `cot^2(ax + b) = 1/sin^2(ax + b) - 1`
     - `sin^2(ax + b) = (1 - cos(2(ax + b))) / 2`
     - `cos^2(ax + b) = (1 + cos(2(ax + b))) / 2`
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.solvers.integrals.basic_integrals import tex_int
from app.templates import khmer_phrases as kp


def _extract_linear_nonzero(expr: sp.Expr, x: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """If `expr == a*x + b` with real `a != 0`, return `(a, b)`."""
    try:
        poly = sp.Poly(sp.expand(expr), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 1:
        return None
    a, b = [sp.simplify(k) for k in poly.all_coeffs()]
    if a == 0 or not (a.is_real and b.is_real):
        return None
    return a, b


def pre_simplify_integrand(
    integrand: sp.Expr, x: sp.Symbol
) -> tuple[sp.Expr, Optional[tuple[str, str]]]:
    """
    Apply authentic MoEYS algebraic/trig pre-simplifications that remove
    common factors or removable singularities before pole checking & integration.

    Returns `(simplified_expr, note_tuple_or_None)` where `note_tuple = (km, en)`.
    Only returns a modified expression when a genuine simplification/cancellation occurs.
    """
    # 1. Rational / log-fraction combining with actual denominator cancellation
    #    e.g., `ln(x)/(1 - ln(x)) + 1/(ln(x) - 1)` -> `-1`
    _, orig_den = sp.fraction(sp.together(integrand))
    if orig_den != 1 and orig_den.has(x):
        if isinstance(integrand, sp.Add):
            combined = sp.cancel(sp.together(integrand))
            _, new_den = sp.fraction(sp.together(combined))
            # Only adopt if combining actually eliminated or strictly simplified denominator
            if new_den == 1 or (
                sp.simplify(orig_den - new_den) != 0
                and len(sp.preorder_traversal(combined).__iter__().__class__.__name__) > 0
                and sp.count_ops(combined) < sp.count_ops(integrand)
            ):
                if sp.simplify(combined - integrand) == 0:
                    return combined, (
                        "តម្រូវភាគបែងរួម និងសម្រួលកត្តារួមមុនពេលគណនាអាំងតេក្រាល។",
                        "Combine fractions over a common denominator and cancel the common factor before integrating.",
                    )

    # 2. Trig double-angle / Pythagorean simplification removing denominators
    #    e.g., `cos(x)*(1 - cos(2x))/sin(x)` -> `2*sin(x)*cos(x)`
    if integrand.atoms(sp.sin, sp.cos, sp.tan, sp.cot) and orig_den != 1 and orig_den.has(x):
        rewritten = integrand.replace(
            lambda e: isinstance(e, sp.cos) and e.args[0].has(x),
            lambda e: (
                1 - 2 * sp.sin(e.args[0] / 2) ** 2
                if _is_even_multiple_arg(e.args[0], x)
                else e
            ),
        )
        rewritten = rewritten.replace(
            lambda e: isinstance(e, sp.sin) and e.args[0].has(x),
            lambda e: (
                2 * sp.sin(e.args[0] / 2) * sp.cos(e.args[0] / 2)
                if _is_even_multiple_arg(e.args[0], x)
                else e
            ),
        )
        cancelled = sp.cancel(sp.together(rewritten))
        _, canc_den = sp.fraction(sp.together(cancelled))
        if canc_den == 1 or sp.count_ops(canc_den) < sp.count_ops(orig_den):
            if sp.simplify(sp.trigsimp(cancelled - integrand)) == 0:
                return cancelled, (
                    "ប្រើរូបមន្តត្រីកោណមាត្រ (1 - cos 2x = 2sin²x, sin 2x = 2sin x cos x) រួចសម្រួលកត្តារួម។",
                    "Apply trigonometric identities (1 − cos 2x = 2 sin²x, sin 2x = 2 sin x cos x) and cancel common factors.",
                )

    return integrand, None


def _is_even_multiple_arg(arg: sp.Expr, x: sp.Symbol) -> bool:
    """Return True if `arg == 2 * k * x` for a non-zero integer `k`."""
    try:
        poly = sp.Poly(sp.expand(arg), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return False
    if poly.degree() != 1 or poly.nth(0) != 0:
        return False
    coeff = sp.simplify(poly.nth(1))
    return bool(coeff.is_Integer and int(coeff) != 0 and int(coeff) % 2 == 0)


def find_trig_identity_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """
    Handle single-term squared trig integrals using pure MoEYS Grade 12 identities:
      - `c * tan^2(ax + b) = c * (1/cos^2(ax + b) - 1)`
      - `c * cot^2(ax + b) = c * (1/sin^2(ax + b) - 1)`
      - `c * sin^2(ax + b) = c * (1 - cos(2(ax + b))) / 2`
      - `c * cos^2(ax + b) = c * (1 + cos(2(ax + b))) / 2`
    """
    coeff, core = integrand.as_independent(x, as_Add=False)
    if coeff == 0 or not coeff.is_real:
        return None
    if not (isinstance(core, sp.Pow) and core.exp == 2):
        return None

    base = core.base
    if not isinstance(base, (sp.tan, sp.cot, sp.sin, sp.cos)):
        return None

    lin = _extract_linear_nonzero(base.args[0], x)
    if lin is None:
        return None
    a, _b = lin
    u = base.args[0]
    u_tex = tex_int(u)
    var_tex = tex_int(x)

    if isinstance(base, sp.tan):
        rewrite_expr = coeff * (1 / sp.cos(u) ** 2 - 1)
        rewrite_tex = (
            f"\\left(\\frac{{1}}{{\\cos^2({u_tex})}} - 1\\right)"
            if coeff == 1
            else f"{tex_int(coeff)}\\left(\\frac{{1}}{{\\cos^2({u_tex})}} - 1\\right)"
        )
        antideriv = sp.simplify(coeff * (sp.tan(u) / a - x))
        km_id = "ប្រើរូបមន្តត្រីកោណមាត្រ tan²(u) = 1/cos²(u) - 1 រួចគណនាព្រីមីទីវ។"
        en_id = "Rewrite using the identity tan²(u) = 1/cos²(u) − 1 and integrate."
    elif isinstance(base, sp.cot):
        rewrite_expr = coeff * (1 / sp.sin(u) ** 2 - 1)
        rewrite_tex = (
            f"\\left(\\frac{{1}}{{\\sin^2({u_tex})}} - 1\\right)"
            if coeff == 1
            else f"{tex_int(coeff)}\\left(\\frac{{1}}{{\\sin^2({u_tex})}} - 1\\right)"
        )
        antideriv = sp.simplify(-coeff / a) * sp.cot(u) - coeff * x
        km_id = "ប្រើរូបមន្តត្រីកោណមាត្រ cot²(u) = 1/sin²(u) - 1 រួចគណនាព្រីមីទីវ។"
        en_id = "Rewrite using the identity cot²(u) = 1/sin²(u) − 1 and integrate."
    elif isinstance(base, sp.sin):
        two_u = sp.expand(2 * u)
        rewrite_expr = coeff * (1 - sp.cos(two_u)) / 2
        rewrite_tex = (
            f"\\frac{{1 - \\cos({tex_int(two_u)})}}{{2}}"
            if coeff == 1
            else f"{tex_int(coeff)} \\cdot \\frac{{1 - \\cos({tex_int(two_u)})}}{{2}}"
        )
        antideriv = sp.simplify(coeff * (x / 2 - sp.sin(two_u) / (4 * a)))
        km_id = "ប្រើរូបមន្តបន្ថយដឺក្រេ sin²(u) = (1 - cos 2u)/2 រួចគណនាព្រីមីទីវ។"
        en_id = "Apply the power-reduction identity sin²(u) = (1 − cos 2u)/2 and integrate."
    else:  # cos^2
        two_u = sp.expand(2 * u)
        rewrite_expr = coeff * (1 + sp.cos(two_u)) / 2
        rewrite_tex = (
            f"\\frac{{1 + \\cos({tex_int(two_u)})}}{{2}}"
            if coeff == 1
            else f"{tex_int(coeff)} \\cdot \\frac{{1 + \\cos({tex_int(two_u)})}}{{2}}"
        )
        antideriv = sp.simplify(coeff * (x / 2 + sp.sin(two_u) / (4 * a)))
        km_id = "ប្រើរូបមន្តបន្ថយដឺក្រេ cos²(u) = (1 + cos 2u)/2 រួចគណនាព្រីមីទីវ។"
        en_id = "Apply the power-reduction identity cos²(u) = (1 + cos 2u)/2 and integrate."

    _ = rewrite_expr  # kept for clarity & potential future diagnostics
    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    steps = [
        SolutionStep(
            step_number=1,
            formal_khmer_prefix=kp.FORMAL_WE_GET,
            formal_latex=f"I = \\int {tex_int(integrand)} \\, d{var_tex}",
            explanation_km=km_st,
            explanation_en=en_st,
        ),
        SolutionStep(
            step_number=2,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= \\int {rewrite_tex} \\, d{var_tex}",
            explanation_km=km_id,
            explanation_en=en_id,
        ),
        SolutionStep(
            step_number=3,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {tex_int(antideriv)} + C",
            explanation_km=km_id,
            explanation_en=en_id,
        ),
    ]
    return steps, antideriv
