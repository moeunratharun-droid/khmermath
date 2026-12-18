"""
MoEYS Grade 12 Differential Equations Solver (Topic #20) — KhmerMath

Supports:
  1. 1st-Order Linear Homogeneous: `a y' + b y = 0` -> `y = C e^(-(b/a)x)`
  2. 1st-Order Linear with Constant RHS: `y' + a y = b` -> `y = C e^(-ax) + b/a`
  3. 2nd-Order Homogeneous Constant Coefficients: `a y'' + b y' + c y = 0`
     - Characteristic equation (`សមីការសម្គាល់`): `a r² + b r + c = 0`
     - Δ > 0: `y = C_1 e^(r_1 x) + C_2 e^(r_2 x)`
     - Δ = 0: `y = (C_1 x + C_2) e^(r x)`
     - Δ < 0 (`r = α ± iβ`): `y = e^(αx) (C_1 cos(βx) + C_2 sin(βx))`
  4. Unsimplified inputs (e.g., `y'' = 4y`, `y' = 3y`) rearranged cleanly to LHS first.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedODE
from app.solvers.base import ODEDraft
from app.templates import khmer_phrases as kp


def _format_ode_standard_latex(a: sp.Expr, b: sp.Expr, c: sp.Expr, d: sp.Expr) -> str:
    """Format `a y'' + b y' + c y = d` cleanly in LaTeX."""
    parts: list[str] = []

    def _add_term(coeff: sp.Expr, sym_tex: str) -> None:
        if coeff == 0:
            return
        is_neg = coeff.could_extract_minus_sign()
        mag = sp.simplify(-coeff if is_neg else coeff)
        coeff_tex = "" if mag == 1 else sp.latex(mag)
        if not parts:
            prefix = "-" if is_neg else ""
        else:
            prefix = " - " if is_neg else " + "
        parts.append(f"{prefix}{coeff_tex}{sym_tex}")

    _add_term(a, "y''")
    _add_term(b, "y'")
    _add_term(c, "y")
    lhs_tex = "".join(parts) if parts else "0"
    return f"{lhs_tex} = {sp.latex(d)}"


def _exp_latex(coeff: sp.Expr, x_tex: str) -> str:
    """Format `e^{coeff * x}` cleanly (`1` if coeff == 0)."""
    if coeff == 0:
        return ""
    if coeff == 1:
        return f"e^{{{x_tex}}}"
    if coeff == -1:
        return f"e^{{-{x_tex}}}"
    return f"e^{{{sp.latex(coeff * sp.Symbol(x_tex))}}}"


def _ode_latex(expr: sp.Expr) -> str:
    """Format an ODE expression cleanly using \\ln notation."""
    return sp.latex(expr, ln_notation=True)


def _solve_undetermined_coeffs_single(
    a: sp.Expr,
    b: sp.Expr,
    c: sp.Expr,
    rhs_term: sp.Expr,
    x: sp.Symbol,
) -> Optional[tuple[sp.Expr, str, str]]:
    """
    Find a particular solution `y_p` for `a*y'' + b*y' + c*y = rhs_term` using pure
    MoEYS Grade 12 undetermined coefficients (`វិធីមេគុណមិនកំណត់`).
    Returns `(y_p_expr, trial_latex, form_desc)` or `None`.
    """
    r = sp.Symbol("_r_char")
    char_poly = sp.expand(a * r**2 + b * r + c)

    def _root_mult(val: sp.Expr) -> int:
        if sp.simplify(char_poly.subs(r, val)) != 0:
            return 0
        if sp.simplify(sp.diff(char_poly, r).subs(r, val)) == 0:
            return 2
        return 1

    def _apply_L(y_cand: sp.Expr) -> sp.Expr:
        return a * sp.diff(y_cand, x, 2) + b * sp.diff(y_cand, x) + c * y_cand

    # 1. Polynomial RHS `P(x)` of degree <= 2
    if not rhs_term.atoms(sp.exp, sp.sin, sp.cos, sp.tan, sp.cot, sp.log):
        try:
            poly = sp.Poly(sp.expand(rhs_term), x)
            deg = poly.degree()
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            if not rhs_term.has(x):
                deg = 0
            else:
                deg = -1
        if 0 <= deg <= 2:
            mult = _root_mult(sp.Integer(0))
            unknowns = [sp.Symbol(f"_A{k}") for k in range(deg, -1, -1)]
            display_names = ["A", "B", "C"][: deg + 1]
            poly_trial = sum(unknowns[i] * x ** (deg - i) for i in range(deg + 1))
            y_trial = (x**mult) * poly_trial
            residual = sp.Poly(sp.expand(_apply_L(y_trial) - rhs_term), x)
            eqs = [sp.Eq(coeff, 0) for coeff in residual.all_coeffs()]
            sol_set = sp.linsolve(eqs, unknowns)
            if not sol_set or len(sol_set) != 1:
                return None
            sol_tuple = next(iter(sol_set))
            if any(v.free_symbols for v in sol_tuple):
                return None
            y_p = sp.simplify(y_trial.subs(dict(zip(unknowns, sol_tuple))))
            disp_poly = sum(sp.Symbol(display_names[i]) * x ** (deg - i) for i in range(deg + 1))
            disp_trial = (x**mult) * disp_poly
            return y_p, _ode_latex(disp_trial), "ពហុធា"

    # 2. Exponential RHS `k * e^{m*x}` (with resonance `x^s` when `m` is a characteristic root)
    exp_atoms = [e for e in rhs_term.atoms(sp.exp) if e.args[0].has(x)]
    if len(exp_atoms) == 1 and not rhs_term.atoms(sp.sin, sp.cos, sp.log):
        e_node = exp_atoms[0]
        try:
            arg_poly = sp.Poly(sp.expand(e_node.args[0]), x)
            if arg_poly.degree() == 1 and arg_poly.nth(0) == 0:
                m = sp.simplify(arg_poly.nth(1))
                k_coeff = sp.simplify(rhs_term / e_node)
                if not k_coeff.has(x) and m != 0 and k_coeff != 0:
                    mult = _root_mult(m)
                    A = sp.Symbol("_A_exp")
                    y_trial = A * (x**mult) * e_node
                    res_div = sp.simplify(sp.expand(_apply_L(y_trial) - rhs_term) / e_node)
                    sol = sp.solve(sp.Eq(res_div, 0), A)
                    if len(sol) == 1 and not sol[0].has(x):
                        y_p = sp.simplify(sol[0] * (x**mult) * e_node)
                        disp_trial = sp.Symbol("A") * (x**mult) * e_node
                        return y_p, _ode_latex(disp_trial), "អ៊ិចស្ប៉ូណង់ស្យែល"
        except Exception:
            pass

    # 3. Trigonometric RHS `p * cos(w*x) + q * sin(w*x)` (with resonance `x` if `±i*w` is a char root)
    trig_atoms = list(rhs_term.atoms(sp.sin, sp.cos))
    if trig_atoms and not rhs_term.atoms(sp.exp, sp.log):
        # Verify all trig atoms share a single linear angle `w * x` (w > 0)
        angles: list[sp.Expr] = []
        for ta in trig_atoms:
            try:
                ap = sp.Poly(sp.expand(ta.args[0]), x)
                if ap.degree() != 1 or ap.nth(0) != 0:
                    return None
                w_cand = sp.simplify(sp.Abs(ap.nth(1)))
                if not angles:
                    angles.append(w_cand)
                elif sp.simplify(w_cand - angles[0]) != 0:
                    return None
            except Exception:
                return None
        if len(angles) == 1 and angles[0] != 0:
            w = angles[0]
            cos_w = sp.cos(w * x)
            sin_w = sp.sin(w * x)
            # Confirm rhs_term is linear combination of cos(wx) and sin(wx) with constant coeffs
            expanded_rhs = sp.expand_trig(rhs_term) if rhs_term.has(-w * x) else sp.expand(rhs_term)
            p_c = sp.simplify(expanded_rhs.coeff(cos_w))
            q_c = sp.simplify(expanded_rhs.coeff(sin_w))
            if (
                not p_c.has(x)
                and not q_c.has(x)
                and sp.simplify(expanded_rhs - (p_c * cos_w + q_c * sin_w)) == 0
            ):
                mult = _root_mult(sp.I * w)
                A, B = sp.Symbol("_A_trig"), sp.Symbol("_B_trig")
                y_trial = (x**mult) * (A * cos_w + B * sin_w)
                res = sp.expand(_apply_L(y_trial) - (p_c * cos_w + q_c * sin_w))
                eq_cos = sp.Eq(sp.simplify(res.coeff(cos_w)), 0)
                eq_sin = sp.Eq(sp.simplify(res.coeff(sin_w)), 0)
                sol_set = sp.linsolve([eq_cos, eq_sin], [A, B])
                if sol_set and len(sol_set) == 1:
                    a_val, b_val = next(iter(sol_set))
                    if not a_val.has(x) and not b_val.has(x):
                        y_p = sp.simplify((x**mult) * (a_val * cos_w + b_val * sin_w))
                        disp_trial = (x**mult) * (sp.Symbol("A") * cos_w + sp.Symbol("B") * sin_w)
                        return y_p, _ode_latex(disp_trial), "ត្រីកោណមាត្រ"

    return None


def _find_particular_solution(
    a: sp.Expr, b: sp.Expr, c: sp.Expr, d_expr: sp.Expr, x: sp.Symbol
) -> Optional[tuple[sp.Expr, str, str]]:
    """
    Find particular solution `y_p` for `a*y'' + b*y' + c*y = d_expr`, supporting single
    Grade 12 RHS families (poly, exp, trig) or superposition of polynomial + exp/trig terms.
    """
    direct = _solve_undetermined_coeffs_single(a, b, c, d_expr, x)
    if direct is not None:
        return direct

    # Group additive terms by family: polynomial bucket + trig buckets by frequency + exp buckets
    if not isinstance(d_expr, sp.Add):
        return None

    poly_terms: list[sp.Expr] = []
    trig_buckets: dict[sp.Expr, list[sp.Expr]] = {}
    exp_terms: list[sp.Expr] = []

    for t in d_expr.args:
        if not t.atoms(sp.exp, sp.sin, sp.cos, sp.tan, sp.cot, sp.log):
            poly_terms.append(t)
        elif t.atoms(sp.exp) and not t.atoms(sp.sin, sp.cos, sp.log):
            exp_terms.append(t)
        elif t.atoms(sp.sin, sp.cos) and not t.atoms(sp.exp, sp.log):
            tas = list(t.atoms(sp.sin, sp.cos))
            if len(tas) != 1:
                return None
            try:
                ap = sp.Poly(sp.expand(tas[0].args[0]), x)
                if ap.degree() != 1 or ap.nth(0) != 0:
                    return None
                w = sp.simplify(sp.Abs(ap.nth(1)))
            except Exception:
                return None
            trig_buckets.setdefault(w, []).append(t)
        else:
            return None

    groups: list[sp.Expr] = []
    if poly_terms:
        groups.append(sp.Add(*poly_terms))
    for w_terms in trig_buckets.values():
        groups.append(sp.Add(*w_terms))
    groups.extend(exp_terms)

    if len(groups) < 2:
        return None

    yp_parts: list[sp.Expr] = []
    trial_parts: list[str] = []
    for g in groups:
        sub = _solve_undetermined_coeffs_single(a, b, c, g, x)
        if sub is None:
            return None
        yp_parts.append(sub[0])
        trial_parts.append(sub[1])

    return sp.simplify(sp.Add(*yp_parts)), " + ".join(trial_parts), "ផលបូកមេគុណមិនកំណត់"


class ODESolver:
    """Builds explicit MoEYS Grade 12 step-by-step ODE general & IVP solutions."""

    def try_solve(self, parsed: ParsedODE) -> Optional[ODEDraft]:
        # 1. Existing exact 1st-order path (homogeneous or constant RHS, no ICs)
        if parsed.order == 1 and not parsed.d.has(parsed.var) and not parsed.initial_conditions:
            return self._solve_first_order(parsed)

        # 2. Existing exact 2nd-order homogeneous path (no ICs)
        if parsed.order == 2 and parsed.d == 0 and not parsed.initial_conditions:
            return self._solve_second_order_hom(parsed)

        # 3. General Wave 2 pipeline: Homogeneous (E_0) -> Particular y_p (if d != 0) -> IVP (if ICs)
        return self._solve_general_and_ivp(parsed)

    def _solve_first_order(self, parsed: ParsedODE) -> Optional[ODEDraft]:
        x = parsed.var
        b, c, d = parsed.b, parsed.c, parsed.d
        if b == 0:
            return None

        # Normalize leading coefficient b to be positive if negative
        if b.could_extract_minus_sign():
            b, c, d = sp.simplify(-b), sp.simplify(-c), sp.simplify(-d)

        C = sp.Symbol("C")
        steps: list[SolutionStep] = []
        step_num = 1

        km_re, en_re = kp.ode_rearrange_explanation()
        std_tex = _format_ode_standard_latex(sp.Integer(0), b, c, d)
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_EQUATION,
                formal_latex=f"{parsed.lhs_raw_latex} = {parsed.rhs_raw_latex}",
                explanation_km=km_re,
                explanation_en=en_re,
            )
        )
        step_num += 1

        if parsed.rhs_raw_latex.strip() != sp.latex(d) or parsed.lhs_raw_latex.strip() != std_tex.split("=")[0].strip():
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {std_tex}",
                    explanation_km=km_re,
                    explanation_en=en_re,
                )
            )
            step_num += 1

        # Degenerate c == 0: b*y' = d => y' = d/b => y = (d/b)x + C
        if c == 0:
            slope = sp.simplify(d / b)
            y_sol = slope * x + C
            km_h, en_h = kp.ode_first_order_hom_explanation()
            sol_tex = f"y = {sp.latex(slope * x)} + C" if slope != 0 else "y = C"
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                    formal_latex=sol_tex,
                    explanation_km=km_h,
                    explanation_en=en_h,
                )
            )
            return ODEDraft(
                steps=steps,
                general_solution_expr=y_sol,
                final_answer_latex=sol_tex,
                constants=[C],
            )

        k = sp.simplify(-c / b)
        exp_part = sp.exp(k * x)
        exp_tex = _exp_latex(k, "x")

        # Case 1a: Homogeneous b*y' + c*y = 0
        if d == 0:
            y_sol = C * exp_part
            sol_tex = f"y = C {exp_tex}"
            km_h, en_h = kp.ode_first_order_hom_explanation()
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow y' = {sp.latex(k)}y",
                    explanation_km=km_h,
                    explanation_en=en_h,
                )
            )
            step_num += 1
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                    formal_latex=sol_tex,
                    explanation_km=km_h,
                    explanation_en=en_h,
                )
            )
            return ODEDraft(
                steps=steps,
                general_solution_expr=y_sol,
                final_answer_latex=sol_tex,
                constants=[C],
            )

        # Case 1b: Constant RHS b*y' + c*y = d
        y_p = sp.simplify(d / c)
        y_sol = C * exp_part + y_p
        yp_sign = f" - {sp.latex(-y_p)}" if y_p.could_extract_minus_sign() else f" + {sp.latex(y_p)}"
        sol_tex = f"y = C {exp_tex}{yp_sign}"
        km_nr, en_nr = kp.ode_first_order_const_rhs_explanation()

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix="",
                formal_latex=f"y_p = \\frac{{{sp.latex(d)}}}{{{sp.latex(c)}}} = {sp.latex(y_p)},\\; y_h = C {exp_tex}",
                explanation_km=km_nr,
                explanation_en=en_nr,
            )
        )
        step_num += 1
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                formal_latex=sol_tex,
                explanation_km=km_nr,
                explanation_en=en_nr,
            )
        )
        return ODEDraft(
            steps=steps,
            general_solution_expr=y_sol,
            final_answer_latex=sol_tex,
            constants=[C],
        )

    def _solve_second_order_hom(self, parsed: ParsedODE) -> Optional[ODEDraft]:
        x = parsed.var
        a, b, c, d = parsed.a, parsed.b, parsed.c, parsed.d
        if a == 0 or d != 0:
            return None

        if a.could_extract_minus_sign():
            a, b, c = sp.simplify(-a), sp.simplify(-b), sp.simplify(-c)

        r = sp.Symbol("r")
        C1 = sp.Symbol("C_1")
        C2 = sp.Symbol("C_2")

        steps: list[SolutionStep] = []
        step_num = 1
        km_re, en_re = kp.ode_rearrange_explanation()
        std_tex = _format_ode_standard_latex(a, b, c, sp.Integer(0))

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_EQUATION,
                formal_latex=f"{parsed.lhs_raw_latex} = {parsed.rhs_raw_latex}",
                explanation_km=km_re,
                explanation_en=en_re,
            )
        )
        step_num += 1

        if parsed.rhs_raw_latex.strip() != "0":
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {std_tex}",
                    explanation_km=km_re,
                    explanation_en=en_re,
                )
            )
            step_num += 1

        # Step: Characteristic equation `សមីការសម្គាល់`: a*r^2 + b*r + c = 0
        char_poly = sp.expand(a * r**2 + b * r + c)
        km_ch, en_ch = kp.ode_char_equation_explanation()
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_CHAR_EQ,
                formal_latex=f"{sp.latex(char_poly)} = 0",
                explanation_km=km_ch,
                explanation_en=en_ch,
            )
        )
        step_num += 1

        # Compute Δ (or Δ' if b is even integer)
        use_prime = b.is_Integer and int(b) % 2 == 0 and b != 0
        if use_prime:
            bp = sp.Integer(int(b) // 2)
            disc = sp.simplify(bp**2 - a * c)
            disc_sym = r"\Delta'"
            disc_tex = f"b' = {sp.latex(bp)},\\; \\Delta' = (b')^2 - ac = {sp.latex(disc)}"
        else:
            bp = None
            disc = sp.simplify(b**2 - 4 * a * c)
            disc_sym = r"\Delta"
            disc_tex = f"\\Delta = b^2 - 4ac = {sp.latex(disc)}"

        # Branch on sign of discriminant
        if disc > 0:
            sq = sp.simplify(sp.sqrt(disc))
            if use_prime and bp is not None:
                r1 = sp.simplify((-bp - sq) / a)
                r2 = sp.simplify((-bp + sq) / a)
            else:
                r1 = sp.simplify((-b - sq) / (2 * a))
                r2 = sp.simplify((-b + sq) / (2 * a))
            try:
                if bool(r1 > r2):
                    r1, r2 = r2, r1
            except TypeError:
                pass

            km_d, en_d = kp.quadratic_delta_explanation(sp.latex(disc))
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"{disc_tex} > 0 \\Rightarrow r_1 = {sp.latex(r1)},\\; r_2 = {sp.latex(r2)}",
                    inline_note_km="ព្រោះ Δ > 0",
                    inline_note_en="since Δ > 0",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )
            step_num += 1

            y_sol = C1 * sp.exp(r1 * x) + C2 * sp.exp(r2 * x)
            t1 = f"C_1 {_exp_latex(r1, 'x')}".strip()
            t2 = f"C_2 {_exp_latex(r2, 'x')}".strip()
            sol_tex = f"y = {t1} + {t2}"
            km_s, en_s = kp.ode_second_order_sol_explanation(
                "ដោយ Δ > 0 សមីការសម្គាល់មានឫសពិតពីរ r₁, r₂ ដូច្នេះចម្លើយទូទៅគឺ y = C₁e^(r₁x) + C₂e^(r₂x)។",
                "Since Δ > 0, the characteristic equation has two real roots r₁, r₂, so y = C₁e^(r₁x) + C₂e^(r₂x).",
            )
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                    formal_latex=sol_tex,
                    explanation_km=km_s,
                    explanation_en=en_s,
                )
            )
            return ODEDraft(
                steps=steps,
                general_solution_expr=y_sol,
                final_answer_latex=sol_tex,
                constants=[C1, C2],
            )

        if disc == 0:
            r0 = sp.simplify(-b / (2 * a))
            km_d, en_d = kp.quadratic_delta_explanation("0")
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"{disc_tex} = 0 \\Rightarrow r_1 = r_2 = {sp.latex(r0)}",
                    inline_note_km="ព្រោះ Δ = 0",
                    inline_note_en="since Δ = 0",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )
            step_num += 1

            y_sol = (C1 * x + C2) * sp.exp(r0 * x)
            exp_tex = _exp_latex(r0, "x")
            sol_tex = f"y = (C_1 x + C_2){exp_tex}" if exp_tex else "y = C_1 x + C_2"
            km_s, en_s = kp.ode_second_order_sol_explanation(
                "ដោយ Δ = 0 សមីការសម្គាល់មានឫសឌុប r ដូច្នេះចម្លើយទូទៅគឺ y = (C₁x + C₂)e^(rx)។",
                "Since Δ = 0, the characteristic equation has repeated root r, so y = (C₁x + C₂)e^(rx).",
            )
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                    formal_latex=sol_tex,
                    explanation_km=km_s,
                    explanation_en=en_s,
                )
            )
            return ODEDraft(
                steps=steps,
                general_solution_expr=y_sol,
                final_answer_latex=sol_tex,
                constants=[C1, C2],
            )

        # disc < 0: Complex roots r = alpha ± i*beta
        sq_abs = sp.simplify(sp.sqrt(-disc))
        if use_prime and bp is not None:
            alpha = sp.simplify(-bp / a)
            beta = sp.simplify(sq_abs / a)
        else:
            alpha = sp.simplify(-b / (2 * a))
            beta = sp.simplify(sq_abs / (2 * a))
        if beta.could_extract_minus_sign():
            beta = sp.simplify(-beta)

        km_d, en_d = kp.quadratic_delta_explanation(sp.latex(disc))
        root_tex = (
            f"\\pm {sp.latex(beta)}i"
            if alpha == 0
            else f"{sp.latex(alpha)} \\pm {sp.latex(beta)}i"
        )
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=f"{disc_tex} < 0 \\Rightarrow r_{{1,2}} = {root_tex}",
                inline_note_km="ព្រោះ Δ < 0",
                inline_note_en="since Δ < 0",
                explanation_km=km_d,
                explanation_en=en_d,
            )
        )
        step_num += 1

        y_sol = sp.exp(alpha * x) * (C1 * sp.cos(beta * x) + C2 * sp.sin(beta * x))
        bx_tex = sp.latex(beta * x)
        trig_part = f"C_1 \\cos\\left({bx_tex}\\right) + C_2 \\sin\\left({bx_tex}\\right)"
        exp_tex = _exp_latex(alpha, "x")
        sol_tex = f"y = {exp_tex}\\left({trig_part}\\right)" if exp_tex else f"y = {trig_part}"

        km_s, en_s = kp.ode_second_order_sol_explanation(
            "ដោយ Δ < 0 សមីការសម្គាល់មានឫសកុំផ្លិច r = α ± iβ ដូច្នេះចម្លើយទូទៅគឺ y = e^(αx)(C₁cos(βx) + C₂sin(βx))។",
            "Since Δ < 0, the characteristic roots are r = α ± iβ, so y = e^(αx)(C₁cos(βx) + C₂sin(βx)).",
        )
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_GENERAL_SOL,
                formal_latex=sol_tex,
                explanation_km=km_s,
                explanation_en=en_s,
            )
        )
        return ODEDraft(
            steps=steps,
            general_solution_expr=y_sol,
            final_answer_latex=sol_tex,
            constants=[C1, C2],
        )

    def _solve_general_and_ivp(self, parsed: ParsedODE) -> Optional[ODEDraft]:
        """
        Solve non-homogeneous 1st/2nd-order ODEs via undetermined coefficients AND/OR
        Initial Value Problems (`រកចម្លើយពិសេស`) for 1st/2nd-order ODEs.
        """
        x = parsed.var
        a, b, c, d = parsed.a, parsed.b, parsed.c, parsed.d

        # Build associated homogeneous ODE (E_0)
        hom_parsed = ParsedODE(
            var=x,
            a=a,
            b=b,
            c=c,
            d=sp.Integer(0),
            order=parsed.order,
            lhs_raw_latex=parsed.lhs_raw_latex,
            rhs_raw_latex="0",
            raw_latex=parsed.raw_latex,
        )

        # Reuse existing homogeneous solvers to get clean MoEYS y_0 steps & basis
        hom_draft = (
            self._solve_first_order(hom_parsed)
            if parsed.order == 1
            else self._solve_second_order_hom(hom_parsed)
        )
        if hom_draft is None:
            return None

        y_h = hom_draft.general_solution_expr
        constants = hom_draft.constants
        steps: list[SolutionStep] = []
        step_num = 1

        # Opening equation statement
        std_tex = _format_ode_standard_latex(a, b, c, d)
        km_re, en_re = kp.ode_rearrange_explanation()
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=std_tex,
                explanation_km=km_re,
                explanation_en=en_re,
            )
        )
        step_num += 1

        # Append homogeneous derivation steps (skipping duplicate Step 1 equation echo)
        if d != 0:
            km_h0, en_h0 = kp.ode_homogeneous_part_explanation()
            hom_std_tex = _format_ode_standard_latex(a, b, c, sp.Integer(0))
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_WE_HAVE,
                    formal_latex=f"(E_0): \\; {hom_std_tex}",
                    explanation_km=km_h0,
                    explanation_en=en_h0,
                )
            )
            step_num += 1

        for hs in hom_draft.steps[1:]:
            # Relabel final homogeneous step as y_0 when non-homogeneous
            h_latex = hs.formal_latex
            if d != 0 and h_latex.startswith("y = "):
                h_latex = "y_0 = " + h_latex[4:]
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=hs.formal_khmer_prefix if (d == 0 or hs.formal_khmer_prefix != kp.FORMAL_GENERAL_SOL) else kp.FORMAL_WE_GET,
                    formal_latex=h_latex,
                    inline_note_km=hs.inline_note_km,
                    inline_note_en=hs.inline_note_en,
                    is_continuation=hs.is_continuation,
                    explanation_km=hs.explanation_km,
                    explanation_en=hs.explanation_en,
                )
            )
            step_num += 1

        # Find particular solution y_p if non-homogeneous (d != 0)
        y_general = y_h
        if d != 0:
            found_p = _find_particular_solution(a, b, c, d, x)
            if found_p is None:
                return None
            y_p, trial_tex, form_desc = found_p
            km_uc, en_uc = kp.ode_particular_uc_explanation(form_desc)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"y_p = {trial_tex} \\Rightarrow y_p = {_ode_latex(y_p)}",
                    explanation_km=km_uc,
                    explanation_en=en_uc,
                )
            )
            step_num += 1

            y_general = sp.Add(y_h, y_p)
            km_sum, en_sum = kp.ode_general_sum_explanation()
            gen_tex = f"y = y_0 + y_p = {_ode_latex(y_general)}"
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_WE_GET if parsed.initial_conditions else kp.FORMAL_THEREFORE,
                    formal_latex=gen_tex,
                    explanation_km=km_sum,
                    explanation_en=en_sum,
                )
            )
            step_num += 1

        # If no initial conditions -> return general solution!
        if not parsed.initial_conditions:
            final_tex = f"y = {_ode_latex(y_general)}"
            return ODEDraft(
                steps=steps,
                general_solution_expr=y_general,
                final_answer_latex=final_tex,
                constants=constants,
                is_ivp=False,
            )

        # Solve IVP linear system for constants
        ic_eqs: list[sp.Eq] = []
        ic_labels: list[str] = []
        for deriv_ord, x0, y0 in parsed.initial_conditions:
            lhs_val = sp.simplify(sp.diff(y_general, x, deriv_ord).subs(x, x0))
            ic_eqs.append(sp.Eq(lhs_val, y0))
            fn_lbl = "y'" if deriv_ord == 1 else "y"
            ic_labels.append(f"{fn_lbl}\\left({_ode_latex(x0)}\\right) = {_ode_latex(y0)}")

        sol_set = sp.linsolve(ic_eqs, constants)
        if not sol_set or len(sol_set) != 1:
            return None
        const_vals = next(iter(sol_set))
        if any(v.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or v.free_symbols for v in const_vals):
            return None

        subs_map = {sym: sp.simplify(val) for sym, val in zip(constants, const_vals)}
        y_particular = sp.expand(y_general.subs(subs_map))
        if y_particular.atoms(sp.sinh, sp.cosh):
            y_particular = sp.expand(y_particular.rewrite(sp.exp))

        const_tex = r",\; ".join(
            f"{sp.latex(sym)} = {_ode_latex(val)}" for sym, val in subs_map.items()
        )
        km_ivp, en_ivp = kp.ode_ivp_sub_explanation()
        if len(ic_labels) == 1:
            ic_block = ic_labels[0]
        else:
            ic_block = r"\begin{cases} " + r" \\ ".join(ic_labels) + r" \end{cases}"

        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_SINCE,
                formal_latex=f"{ic_block} \\Rightarrow {const_tex}",
                explanation_km=km_ivp,
                explanation_en=en_ivp,
            )
        )
        step_num += 1

        part_tex = f"y = {_ode_latex(y_particular)}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=part_tex,
                inline_note_km="ចម្លើយពិសេស",
                inline_note_en="particular solution",
                explanation_km=km_ivp,
                explanation_en=en_ivp,
            )
        )

        return ODEDraft(
            steps=steps,
            general_solution_expr=y_particular,
            final_answer_latex=part_tex,
            constants=[],
            is_ivp=True,
        )
