"""
Integration by Parts Solver (`∫ u dv = uv - ∫ v du`) — KhmerMath (Topic #19)

Handles classic Cambodian BacII Grade 12 forms:
  - ∫ P(x) · e^(ax) dx  (u = P(x), dv = e^(ax) dx)
  - ∫ P(x) · sin(ax) dx (u = P(x), dv = sin(ax) dx)
  - ∫ P(x) · cos(ax) dx (u = P(x), dv = cos(ax) dx)
  - ∫ P(x) · ln(ax) dx  (including ∫ ln(x) dx with P(x) = 1: u = ln(ax), dv = P(x) dx)

Explicitly shows `តាង u = ... ⇒ du = ...` and `dv = ... ⇒ v = ...` steps.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.solvers.base import IntegralDraft
from app.solvers.integrals.basic_integrals import tex_int
from app.templates import khmer_phrases as kp


def _is_poly_of_degree_le(expr: sp.Expr, x: sp.Symbol, max_deg: int) -> bool:
    try:
        poly = sp.Poly(sp.expand(expr), x)
        return 0 <= poly.degree() <= max_deg
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return not expr.has(x)


def _match_ax(expr: sp.Expr, x: sp.Symbol) -> Optional[sp.Expr]:
    """If `expr == a*x` (or `a*x + b`) with real `a != 0`, return `a`."""
    try:
        poly = sp.Poly(sp.expand(expr), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 1:
        return None
    a = sp.simplify(poly.LC())
    if a == 0 or not a.is_real:
        return None
    return a


def find_by_parts_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """
    Match classic BacII integration-by-parts patterns and build explicit steps.
    """
    var_tex = tex_int(x)
    u: Optional[sp.Expr] = None
    dv_factor: Optional[sp.Expr] = None

    # Pattern 1: P(x) * ln(ax) (including 1 * ln(x))
    log_atoms = [l for l in integrand.atoms(sp.log) if _match_ax(l.args[0], x) is not None]
    if len(log_atoms) == 1 and not integrand.atoms(sp.exp, sp.sin, sp.cos):
        log_node = log_atoms[0]
        p_expr = sp.simplify(integrand / log_node)
        if _is_poly_of_degree_le(p_expr, x, 3):
            u = log_node
            dv_factor = p_expr

    # Pattern 2: P(x) * e^(ax + b)
    if u is None:
        exp_atoms = [e for e in integrand.atoms(sp.exp) if _match_ax(e.args[0], x) is not None]
        if len(exp_atoms) == 1 and not integrand.atoms(sp.log, sp.sin, sp.cos):
            exp_node = exp_atoms[0]
            p_expr = sp.simplify(integrand / exp_node)
            if p_expr.has(x) and _is_poly_of_degree_le(p_expr, x, 2):
                u = p_expr
                dv_factor = exp_node

    # Pattern 3: P(x) * sin(ax + b) or P(x) * cos(ax + b)
    if u is None:
        trig_atoms = [
            t for t in integrand.atoms(sp.sin, sp.cos) if _match_ax(t.args[0], x) is not None
        ]
        if len(trig_atoms) == 1 and not integrand.atoms(sp.log, sp.exp):
            trig_node = trig_atoms[0]
            p_expr = sp.simplify(integrand / trig_node)
            if p_expr.has(x) and _is_poly_of_degree_le(p_expr, x, 2):
                u = p_expr
                dv_factor = trig_node

    if u is None or dv_factor is None:
        return None

    du_dx = sp.simplify(sp.diff(u, x))
    v = sp.simplify(sp.integrate(dv_factor, x))
    if isinstance(v, sp.Integral):
        return None

    rem_integrand = sp.simplify(v * du_dx)
    rem_integral = sp.simplify(sp.integrate(rem_integrand, x))
    if isinstance(rem_integral, sp.Integral):
        return None

    antideriv = sp.simplify(u * v - rem_integral)
    if isinstance(antideriv, sp.Integral):
        return None

    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    km_setup, en_setup = kp.integral_by_parts_setup_explanation()
    km_apply, en_apply = kp.integral_by_parts_apply_explanation()

    uv_expr = sp.simplify(u * v)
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
            formal_khmer_prefix=kp.FORMAL_LET,
            formal_latex=(
                f"u = {tex_int(u)} \\Rightarrow du = {tex_int(du_dx)} \\, d{var_tex};\\; "
                f"dv = {tex_int(dv_factor)} \\, d{var_tex} \\Rightarrow v = {tex_int(v)}"
            ),
            explanation_km=km_setup,
            explanation_en=en_setup,
        ),
        SolutionStep(
            step_number=3,
            formal_khmer_prefix=kp.FORMAL_WE_GET,
            formal_latex=f"I = uv - \\int v \\, du = {tex_int(uv_expr)} - \\int {tex_int(rem_integrand)} \\, d{var_tex}",
            explanation_km=km_apply,
            explanation_en=en_apply,
        ),
        SolutionStep(
            step_number=4,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {tex_int(antideriv)} + C",
            explanation_km=km_apply,
            explanation_en=en_apply,
        ),
    ]
    return steps, antideriv


class ByPartsIntegralsSolver:
    """Sub-solver for BacII integration by parts."""

    def try_solve_indefinite(self, integrand: sp.Expr, x: sp.Symbol) -> Optional[IntegralDraft]:
        found = find_by_parts_antiderivative(integrand, x)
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
