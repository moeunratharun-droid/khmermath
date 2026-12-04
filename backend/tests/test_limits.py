"""
Unit & API Tests for KhmerMath Phase 2 Limit Solvers, Verifier, and Router.

Run from `backend/`:
    pytest
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolutionStep, SolveRequest
from app.core.parser import parse_limit_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_limit_solution
from app.main import health_check
from app.solvers.base import DraftStep, SolverDraft
from app.solvers.limits.infinity_rat import InfinityRatSolver
from app.solvers.limits.one_sided import OneSidedSolver
from app.solvers.limits.poly_factor import PolyFactorSolver
from app.solvers.limits.radical_conj import RadicalConjSolver


# ---------------------------------------------------------------------------
# 1. Direct Substitution Limits
# ---------------------------------------------------------------------------

def test_direct_substitution_polynomial() -> None:
    res = route_and_solve(r"\lim_{x \to 3} (2x^2 - 5x + 1)")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) >= 2
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")
    assert res.steps[0].formal_khmer_prefix == "គេបាន"
    assert all(step.explanation_km and step.explanation_en for step in res.steps)


def test_direct_substitution_negative_point() -> None:
    res = route_and_solve(r"\lim_{x \to -2} (x^3 + 3x - 1)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -15")


def test_direct_substitution_rational_nonzero_denominator() -> None:
    res = route_and_solve(r"\lim_{x \to 1} \frac{x^2 + 3}{x + 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


# ---------------------------------------------------------------------------
# 2. 0/0 Polynomial Factoring Limits
# ---------------------------------------------------------------------------

def test_poly_factor_difference_of_squares() -> None:
    res = route_and_solve(r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) == 4
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")
    # Formal exam solution must include the 0/0 indeterminate notation on step 1
    assert r"\frac{0}{0}" in res.steps[0].formal_latex


def test_poly_factor_quadratic_numerator() -> None:
    res = route_and_solve(r"\lim_{x \to 3} \frac{x^2 - x - 6}{x - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 5")


def test_poly_factor_cubic_numerator() -> None:
    res = route_and_solve(r"\lim_{x \to 1} \frac{x^3 - 1}{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_poly_factor_both_numerator_and_denominator() -> None:
    res = route_and_solve(r"\lim_{x \to 1} \frac{x^2 - 1}{x^2 + x - 2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{2}{3}" in res.final_answer_latex


def test_poly_factor_mathlive_compact_latex() -> None:
    """MathLive often omits spaces around \\to and \\frac."""
    res = route_and_solve(r"\lim_{x\to 2}\frac{x^2-4}{x-2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


# ---------------------------------------------------------------------------
# 3. SymPy Oracle Verifier & Step Equivalence Checks
# ---------------------------------------------------------------------------

def test_verifier_passes_valid_draft() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}")
    assert parsed is not None
    draft = PolyFactorSolver().try_solve(parsed)
    assert draft is not None
    assert verify_limit_solution(parsed, draft) is True


def test_verifier_rejects_tampered_intermediate_step() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}")
    assert parsed is not None
    x = parsed.var

    # Incorrect algebraic simplification: x + 3 is NOT equivalent to (x^2 - 4)/(x - 2)
    tampered_draft = SolverDraft(
        steps=[
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_latex=r"L = \lim_{x \to 2} (x + 3)",
                    explanation_km="test",
                    explanation_en="test",
                ),
                sympy_expr=x + 3,
                check_kind="symbolic",
            )
        ],
        final_sympy_expr=sp.Integer(4),
        final_answer_latex=r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2} = 4",
    )
    assert verify_limit_solution(parsed, tampered_draft) is False


def test_verifier_rejects_wrong_final_answer() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}")
    assert parsed is not None
    draft = PolyFactorSolver().try_solve(parsed)
    assert draft is not None

    # Tamper only the final answer (5 instead of 4)
    wrong_draft = SolverDraft(
        steps=draft.steps,
        final_sympy_expr=sp.Integer(5),
        final_answer_latex=r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2} = 5",
    )
    assert verify_limit_solution(parsed, wrong_draft) is False


# ---------------------------------------------------------------------------
# 4. Unsupported Problems (Clean Fallback, Never Crash)
# ---------------------------------------------------------------------------

def test_unsupported_matrix_product() -> None:
    res = route_and_solve(r"\prod_{k=1}^{5} k")
    assert res.status == "unsupported"
    assert res.domain == "unknown"
    assert res.unsupported_reason_km
    assert res.unsupported_reason_en


def test_unsupported_summation() -> None:
    res = route_and_solve(r"\prod_{n=1}^{5} n^2")
    assert res.status == "unsupported"
    assert res.domain == "unknown"


def test_unsupported_non_rational_limit_at_infinity() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \sin(x)")
    assert res.status == "unsupported"
    assert res.domain == "limits"


def test_unsupported_higher_order_trig_limit() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sin(x) - x}{x^3}")
    assert res.status == "unsupported"
    assert res.domain == "limits"


def test_two_sided_vertical_asymptote_dne() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{1}{x}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert res.final_answer_latex is not None
    assert "គ្មានលីមីត" in res.final_answer_latex


def test_unsupported_malformed_limit() -> None:
    res = route_and_solve(r"\lim_{x \to } \frac{x^2}{")
    assert res.status == "unsupported"
    assert res.domain == "limits"


# ---------------------------------------------------------------------------
# 5. FastAPI Endpoint Handler Tests
# ---------------------------------------------------------------------------

def test_api_health() -> None:
    assert health_check() == {
        "status": "ok",
        "message": "KhmerMath backend ready",
    }


def test_api_solve_endpoint_solved() -> None:
    res = solve_problem(SolveRequest(latex=r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}"))
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) == 4
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_api_solve_endpoint_unsupported() -> None:
    res = solve_problem(SolveRequest(latex=r"\prod_{n=1}^{5} n^2"))
    assert res.status == "unsupported"
    assert res.unsupported_reason_km
    assert res.unsupported_reason_en


# ---------------------------------------------------------------------------
# 6. Phase 3 — Square Root Conjugate Limits (0/0)
# ---------------------------------------------------------------------------

def test_radical_conj_sqrt_x_minus_2() -> None:
    res = route_and_solve(r"\lim_{x \to 4} \frac{\sqrt{x} - 2}{x - 4}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) == 5
    assert res.final_answer_latex is not None
    assert r"\frac{1}{4}" in res.final_answer_latex
    assert r"\frac{0}{0}" in res.steps[0].formal_latex


def test_radical_conj_sqrt_x_plus_1() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sqrt{x + 1} - 1}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_radical_conj_shifted_point() -> None:
    res = route_and_solve(r"\lim_{x \to 3} \frac{\sqrt{x + 1} - 2}{x - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{4}" in res.final_answer_latex


def test_radical_conj_sqrt_x_plus_4() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sqrt{x + 4} - 2}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{4}" in res.final_answer_latex


def test_radical_conj_reversed_order_negative_result() -> None:
    res = route_and_solve(r"\lim_{x \to 9} \frac{3 - \sqrt{x}}{x - 9}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\frac{1}{6}" in res.final_answer_latex.replace(" ", "")


def test_radical_conj_in_denominator() -> None:
    res = route_and_solve(r"\lim_{x \to 3} \frac{x - 3}{\sqrt{x + 1} - 2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_radical_conj_two_square_roots() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sqrt{x + 4} - \sqrt{4 - x}}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_radical_conj_linear_inside_sqrt() -> None:
    res = route_and_solve(r"\lim_{x \to 1} \frac{\sqrt{2x + 2} - 2}{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_radical_conj_verifier_rejects_tampered_draft() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to 4} \frac{\sqrt{x} - 2}{x - 4}")
    assert parsed is not None
    draft = RadicalConjSolver().try_solve(parsed)
    assert draft is not None
    assert verify_limit_solution(parsed, draft) is True

    bad_draft = SolverDraft(
        steps=draft.steps,
        final_sympy_expr=sp.Rational(1, 2),  # wrong answer (true is 1/4)
        final_answer_latex=draft.final_answer_latex,
    )
    assert verify_limit_solution(parsed, bad_draft) is False


# ---------------------------------------------------------------------------
# 7. Phase 3 — Rational Limits at Infinity (∞/∞)
# ---------------------------------------------------------------------------

def test_infinity_rat_same_degree_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{2x^2 + 1}{x^2 - 3}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) == 4
    assert r"\frac{\infty}{\infty}" in res.steps[0].formal_latex
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_infinity_rat_same_degree_neg_inf() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{3x^2 - x + 5}{2x^2 + 4}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex


def test_infinity_rat_compact_infty() -> None:
    res = route_and_solve(r"\lim_{x \to \infty} \frac{4x - 1}{2x + 7}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_infinity_rat_lower_degree_num_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{3x + 2}{x^2 - 5}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_infinity_rat_lower_degree_num_neg_inf() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{x - 1}{2x^3 + 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_infinity_rat_higher_degree_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{2x^3 + 1}{x^2 - 5}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_infinity_rat_higher_degree_neg_inf_odd_diff() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{2x^3 + 1}{x^2 - 5}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_infinity_rat_higher_degree_neg_inf_even_diff() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{x^4 + 1}{x^2 - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_infinity_rat_higher_degree_negative_lc() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{-3x^2 + x}{x + 4}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_infinity_rat_verifier_rejects_wrong_sign() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to +\infty} \frac{2x^3 + 1}{x^2 - 5}")
    assert parsed is not None
    draft = InfinityRatSolver().try_solve(parsed)
    assert draft is not None
    assert verify_limit_solution(parsed, draft) is True

    bad_draft = SolverDraft(
        steps=draft.steps,
        final_sympy_expr=-sp.oo,  # wrong sign (true is +oo)
        final_answer_latex=draft.final_answer_latex,
        allow_infinity=True,
    )
    assert verify_limit_solution(parsed, bad_draft) is False


# ---------------------------------------------------------------------------
# 8. Phase 3 — One-Sided Infinite Limits (c / 0± -> ±∞)
# ---------------------------------------------------------------------------

def test_one_sided_right_positive_inf() -> None:
    res = route_and_solve(r"\lim_{x \to 2^+} \frac{3x + 1}{x - 2}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert len(res.steps) == 3
    assert res.steps[1].formal_khmer_prefix == "ព្រោះ"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_one_sided_left_negative_inf() -> None:
    res = route_and_solve(r"\lim_{x \to 2^-} \frac{3x + 1}{x - 2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_one_sided_negative_numerator_right() -> None:
    res = route_and_solve(r"\lim_{x \to 1^+} \frac{-2}{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_one_sided_negative_numerator_left() -> None:
    res = route_and_solve(r"\lim_{x \to 1^-} \frac{-2}{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_one_sided_reversed_denominator_right() -> None:
    res = route_and_solve(r"\lim_{x \to 3^+} \frac{x + 2}{3 - x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_one_sided_reversed_denominator_left() -> None:
    res = route_and_solve(r"\lim_{x \to 3^-} \frac{x + 2}{3 - x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_one_sided_even_power_denominator() -> None:
    res = route_and_solve(r"\lim_{x \to 2^-} \frac{5}{(x - 2)^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_one_sided_zero_plus_and_minus() -> None:
    res_plus = route_and_solve(r"\lim_{x \to 0^+} \frac{1}{x}")
    res_minus = route_and_solve(r"\lim_{x \to 0^-} \frac{1}{x}")
    assert res_plus.status == "solved"
    assert res_plus.final_answer_latex is not None
    assert res_plus.final_answer_latex.endswith(r"= +\infty")
    assert res_minus.status == "solved"
    assert res_minus.final_answer_latex is not None
    assert res_minus.final_answer_latex.endswith(r"= -\infty")


def test_one_sided_verifier_rejects_wrong_sign() -> None:
    parsed = parse_limit_latex(r"\lim_{x \to 2^+} \frac{3x + 1}{x - 2}")
    assert parsed is not None
    draft = OneSidedSolver().try_solve(parsed)
    assert draft is not None
    assert verify_limit_solution(parsed, draft) is True

    bad_draft = SolverDraft(
        steps=draft.steps,
        final_sympy_expr=-sp.oo,  # wrong sign (true is +oo)
        final_answer_latex=draft.final_answer_latex,
        allow_infinity=True,
    )
    assert verify_limit_solution(parsed, bad_draft) is False


def test_two_sided_c_over_zero_opposite_signs_dne() -> None:
    res = route_and_solve(r"\lim_{x \to 2} \frac{3x + 1}{x - 2}")
    assert res.status == "solved"
    assert res.domain == "limits"
    assert res.final_answer_latex is not None
    assert "គ្មានលីមីត" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 9. Regression Tests — Raw MathLive LaTeX Normalization
# ---------------------------------------------------------------------------

def test_mathlive_compact_limit_x_to_3() -> None:
    res = route_and_solve(r"\lim_{x\to3}\frac{x^2-9}{x-3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 6")


def test_mathlive_spaced_limit_x_to_3() -> None:
    res = route_and_solve(r"\lim_{x \to 3} \frac{x^2 - 9}{x - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 6")


def test_mathlive_displaystyle_and_limits_wrappers() -> None:
    for variant in (
        r"\displaystyle\lim_{x\to3}\frac{x^2-9}{x-3}",
        r"\textstyle \lim\limits_{x \rightarrow 3}\left(\frac{x^2-9}{x-3}\right)",
        r"\lim_{x\to3}\dfrac{x^2-9}{x-3}\placeholder{}",
        r"\lim_{x\to 3}\,\frac{x^{2}-9}{x-3}\!",
    ):
        res = route_and_solve(variant)
        assert res.status == "solved", f"Failed on MathLive variant: {variant}"
        assert res.final_answer_latex is not None
        assert res.final_answer_latex.endswith("= 6")


def test_mathlive_limit_x_to_2() -> None:
    res = route_and_solve(r"\lim_{x\to 2}\frac{x^2-4}{x-2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


# ---------------------------------------------------------------------------
# 10. Cube-Root Conjugates (0/0)
# ---------------------------------------------------------------------------

def test_cube_root_conj_x_to_8() -> None:
    res = route_and_solve(r"\lim_{x \to 8} \frac{\sqrt[3]{x} - 2}{x - 8}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{12}" in res.final_answer_latex


def test_cube_root_conj_x_to_0() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sqrt[3]{x + 1} - 1}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{3}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 11. Infinity Radical Limits (BacII ∞ - ∞ & ∞/∞ with |x| = ±x Sign Traps)
# ---------------------------------------------------------------------------

def test_infinity_rad_conjugate_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} (\sqrt{x^2 + 3x} - x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex


def test_infinity_rad_conjugate_neg_inf_sign_trap() -> None:
    """As x -> -∞, √(x² + 3x) + x is ∞ - ∞ and evaluates to -3/2."""
    res = route_and_solve(r"\lim_{x \to -\infty} (\sqrt{x^2 + 3x} + x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\frac{3}{2}" in res.final_answer_latex.replace(" ", "")


def test_infinity_rad_conjugate_x2_plus_x() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} (\sqrt{x^2 + x} - x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_infinity_rad_non_canceling_a_neq_d2() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} (\sqrt{4x^2 + x} - x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_infinity_rad_neg_inf_non_canceling() -> None:
    """As x -> -∞, √(x² + 3x) - x is (+∞) - (-∞) = +∞."""
    res = route_and_solve(r"\lim_{x \to -\infty} (\sqrt{x^2 + 3x} - x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_infinity_rad_quotient_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{\sqrt{4x^2 + 1}}{2x - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")
    # Must explicitly show |x| in intermediate step
    assert any("|x|" in step.formal_latex for step in res.steps)


def test_infinity_rad_quotient_neg_inf_sign_trap() -> None:
    """Classic BacII trap: as x -> -∞, √(x²) = |x| = -x, so limit is -1 (not +1)."""
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{\sqrt{4x^2 + 1}}{2x - 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")
    assert any("|x|" in step.formal_latex for step in res.steps)


def test_infinity_rad_quotient_neg_inf_sqrt9() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} \frac{\sqrt{9x^2 - x + 2}}{3x + 5}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")


# ---------------------------------------------------------------------------
# 12. Trigonometric Limits (at 0 and at a ≠ 0 via t = x - a)
# ---------------------------------------------------------------------------

def test_trig_sin_x_over_x() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sin(x)}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")


def test_trig_sin_ax_over_bx() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sin 3x}{2x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex


def test_trig_sin_ax_over_sin_bx() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\sin(5x)}{\sin(2x)}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{5}{2}" in res.final_answer_latex


def test_trig_tan_ax_over_bx() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\tan(4x)}{2x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_trig_tan_over_sin() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\tan(3x)}{\sin(6x)}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_trig_one_minus_cos_ax_over_bx2() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{1 - \cos(2x)}{x^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_trig_one_minus_cos_x_over_3x2() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{1 - \cos(x)}{3x^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{6}" in res.final_answer_latex


def test_trig_nonzero_point_x_to_pi() -> None:
    res = route_and_solve(r"\lim_{x \to \pi} \frac{\sin(x)}{x - \pi}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")
    # Must show change of variable t = x - pi
    assert any("t = x -" in step.formal_latex for step in res.steps)


def test_trig_nonzero_point_x_to_pi_over_2() -> None:
    res = route_and_solve(r"\lim_{x \to \frac{\pi}{2}} \frac{\cos(x)}{x - \frac{\pi}{2}}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")


def test_trig_nonzero_point_x_to_1() -> None:
    res = route_and_solve(r"\lim_{x \to 1} \frac{\sin(x - 1)}{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")


# ---------------------------------------------------------------------------
# 13. Grade 12 Exponential & Logarithmic Limits
# ---------------------------------------------------------------------------

def test_exp_e_x_minus_1_over_x() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{e^x - 1}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")


def test_exp_e_3x_minus_1_over_2x() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{e^{3x} - 1}{2x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex


def test_exp_a_x_minus_1_over_x() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{2^x - 1}{x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\log{\left(2 \right)}" in res.final_answer_latex or r"\ln" in res.final_answer_latex


def test_log_ln_1_plus_4x_over_2x() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{\ln(1 + 4x)}{2x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_log_growth_ln_x_over_x2() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{\ln x}{x^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_exp_growth_e_x_over_x3() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{e^x}{x^3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_exp_neg_inf_x2_e_x() -> None:
    res = route_and_solve(r"\lim_{x \to -\infty} x^2 e^x")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_log_zero_plus_x_ln_x() -> None:
    res = route_and_solve(r"\lim_{x \to 0^+} x \ln x")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_log_zero_plus_x3_ln_x() -> None:
    res = route_and_solve(r"\lim_{x \to 0^+} x^3 \ln(x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


# ---------------------------------------------------------------------------
# 14. Full MoEYS Coverage — Euler 1^∞, Exp/Log ∞±∞, Two-Sided c/0, 0·∞
# ---------------------------------------------------------------------------

def test_euler_limit_inf_basic() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \left(1 + \frac{1}{x}\right)^x")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= e")


def test_euler_limit_inf_ab() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \left(1 + \frac{3}{x}\right)^{2x}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{6}" in res.final_answer_latex


def test_euler_limit_zero_form() -> None:
    res = route_and_solve(r"\lim_{x \to 0} (1 + 2x)^{\frac{3}{x}}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{6}" in res.final_answer_latex


def test_exp_inf_minus_inf_e_x_minus_x() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} (e^x - x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_log_inf_minus_inf_x_minus_ln_x() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} (x - \ln x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_exp_quotient_at_inf() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} \frac{3e^x + 1}{2e^x - 5}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex


def test_two_sided_c_over_zero_constant_sign_pos_inf() -> None:
    res = route_and_solve(r"\lim_{x \to 2} \frac{3}{(x - 2)^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= +\infty")


def test_two_sided_c_over_zero_constant_sign_neg_inf() -> None:
    res = route_and_solve(r"\lim_{x \to 0} \frac{-1}{x^2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(r"= -\infty")


def test_zero_times_inf_x_cot_ax() -> None:
    res = route_and_solve(r"\lim_{x \to 0} x \cot(3x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{3}" in res.final_answer_latex


def test_inf_times_zero_x_sin_a_over_x() -> None:
    res = route_and_solve(r"\lim_{x \to +\infty} x \sin\left(\frac{4}{x}\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")
