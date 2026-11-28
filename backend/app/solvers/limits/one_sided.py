"""
One-Sided Infinite Limit Solver (c / 0± -> ±∞) — KhmerMath

Handles one-sided limits approaching `a^+` or `a^-` that produce `c / 0`
where `c ≠ 0` is finite, evaluating to `+∞` or `-∞`, e.g.:
    lim_{x -> 2^+} (3x + 1) / (x - 2) = +∞
    lim_{x -> 2^-} (3x + 1) / (x - 2) = -∞

Formal MoEYS exam steps:
  1. State the one-sided limit
  2. Show numerator limit (`c ≠ 0`) and denominator approaching `0^+` or `0^-` (`ព្រោះ...`)
  3. Apply the sign rule to conclude `+∞` or `-∞`
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLimit
from app.solvers.base import DraftStep, SolverDraft
from app.templates import khmer_phrases as kp


class OneSidedSolver:
    """Sub-solver for one-sided limits of type c/0 (c ≠ 0) evaluating to ±∞."""

    def try_solve(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        if parsed.direction not in ("+", "-") or parsed.point.is_finite is not True:
            return None

        x = parsed.var
        a = parsed.point
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)

        try:
            num_val = sp.simplify(num.subs(x, a))
            den_val = sp.simplify(den.subs(x, a))
        except Exception:
            return None

        # Must be c / 0 with finite real non-zero c
        if den_val != 0:
            return None
        if (
            num_val == 0
            or num_val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I)
            or num_val.is_finite is not True
            or num_val.is_real is not True
        ):
            return None

        # Determine whether denominator approaches 0^+ or 0^-
        try:
            den_sign_expr = sp.limit(sp.sign(den), x, a, dir=parsed.direction)
            if den_sign_expr == 1:
                den_sign = 1
            elif den_sign_expr == -1:
                den_sign = -1
            else:
                return None
        except Exception:
            return None

        num_sign = 1 if bool(num_val > 0) else -1
        answer = sp.oo if (num_sign * den_sign > 0) else -sp.oo
        answer_latex = r"+\infty" if answer is sp.oo else r"-\infty"

        var_latex = sp.latex(x)
        point_latex = sp.latex(a)
        side_latex = f"{point_latex}^{{{parsed.direction}}}"
        side_text = f"{point_latex}{parsed.direction}"
        zero_sign_latex = "0^{+}" if den_sign > 0 else "0^{-}"
        zero_sign_text = "0⁺" if den_sign > 0 else "0⁻"

        orig_frac_latex = f"\\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
        num_latex = sp.latex(num)
        den_latex = sp.latex(den)
        num_val_latex = sp.latex(num_val)
        num_body = f"\\left({num_latex}\\right)" if isinstance(num, sp.Add) else num_latex
        den_body = f"\\left({den_latex}\\right)" if isinstance(den, sp.Add) else den_latex

        exp1_km, exp1_en = kp.one_sided_step1_explanation(var_latex, side_text)
        exp2_km, exp2_en = kp.one_sided_step2_explanation(num_val_latex, zero_sign_text)
        exp3_km, exp3_en = kp.one_sided_step3_explanation(answer_latex)

        # Formal Khmer justification using `ព្រោះ`
        justification_latex = (
            f"\\lim_{{{var_latex} \\to {side_latex}}} {num_body} = {num_val_latex} \\neq 0"
            f"\\text{{ និង }} \\lim_{{{var_latex} \\to {side_latex}}} {den_body} = {zero_sign_latex}"
        )

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_LET,
                    formal_latex=f"L = \\lim_{{{var_latex} \\to {side_latex}}} {orig_frac_latex}",
                    explanation_km=exp1_km,
                    explanation_en=exp1_en,
                ),
                sympy_expr=together_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BECAUSE,
                    formal_latex=justification_latex,
                    explanation_km=exp2_km,
                    explanation_en=exp2_en,
                ),
                sympy_expr=together_expr,
                check_kind="symbolic",
            ),
            DraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {answer_latex}",
                    explanation_km=exp3_km,
                    explanation_en=exp3_en,
                ),
                sympy_expr=answer,
                check_kind="evaluated",
            ),
        ]

        final_answer_latex = (
            f"\\lim_{{{var_latex} \\to {side_latex}}} {orig_frac_latex} = {answer_latex}"
        )

        return SolverDraft(
            steps=steps,
            final_sympy_expr=answer,
            final_answer_latex=final_answer_latex,
            allow_infinity=True,
        )
