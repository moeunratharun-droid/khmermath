"""
Unit & API Tests for KhmerMath Quadratic Equations Solver (Discriminant Δ).

Covers Δ > 0 (integer, fractional, irrational, unarranged, negative leading coeff,
missing b/c terms, non-x variable), Δ = 0 (double root), Δ < 0 (no real roots),
SymPy verifier tampering rejection, and unsupported equation variations.

Run from `backend/`:
    pytest
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_equation_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_quadratic_solution
from app.solvers.base import QuadraticDraft
from app.solvers.equations.quadratic import QuadraticDeltaSolver


# ---------------------------------------------------------------------------
# 1. Δ > 0: Two Distinct Real Roots
# ---------------------------------------------------------------------------

def test_quadratic_two_integer_roots() -> None:
    res = route_and_solve(r"x^2 - 5x + 6 = 0")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert len(res.steps) == 5  # equation, coeffs, delta, x1, x2
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex
    assert all(step.explanation_km and step.explanation_en for step in res.steps)


def test_quadratic_fractional_root() -> None:
    res = route_and_solve(r"2x^2 + 3x - 2 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-2" in res.final_answer_latex
    assert r"\frac{1}{2}" in res.final_answer_latex


def test_quadratic_irrational_roots() -> None:
    res = route_and_solve(r"x^2 - 2x - 1 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sqrt{2}" in res.final_answer_latex


def test_quadratic_negative_leading_coefficient() -> None:
    res = route_and_solve(r"-x^2 + 4x - 3 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "1" in res.final_answer_latex and "3" in res.final_answer_latex


def test_quadratic_missing_linear_term() -> None:
    res = route_and_solve(r"x^2 - 9 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-3" in res.final_answer_latex and "3" in res.final_answer_latex


def test_quadratic_missing_constant_term() -> None:
    res = route_and_solve(r"3x^2 - 6x = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "0" in res.final_answer_latex and "2" in res.final_answer_latex


def test_quadratic_unarranged_rhs_nonzero() -> None:
    """Non-zero RHS must include an explicit rearrangement step into ax^2 + bx + c = 0."""
    res = route_and_solve(r"x^2 - 5x = -6")
    assert res.status == "solved"
    assert len(res.steps) == 6  # includes rearrange step
    assert r"\Leftrightarrow" in res.steps[1].formal_latex
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


def test_quadratic_different_variable_name() -> None:
    res = route_and_solve(r"t^2 - 7t + 10 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "5" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. Δ = 0: Repeated Real Root (Double Root)
# ---------------------------------------------------------------------------

def test_quadratic_double_root_integer() -> None:
    res = route_and_solve(r"x^2 - 6x + 9 = 0")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_quadratic_double_root_fraction() -> None:
    res = route_and_solve(r"4x^2 + 4x + 1 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\frac{1}{2}" in res.final_answer_latex.replace(" ", "")


# ---------------------------------------------------------------------------
# 3. Δ < 0: No Real Roots in R
# ---------------------------------------------------------------------------

def test_quadratic_no_real_roots() -> None:
    res = route_and_solve(r"x^2 + 2x + 5 = 0")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_quadratic_no_real_roots_simple() -> None:
    res = route_and_solve(r"x^2 + 1 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. SymPy Oracle Verifier Tampering Rejection
# ---------------------------------------------------------------------------

def test_verifier_passes_valid_quadratic_draft() -> None:
    parsed = parse_equation_latex(r"x^2 - 5x + 6 = 0")
    assert parsed is not None
    draft = QuadraticDeltaSolver().try_solve(parsed)
    assert draft is not None
    assert verify_quadratic_solution(parsed, draft) is True


def test_verifier_rejects_tampered_discriminant() -> None:
    parsed = parse_equation_latex(r"x^2 - 5x + 6 = 0")
    assert parsed is not None
    draft = QuadraticDeltaSolver().try_solve(parsed)
    assert draft is not None

    bad_draft = QuadraticDraft(
        steps=draft.steps,
        standard_poly=draft.standard_poly,
        a=draft.a,
        b=draft.b,
        c=draft.c,
        discriminant=sp.Integer(99),  # true Δ is 1
        roots=draft.roots,
        final_answer_latex=draft.final_answer_latex,
    )
    assert verify_quadratic_solution(parsed, bad_draft) is False


def test_verifier_rejects_tampered_root() -> None:
    parsed = parse_equation_latex(r"x^2 - 5x + 6 = 0")
    assert parsed is not None
    draft = QuadraticDeltaSolver().try_solve(parsed)
    assert draft is not None

    bad_draft = QuadraticDraft(
        steps=draft.steps,
        standard_poly=draft.standard_poly,
        a=draft.a,
        b=draft.b,
        c=draft.c,
        discriminant=draft.discriminant,
        roots=[sp.Integer(2), sp.Integer(9)],  # 9 is not a root
        final_answer_latex=draft.final_answer_latex,
    )
    assert verify_quadratic_solution(parsed, bad_draft) is False


# ---------------------------------------------------------------------------
# 5. Unsupported Equation Variations & Endpoint Integration
# ---------------------------------------------------------------------------

def test_unsupported_quintic_equation() -> None:
    res = route_and_solve(r"x^5 - x + 1 = 0")
    assert res.status == "unsupported"
    assert res.domain == "equations"


def test_unsupported_cubic_equation() -> None:
    res = route_and_solve(r"x^3 - 1 = 0")
    assert res.status == "unsupported"
    assert res.domain == "equations"


def test_unsupported_two_variable_equation() -> None:
    res = route_and_solve(r"x^2 + y^2 = 1")
    assert res.status == "unsupported"
    assert res.domain == "equations"


def test_unsupported_trig_equation() -> None:
    res = route_and_solve(r"\sin(x) = 0")
    assert res.status == "unsupported"
    assert res.domain == "equations"


def test_unsupported_two_variable_inequality() -> None:
    res = route_and_solve(r"x + y \le 1")
    assert res.status == "unsupported"


def test_api_solve_quadratic_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"x^2 - 5x + 6 = 0"))
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 6. Full MoEYS Coverage — Non-standard, Special Cases, Δ', Complex ℂ, Biquadratic
# ---------------------------------------------------------------------------

def test_quadratic_factored_nonstandard_input() -> None:
    res = route_and_solve(r"(x + 1)(x - 3) = 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-2" in res.final_answer_latex and "4" in res.final_answer_latex


def test_quadratic_special_case_a_plus_b_plus_c() -> None:
    res = route_and_solve(r"2x^2 - 5x + 3 = 0")
    assert res.status == "solved"
    assert any("a + b + c = 0" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "1" in res.final_answer_latex and r"\frac{3}{2}" in res.final_answer_latex


def test_quadratic_special_case_a_minus_b_plus_c() -> None:
    res = route_and_solve(r"2x^2 + 5x + 3 = 0")
    assert res.status == "solved"
    assert any("a - b + c = 0" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "-1" in res.final_answer_latex and r"-\frac{3}{2}" in res.final_answer_latex.replace(" ", "")


def test_quadratic_reduced_discriminant_delta_prime() -> None:
    res = route_and_solve(r"x^2 - 6x + 8 = 0")
    assert res.status == "solved"
    assert any(r"\Delta'" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "4" in res.final_answer_latex


def test_quadratic_complex_roots_in_C() -> None:
    res = route_and_solve(r"x^2 + 2x + 5 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex
    assert "2 i" in res.final_answer_latex or "2i" in res.final_answer_latex


def test_biquadratic_four_real_roots() -> None:
    res = route_and_solve(r"x^4 - 5x^2 + 4 = 0")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    for root in ("-2", "-1", "1", "2"):
        assert root in res.final_answer_latex


def test_biquadratic_rejects_negative_t() -> None:
    """x^4 - 3x^2 - 4 = 0 -> t = 4 (keep), t = -1 (reject) -> x = ±2."""
    res = route_and_solve(r"x^4 - 3x^2 - 4 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-2" in res.final_answer_latex and "2" in res.final_answer_latex
    assert any("មិនយក" in s.formal_latex for s in res.steps)


def test_biquadratic_no_real_roots() -> None:
    res = route_and_solve(r"x^4 + 5x^2 + 4 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 7. Batch 2 — Linear Equations (Grades 7–9)
# ---------------------------------------------------------------------------

def test_linear_basic_ax_plus_b_eq_0() -> None:
    res = route_and_solve(r"2x + 3 = 0")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert r"-\frac{3}{2}" in res.final_answer_latex.replace(" ", "")


def test_linear_both_sides_integer_root() -> None:
    res = route_and_solve(r"3x - 5 = x + 7")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 6")


def test_linear_with_parentheses() -> None:
    res = route_and_solve(r"2(x - 3) + 4 = 5x - 8")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_linear_with_numeric_fractions() -> None:
    res = route_and_solve(r"\frac{x + 1}{2} - \frac{x - 3}{3} = 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -3")


def test_linear_numeric_fractions_two_sides() -> None:
    res = route_and_solve(r"\frac{2x - 1}{3} = \frac{x + 4}{2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 14")


def test_linear_infinite_solutions_identity() -> None:
    res = route_and_solve(r"2(x + 3) = 2x + 6")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{R}" in res.final_answer_latex


def test_linear_no_solution_contradiction() -> None:
    res = route_and_solve(r"3x + 2 = 3x - 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_linear_negative_coefficient() -> None:
    res = route_and_solve(r"-4x + 12 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_linear_different_variable_m() -> None:
    res = route_and_solve(r"5m - 10 = 15")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "m = 5" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 8. Batch 2 — Fractional / Rational Equations (x in Denominator)
# ---------------------------------------------------------------------------

def test_rational_eq_simple_cross_multiply() -> None:
    res = route_and_solve(r"\frac{2x + 1}{x - 3} = 5")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert any(r"x \neq 3" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert r"\frac{16}{3}" in res.final_answer_latex


def test_rational_eq_sum_of_fractions_valid_root() -> None:
    res = route_and_solve(r"\frac{1}{x - 1} + \frac{2}{x + 1} = \frac{3}{x^2 - 1}")
    assert res.status == "solved"
    assert any(r"x \neq -1" in s.formal_latex and r"x \neq 1" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert r"\frac{4}{3}" in res.final_answer_latex


def test_rational_eq_extraneous_root_rejected_empty() -> None:
    """(x)/(x - 2) = 2/(x - 2) yields x = 2 which violates x ≠ 2 -> no solution!"""
    res = route_and_solve(r"\frac{x}{x - 2} = \frac{2}{x - 2}")
    assert res.status == "solved"
    assert any("មិនយក" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_rational_eq_quadratic_one_extraneous_one_valid() -> None:
    """(x^2 - 1)/(x - 1) = 3 => x^2 - 3x + 2 = 0 => x=1 (reject), x=2 (keep)."""
    res = route_and_solve(r"\frac{x^2 - 1}{x - 1} = 3")
    assert res.status == "solved"
    assert any("មិនយក" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex == "x = 2"


def test_rational_eq_quadratic_two_valid_roots() -> None:
    """x + 6/x = 5 => x^2 - 5x + 6 = 0 => x = 2, x = 3 (both ≠ 0)."""
    res = route_and_solve(r"x + \frac{6}{x} = 5")
    assert res.status == "solved"
    assert any(r"x \neq 0" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


def test_rational_eq_two_fractions_equal() -> None:
    res = route_and_solve(r"\frac{x + 2}{x - 1} = \frac{x + 5}{x + 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 7")


def test_rational_eq_no_real_roots_negative_delta() -> None:
    res = route_and_solve(r"x + \frac{1}{x} = 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 9. Batch 2 — Systems of 2 Linear Equations (Grade 9)
# ---------------------------------------------------------------------------

def test_system_comma_elimination_add() -> None:
    res = route_and_solve(r"2x + y = 5, x - y = 1")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert any("(1)" in s.formal_latex and "(2)" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "1" in res.final_answer_latex


def test_system_cases_latex_elimination_scaled() -> None:
    res = route_and_solve(r"\begin{cases} 3x + 2y = 12 \\ x - y = 1 \end{cases}")
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert r"\frac{14}{5}" in res.final_answer_latex and r"\frac{9}{5}" in res.final_answer_latex


def test_system_cases_integer_solution() -> None:
    res = route_and_solve(r"\begin{cases} 2x + 3y = 13 \\ 3x - y = 3 \end{cases}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


def test_system_semicolon_separator() -> None:
    res = route_and_solve(r"x + y = 10; x - y = 4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "7" in res.final_answer_latex and "3" in res.final_answer_latex


def test_system_substitution_method() -> None:
    res = route_and_solve(r"y = 2x - 1, 3x + y = 9")
    assert res.status == "solved"
    assert any("ជំនួស" in s.formal_khmer_prefix for s in res.steps)
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


def test_system_substitution_x_isolated() -> None:
    res = route_and_solve(r"x = y + 2, 2x + y = 10")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "4" in res.final_answer_latex and "2" in res.final_answer_latex


def test_system_parallel_lines_no_solution() -> None:
    res = route_and_solve(r"x + y = 3, 2x + 2y = 10")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_system_coincident_lines_infinite_solutions() -> None:
    res = route_and_solve(r"x + 2y = 4, 2x + 4y = 8")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "រាប់មិនអស់" in res.final_answer_latex


def test_system_negative_solution() -> None:
    res = route_and_solve(r"x + y = -1, 2x - y = -5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-2" in res.final_answer_latex and "1" in res.final_answer_latex


def test_system_different_variables_a_b() -> None:
    res = route_and_solve(r"a + b = 7, a - b = 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "(a," in res.final_answer_latex and "4" in res.final_answer_latex and "3" in res.final_answer_latex


def test_system_api_solve_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"\begin{cases} x + y = 5 \\ x - y = 1 \end{cases}"))
    assert res.status == "solved"
    assert res.domain == "equations"
    assert res.final_answer_latex is not None
    assert "3" in res.final_answer_latex and "2" in res.final_answer_latex


def test_system_nonlinear_unsupported() -> None:
    res = route_and_solve(r"x^2 + y = 5, x - y = 1")
    assert res.status == "unsupported"
    assert res.domain == "equations"
