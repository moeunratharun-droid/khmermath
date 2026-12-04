"""
Systems of 2 Linear Equations Solver (Topic #5 — MoEYS Grade 9) — KhmerMath

Supports:
  - Comma/semicolon systems: `2x + y = 5, x - y = 1`
  - LaTeX cases systems: `\\begin{cases} 3x + 2y = 12 \\\\ x - y = 1 \\end{cases}`
  - MoEYS Elimination (`វិធីបូកបំបាត់`) and Substitution (`វិធីជំនួស`)
  - Unique solution `(x, y) = (x₀, y₀)`, parallel lines (`គ្មានចម្លើយ`),
    and coincident lines (`មានចម្លើយរាប់មិនអស់`).
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep, SolveResponse
from app.core.parser import ParsedSystem2x2, is_system_latex, parse_system_latex
from app.core.verifier import verify_system_2x2_solution
from app.solvers.base import BaseSolver, System2x2Draft
from app.templates import khmer_phrases as kp


def _format_lin_eq(a: sp.Expr, b: sp.Expr, c: sp.Expr, x: sp.Symbol, y: sp.Symbol) -> str:
    return f"{sp.latex(sp.expand(a * x + b * y))} = {sp.latex(c)}"


def _extract_standard_coeffs(
    lhs: sp.Expr, rhs: sp.Expr, x: sp.Symbol, y: sp.Symbol
) -> tuple[sp.Expr, sp.Expr, sp.Expr]:
    """Return `(a, b, c)` such that `a*x + b*y = c` is equivalent to `lhs = rhs`."""
    diff = sp.expand(lhs - rhs)
    a = sp.simplify(diff.coeff(x))
    b = sp.simplify(diff.coeff(y))
    const = sp.simplify(diff.subs({x: 0, y: 0}))
    c = sp.simplify(-const)
    return a, b, c


class System2x2Solver:
    """Builds step-by-step MoEYS Grade 9 solutions for 2×2 linear systems."""

    def try_solve(self, parsed: ParsedSystem2x2) -> Optional[System2x2Draft]:
        x, y = parsed.x_var, parsed.y_var
        x_tex, y_tex = sp.latex(x), sp.latex(y)

        a1, b1, c1 = _extract_standard_coeffs(parsed.eq1_lhs, parsed.eq1_rhs, x, y)
        a2, b2, c2 = _extract_standard_coeffs(parsed.eq2_lhs, parsed.eq2_rhs, x, y)

        steps: list[SolutionStep] = []
        step_num = 1

        # Step 1: Write the system labeled (1) and (2)
        eq1_std = _format_lin_eq(a1, b1, c1, x, y)
        eq2_std = _format_lin_eq(a2, b2, c2, x, y)
        km_st, en_st = kp.system_state_explanation()
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_SYSTEM_GIVEN,
                formal_latex=(
                    f"\\begin{{cases}} {eq1_std} & (1) \\\\ {eq2_std} & (2) \\end{{cases}}"
                ),
                explanation_km=km_st,
                explanation_en=en_st,
            )
        )
        step_num += 1

        D = sp.simplify(a1 * b2 - a2 * b1)
        Dx = sp.simplify(c1 * b2 - c2 * b1)
        Dy = sp.simplify(a1 * c2 - a2 * c1)

        # Handle degenerate / parallel / coincident cases (D == 0)
        if D == 0:
            # Check for explicit contradiction in either single equation `0 = nonzero`
            eq1_impossible = a1 == 0 and b1 == 0 and c1 != 0
            eq2_impossible = a2 == 0 and b2 == 0 and c2 != 0
            if eq1_impossible or eq2_impossible or Dx != 0 or Dy != 0:
                km_no, en_no = kp.system_special_case_explanation(infinite=False)
                ans_tex = r"S = \emptyset \; \text{(ប្រព័ន្ធគ្មានចម្លើយ)}"
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=f"0{x_tex} + 0{y_tex} \\neq 0 \\Rightarrow {ans_tex}",
                        explanation_km=km_no,
                        explanation_en=en_no,
                    )
                )
                return System2x2Draft(
                    steps=steps,
                    kind="none",
                    solution_pair=None,
                    final_answer_latex=ans_tex,
                )

            km_inf, en_inf = kp.system_special_case_explanation(infinite=True)
            ans_tex = r"\text{ប្រព័ន្ធមានចម្លើយរាប់មិនអស់ (បន្ទាត់ត្រួតស៊ីគ្នា)}"
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=f"0{x_tex} + 0{y_tex} = 0 \\Rightarrow {ans_tex}",
                    explanation_km=km_inf,
                    explanation_en=en_inf,
                )
            )
            return System2x2Draft(
                steps=steps,
                kind="infinite",
                solution_pair=None,
                final_answer_latex=ans_tex,
            )

        x_val = sp.simplify(Dx / D)
        y_val = sp.simplify(Dy / D)

        # Decide between Substitution (if an equation already isolates x or y, e.g. y = 2x - 1)
        # and Elimination (standard MoEYS method).
        isolated_eq1_y = parsed.eq1_lhs == y and not parsed.eq1_rhs.has(y)
        isolated_eq2_y = parsed.eq2_lhs == y and not parsed.eq2_rhs.has(y)
        isolated_eq1_x = parsed.eq1_lhs == x and not parsed.eq1_rhs.has(x)
        isolated_eq2_x = parsed.eq2_lhs == x and not parsed.eq2_rhs.has(x)

        if isolated_eq1_y or isolated_eq2_y:
            sub_expr = parsed.eq1_rhs if isolated_eq1_y else parsed.eq2_rhs
            other_a, other_b, other_c = (a2, b2, c2) if isolated_eq1_y else (a1, b1, c1)
            src_label, dst_label = ("(1)", "(2)") if isolated_eq1_y else ("(2)", "(1)")
            comb_a = sp.simplify(other_a + other_b * sp.diff(sub_expr, x))
            comb_rhs = sp.simplify(other_c - other_b * sub_expr.subs(x, 0))
            km_sub, en_sub = kp.system_substitution_explanation(y.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_BY_SUBSTITUTION,
                    formal_latex=(
                        f"\\text{{ពី }} {src_label}: {y_tex} = {sp.latex(sub_expr)},\\; "
                        f"\\text{{ជំនួសចូល }} {dst_label} \\Rightarrow {sp.latex(comb_a * x)} = {sp.latex(comb_rhs)} "
                        f"\\Rightarrow {x_tex} = {sp.latex(x_val)}"
                    ),
                    explanation_km=km_sub,
                    explanation_en=en_sub,
                )
            )
            step_num += 1
            km_bk, en_bk = kp.system_back_sub_explanation(x.name, y.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_SUBSTITUTE_BACK,
                    formal_latex=f"{y_tex} = {sp.latex(sub_expr.subs(x, x_val))} = {sp.latex(y_val)}",
                    explanation_km=km_bk,
                    explanation_en=en_bk,
                )
            )
            step_num += 1
        elif isolated_eq1_x or isolated_eq2_x:
            sub_expr = parsed.eq1_rhs if isolated_eq1_x else parsed.eq2_rhs
            other_a, other_b, other_c = (a2, b2, c2) if isolated_eq1_x else (a1, b1, c1)
            src_label, dst_label = ("(1)", "(2)") if isolated_eq1_x else ("(2)", "(1)")
            comb_b = sp.simplify(other_b + other_a * sp.diff(sub_expr, y))
            comb_rhs = sp.simplify(other_c - other_a * sub_expr.subs(y, 0))
            km_sub, en_sub = kp.system_substitution_explanation(x.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_BY_SUBSTITUTION,
                    formal_latex=(
                        f"\\text{{ពី }} {src_label}: {x_tex} = {sp.latex(sub_expr)},\\; "
                        f"\\text{{ជំនួសចូល }} {dst_label} \\Rightarrow {sp.latex(comb_b * y)} = {sp.latex(comb_rhs)} "
                        f"\\Rightarrow {y_tex} = {sp.latex(y_val)}"
                    ),
                    explanation_km=km_sub,
                    explanation_en=en_sub,
                )
            )
            step_num += 1
            km_bk, en_bk = kp.system_back_sub_explanation(y.name, x.name)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix=kp.FORMAL_SUBSTITUTE_BACK,
                    formal_latex=f"{x_tex} = {sp.latex(sub_expr.subs(y, y_val))} = {sp.latex(x_val)}",
                    explanation_km=km_bk,
                    explanation_en=en_bk,
                )
            )
            step_num += 1
        else:
            # Standard MoEYS Elimination (`វិធីបូកបំបាត់`)
            # Prefer eliminating `y` unless `x` already matches or `b1 == 0` or `b2 == 0`
            eliminate_x = (
                b1 == 0
                or b2 == 0
                or (a1 != 0 and a2 != 0 and (a1 + a2 == 0 or a1 == a2) and b1 + b2 != 0 and b1 != b2)
            )

            if not eliminate_x and b1 != 0 and b2 != 0:
                # Eliminate y
                km_el, en_el = kp.system_elimination_explanation(y.name)
                if b1 + b2 == 0:
                    comb_a = sp.simplify(a1 + a2)
                    comb_c = sp.simplify(c1 + c2)
                    op_tex = "(1) + (2)"
                elif b1 == b2:
                    comb_a = sp.simplify(a1 - a2)
                    comb_c = sp.simplify(c1 - c2)
                    op_tex = "(1) - (2)"
                else:
                    # Multiply (1) by m1 and (2) by m2 so m1*b1 + m2*b2 == 0
                    g = sp.gcd(b1, b2) if (b1.is_Integer and b2.is_Integer) else sp.Integer(1)
                    m1 = sp.simplify(b2 / g)
                    m2 = sp.simplify(-b1 / g)
                    if m1.could_extract_minus_sign() and m2.could_extract_minus_sign():
                        m1, m2 = -m1, -m2
                    comb_a = sp.simplify(m1 * a1 + m2 * a2)
                    comb_c = sp.simplify(m1 * c1 + m2 * c2)
                    m1_s = "" if m1 == 1 else f"{sp.latex(m1)} \\times "
                    if m2.could_extract_minus_sign():
                        m2_abs = sp.simplify(-m2)
                        m2_s = "" if m2_abs == 1 else f"{sp.latex(m2_abs)} \\times "
                        op_tex = f"{m1_s}(1) - {m2_s}(2)"
                    else:
                        m2_s = "" if m2 == 1 else f"{sp.latex(m2)} \\times "
                        op_tex = f"{m1_s}(1) + {m2_s}(2)"

                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=kp.FORMAL_BY_ELIMINATION,
                        formal_latex=(
                            f"{op_tex} \\Rightarrow {sp.latex(comb_a * x)} = {sp.latex(comb_c)} "
                            f"\\Rightarrow {x_tex} = {sp.latex(x_val)}"
                        ),
                        explanation_km=km_el,
                        explanation_en=en_el,
                    )
                )
                step_num += 1

                # Substitute x_val back into whichever equation has simpler non-zero b
                use_eq1 = b1 != 0 and (abs(float(b1.evalf())) <= abs(float(b2.evalf())) or b2 == 0)
                ba, bb, bc, lbl = (a1, b1, c1, "(1)") if use_eq1 else (a2, b2, c2, "(2)")
                back_prefix = kp.FORMAL_FROM_EQ1 if use_eq1 else kp.FORMAL_FROM_EQ2
                km_bk, en_bk = kp.system_back_sub_explanation(x.name, y.name)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=back_prefix,
                        formal_latex=(
                            f"{sp.latex(sp.expand(ba * x_val + bb * y))} = {sp.latex(bc)} "
                            f"\\Rightarrow {y_tex} = {sp.latex(y_val)}"
                        ),
                        explanation_km=km_bk,
                        explanation_en=en_bk,
                    )
                )
                step_num += 1
            else:
                # Eliminate x (or one equation already gives x or y directly)
                km_el, en_el = kp.system_elimination_explanation(x.name)
                if a1 == 0:
                    steps.append(
                        SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix="",
                            formal_latex=f"\\text{{ពី }} (1) \\Rightarrow {y_tex} = {sp.latex(y_val)}",
                            explanation_km=km_el,
                            explanation_en=en_el,
                        )
                    )
                elif a2 == 0:
                    steps.append(
                        SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix="",
                            formal_latex=f"\\text{{ពី }} (2) \\Rightarrow {y_tex} = {sp.latex(y_val)}",
                            explanation_km=km_el,
                            explanation_en=en_el,
                        )
                    )
                else:
                    if a1 + a2 == 0:
                        comb_b = sp.simplify(b1 + b2)
                        comb_c = sp.simplify(c1 + c2)
                        op_tex = "(1) + (2)"
                    elif a1 == a2:
                        comb_b = sp.simplify(b1 - b2)
                        comb_c = sp.simplify(c1 - c2)
                        op_tex = "(1) - (2)"
                    else:
                        g = sp.gcd(a1, a2) if (a1.is_Integer and a2.is_Integer) else sp.Integer(1)
                        m1 = sp.simplify(a2 / g)
                        m2 = sp.simplify(-a1 / g)
                        comb_b = sp.simplify(m1 * b1 + m2 * b2)
                        comb_c = sp.simplify(m1 * c1 + m2 * c2)
                        m1_s = "" if m1 == 1 else f"{sp.latex(m1)} \\times "
                        if m2.could_extract_minus_sign():
                            m2_abs = sp.simplify(-m2)
                            m2_s = "" if m2_abs == 1 else f"{sp.latex(m2_abs)} \\times "
                            op_tex = f"{m1_s}(1) - {m2_s}(2)"
                        else:
                            m2_s = "" if m2 == 1 else f"{sp.latex(m2)} \\times "
                            op_tex = f"{m1_s}(1) + {m2_s}(2)"
                    steps.append(
                        SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix=kp.FORMAL_BY_ELIMINATION,
                            formal_latex=(
                                f"{op_tex} \\Rightarrow {sp.latex(comb_b * y)} = {sp.latex(comb_c)} "
                                f"\\Rightarrow {y_tex} = {sp.latex(y_val)}"
                            ),
                            explanation_km=km_el,
                            explanation_en=en_el,
                        )
                    )
                step_num += 1

                use_eq1 = a1 != 0
                ba, bb, bc, lbl = (a1, b1, c1, "(1)") if use_eq1 else (a2, b2, c2, "(2)")
                back_prefix = kp.FORMAL_FROM_EQ1 if use_eq1 else kp.FORMAL_FROM_EQ2
                km_bk, en_bk = kp.system_back_sub_explanation(y.name, x.name)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix=back_prefix,
                        formal_latex=(
                            f"{sp.latex(sp.expand(ba * x + bb * y_val))} = {sp.latex(bc)} "
                            f"\\Rightarrow {x_tex} = {sp.latex(x_val)}"
                        ),
                        explanation_km=km_bk,
                        explanation_en=en_bk,
                    )
                )
                step_num += 1

        # Final ordered pair step
        pair_tex = f"({x_tex},\\; {y_tex}) = \\left({sp.latex(x_val)},\\; {sp.latex(y_val)}\\right)"
        steps.append(
            SolutionStep(
                step_number=step_num,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=pair_tex,
                explanation_km="សរសេរគូចម្លើយនៃប្រព័ន្ធសមីការ។",
                explanation_en="Write the ordered solution pair of the system.",
            )
        )
        return System2x2Draft(
            steps=steps,
            kind="unique",
            solution_pair=(x_val, y_val),
            final_answer_latex=pair_tex,
        )


class SystemsClassifier(BaseSolver):
    """Domain plugin for 2×2 Systems of Linear Equations (must precede EquationsClassifier)."""

    domain = "equations"

    def __init__(self) -> None:
        self._solver = System2x2Solver()

    def can_solve(self, latex: str) -> bool:
        return is_system_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_system_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_EQUATION_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_EQUATION_FORM_EN,
            )

        draft = self._solver.try_solve(parsed)
        if draft is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_EQUATION_FORM_KM,
                unsupported_reason_en=kp.UNSUPPORTED_EQUATION_FORM_EN,
            )

        if verify_system_2x2_solution(parsed, draft):
            return SolveResponse(
                status="solved",
                domain=self.domain,
                problem_latex=latex,
                steps=draft.steps,
                final_answer_latex=draft.final_answer_latex,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
