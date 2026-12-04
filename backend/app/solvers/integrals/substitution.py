"""
Integration by Substitution Solver (`តាង u = ...`) — KhmerMath (Topic #19)

Handles Grade 12 u-substitution forms:
  1. Linear shift `u = a*x + b`:
     `(ax + b)^n`, `1/(ax + b)`, `√(ax + b)`, `e^(ax + b)`, `sin(ax + b)`,
     `cos(ax + b)`, `1/cos²(ax + b)`, `1/sin²(ax + b)`.
  2. Standard `u' · f(u)` forms:
     - `c · u' / u -> c · ln|u| + C` (including `tan(ax) = sin(ax)/cos(ax)`)
     - `c · u' · e^u -> c · e^u + C`
     - `c · u' · u^n -> c · u^(n+1)/(n+1) + C` (including `sin^n(x) cos(x)`, `ln(x)/x`)
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.solvers.base import IntegralDraft
from app.solvers.integrals.basic_integrals import _integrate_single_basic_term, tex_int
from app.templates import khmer_phrases as kp


def _extract_linear(expr: sp.Expr, x: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """If `expr == a*x + b` with real `a != 0` and `(a != 1 or b != 0)`, return `(a, b)`."""
    try:
        poly = sp.Poly(sp.expand(expr), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    if poly.degree() != 1:
        return None
    a, b = [sp.simplify(k) for k in poly.all_coeffs()]
    if a == 0 or not (a.is_real and b.is_real):
        return None
    if a == 1 and b == 0:
        return None
    return a, b


def _build_sub_steps(
    integrand: sp.Expr,
    x: sp.Symbol,
    u_expr: sp.Expr,
    du_dx: sp.Expr,
    integrand_in_u: sp.Expr,
    u_sym: sp.Symbol,
    antideriv_in_u: sp.Expr,
    antideriv_in_x: sp.Expr,
) -> list[SolutionStep]:
    var_tex = tex_int(x)
    u_tex = tex_int(u_expr)
    du_tex = tex_int(du_dx)
    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    km_sub, en_sub = kp.integral_substitution_setup_explanation(u_tex)
    km_back, en_back = kp.integral_substitution_back_explanation()

    return [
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
            formal_latex=f"u = {u_tex} \\Rightarrow du = {du_tex} \\, d{var_tex}",
            explanation_km=km_sub,
            explanation_en=en_sub,
        ),
        SolutionStep(
            step_number=3,
            formal_khmer_prefix=kp.FORMAL_WE_GET,
            formal_latex=f"I = \\int {tex_int(integrand_in_u)} \\, du = {tex_int(antideriv_in_u)} + C",
            explanation_km=km_back,
            explanation_en=en_back,
        ),
        SolutionStep(
            step_number=4,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {tex_int(antideriv_in_x)} + C",
            explanation_km=km_back,
            explanation_en=en_back,
        ),
    ]


def find_substitution_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """Try linear-shift and standard `u' * f(u)` u-substitution."""
    u = sp.Symbol("u") if x.name != "u" else sp.Symbol("t")

    # ------------------------------------------------------------------
    # 1. Linear shift `u = a*x + b` inside a single outer elementary function
    # ------------------------------------------------------------------
    coeff, core = integrand.as_coeff_Mul()
    if not coeff.has(x):
        u_candidate: Optional[sp.Expr] = None
        expr_in_u: Optional[sp.Expr] = None

        if isinstance(core, sp.Pow) and not core.exp.has(x) and core.base.has(x):
            if _extract_linear(core.base, x) is not None:
                u_candidate = core.base
                expr_in_u = coeff * u**core.exp
        elif isinstance(core, sp.Pow) and core.exp == -2:
            if isinstance(core.base, (sp.cos, sp.sin)) and _extract_linear(core.base.args[0], x) is not None:
                u_candidate = core.base.args[0]
                expr_in_u = coeff * (type(core.base)(u)) ** (-2)
        elif isinstance(core, (sp.sin, sp.cos, sp.exp)) and _extract_linear(core.args[0], x) is not None:
            u_candidate = core.args[0]
            expr_in_u = coeff * type(core)(u)
        elif isinstance(core, sp.Pow) and not core.base.has(x) and _extract_linear(core.exp, x) is not None:
            u_candidate = core.exp
            expr_in_u = coeff * core.base**u

        if u_candidate is not None and expr_in_u is not None:
            lin = _extract_linear(u_candidate, x)
            if lin is not None:
                a, _b = lin
                scaled_u = sp.simplify(expr_in_u / a)
                anti_u = _integrate_single_basic_term(scaled_u, u)
                if anti_u is not None:
                    anti_x = anti_u.subs(u, u_candidate)
                    steps = _build_sub_steps(
                        integrand, x, u_candidate, a, scaled_u, u, anti_u, anti_x
                    )
                    return steps, anti_x

    # ------------------------------------------------------------------
    # 2. Classic `c * u' / u` -> `c * ln|u| + C` (includes tan(ax) = sin/cos)
    # ------------------------------------------------------------------
    num, den = sp.fraction(sp.together(integrand))
    if den != 1 and den.has(x):
        d_den = sp.diff(den, x)
        if d_den != 0:
            ratio = sp.simplify(num / d_den)
            if not ratio.has(x) and ratio.is_real:
                integrand_u = ratio / u
                anti_u = ratio * sp.log(sp.Abs(u))
                anti_x = ratio * sp.log(sp.Abs(den))
                steps = _build_sub_steps(
                    integrand, x, den, d_den, integrand_u, u, anti_u, anti_x
                )
                return steps, anti_x

    # Handle `c * tan(ax + b)` -> rewrite as `sin/cos` with `u = cos(ax + b)`
    if not coeff.has(x) and isinstance(core, sp.tan):
        arg = core.args[0]
        d_arg = sp.diff(arg, x)
        if not d_arg.has(x) and d_arg != 0:
            u_expr = sp.cos(arg)
            du_dx = sp.diff(u_expr, x)
            ratio = sp.simplify(-coeff / d_arg)
            integrand_u = ratio / u
            anti_u = ratio * sp.log(sp.Abs(u))
            anti_x = ratio * sp.log(sp.Abs(u_expr))
            steps = _build_sub_steps(
                integrand, x, u_expr, du_dx, integrand_u, u, anti_u, anti_x
            )
            return steps, anti_x

    # Handle `c * cot(ax + b)` -> rewrite as `cos/sin` with `u = sin(ax + b)`
    if not coeff.has(x) and isinstance(core, sp.cot):
        arg = core.args[0]
        d_arg = sp.diff(arg, x)
        if not d_arg.has(x) and d_arg != 0:
            u_expr = sp.sin(arg)
            du_dx = sp.diff(u_expr, x)
            ratio = sp.simplify(coeff / d_arg)
            integrand_u = ratio / u
            anti_u = ratio * sp.log(sp.Abs(u))
            anti_x = ratio * sp.log(sp.Abs(u_expr))
            steps = _build_sub_steps(
                integrand, x, u_expr, du_dx, integrand_u, u, anti_u, anti_x
            )
            return steps, anti_x

    # ------------------------------------------------------------------
    # 3. `c * u' * e^u` -> `c * e^u + C`
    # ------------------------------------------------------------------
    exp_atoms = [e for e in integrand.atoms(sp.exp) if e.args[0].has(x)]
    for e_node in exp_atoms:
        u_expr = e_node.args[0]
        du_dx = sp.diff(u_expr, x)
        if du_dx == 0:
            continue
        ratio = sp.simplify(integrand / (e_node * du_dx))
        if not ratio.has(x) and ratio.is_real:
            integrand_u = ratio * sp.exp(u)
            anti_u = ratio * sp.exp(u)
            anti_x = ratio * sp.exp(u_expr)
            steps = _build_sub_steps(
                integrand, x, u_expr, du_dx, integrand_u, u, anti_u, anti_x
            )
            return steps, anti_x

    # ------------------------------------------------------------------
    # 3b. `c * u' * sin(u)` -> `-c * cos(u) + C`, `c * u' * cos(u)` -> `c * sin(u) + C`
    # ------------------------------------------------------------------
    for trig_node in integrand.atoms(sp.sin, sp.cos):
        u_expr = trig_node.args[0]
        if not u_expr.has(x) or u_expr == x:
            continue
        du_dx = sp.diff(u_expr, x)
        if du_dx == 0:
            continue
        try:
            ratio = sp.simplify(integrand / (trig_node * du_dx))
        except Exception:
            continue
        if not ratio.has(x) and ratio.is_real and ratio != 0:
            if isinstance(trig_node, sp.sin):
                integrand_u = ratio * sp.sin(u)
                anti_u = -ratio * sp.cos(u)
                anti_x = -ratio * sp.cos(u_expr)
            else:
                integrand_u = ratio * sp.cos(u)
                anti_u = ratio * sp.sin(u)
                anti_x = ratio * sp.sin(u_expr)
            steps = _build_sub_steps(
                integrand, x, u_expr, du_dx, integrand_u, u, anti_u, anti_x
            )
            return steps, anti_x

    # ------------------------------------------------------------------
    # 4. `c * u' * u^n` (covers x*(x^2+1)^3, sin^n(x)*cos(x), ln(x)/x, etc.)
    # ------------------------------------------------------------------
    candidates: list[tuple[sp.Expr, sp.Expr]] = []
    for node in sp.preorder_traversal(integrand):
        if isinstance(node, sp.Pow) and node.base.has(x) and not node.exp.has(x):
            candidates.append((node.base, node.exp))
        elif isinstance(node, (sp.log, sp.sin, sp.cos)) and node.has(x):
            candidates.append((node, sp.Integer(1)))

    for u_expr, n in candidates:
        if u_expr == x or n == -1:
            continue
        du_dx = sp.diff(u_expr, x)
        if du_dx == 0:
            continue
        try:
            ratio = sp.simplify(integrand / (u_expr**n * du_dx))
        except Exception:
            continue
        if not ratio.has(x) and ratio.is_real and ratio != 0:
            integrand_u = ratio * u**n
            anti_u = sp.simplify(ratio * u ** (n + 1) / (n + 1))
            anti_x = sp.simplify(ratio * u_expr ** (n + 1) / (n + 1))
            steps = _build_sub_steps(
                integrand, x, u_expr, du_dx, integrand_u, u, anti_u, anti_x
            )
            return steps, anti_x

    # ------------------------------------------------------------------
    # 5. MoEYS Rational Functions: polynomial division & distinct-linear partial fractions
    # ------------------------------------------------------------------
    rat_res = _find_rational_antiderivative(integrand, x)
    if rat_res is not None:
        return rat_res

    return None


def _integrate_linear_recip_term(term: sp.Expr, x: sp.Symbol) -> Optional[sp.Expr]:
    """Integrate a polynomial term OR `A / (a*x + b)` cleanly into `A/a * ln|a*x + b|`."""
    basic = _integrate_single_basic_term(term, x)
    if basic is not None:
        return basic

    num, den = sp.fraction(sp.together(term))
    if num.has(x) or not den.has(x):
        return None
    lin = _extract_linear(den, x)
    if lin is None:
        return None
    a, b = lin
    # Factor out numeric content from `a*x + b` so `1/(2x - 2)` gives `(1/2)*ln|x - 1|`
    monic_arg = sp.simplify(x + b / a)
    if a.is_Integer and b.is_Integer:
        g = sp.gcd(sp.Abs(a), sp.Abs(b))
        clean_den = sp.simplify(den / g) if g > 1 else den
        clean_a = sp.simplify(a / g) if g > 1 else a
        return sp.simplify(num / a) * sp.log(sp.Abs(clean_den if clean_a != 1 else monic_arg))
    return sp.simplify(num / a) * sp.log(sp.Abs(monic_arg))


def _find_rational_antiderivative(
    integrand: sp.Expr, x: sp.Symbol
) -> Optional[tuple[list[SolutionStep], sp.Expr]]:
    """
    Handle Grade 12 rational functions `P(x) / Q(x)`:
      1. Polynomial long division when `deg(P) >= deg(Q)` (`P/Q = q(x) + r(x)/Q(x)`).
      2. Distinct real linear partial fractions (`sp.apart`) -> `sum(A_i/a_i * ln|a_i x + b_i|)`.
    """
    if integrand.atoms(sp.sin, sp.cos, sp.tan, sp.cot, sp.exp, sp.log):
        return None

    num, den = sp.fraction(sp.together(integrand))
    if den == 1 or not den.has(x):
        return None

    try:
        p_num = sp.Poly(sp.expand(num), x)
        p_den = sp.Poly(sp.expand(den), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None

    if p_den.degree() < 1 or p_den.degree() > 3:
        return None

    decomposed = sp.apart(num / den, x)
    if decomposed == integrand and p_num.degree() < p_den.degree():
        return None

    # Expand polynomial quotient part while keeping proper fractions separated
    terms_to_integrate: list[sp.Expr] = []
    for t in sp.Add.make_args(decomposed):
        tn, td = sp.fraction(sp.together(t))
        if not td.has(x):
            terms_to_integrate.extend(sp.Add.make_args(sp.expand(t)))
        else:
            terms_to_integrate.append(t)

    anti_parts: list[sp.Expr] = []
    for t in terms_to_integrate:
        a_part = _integrate_linear_recip_term(t, x)
        if a_part is None:
            return None
        anti_parts.append(a_part)

    antideriv = sp.Add(*anti_parts)
    var_tex = tex_int(x)
    km_st, en_st = kp.integral_state_explanation(is_definite=False)
    is_div = p_num.degree() >= p_den.degree()
    km_dec = (
        "ចែកពហុធា និងបំបែកជាប្រភាគងាយ ដើម្បីគណនាព្រីមីទីវតាមរូបមន្តគោល។"
        if is_div
        else "បំបែកជាប្រភាគងាយតាមវិធីប្រភាគភាគបែងដឺក្រេទី ១ រួចគណនាព្រីមីទីវ។"
    )
    en_dec = (
        "Perform polynomial long division and partial fractions to integrate term by term."
        if is_div
        else "Decompose into partial fractions over distinct linear factors and integrate."
    )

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
            formal_latex=f"= \\int \\left({tex_int(decomposed)}\\right) \\, d{var_tex}",
            explanation_km=km_dec,
            explanation_en=en_dec,
        ),
        SolutionStep(
            step_number=3,
            formal_khmer_prefix="",
            is_continuation=True,
            formal_latex=f"= {tex_int(antideriv)} + C",
            explanation_km=km_dec,
            explanation_en=en_dec,
        ),
    ]
    return steps, antideriv


class SubstitutionIntegralsSolver:
    """Sub-solver for indefinite integrals via u-substitution."""

    def try_solve_indefinite(self, integrand: sp.Expr, x: sp.Symbol) -> Optional[IntegralDraft]:
        found = find_substitution_antiderivative(integrand, x)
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
