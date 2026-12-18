"""
MoEYS Grade 12 Exponentials Solver (Topic #13) — KhmerMath

Supports:
  1. Same-Base & Direct Equations:
     - `a^{u(x)} = a^{v(x)} <=> u(x) = v(x)` (including exact power rewriting like `16 = 2^4`, `1/9 = 3^{-2}`)
     - `a^{u(x)} = b` (`b > 0 => u(x) = log_a(b)` or `ln(b)`; `b <= 0 =>` no solution)
  2. Quadratic-in-`e^x` / `a^x` (Classic BacII):
     - `A e^{2x} + B e^x + C = 0` or `A a^{2x} + B a^x + C = 0` (also `4^x - 5*2^x + 4 = 0`)
     - Explicit `តាង t = e^x (t > 0)` substitution, rejecting `t <= 0`, solving back for `x`
  3. Exponential Inequalities:
     - `a^{u(x)} ≶ a^{v(x)}` and `a^{u(x)} ≶ b`
     - Explicit MoEYS base monotonicity (`a > 1` keeps sign, `0 < a < 1` flips sign)
     - Output in standard interval notation (`x ∈ (...)`, `ℝ`, or `∅`)
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedExponential
from app.solvers.base import ExponentialDraft
from app.solvers.inequalities.inequality_solver import set_to_interval_latex
from app.templates import khmer_phrases as kp


_OP_LATEX = {"=": "=", "<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}
_OP_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
_REL_MAP = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}


def _tex(expr: sp.Expr) -> str:
    return sp.latex(expr, ln_notation=True)


def _exact_rational_log(val: sp.Expr, base: sp.Expr) -> Optional[sp.Rational]:
    """Return exact rational `k` if `base**k == val` (with `val > 0, base > 0, base != 1`)."""
    try:
        if not (val.is_real and base.is_real):
            return None
        if not (bool(val > 0) and bool(base > 0) and base != 1):
            return None
        ratio = sp.simplify(sp.log(val) / sp.log(base))
        if ratio.is_rational:
            return sp.Rational(ratio)
        return None
    except Exception:
        return None


def _format_log_base(val: sp.Expr, base: sp.Expr) -> tuple[sp.Expr, str]:
    """Return `(sympy_value, latex_string)` for `log_base(val)` simplified nicely."""
    exact_k = _exact_rational_log(val, base)
    if exact_k is not None:
        return exact_k, sp.latex(exact_k)
    if base == sp.E:
        expr = sp.simplify(sp.log(val))
        return expr, _tex(expr)
    expr = sp.simplify(sp.log(val) / sp.log(base))
    return expr, f"\\log_{{{sp.latex(base)}}}\\left({sp.latex(val)}\\right)"


def _extract_single_exp(
    expr: sp.Expr, x: sp.Symbol
) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """
    Match `expr == coeff * base**exponent` where `coeff != 0` and `base > 0, base != 1`
    are free of `x`, and `exponent` depends on `x`.
    Returns `(coeff, base, exponent)` or `None`.
    """
    coeff, rest = expr.as_coeff_Mul()
    if coeff.has(x):
        return None

    # Handle `exp(u)`
    if isinstance(rest, sp.exp) and rest.args[0].has(x):
        return coeff, sp.E, sp.expand(rest.args[0])

    # Handle `a**(u)`
    if isinstance(rest, sp.Pow) and not rest.base.has(x) and rest.exp.has(x):
        base = sp.simplify(rest.base)
        if base.is_real and bool(base > 0) and base != 1:
            return coeff, base, sp.expand(rest.exp)

    # Handle product of constant powers & exp of same base (SymPy splits `2**(x+1)` into `2 * 2**x`!)
    if isinstance(rest, sp.Mul):
        const_factors: list[sp.Expr] = [coeff]
        exp_factors: list[tuple[sp.Expr, sp.Expr]] = []
        for f in rest.args:
            if not f.has(x):
                const_factors.append(f)
            elif isinstance(f, sp.exp):
                exp_factors.append((sp.E, f.args[0]))
            elif isinstance(f, sp.Pow) and not f.base.has(x) and f.exp.has(x):
                exp_factors.append((sp.simplify(f.base), f.exp))
            else:
                return None
        if len(exp_factors) == 1:
            base, exp_u = exp_factors[0]
            if not (base.is_real and bool(base > 0) and base != 1):
                return None
            total_c = sp.simplify(sp.Mul(*const_factors))
            # Absorb exact powers of `base` from positive `total_c` into `exp_u` if nice?
            # Keep `total_c` clean; caller handles absorbing or dividing!
            return total_c, base, sp.expand(exp_u)

    return None


def _solve_alg_equation_poly(expr_zero: sp.Expr, x: sp.Symbol) -> Optional[list[sp.Expr]]:
    """Solve degree 0, 1, or 2 polynomial `expr_zero = 0` over R."""
    try:
        poly = sp.Poly(sp.expand(expr_zero), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    deg = poly.degree()
    if deg <= 0:
        return [] if not poly.is_zero else None
    if deg == 1:
        a, b = sp.simplify(poly.nth(1)), sp.simplify(poly.nth(0))
        return [sp.simplify(-b / a)]
    if deg == 2:
        a, b, c = sp.simplify(poly.nth(2)), sp.simplify(poly.nth(1)), sp.simplify(poly.nth(0))
        disc = sp.simplify(b**2 - 4 * a * c)
        if disc < 0:
            return []
        if disc == 0:
            return [sp.simplify(-b / (2 * a))]
        sq = sp.simplify(sp.sqrt(disc))
        r1 = sp.simplify((-b - sq) / (2 * a))
        r2 = sp.simplify((-b + sq) / (2 * a))
        if float(r1.evalf()) > float(r2.evalf()):
            r1, r2 = r2, r1
        return [r1, r2]
    return None


class ExponentialSolver:
    """Solves Grade 12 MoEYS exponential equations and inequalities."""

    def try_solve(self, parsed: ParsedExponential) -> Optional[ExponentialDraft]:
        if parsed.op == "=":
            return self._try_direct_or_same_base_eq(parsed) or self._try_quadratic_in_exp_eq(parsed)
        return self._try_exp_inequality(parsed)

    # -----------------------------------------------------------------------
    # 1. Same-Base & Direct Exponential Equations
    # -----------------------------------------------------------------------

    def _try_direct_or_same_base_eq(
        self, parsed: ParsedExponential
    ) -> Optional[ExponentialDraft]:
        x = parsed.var
        var_tex = sp.latex(x)

        lhs_e = _extract_single_exp(parsed.lhs, x)
        rhs_e = _extract_single_exp(parsed.rhs, x)

        # Normalize `const = c * a^u` -> swap sides
        if lhs_e is None and rhs_e is not None and not parsed.lhs.has(x):
            lhs_e, rhs_val = rhs_e, parsed.lhs
            rhs_e = None
        else:
            rhs_val = parsed.rhs

        # Subcase A: `c * a^{u(x)} = b` (constant RHS)
        if lhs_e is not None and not rhs_val.has(x):
            coeff, base, u_expr = lhs_e
            if coeff == 0:
                return None
            # Check if `coeff` itself is an exact power of `base` (e.g. `2 * 2^x = 2^{x+1}`)
            k_c = _exact_rational_log(coeff, base) if bool(coeff > 0) else None
            if k_c is not None and k_c != 0:
                u_expr = sp.expand(u_expr + k_c)
                target_b = sp.simplify(rhs_val)
            else:
                target_b = sp.simplify(rhs_val / coeff)

            steps: list[SolutionStep] = []
            step_num = 1
            km_sb, en_sb = kp.exp_same_base_explanation()
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_EXP_EQ,
                    formal_latex=f"{_tex(parsed.lhs)} = {_tex(parsed.rhs)}",
                    explanation_km=km_sb,
                    explanation_en=en_sb,
                )
            )
            step_num += 1

            # If b <= 0 -> impossible since a^{u(x)} > 0
            if target_b.is_real and bool(target_b <= 0):
                km_pos, en_pos = kp.exp_always_positive_explanation()
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=f"{_tex(base)}^{{{_tex(u_expr)}}} > 0 \\; (\\forall {var_tex} \\in \\mathbb{{R}}) \\Rightarrow {ans_tex}",
                        explanation_km=km_pos,
                        explanation_en=en_pos,
                    )
                )
                return ExponentialDraft(
                    steps=steps,
                    is_inequality=False,
                    roots=[],
                    solution_set=None,
                    final_answer_latex=ans_tex,
                )

            if not (target_b.is_real and bool(target_b > 0)):
                return None

            k_exact = _exact_rational_log(target_b, base)
            if k_exact is not None:
                rhs_exp = k_exact
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {_tex(base)}^{{{_tex(u_expr)}}} = {_tex(base)}^{{{sp.latex(k_exact)}}} \\Leftrightarrow {_tex(u_expr)} = {sp.latex(k_exact)}",
                        explanation_km=km_sb,
                        explanation_en=en_sb,
                    )
                )
                step_num += 1
            else:
                rhs_exp, log_tex = _format_log_base(target_b, base)
                km_dl, en_dl = kp.exp_direct_log_explanation(is_e=(base == sp.E))
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"\\Leftrightarrow {_tex(u_expr)} = {log_tex}",
                        explanation_km=km_dl,
                        explanation_en=en_dl,
                    )
                )
                step_num += 1

            roots = _solve_alg_equation_poly(u_expr - rhs_exp, x)
            if roots is None:
                return None

            if not roots:
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
            elif len(roots) == 1:
                # Format nicely using base-a log if exact rational wasn't available and u = x
                if k_exact is None and u_expr == x and base != sp.E:
                    _, nice_tex = _format_log_base(target_b, base)
                    ans_tex = f"{var_tex} = {nice_tex}"
                else:
                    ans_tex = f"{var_tex} = {_tex(roots[0])}"
            else:
                ans_tex = f"{var_tex}_1 = {_tex(roots[0])},\\; {var_tex}_2 = {_tex(roots[1])}"

            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=kp.linear_eq_divide_explanation(x.name)[0],
                    explanation_en=kp.linear_eq_divide_explanation(x.name)[1],
                )
            )
            return ExponentialDraft(
                steps=steps,
                is_inequality=False,
                roots=roots,
                solution_set=None,
                final_answer_latex=ans_tex,
            )

        # Subcase B: `c1 * a^{u(x)} = c2 * d^{v(x)}` where `d = a^k` OR different bases via `ln`
        if lhs_e is not None and rhs_e is not None:
            c1, b1, u1 = lhs_e
            c2, b2, u2 = rhs_e
            ratio_c = sp.simplify(c2 / c1)
            if not (ratio_c.is_real and bool(ratio_c > 0)):
                return None

            k_base = _exact_rational_log(b2, b1)
            k_c = _exact_rational_log(ratio_c, b1) if k_base is not None else None
            if k_base is not None and k_c is not None:
                rhs_exponent = sp.expand(k_base * u2 + k_c)
                roots = _solve_alg_equation_poly(u1 - rhs_exponent, x)
                if roots is None:
                    return None

                km_sb, en_sb = kp.exp_same_base_explanation()
                steps = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_EXP_EQ,
                        formal_latex=f"{_tex(parsed.lhs)} = {_tex(parsed.rhs)}",
                        explanation_km=km_sb,
                        explanation_en=en_sb,
                    ),
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="",
                        formal_latex=(
                            f"\\Leftrightarrow {_tex(b1)}^{{{_tex(u1)}}} = {_tex(b1)}^{{{_tex(rhs_exponent)}}} "
                            f"\\Leftrightarrow {_tex(u1)} = {_tex(rhs_exponent)}"
                        ),
                        explanation_km=km_sb,
                        explanation_en=en_sb,
                    ),
                ]
                if not roots:
                    ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
                elif len(roots) == 1:
                    ans_tex = f"{var_tex} = {_tex(roots[0])}"
                else:
                    ans_tex = f"{var_tex}_1 = {_tex(roots[0])},\\; {var_tex}_2 = {_tex(roots[1])}"
                steps.append(
                    SolutionStep(
                        step_number=3,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=ans_tex,
                        explanation_km=kp.linear_eq_divide_explanation(x.name)[0],
                        explanation_en=kp.linear_eq_divide_explanation(x.name)[1],
                    )
                )
                return ExponentialDraft(
                    steps=steps,
                    is_inequality=False,
                    roots=roots,
                    solution_set=None,
                    final_answer_latex=ans_tex,
                )

            # Wave 2: Different positive bases `c1 * b1^{u1} = c2 * b2^{u2}` -> apply `ln` to both sides
            ln_lhs = (sp.log(c1) if c1 != 1 else sp.Integer(0)) + u1 * sp.log(b1)
            ln_rhs = (sp.log(c2) if c2 != 1 else sp.Integer(0)) + u2 * sp.log(b2)
            roots = _solve_alg_equation_poly(ln_lhs - ln_rhs, x)
            if roots is None:
                return None

            km_ln, en_ln = kp.exp_diff_base_ln_explanation()
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                    formal_latex=f"{_tex(parsed.lhs)} = {_tex(parsed.rhs)}",
                    explanation_km=km_ln,
                    explanation_en=en_ln,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"{_tex(ln_lhs)} = {_tex(ln_rhs)}",
                    inline_note_km=r"បំពាក់ \ln ទាំងសងខាង",
                    inline_note_en=r"taking \ln of both sides",
                    explanation_km=km_ln,
                    explanation_en=en_ln,
                ),
            ]
            if not roots:
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
            elif len(roots) == 1:
                ans_tex = f"{var_tex} = {_tex(roots[0])}"
            else:
                ans_tex = f"{var_tex}_1 = {_tex(roots[0])},\\; {var_tex}_2 = {_tex(roots[1])}"
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=kp.linear_eq_divide_explanation(x.name)[0],
                    explanation_en=kp.linear_eq_divide_explanation(x.name)[1],
                )
            )
            return ExponentialDraft(
                steps=steps,
                is_inequality=False,
                roots=roots,
                solution_set=None,
                final_answer_latex=ans_tex,
            )

        return None

    # -----------------------------------------------------------------------
    # 2. Quadratic-in-e^x / a^x (Classic BacII)
    # -----------------------------------------------------------------------

    def _try_quadratic_in_exp_eq(
        self, parsed: ParsedExponential
    ) -> Optional[ExponentialDraft]:
        x = parsed.var
        var_tex = sp.latex(x)
        diff = sp.expand(parsed.lhs - parsed.rhs)

        # Collect candidate bases from exponential atoms
        candidate_bases: list[sp.Expr] = []
        if any(e_node.args[0].has(x) for e_node in diff.atoms(sp.exp)):
            candidate_bases.append(sp.E)
        for p_node in diff.atoms(sp.Pow):
            if p_node.exp.has(x) and not p_node.base.has(x):
                b_val = sp.simplify(p_node.base)
                if b_val.is_real and bool(b_val > 0) and b_val != 1:
                    if b_val not in candidate_bases:
                        candidate_bases.append(b_val)

        # Try smallest base first (e.g., 2 before 4 for `4^x - 5*2^x + 4 = 0`)
        candidate_bases.sort(key=lambda b: float(b.evalf()))

        t = sp.Symbol("t", positive=True)
        for base in candidate_bases:
            # Rewrite every `d**(m*x + c)` where `d = base**k` into `base**(k*c) * t**(k*m)`
            def _to_t(node: sp.Expr) -> Optional[sp.Expr]:
                if not node.has(x):
                    return node
                if isinstance(node, sp.Add):
                    parts = [_to_t(arg) for arg in node.args]
                    return None if any(p is None for p in parts) else sp.Add(*parts)  # type: ignore[arg-type]
                if isinstance(node, sp.Mul):
                    parts = [_to_t(arg) for arg in node.args]
                    return None if any(p is None for p in parts) else sp.Mul(*parts)  # type: ignore[arg-type]
                if isinstance(node, sp.exp) and base == sp.E:
                    arg = sp.expand(node.args[0])
                    try:
                        p = sp.Poly(arg, x)
                    except sp.PolynomialError:
                        return None
                    if p.degree() != 1:
                        return None
                    m_c, c0 = sp.simplify(p.nth(1)), sp.simplify(p.nth(0))
                    if m_c.is_Integer:
                        return sp.exp(c0) * (t**int(m_c))
                    return None
                if isinstance(node, sp.Pow) and not node.base.has(x) and node.exp.has(x):
                    k_b = _exact_rational_log(sp.simplify(node.base), base)
                    if k_b is None:
                        return None
                    arg = sp.expand(node.exp)
                    try:
                        p = sp.Poly(arg, x)
                    except sp.PolynomialError:
                        return None
                    if p.degree() != 1:
                        return None
                    m_c, c0 = sp.simplify(p.nth(1)), sp.simplify(p.nth(0))
                    deg_t = sp.simplify(k_b * m_c)
                    if deg_t.is_Integer:
                        return (base ** (k_b * c0)) * (t ** int(deg_t))
                    return None
                return None

            poly_t_expr = _to_t(diff)
            if poly_t_expr is None or poly_t_expr.has(x):
                continue

            # Clear negative powers of t (e.g. `e^x + e^{-x} = 2` -> multiply by `t` > 0)
            num_t, den_t = sp.fraction(sp.together(poly_t_expr))
            if den_t.has(t):
                # Only allow monomial `t^k` in denominator since `t > 0`
                try:
                    d_poly = sp.Poly(sp.expand(den_t), t)
                    if len(d_poly.terms()) != 1:
                        continue
                except sp.PolynomialError:
                    continue
                poly_t_expr = sp.expand(num_t)

            try:
                poly_t = sp.Poly(sp.expand(poly_t_expr), t)
            except (sp.PolynomialError, sp.GeneratorsNeeded):
                continue
            if poly_t.degree() != 2:
                continue

            A, B, C = (
                sp.simplify(poly_t.nth(2)),
                sp.simplify(poly_t.nth(1)),
                sp.simplify(poly_t.nth(0)),
            )
            if A.could_extract_minus_sign():
                A, B, C = sp.simplify(-A), sp.simplify(-B), sp.simplify(-C)

            std_t = sp.expand(A * t**2 + B * t + C)
            disc = sp.simplify(B**2 - 4 * A * C)
            try:
                disc_num = float(disc.evalf())
            except Exception:
                continue

            base_pow_tex = f"e^{{{var_tex}}}" if base == sp.E else f"{sp.latex(base)}^{{{var_tex}}}"
            km_sub, en_sub = kp.exp_quadratic_sub_explanation(base_pow_tex)

            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_EXP_EQ,
                    formal_latex=f"{_tex(parsed.lhs)} = {_tex(parsed.rhs)}",
                    explanation_km=km_sub,
                    explanation_en=en_sub,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"t = {base_pow_tex} \\; (t > 0) \\Rightarrow {_tex(std_t)} = 0",
                    explanation_km=km_sub,
                    explanation_en=en_sub,
                ),
            ]

            if disc_num < -1e-12:
                km_d, en_d = kp.quadratic_delta_explanation(_tex(disc))
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
                steps.append(
                    SolutionStep(
                        step_number=3,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=f"\\Delta = {_tex(disc)} < 0 \\Rightarrow {ans_tex}",
                        explanation_km=km_d,
                        explanation_en=en_d,
                    )
                )
                return ExponentialDraft(
                    steps=steps,
                    is_inequality=False,
                    roots=[],
                    solution_set=None,
                    final_answer_latex=ans_tex,
                )

            sq = sp.simplify(sp.sqrt(disc))
            if abs(disc_num) <= 1e-12:
                t_cands = [sp.simplify(-B / (2 * A))]
            else:
                t1 = sp.simplify((-B - sq) / (2 * A))
                t2 = sp.simplify((-B + sq) / (2 * A))
                if float(t1.evalf()) > float(t2.evalf()):
                    t1, t2 = t2, t1
                t_cands = [t1, t2]

            valid_t: list[sp.Expr] = []
            t_parts: list[str] = []
            for tc in t_cands:
                if float(tc.evalf()) > 1e-12:
                    valid_t.append(tc)
                    t_parts.append(f"t = {_tex(tc)} \\; \\text{{(យក)}}")
                else:
                    t_parts.append(f"t = {_tex(tc)} \\; \\text{{(មិនយក ព្រោះ }} t > 0\\text{{)}}")

            km_d, en_d = kp.quadratic_delta_explanation(_tex(disc))
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = {_tex(disc)} \\Rightarrow " + ",\\quad ".join(t_parts),
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )

            if not valid_t:
                ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
                steps.append(
                    SolutionStep(
                        step_number=4,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=ans_tex,
                        explanation_km=km_sub,
                        explanation_en=en_sub,
                    )
                )
                return ExponentialDraft(
                    steps=steps,
                    is_inequality=False,
                    roots=[],
                    solution_set=None,
                    final_answer_latex=ans_tex,
                )

            x_roots: list[sp.Expr] = []
            x_tex_parts: list[str] = []
            for idx, tv in enumerate(valid_t, start=1):
                xv, xv_tex = _format_log_base(tv, base)
                x_roots.append(xv)
                lbl = var_tex if len(valid_t) == 1 else f"{var_tex}_{idx}"
                x_tex_parts.append(f"{lbl} = {xv_tex}")

            ans_tex = ",\\; ".join(x_tex_parts)
            km_dl, en_dl = kp.exp_direct_log_explanation(is_e=(base == sp.E))
            steps.append(
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=km_dl,
                    explanation_en=en_dl,
                )
            )
            return ExponentialDraft(
                steps=steps,
                is_inequality=False,
                roots=x_roots,
                solution_set=None,
                final_answer_latex=ans_tex,
            )

        return None

    # -----------------------------------------------------------------------
    # 3. Exponential Inequalities (Base Monotonicity: a > 1 vs 0 < a < 1)
    # -----------------------------------------------------------------------

    def _try_exp_inequality(
        self, parsed: ParsedExponential
    ) -> Optional[ExponentialDraft]:
        x = parsed.var
        var_tex = sp.latex(x)
        op = parsed.op
        op_tex = _OP_LATEX[op]

        lhs_e = _extract_single_exp(parsed.lhs, x)
        rhs_e = _extract_single_exp(parsed.rhs, x)

        # Swap if constant is on LHS (`8 >= (1/2)^x` -> `(1/2)^x <= 8`)
        if lhs_e is None and rhs_e is not None and not parsed.lhs.has(x):
            lhs_e, rhs_val = rhs_e, parsed.lhs
            rhs_e = None
            op = _OP_FLIP[op]
        else:
            rhs_val = parsed.rhs

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_EXP_INEQ,
                formal_latex=f"{_tex(parsed.lhs)} {op_tex} {_tex(parsed.rhs)}",
                explanation_km="សរសេរវិសមីការអ៊ិចស្ប៉ូណង់ស្យែលដែលគេឱ្យ។",
                explanation_en="Write the given exponential inequality.",
            )
        ]

        # Case A: `c * a^{u(x)} <op> b`
        if lhs_e is not None and not rhs_val.has(x):
            coeff, base, u_expr = lhs_e
            if coeff == 0 or not coeff.is_real:
                return None
            if bool(coeff < 0):
                op = _OP_FLIP[op]
                coeff = -coeff
                rhs_val = -rhs_val

            k_c = _exact_rational_log(coeff, base) if bool(coeff > 0) else None
            if k_c is not None and k_c != 0:
                u_expr = sp.expand(u_expr + k_c)
                target_b = sp.simplify(rhs_val)
            else:
                target_b = sp.simplify(rhs_val / coeff)

            if not target_b.is_real:
                return None

            # If b <= 0: a^{u(x)} > 0 always!
            if bool(target_b <= 0):
                is_all = op in (">", ">=")
                sol_set = sp.S.Reals if is_all else sp.S.EmptySet
                ans_tex = set_to_interval_latex(sol_set, var_tex)
                km_pos, en_pos = kp.exp_always_positive_explanation()
                steps.append(
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=f"{_tex(base)}^{{{_tex(u_expr)}}} > 0 \\; (\\forall {var_tex} \\in \\mathbb{{R}}) \\Rightarrow {ans_tex}",
                        explanation_km=km_pos,
                        explanation_en=en_pos,
                    )
                )
                return ExponentialDraft(
                    steps=steps,
                    is_inequality=True,
                    roots=None,
                    solution_set=sol_set,
                    final_answer_latex=ans_tex,
                )

            base_gt_one = bool(base > 1)
            new_op = op if base_gt_one else _OP_FLIP[op]
            rhs_exp, rhs_exp_tex = _format_log_base(target_b, base)

            km_mono, en_mono = kp.exp_ineq_monotonicity_explanation(base_gt_one)
            base_note = f"{_tex(base)} > 1" if base_gt_one else f"0 < {_tex(base)} < 1"
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"\\Leftrightarrow {_tex(u_expr)} {_OP_LATEX[new_op]} {rhs_exp_tex} "
                        f"\\quad \\left(\\text{{ព្រោះ }} {base_note}\\right)"
                    ),
                    explanation_km=km_mono,
                    explanation_en=en_mono,
                )
            )

            sol_set = sp.solveset(_REL_MAP[new_op](u_expr, rhs_exp), x, domain=sp.S.Reals)
            if isinstance(sol_set, sp.ConditionSet):
                return None
            ans_tex = set_to_interval_latex(sol_set, var_tex)
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=kp.ineq_interval_answer_explanation()[0],
                    explanation_en=kp.ineq_interval_answer_explanation()[1],
                )
            )
            return ExponentialDraft(
                steps=steps,
                is_inequality=True,
                roots=None,
                solution_set=sol_set,
                final_answer_latex=ans_tex,
            )

        # Case B: `c1 * a^{u(x)} <op> c2 * d^{v(x)}` where `d = a^k`
        if lhs_e is not None and rhs_e is not None:
            c1, b1, u1 = lhs_e
            c2, b2, u2 = rhs_e
            if not (c1.is_real and c2.is_real and bool(c1 > 0) and bool(c2 > 0)):
                return None
            k_base = _exact_rational_log(b2, b1)
            k_c = _exact_rational_log(sp.simplify(c2 / c1), b1)
            if k_base is None or k_c is None:
                return None

            rhs_exp = sp.expand(k_base * u2 + k_c)
            base_gt_one = bool(b1 > 1)
            new_op = op if base_gt_one else _OP_FLIP[op]
            km_mono, en_mono = kp.exp_ineq_monotonicity_explanation(base_gt_one)
            base_note = f"{_tex(b1)} > 1" if base_gt_one else f"0 < {_tex(b1)} < 1"
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"\\Leftrightarrow {_tex(u1)} {_OP_LATEX[new_op]} {_tex(rhs_exp)} "
                        f"\\quad \\left(\\text{{ព្រោះ }} {base_note}\\right)"
                    ),
                    explanation_km=km_mono,
                    explanation_en=en_mono,
                )
            )

            sol_set = sp.solveset(_REL_MAP[new_op](u1, rhs_exp), x, domain=sp.S.Reals)
            if isinstance(sol_set, sp.ConditionSet):
                return None
            ans_tex = set_to_interval_latex(sol_set, var_tex)
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=kp.ineq_interval_answer_explanation()[0],
                    explanation_en=kp.ineq_interval_answer_explanation()[1],
                )
            )
            return ExponentialDraft(
                steps=steps,
                is_inequality=True,
                roots=None,
                solution_set=sol_set,
                final_answer_latex=ans_tex,
            )

        # Case C (Wave 2): Quadratic-in-e^x / a^x Inequality (`A a^{2x} + B a^x + C <op> 0`)
        return self._try_quadratic_in_exp_ineq(parsed)

    def _try_quadratic_in_exp_ineq(
        self, parsed: ParsedExponential
    ) -> Optional[ExponentialDraft]:
        """Solve `A a^{2x} + B a^x + C <op> 0` via `t = a^x (t > 0)` and base monotonicity."""
        x = parsed.var
        var_tex = sp.latex(x)
        op = parsed.op
        op_tex = _OP_LATEX[op]
        diff = sp.expand(parsed.lhs - parsed.rhs)

        candidate_bases: list[sp.Expr] = []
        if any(e_node.args[0].has(x) for e_node in diff.atoms(sp.exp)):
            candidate_bases.append(sp.E)
        for p_node in diff.atoms(sp.Pow):
            if p_node.exp.has(x) and not p_node.base.has(x):
                b_val = sp.simplify(p_node.base)
                if b_val.is_real and bool(b_val > 0) and b_val != 1:
                    if b_val not in candidate_bases:
                        candidate_bases.append(b_val)
        candidate_bases.sort(key=lambda b: float(b.evalf()))

        t = sp.Symbol("t", real=True)
        for base in candidate_bases:
            def _to_t(node: sp.Expr) -> Optional[sp.Expr]:
                if not node.has(x):
                    return node
                if isinstance(node, sp.Add):
                    parts = [_to_t(arg) for arg in node.args]
                    return None if any(p is None for p in parts) else sp.Add(*parts)  # type: ignore[arg-type]
                if isinstance(node, sp.Mul):
                    parts = [_to_t(arg) for arg in node.args]
                    return None if any(p is None for p in parts) else sp.Mul(*parts)  # type: ignore[arg-type]
                if isinstance(node, sp.exp) and base == sp.E:
                    arg = sp.expand(node.args[0])
                    try:
                        p_arg = sp.Poly(arg, x)
                    except sp.PolynomialError:
                        return None
                    if p_arg.degree() != 1:
                        return None
                    m_c, c0 = sp.simplify(p_arg.nth(1)), sp.simplify(p_arg.nth(0))
                    return sp.exp(c0) * (t ** int(m_c)) if m_c.is_Integer else None
                if isinstance(node, sp.Pow) and not node.base.has(x) and node.exp.has(x):
                    k_b = _exact_rational_log(sp.simplify(node.base), base)
                    if k_b is None:
                        return None
                    arg = sp.expand(node.exp)
                    try:
                        p_arg = sp.Poly(arg, x)
                    except sp.PolynomialError:
                        return None
                    if p_arg.degree() != 1:
                        return None
                    m_c, c0 = sp.simplify(p_arg.nth(1)), sp.simplify(p_arg.nth(0))
                    deg_t = sp.simplify(k_b * m_c)
                    return (base ** (k_b * c0)) * (t ** int(deg_t)) if deg_t.is_Integer else None
                return None

            poly_t_expr = _to_t(diff)
            if poly_t_expr is None or poly_t_expr.has(x):
                continue

            num_t, den_t = sp.fraction(sp.together(poly_t_expr))
            if den_t.has(t):
                try:
                    d_poly = sp.Poly(sp.expand(den_t), t)
                    if len(d_poly.terms()) != 1:
                        continue
                except sp.PolynomialError:
                    continue
                poly_t_expr = sp.expand(num_t)

            try:
                poly_t = sp.Poly(sp.expand(poly_t_expr), t)
            except (sp.PolynomialError, sp.GeneratorsNeeded):
                continue
            if poly_t.degree() != 2:
                continue

            A, B, C = sp.simplify(poly_t.nth(2)), sp.simplify(poly_t.nth(1)), sp.simplify(poly_t.nth(0))
            eff_op = op
            if float(A.evalf()) < 0:
                A, B, C = sp.simplify(-A), sp.simplify(-B), sp.simplify(-C)
                eff_op = _OP_FLIP[eff_op]

            std_t = sp.expand(A * t**2 + B * t + C)
            t_set = sp.solveset(_REL_MAP[eff_op](std_t, 0), t, domain=sp.Interval.open(0, sp.oo))
            if isinstance(t_set, sp.ConditionSet):
                return None

            base_gt_one = bool(base > 1)

            def _map_t_set_to_x(s_t: sp.Set) -> Optional[sp.Set]:
                if s_t is sp.S.EmptySet:
                    return sp.S.EmptySet
                if isinstance(s_t, sp.FiniteSet):
                    pts = []
                    for pt in s_t:
                        xv, _ = _format_log_base(pt, base)
                        pts.append(xv)
                    return sp.FiniteSet(*pts)
                if isinstance(s_t, sp.Interval):
                    l_t, r_t = s_t.start, s_t.end
                    l_open, r_open = s_t.left_open, s_t.right_open
                    if l_t == 0:
                        x_l = -sp.oo if base_gt_one else sp.oo
                        xl_open = True
                    else:
                        x_l, _ = _format_log_base(l_t, base)
                        xl_open = l_open
                    if r_t is sp.oo:
                        x_r = sp.oo if base_gt_one else -sp.oo
                        xr_open = True
                    else:
                        x_r, _ = _format_log_base(r_t, base)
                        xr_open = r_open
                    if base_gt_one:
                        return sp.Interval(x_l, x_r, left_open=xl_open, right_open=xr_open)
                    return sp.Interval(x_r, x_l, left_open=xr_open, right_open=xl_open)
                if isinstance(s_t, sp.Union):
                    mapped = [_map_t_set_to_x(arg) for arg in s_t.args]
                    if any(m is None for m in mapped):
                        return None
                    return sp.Union(*mapped)  # type: ignore[arg-type]
                return None

            x_set = _map_t_set_to_x(t_set)
            if x_set is None:
                return None

            base_pow_tex = f"e^{{{var_tex}}}" if base == sp.E else f"{sp.latex(base)}^{{{var_tex}}}"
            km_qi, en_qi = kp.exp_quad_ineq_sub_explanation(base_pow_tex)
            km_mono, en_mono = kp.exp_ineq_monotonicity_explanation(base_gt_one)
            base_note = f"{_tex(base)} > 1" if base_gt_one else f"0 < {_tex(base)} < 1"
            t_set_tex = set_to_interval_latex(t_set, "t")
            ans_tex = set_to_interval_latex(x_set, var_tex)

            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                    formal_latex=f"{_tex(parsed.lhs)} {op_tex} {_tex(parsed.rhs)}",
                    explanation_km="សរសេរវិសមីការអ៊ិចស្ប៉ូណង់ស្យែលដែលគេឱ្យ។",
                    explanation_en="Write the given exponential inequality.",
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"t = {base_pow_tex} \\; (t > 0) \\Rightarrow {_tex(std_t)} {_OP_LATEX[eff_op]} 0",
                    explanation_km=km_qi,
                    explanation_en=en_qi,
                ),
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=t_set_tex,
                    inline_note_km="ព្រោះ t > 0",
                    inline_note_en="since t > 0",
                    explanation_km=km_qi,
                    explanation_en=en_qi,
                ),
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    inline_note_km=f"ព្រោះ {base_note}",
                    inline_note_en=f"since {base_note}",
                    explanation_km=km_mono,
                    explanation_en=en_mono,
                ),
            ]
            return ExponentialDraft(
                steps=steps,
                is_inequality=True,
                roots=None,
                solution_set=x_set,
                final_answer_latex=ans_tex,
            )

        return None
