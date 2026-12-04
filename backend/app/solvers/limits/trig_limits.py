"""
Trigonometric Limits Solver (Pure MoEYS Grade 11–12) — KhmerMath

Strictly uses Cambodian Grade 11–12 (`អត្រាកំណែ`) methods (NO L'Hôpital, NO Taylor):
  1. Standard `x -> 0` forms:
     - `lim_{u -> 0} sin(u)/u = 1`, `lim_{u -> 0} tan(u)/u = 1`,
       `lim_{u -> 0} (1 - cos(u))/u² = 1/2`, `lim_{u -> 0} (1 - cos(u))/u = 0`.
     - Product/quotient grouping with non-vanishing factors (e.g., `1/cos(x)`).
     - `tan(x) - sin(x) = sin(x)(1 - cos(x))/cos(x)`.
     - Sum-to-product: `cos(ax) - cos(bx) = -2 sin((a+b)x/2) sin((a-b)x/2)` and
       `sin(ax) - sin(bx) = 2 cos((a+b)x/2) sin((a-b)x/2)`.
     - Additive splitting: `(A sin(mt) + B(1 - cos(nt))) / (c t)`.
  2. Direct MoEYS identity factoring at `x -> a` (`a ≠ 0`):
     - `cos(2x) = (cos x - sin x)(cos x + sin x)`, `1 - tan x = (cos x - sin x)/cos x`, etc.
  3. Change of variable `t = x - a ⇒ x = a + t` (`t -> 0`):
     - Expands linear trig arguments before `expand_trig` (fixes `sin(π(t+1)) = -sin(πt)`).
     - Rewrites `tan/cot` into `sin/cos` to handle finite `0 · ∞` trig products
       such as `lim_{x -> π/2} (π² - 4x²) tan(x) = 4π`.
     - Directly evaluates shifted expressions if trig simplification cancels the 0/0 form.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


def _has_trig(expr: sp.Expr) -> bool:
    return bool(expr.atoms(sp.sin, sp.cos, sp.tan, sp.cot))


def _expand_trig_args(expr: sp.Expr) -> sp.Expr:
    """Expand arguments inside sin/cos/tan/cot so `sin(pi*(t+1))` becomes `sin(pi*t + pi)`."""
    return expr.replace(
        lambda e: isinstance(e, (sp.sin, sp.cos, sp.tan, sp.cot)),
        lambda e: e.func(sp.expand(e.args[0])),
    )


def _rewrite_tan_cot_to_sincos(expr: sp.Expr) -> sp.Expr:
    """Rewrite `tan(u) -> sin(u)/cos(u)` and `cot(u) -> cos(u)/sin(u)`."""
    out = expr.replace(
        lambda e: isinstance(e, sp.tan),
        lambda e: sp.sin(e.args[0]) / sp.cos(e.args[0]),
    )
    out = out.replace(
        lambda e: isinstance(e, sp.cot),
        lambda e: sp.cos(e.args[0]) / sp.sin(e.args[0]),
    )
    return out


def _safe_eval_finite_real(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> Optional[sp.Expr]:
    """Return finite real value `expr.subs(var, point)` or `None` if indeterminate/infinite."""
    try:
        val = sp.simplify(expr.subs(var, point))
    except Exception:
        return None
    if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
        return None
    if val.is_finite is not True or val.is_real is False:
        return None
    return val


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
    coeff, rest = expr.as_independent(var, as_Add=False)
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
    return const_part, a


def _match_cos_diff_sum_to_product(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """Match `c * (cos(a*var) - cos(b*var))` with `a != ±b`. Returns `(c, a, b)`."""
    expanded = sp.expand(expr)
    terms = list(sp.Add.make_args(expanded))
    if len(terms) != 2:
        return None
    parsed_terms: list[tuple[sp.Expr, sp.Expr]] = []
    for term in terms:
        coeff, rest = term.as_independent(var, as_Add=False)
        if coeff == 0 or not coeff.is_real or not isinstance(rest, sp.cos):
            return None
        ang = _match_const_times_var_power(rest.args[0], var, 1)
        if ang is None:
            return None
        parsed_terms.append((sp.simplify(coeff), ang))
    (c1, a), (c2, b) = parsed_terms
    if sp.simplify(c1 + c2) != 0:
        return None
    if sp.simplify(a - b) == 0 or sp.simplify(a + b) == 0:
        return None
    # Put positive coefficient first for clean notation
    if c1.could_extract_minus_sign() and not c2.could_extract_minus_sign():
        c1, a, b = c2, b, a
    return c1, a, b


def _match_sin_diff_sum_to_product(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """Match `c * (sin(a*var) - sin(b*var))` with `a != b`. Returns `(c, a, b)`."""
    expanded = sp.expand(expr)
    terms = list(sp.Add.make_args(expanded))
    if len(terms) != 2:
        return None
    parsed_terms: list[tuple[sp.Expr, sp.Expr]] = []
    for term in terms:
        coeff, rest = term.as_independent(var, as_Add=False)
        if coeff == 0 or not coeff.is_real or not isinstance(rest, sp.sin):
            return None
        ang = _match_const_times_var_power(rest.args[0], var, 1)
        if ang is None:
            return None
        parsed_terms.append((sp.simplify(coeff), ang))
    (c1, a), (c2, b) = parsed_terms
    if sp.simplify(c1 + c2) != 0:
        return None
    if sp.simplify(a - b) == 0:
        return None
    if c1.could_extract_minus_sign() and not c2.could_extract_minus_sign():
        c1, a, b = c2, b, a
    return c1, a, b


def _classify_vanishing_factor(
    factor: sp.Expr, var: sp.Symbol
) -> Optional[tuple[str, int, sp.Expr, sp.Expr, int]]:
    """
    Classify a single multiplicative factor vanishing at `var = 0`.
    Returns `(kind, order_per_power, coeff_factor, arg_coeff, exp)` where:
      - `kind == "var"`: `var^exp`, order `1 * exp`, `coeff_factor = 1`, `arg_coeff = 1`
      - `kind == "sin"`: `sin(a*var)^exp`, order `1 * exp`, `coeff_factor = 1`, `arg_coeff = a`
      - `kind == "tan"`: `tan(a*var)^exp`, order `1 * exp`, `coeff_factor = 1`, `arg_coeff = a`
      - `kind == "one_minus_cos"`: `(c*(1 - cos(a*var)))^exp`, order `2 * exp`, `coeff_factor = c`, `arg_coeff = a`
    """
    if isinstance(factor, sp.Pow) and factor.exp.is_Integer and int(factor.exp) > 0:
        base = factor.base
        exp = int(factor.exp)
    else:
        base = factor
        exp = 1

    if base == var:
        return ("var", 1, sp.Integer(1), sp.Integer(1), exp)

    if isinstance(base, sp.sin):
        a = _match_const_times_var_power(base.args[0], var, 1)
        if a is not None:
            return ("sin", 1, sp.Integer(1), a, exp)

    if isinstance(base, sp.tan):
        a = _match_const_times_var_power(base.args[0], var, 1)
        if a is not None:
            return ("tan", 1, sp.Integer(1), a, exp)

    omc = _match_one_minus_cos(base, var)
    if omc is not None:
        c, a = omc
        return ("one_minus_cos", 2, c, a, exp)

    return None


def _factor_product_parts(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[tuple[sp.Expr, list[tuple[str, int, sp.Expr, sp.Expr, int]], int]]:
    """
    Split `expr` (factored) into `(non_vanishing_expr, vanishing_descriptors, total_order)`
    at `var = 0`. Returns `None` if any vanishing factor is unrecognized.
    """
    factored = sp.factor(expr)
    factors = list(sp.Mul.make_args(factored))
    nz_factors: list[sp.Expr] = []
    vanishing: list[tuple[str, int, sp.Expr, sp.Expr, int]] = []
    total_order = 0

    for f in factors:
        val0 = _safe_eval_finite_real(f, var, sp.Integer(0))
        if val0 is not None and val0 != 0:
            nz_factors.append(f)
            continue
        desc = _classify_vanishing_factor(f, var)
        if desc is None:
            # Try factoring polynomials/sums inside `f` once more (e.g. `4*v**2 + 4*pi*v` -> `4*v*(v + pi)`)
            sub_factored = sp.factor(sp.expand(f))
            if sub_factored != f:
                sub_parts = list(sp.Mul.make_args(sub_factored))
                for sf in sub_parts:
                    sv0 = _safe_eval_finite_real(sf, var, sp.Integer(0))
                    if sv0 is not None and sv0 != 0:
                        nz_factors.append(sf)
                    else:
                        sdesc = _classify_vanishing_factor(sf, var)
                        if sdesc is None:
                            return None
                        vanishing.append(sdesc)
                        total_order += sdesc[1] * sdesc[4]
                continue
            return None
        vanishing.append(desc)
        total_order += desc[1] * desc[4]

    nz_expr = sp.Mul(*nz_factors) if nz_factors else sp.Integer(1)
    return nz_expr, vanishing, total_order


def _format_standard_block(
    kind: str, a: sp.Expr, exp: int, var: sp.Symbol, in_den: bool
) -> tuple[sp.Expr, str, sp.Expr]:
    """
    Build the exact MoEYS standard limit block `(sympy_block, latex_block, scale_factor)`
    so `original_factor == scale_factor * sympy_block`, where `lim_{var->0} sympy_block` is
    `1` (for sin/tan) or `1/2` (for 1 - cos).
    """
    u = a * var
    u_tex = sp.latex(u)
    u_sq_tex = f"({u_tex})^2" if a != 1 else f"{sp.latex(var)}^2"

    if kind == "sin":
        base_expr = u / sp.sin(u) if in_den else sp.sin(u) / u
        base_tex = (
            f"\\frac{{{u_tex}}}{{\\sin({u_tex})}}"
            if in_den
            else f"\\frac{{\\sin({u_tex})}}{{{u_tex}}}"
        )
        scale = (1 / a) ** exp if in_den else a**exp
    elif kind == "tan":
        base_expr = u / sp.tan(u) if in_den else sp.tan(u) / u
        base_tex = (
            f"\\frac{{{u_tex}}}{{\\tan({u_tex})}}"
            if in_den
            else f"\\frac{{\\tan({u_tex})}}{{{u_tex}}}"
        )
        scale = (1 / a) ** exp if in_den else a**exp
    else:  # one_minus_cos
        base_expr = (u**2) / (1 - sp.cos(u)) if in_den else (1 - sp.cos(u)) / (u**2)
        base_tex = (
            f"\\frac{{{u_sq_tex}}}{{1 - \\cos({u_tex})}}"
            if in_den
            else f"\\frac{{1 - \\cos({u_tex})}}{{{u_sq_tex}}}"
        )
        scale = (1 / (a**2)) ** exp if in_den else (a**2) ** exp

    if exp == 1:
        return base_expr, base_tex, scale
    return base_expr**exp, f"\\left({base_tex}\\right)^{{{exp}}}", scale


def _match_additive_sin_and_one_minus_cos(
    expr: sp.Expr, var: sp.Symbol
) -> Optional[list[tuple[str, sp.Expr, sp.Expr]]]:
    """
    Decompose a vanishing additive trig numerator at `var = 0` into a list of
    `("sin", coeff, a)` (`coeff * sin(a*var)`) and `("one_minus_cos", coeff, b)`
    (`coeff * (1 - cos(b*var))`) terms.
    Example: `sin(t) + sqrt(3)*cos(t) - sqrt(3)` -> `[("sin", 1, 1), ("one_minus_cos", -sqrt(3), 1)]`.
    """
    expanded = sp.expand(expr)
    if sp.simplify(expanded.subs(var, 0)) != 0:
        return None

    terms = list(sp.Add.make_args(expanded))
    sin_parts: list[tuple[sp.Expr, sp.Expr]] = []
    cos_parts: list[tuple[sp.Expr, sp.Expr]] = []
    const_sum = sp.Integer(0)

    for term in terms:
        if not term.has(var):
            const_sum += term
            continue
        coeff, rest = term.as_independent(var, as_Add=False)
        if coeff == 0 or not coeff.is_real:
            return None
        if isinstance(rest, sp.sin):
            a = _match_const_times_var_power(rest.args[0], var, 1)
            if a is None:
                return None
            sin_parts.append((sp.simplify(coeff), a))
        elif isinstance(rest, sp.cos):
            b = _match_const_times_var_power(rest.args[0], var, 1)
            if b is None:
                return None
            cos_parts.append((sp.simplify(coeff), b))
        else:
            return None

    # Every cos term `c*cos(b*var)` pairs with `-c` so `c*cos(b*var) - c = -c*(1 - cos(b*var))`
    cos_coeff_sum = sp.simplify(sum((c for c, _ in cos_parts), sp.Integer(0)))
    if sp.simplify(const_sum + cos_coeff_sum) != 0:
        return None
    if not sin_parts and not cos_parts:
        return None

    result: list[tuple[str, sp.Expr, sp.Expr]] = []
    for c, a in sin_parts:
        result.append(("sin", c, a))
    for c, b in cos_parts:
        result.append(("one_minus_cos", sp.simplify(-c), b))
    return result


class TrigLimitsSolver:
    """Sub-solver for Grade 11–12 trigonometric limits (pure MoEYS methods, no L'Hôpital)."""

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

        # First try clean MoEYS direct trig identity cancellation (e.g. cos(2x)/(cos x - sin x))
        direct_id = self._try_direct_trig_identity_cancel(parsed)
        if direct_id is not None:
            return direct_id

        return self._solve_nonzero_point(parsed)

    def _try_direct_trig_identity_cancel(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """
        Handle classic Cambodian BacII non-zero trig limits solved directly via
        identities like `cos(2x) = (cos x - sin x)(cos x + sin x)` and
        `1 - tan x = (cos x - sin x)/cos x`, cancelling the removable 0/0 factor.
        """
        x = parsed.var
        a = parsed.point
        expr = parsed.expr

        # Only apply when original is 0/0 (possibly after rewriting tan/cot)
        orig_num, orig_den = sp.fraction(sp.together(expr))
        orig_n0 = _safe_eval_finite_real(orig_num, x, a)
        orig_d0 = _safe_eval_finite_real(orig_den, x, a)
        if orig_n0 != 0 or orig_d0 != 0:
            return None

        # Rewrite tan/cot -> sin/cos and double-angle cos(2u) -> cos²u - sin²u, sin(2u) -> 2 sin u cos u
        step_expr = _rewrite_tan_cot_to_sincos(expr)
        step_expr = step_expr.replace(
            lambda e: isinstance(e, sp.cos) and sp.simplify(e.args[0] / (2 * x)) == 1,
            lambda e: sp.cos(x) ** 2 - sp.sin(x) ** 2,
        )
        step_expr = step_expr.replace(
            lambda e: isinstance(e, sp.sin) and sp.simplify(e.args[0] / (2 * x)) == 1,
            lambda e: 2 * sp.sin(x) * sp.cos(x),
        )

        # Combine into single fraction and factor top & bottom
        comb = sp.together(step_expr)
        c_num, c_den = sp.fraction(comb)
        f_num = sp.factor(c_num)
        f_den = sp.factor(c_den)
        factored_expr = f_num / f_den
        cancelled = sp.cancel(factored_expr)

        # Must actually cancel a common factor and become directly evaluable at x = a
        val_a = _safe_eval_finite_real(cancelled, x, a)
        if val_a is None:
            return None
        # Ensure cancellation actually happened (numerator/denominator simplified)
        canc_num, canc_den = sp.fraction(sp.together(cancelled))
        if sp.simplify(canc_num - c_num) == 0 and sp.simplify(canc_den - c_den) == 0:
            return None

        var_tex = sp.latex(x)
        pt_tex = sp.latex(a)
        orig_tex = sp.latex(expr)
        ans_tex = sp.latex(val_a)

        exp1_km, exp1_en = kp.trig_limit_step1_explanation(var_tex, pt_tex)
        exp_id_km, exp_id_en = kp.trig_limit_identity_explanation(
            "Apply trigonometric identities (such as cos(2x) = cos²x − sin²x = (cos x − sin x)(cos x + sin x) or tan x = sin x / cos x) to reveal the common factor.",
            "ប្រើរូបមន្តត្រីកោណមាត្រ (ដូចជា cos 2x = (cos x - sin x)(cos x + sin x) ឬ tan x = sin x / cos x) ដើម្បីដាក់ជាផលគុណកត្តា។",
        )
        exp_canc_km, exp_canc_en = kp.trig_limit_identity_explanation(
            "Cancel the common factor causing the 0/0 indeterminate form.",
            "សម្រួលកត្តារួមនៅភាគយក និងភាគបែង ដើម្បីបំបាត់រាងមិនកំណត់ 0/0។",
        )
        exp_eval_km, exp_eval_en = kp.trig_limit_eval_explanation(ans_tex)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex}{kp.FORMAL_INDETERMINATE_0_0_LATEX}",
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
                    formal_latex=f"= \\lim_{{{var_tex} \\to {pt_tex}}} \\frac{{{sp.latex(f_num)}}}{{{sp.latex(f_den)}}}",
                    explanation_km=exp_id_km,
                    explanation_en=exp_id_en,
                ),
                sympy_expr=factored_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_tex} \\to {pt_tex}}} {sp.latex(cancelled)}",
                    explanation_km=exp_canc_km,
                    explanation_en=exp_canc_en,
                ),
                sympy_expr=cancelled,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= {ans_tex}",
                    explanation_km=exp_eval_km,
                    explanation_en=exp_eval_en,
                ),
                sympy_expr=val_a,
                check_kind="evaluated",
            ),
        ]

        return SolverDraft(
            steps=steps,
            final_sympy_expr=val_a,
            final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} = {ans_tex}",
            allow_infinity=False,
        )

    def _solve_at_zero(
        self,
        expr: sp.Expr,
        var: sp.Symbol,
        orig_parsed: ParsedLimit,
        prefix_steps: list[DraftStep],
    ) -> Optional[SolverDraft]:
        """Solve a `var -> 0` trigonometric limit using pure MoEYS Grade 12 methods."""
        var_latex = sp.latex(var)
        orig_x = orig_parsed.var
        orig_a = orig_parsed.point
        to_orig = lambda e: e if var == orig_x else e.subs(var, orig_x - orig_a)

        # Pattern 0: If already simplified to a non-indeterminate expression (e.g., after shift + trigsimp)
        if prefix_steps:
            direct_val = _safe_eval_finite_real(expr, var, sp.Integer(0))
            if direct_val is not None:
                ans_tex = sp.latex(direct_val)
                steps = list(prefix_steps)
                step_num = len(steps) + 1
                exp_sub_km, exp_sub_en = kp.trig_limit_identity_explanation(
                    "Simplify the substituted trigonometric expression as the new variable approaches 0.",
                    "ជំនួសអថេរថ្មី និងសម្រួលកន្សោមត្រីកោណមាត្រពេលអថេរថ្មីខិតទៅរក 0។",
                )
                exp_ev_km, exp_ev_en = kp.trig_limit_eval_explanation(ans_tex)
                steps.append(
                    DraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix=kp.FORMAL_WE_GET,
                            formal_latex=f"L = \\lim_{{{var_latex} \\to 0}} {sp.latex(expr)}",
                            explanation_km=exp_sub_km,
                            explanation_en=exp_sub_en,
                        ),
                        sympy_expr=to_orig(expr),
                        check_kind="symbolic",
                    )
                )
                steps.append(
                    DraftStep(
                        step=SolutionStep(
                            step_number=step_num + 1,
                            formal_khmer_prefix="",
                            is_continuation=True,
                            formal_latex=f"= {ans_tex}",
                            explanation_km=exp_ev_km,
                            explanation_en=exp_ev_en,
                        ),
                        sympy_expr=direct_val,
                        check_kind="evaluated",
                    )
                )
                orig_var_tex = sp.latex(orig_parsed.var)
                orig_pt_tex = sp.latex(orig_parsed.point)
                return SolverDraft(
                    steps=steps,
                    final_sympy_expr=direct_val,
                    final_answer_latex=f"\\lim_{{{orig_var_tex} \\to {orig_pt_tex}}} {sp.latex(orig_parsed.expr)} = {ans_tex}",
                    allow_infinity=False,
                )

        together_expr = sp.together(expr)
        num, den = sp.fraction(together_expr)

        # Check 0/0 directly; if not, try rewriting tan/cot -> sin/cos
        n0 = _safe_eval_finite_real(num, var, sp.Integer(0))
        d0 = _safe_eval_finite_real(den, var, sp.Integer(0))
        rewritten_for_tan_cot = False
        if n0 != 0 or d0 != 0:
            if expr.atoms(sp.tan, sp.cot):
                alt_expr = sp.together(_rewrite_tan_cot_to_sincos(expr))
                alt_num, alt_den = sp.fraction(alt_expr)
                if (
                    _safe_eval_finite_real(alt_num, var, sp.Integer(0)) == 0
                    and _safe_eval_finite_real(alt_den, var, sp.Integer(0)) == 0
                ):
                    together_expr = alt_expr
                    num, den = alt_num, alt_den
                    rewritten_for_tan_cot = True
                else:
                    return None
            else:
                return None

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

        # Pattern 4: Sum-to-product `cos(ax) - cos(bx)` or `sin(ax) - sin(bx)`
        cos_diff = _match_cos_diff_sum_to_product(num, var)
        if cos_diff is not None:
            c, a, b = cos_diff
            half_sum = sp.simplify((a + b) / 2)
            half_diff = sp.simplify((a - b) / 2)
            stp_num = -2 * c * sp.sin(half_sum * var) * sp.sin(half_diff * var)
            stp_expr = stp_num / den
            res = self._try_product_grouping_at_zero(
                orig_expr=together_expr,
                working_expr=stp_expr,
                var=var,
                orig_parsed=orig_parsed,
                prefix_steps=prefix_steps,
                mid_step_latex=f"\\frac{{{sp.latex(stp_num)}}}{{{sp.latex(den)}}}",
                mid_step_expr=stp_expr,
                mid_km="ប្រើរូបមន្តបម្លែងផលដកទៅជាផលគុណ cos p - cos q = -2 sin((p+q)/2) sin((p-q)/2)។",
                mid_en="Apply the sum-to-product identity cos p − cos q = −2 sin((p+q)/2) sin((p−q)/2).",
            )
            if res is not None:
                return res

        sin_diff = _match_sin_diff_sum_to_product(num, var)
        if sin_diff is not None:
            c, a, b = sin_diff
            half_sum = sp.simplify((a + b) / 2)
            half_diff = sp.simplify((a - b) / 2)
            stp_num = 2 * c * sp.cos(half_sum * var) * sp.sin(half_diff * var)
            stp_expr = stp_num / den
            res = self._try_product_grouping_at_zero(
                orig_expr=together_expr,
                working_expr=stp_expr,
                var=var,
                orig_parsed=orig_parsed,
                prefix_steps=prefix_steps,
                mid_step_latex=f"\\frac{{{sp.latex(stp_num)}}}{{{sp.latex(den)}}}",
                mid_step_expr=stp_expr,
                mid_km="ប្រើរូបមន្តបម្លែងផលដកទៅជាផលគុណ sin p - sin q = 2 cos((p+q)/2) sin((p-q)/2)។",
                mid_en="Apply the sum-to-product identity sin p − sin q = 2 cos((p+q)/2) sin((p−q)/2).",
            )
            if res is not None:
                return res

        # Pattern 5: `tan(u) ± sin(u)` (rewrite tan = sin/cos, factor out sin(u)(1 - cos u)/cos u)
        if not rewritten_for_tan_cot and num.atoms(sp.tan):
            tan_rewritten = sp.together(_rewrite_tan_cot_to_sincos(together_expr))
            rn, rd = sp.fraction(tan_rewritten)
            fn = sp.factor(rn)
            fd = sp.factor(rd)
            factored_tan = fn / fd
            res = self._try_product_grouping_at_zero(
                orig_expr=together_expr,
                working_expr=factored_tan,
                var=var,
                orig_parsed=orig_parsed,
                prefix_steps=prefix_steps,
                mid_step_latex=f"\\frac{{{sp.latex(fn)}}}{{{sp.latex(fd)}}}",
                mid_step_expr=factored_tan,
                mid_km="បម្លែង tan u = sin u / cos u រួចទាញកត្តារួមដើម្បីបង្ហាញរូបមន្តលីមីតគោល។",
                mid_en="Rewrite tan u = sin u / cos u and factor to expose the standard trig limits.",
            )
            if res is not None:
                return res

        # Pattern 6: General product/quotient of standard vanishing blocks × non-vanishing factors
        prod_res = self._try_product_grouping_at_zero(
            orig_expr=expr if not rewritten_for_tan_cot else together_expr,
            working_expr=together_expr,
            var=var,
            orig_parsed=orig_parsed,
            prefix_steps=prefix_steps,
        )
        if prod_res is not None:
            return prod_res

        # Pattern 7: Additive numerator `A sin(mt) + B(1 - cos(nt))` over `c * t * F_nz(t)`
        add_res = self._try_additive_sin_cos_split(
            together_expr=together_expr,
            num=num,
            den=den,
            var=var,
            orig_parsed=orig_parsed,
            prefix_steps=prefix_steps,
        )
        if add_res is not None:
            return add_res

        return None

    def _try_product_grouping_at_zero(
        self,
        orig_expr: sp.Expr,
        working_expr: sp.Expr,
        var: sp.Symbol,
        orig_parsed: ParsedLimit,
        prefix_steps: list[DraftStep],
        mid_step_latex: Optional[str] = None,
        mid_step_expr: Optional[sp.Expr] = None,
        mid_km: str = "",
        mid_en: str = "",
    ) -> Optional[SolverDraft]:
        """
        Factor `working_expr = (F_nz_num / F_nz_den) * (vanishing_num / vanishing_den)`
        at `var = 0`. When `order(vanishing_num) == order(vanishing_den) >= 1`,
        group into authentic MoEYS Grade 12 standard blocks:
        `sin(u)/u -> 1`, `tan(u)/u -> 1`, `(1 - cos u)/u² -> 1/2`.
        """
        num, den = sp.fraction(sp.together(working_expr))
        num_parts = _factor_product_parts(num, var)
        den_parts = _factor_product_parts(den, var)
        if num_parts is None or den_parts is None:
            return None

        nz_num, van_num, ord_num = num_parts
        nz_den, van_den, ord_den = den_parts

        if ord_num == 0 or ord_num != ord_den:
            return None

        nz_ratio = sp.cancel(nz_num / nz_den)
        nz_val = _safe_eval_finite_real(nz_ratio, var, sp.Integer(0))
        if nz_val is None or nz_val == 0:
            return None

        scale_total = sp.Integer(1)
        block_exprs: list[sp.Expr] = []
        block_latexes: list[str] = []
        block_limit_val = sp.Integer(1)

        for kind, _ord_p, c_fac, a, exp in van_num:
            scale_total *= c_fac**exp
            if kind == "var":
                continue
            b_expr, b_tex, sc = _format_standard_block(kind, a, exp, var, in_den=False)
            scale_total *= sc
            block_exprs.append(b_expr)
            block_latexes.append(b_tex)
            if kind == "one_minus_cos":
                block_limit_val *= sp.Rational(1, 2) ** exp

        for kind, _ord_p, c_fac, a, exp in van_den:
            scale_total /= c_fac**exp
            if kind == "var":
                continue
            b_expr, b_tex, sc = _format_standard_block(kind, a, exp, var, in_den=True)
            scale_total *= sc
            block_exprs.append(b_expr)
            block_latexes.append(b_tex)
            if kind == "one_minus_cos":
                block_limit_val *= sp.Integer(2) ** exp

        if not block_exprs:
            return None

        prefactor_expr = sp.simplify(scale_total * nz_ratio)
        answer = sp.simplify(scale_total * nz_val * block_limit_val)
        if answer.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or answer.is_finite is not True:
            return None

        rewrite_expr = prefactor_expr * sp.Mul(*block_exprs)
        pref_tex = sp.latex(prefactor_expr)
        if prefactor_expr == 1:
            rewrite_latex = r" \cdot ".join(block_latexes)
        elif prefactor_expr == -1:
            rewrite_latex = "- " + r" \cdot ".join(block_latexes)
        else:
            if isinstance(prefactor_expr, sp.Add):
                pref_tex = f"\\left({pref_tex}\\right)"
            rewrite_latex = pref_tex + r" \cdot " + r" \cdot ".join(block_latexes)

        var_latex = sp.latex(var)
        orig_x = orig_parsed.var
        orig_a = orig_parsed.point
        to_orig = lambda e: e if var == orig_x else e.subs(var, orig_x - orig_a)

        steps = list(prefix_steps)
        step_num = len(steps) + 1
        ans_tex = sp.latex(answer)

        if not prefix_steps:
            exp1_km, exp1_en = kp.trig_limit_step1_explanation(var_latex, "0")
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=f"\\lim_{{{var_latex} \\to 0}} {sp.latex(orig_expr)}{kp.FORMAL_INDETERMINATE_0_0_LATEX}",
                        explanation_km=exp1_km,
                        explanation_en=exp1_en,
                    ),
                    sympy_expr=to_orig(orig_expr),
                    check_kind="symbolic",
                )
            )
            step_num += 1
        else:
            exp_sub_km, exp_sub_en = kp.trig_limit_identity_explanation(
                "Substitute the shifted variable and simplify as the new variable approaches 0.",
                "ជំនួសអថេរថ្មី និងសម្រួលកន្សោមត្រីកោណមាត្រពេលអថេរថ្មីខិតទៅរក 0។",
            )
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=f"L = \\lim_{{{var_latex} \\to 0}} {sp.latex(orig_expr)}",
                        explanation_km=exp_sub_km,
                        explanation_en=exp_sub_en,
                    ),
                    sympy_expr=to_orig(orig_expr),
                    check_kind="symbolic",
                )
            )
            step_num += 1

        if mid_step_latex is not None and mid_step_expr is not None:
            exp_m_km, exp_m_en = kp.trig_limit_identity_explanation(mid_en, mid_km)
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=f"= \\lim_{{{var_latex} \\to 0}} {mid_step_latex}",
                        explanation_km=exp_m_km,
                        explanation_en=exp_m_en,
                    ),
                    sympy_expr=to_orig(mid_step_expr),
                    check_kind="symbolic",
                )
            )
            step_num += 1

        rule_km = "ផ្តុំកន្សោមតាមលីមីតត្រីកោណមាត្រគោល sin(u)/u → 1, tan(u)/u → 1 និង (1 - cos u)/u² → 1/2។"
        rule_en = "Group into standard Grade 12 trigonometric limits sin(u)/u → 1, tan(u)/u → 1, and (1 − cos u)/u² → 1/2."
        exp_id_km, exp_id_en = kp.trig_limit_identity_explanation(rule_en, rule_km)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_latex} \\to 0}} {rewrite_latex}",
                    explanation_km=exp_id_km,
                    explanation_en=exp_id_en,
                ),
                sympy_expr=to_orig(rewrite_expr),
                check_kind="symbolic",
            )
        )
        step_num += 1

        exp_eval_km, exp_eval_en = kp.trig_limit_eval_explanation(ans_tex)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= {ans_tex}",
                    explanation_km=exp_eval_km,
                    explanation_en=exp_eval_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            )
        )

        orig_var_tex = sp.latex(orig_parsed.var)
        orig_pt_tex = sp.latex(orig_parsed.point)
        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=f"\\lim_{{{orig_var_tex} \\to {orig_pt_tex}}} {sp.latex(orig_parsed.expr)} = {ans_tex}",
            allow_infinity=False,
        )

    def _try_additive_sin_cos_split(
        self,
        together_expr: sp.Expr,
        num: sp.Expr,
        den: sp.Expr,
        var: sp.Symbol,
        orig_parsed: ParsedLimit,
        prefix_steps: list[DraftStep],
    ) -> Optional[SolverDraft]:
        """
        Solve `(A*sin(m*v) + B*(1 - cos(n*v))) / (c * v * F_nz(v))` as `v -> 0`
        using `lim_{u->0} sin(u)/u = 1` and `lim_{u->0} (1 - cos(u))/u = 0`.
        """
        den_parts = _factor_product_parts(den, var)
        if den_parts is None:
            return None
        nz_den, van_den, ord_den = den_parts
        if ord_den != 1 or len(van_den) != 1 or van_den[0][0] != "var":
            return None

        nz_den_val = _safe_eval_finite_real(nz_den, var, sp.Integer(0))
        if nz_den_val is None or nz_den_val == 0:
            return None

        add_terms = _match_additive_sin_and_one_minus_cos(num, var)
        if add_terms is None:
            return None

        var_latex = sp.latex(var)
        orig_x = orig_parsed.var
        orig_a = orig_parsed.point
        to_orig = lambda e: e if var == orig_x else e.subs(var, orig_x - orig_a)

        split_exprs: list[sp.Expr] = []
        split_latexes: list[str] = []
        answer = sp.Integer(0)

        for idx, (kind, coeff, a) in enumerate(add_terms):
            u = a * var
            u_tex = sp.latex(u)
            if kind == "sin":
                ratio = sp.simplify(coeff * a / nz_den)
                term_expr = ratio * (sp.sin(u) / u)
                term_val = sp.simplify(coeff * a / nz_den_val)
                answer += term_val
                mag_tex = sp.latex(sp.simplify(sp.Abs(coeff * a / nz_den))) if not nz_den.has(var) else sp.latex(ratio)
                is_neg = (not nz_den.has(var)) and sp.simplify(coeff * a / nz_den).could_extract_minus_sign()
                sign = " - " if is_neg else (" + " if idx > 0 else "")
                if idx == 0 and is_neg:
                    sign = "-"
                body = (
                    f"\\frac{{\\sin({u_tex})}}{{{u_tex}}}"
                    if sp.simplify(sp.Abs(coeff * a / nz_den)) == 1
                    else f"{mag_tex} \\cdot \\frac{{\\sin({u_tex})}}{{{u_tex}}}"
                )
                split_latexes.append(f"{sign}{body}")
                split_exprs.append(term_expr)
            else:
                ratio = sp.simplify(coeff * a / nz_den)
                term_expr = ratio * ((1 - sp.cos(u)) / u)
                is_neg = (not nz_den.has(var)) and sp.simplify(coeff * a / nz_den).could_extract_minus_sign()
                mag_tex = sp.latex(sp.simplify(sp.Abs(coeff * a / nz_den))) if not nz_den.has(var) else sp.latex(ratio)
                sign = " - " if is_neg else (" + " if idx > 0 else "")
                if idx == 0 and is_neg:
                    sign = "-"
                body = (
                    f"\\frac{{1 - \\cos({u_tex})}}{{{u_tex}}}"
                    if sp.simplify(sp.Abs(coeff * a / nz_den)) == 1
                    else f"{mag_tex} \\cdot \\frac{{1 - \\cos({u_tex})}}{{{u_tex}}}"
                )
                split_latexes.append(f"{sign}{body}")
                split_exprs.append(term_expr)

        answer = sp.simplify(answer)
        rewrite_expr = sp.Add(*split_exprs)
        rewrite_latex = f"\\left({''.join(split_latexes)}\\right)"
        rule_km = "បំបែកភាគយក រួចប្រើលីមីតគោល lim (u → 0) sin(u)/u = 1 និង lim (u → 0) (1 - cos u)/u = 0។"
        rule_en = "Split the numerator and apply lim (u → 0) sin(u)/u = 1 and lim (u → 0) (1 − cos u)/u = 0."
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

    def _solve_nonzero_point(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """Apply change of variable t = x - a (so x = a + t, t -> 0) and simplify."""
        x = parsed.var
        a = parsed.point
        t = sp.Symbol("t") if x.name != "t" else sp.Symbol("u")

        together_orig = sp.together(parsed.expr)
        orig_num, orig_den = sp.fraction(together_orig)

        is_zero_over_zero = (
            _safe_eval_finite_real(orig_num, x, a) == 0
            and _safe_eval_finite_real(orig_den, x, a) == 0
        )

        # Also support 0 * inf trig products like (pi^2 - 4x^2)*tan(x) by rewriting tan/cot -> sin/cos
        indet_latex = kp.FORMAL_INDETERMINATE_0_0_LATEX
        working_orig = parsed.expr
        if not is_zero_over_zero:
            if parsed.expr.atoms(sp.tan, sp.cot):
                rewritten = sp.together(_rewrite_tan_cot_to_sincos(parsed.expr))
                rn, rd = sp.fraction(rewritten)
                if (
                    _safe_eval_finite_real(rn, x, a) == 0
                    and _safe_eval_finite_real(rd, x, a) == 0
                ):
                    working_orig = rewritten
                    indet_latex = kp.FORMAL_INDETERMINATE_ZERO_INF_LATEX
                else:
                    return None
            else:
                return None

        # Expand arguments INSIDE sin/cos/tan/cot BEFORE expand_trig so sin(pi*(t+1)) -> -sin(pi*t)!
        subbed = _expand_trig_args(working_orig.subs(x, a + t))
        expanded_sub = sp.expand_trig(subbed)
        shifted = sp.trigsimp(expanded_sub)
        # If tan/cot remained (e.g. cot(t) from tan(t + pi/2)), rewrite cleanly into sin/cos
        if shifted.atoms(sp.cot):
            shifted = sp.together(_rewrite_tan_cot_to_sincos(shifted))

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
                        f"{indet_latex}"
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

        res = self._solve_at_zero(
            expr=shifted,
            var=t,
            orig_parsed=parsed,
            prefix_steps=prefix_steps,
        )
        if res is not None:
            return res

        # If trigsimp folded `sin(t) + sqrt(3)*cos(t)` back into `2*sin(t + pi/3)`, retry on expanded form
        if expanded_sub != shifted:
            return self._solve_at_zero(
                expr=sp.together(expanded_sub),
                var=t,
                orig_parsed=parsed,
                prefix_steps=prefix_steps,
            )
        return None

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

        exp_id_km, exp_id_en = kp.trig_limit_identity_explanation(rule_en, rule_km)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= \\lim_{{{var_latex} \\to 0}} {rewrite_latex}",
                    explanation_km=exp_id_km,
                    explanation_en=exp_id_en,
                ),
                sympy_expr=rewrite_expr_in_orig,
                check_kind="symbolic",
            )
        )
        step_num += 1

        exp_eval_km, exp_eval_en = kp.trig_limit_eval_explanation(answer_latex)
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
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
