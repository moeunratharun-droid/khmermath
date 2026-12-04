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


class ODESolver:
    """Builds explicit MoEYS Grade 12 step-by-step ODE general solutions."""

    def try_solve(self, parsed: ParsedODE) -> Optional[ODEDraft]:
        if parsed.order == 1:
            return self._solve_first_order(parsed)
        if parsed.order == 2:
            return self._solve_second_order_hom(parsed)
        return None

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
