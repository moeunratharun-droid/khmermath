"""
Unit & API Tests for KhmerMath Polynomials Solver (Topic #4 — MoEYS Grades 7–9).

Covers:
  1. Expand & Simplify (remarkable identities: (a±b)^2, (a-b)(a+b), (a±b)^3, products, parentheses)
  2. Factoring (GCF, difference of squares, perfect square trinomial, cubes a^3 ± b^3,
     quadratics, multi-step GCF + identity, irreducible over Q)
  3. Rational Polynomial Fraction Simplification (with Q(x) ≠ 0 condition)
  4. SymPy Verifier tampering rejection & unsupported inputs
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_polynomial_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_polynomial_solution
from app.solvers.base import PolynomialDraft
from app.solvers.polynomials.poly_solver import PolynomialSolver


# ---------------------------------------------------------------------------
# 1. Expand & Simplify (ពន្លាត និងបង្រួម)
# ---------------------------------------------------------------------------

def test_poly_expand_square_sum() -> None:
    res = route_and_solve(r"(x + 3)^2")
    assert res.status == "solved"
    assert res.domain == "polynomials"
    assert res.final_answer_latex is not None
    assert "x^{2} + 6 x + 9" in res.final_answer_latex
    assert any("អត្តសញ្ញាណ" in s.explanation_km for s in res.steps)


def test_poly_expand_square_diff() -> None:
    res = route_and_solve(r"(2x - 5)^2")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "4 x^{2} - 20 x + 25" in res.final_answer_latex


def test_poly_expand_diff_of_squares_product() -> None:
    res = route_and_solve(r"(x - 5)(x + 5)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{2} - 25" in res.final_answer_latex


def test_poly_expand_cube_sum() -> None:
    res = route_and_solve(r"(x + 2)^3")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{3} + 6 x^{2} + 12 x + 8" in res.final_answer_latex


def test_poly_expand_cube_diff() -> None:
    res = route_and_solve(r"(x - 1)^3")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{3} - 3 x^{2} + 3 x - 1" in res.final_answer_latex


def test_poly_expand_two_binomials() -> None:
    res = route_and_solve(r"(2x - 1)(x + 4)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x^{2} + 7 x - 4" in res.final_answer_latex


def test_poly_expand_linear_combination_parens() -> None:
    res = route_and_solve(r"2(x - 1) - 3(x + 2)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "- x - 8" in res.final_answer_latex or "-x - 8" in res.final_answer_latex


def test_poly_expand_monomial_times_poly() -> None:
    res = route_and_solve(r"3x(x^2 - 2x + 1)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "3 x^{3} - 6 x^{2} + 3 x" in res.final_answer_latex


def test_poly_expand_binomial_plus_extra() -> None:
    res = route_and_solve(r"(x + 1)^2 + 2(x - 3)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{2} + 4 x - 5" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. Factoring (ដាក់ជាផលគុណកត្តា)
# ---------------------------------------------------------------------------

def test_poly_factor_diff_of_squares() -> None:
    res = route_and_solve(r"x^2 - 9")
    assert res.status == "solved"
    assert res.domain == "polynomials"
    assert res.final_answer_latex is not None
    assert "x - 3" in res.final_answer_latex and "x + 3" in res.final_answer_latex


def test_poly_factor_diff_of_squares_coeff() -> None:
    res = route_and_solve(r"4x^2 - 25")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x - 5" in res.final_answer_latex and "2 x + 5" in res.final_answer_latex


def test_poly_factor_quadratic_monic() -> None:
    res = route_and_solve(r"x^2 - 5x + 6")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x - 2" in res.final_answer_latex and "x - 3" in res.final_answer_latex


def test_poly_factor_quadratic_non_monic() -> None:
    res = route_and_solve(r"2x^2 + 5x - 3")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x - 1" in res.final_answer_latex and "x + 3" in res.final_answer_latex


def test_poly_factor_perfect_square_trinomial() -> None:
    res = route_and_solve(r"4x^2 + 12x + 9")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\left(2 x + 3\right)^{2}" in res.final_answer_latex


def test_poly_factor_diff_of_cubes() -> None:
    res = route_and_solve(r"x^3 - 8")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x - 2" in res.final_answer_latex and "x^{2} + 2 x + 4" in res.final_answer_latex


def test_poly_factor_sum_of_cubes() -> None:
    res = route_and_solve(r"x^3 + 27")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x + 3" in res.final_answer_latex and "x^{2} - 3 x + 9" in res.final_answer_latex


def test_poly_factor_gcf_then_diff_of_squares() -> None:
    res = route_and_solve(r"2x^3 - 8x")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x" in res.final_answer_latex
    assert "x - 2" in res.final_answer_latex and "x + 2" in res.final_answer_latex


def test_poly_factor_gcf_only_quadratic() -> None:
    res = route_and_solve(r"3x^2 + 6x")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "3 x" in res.final_answer_latex and "x + 2" in res.final_answer_latex


def test_poly_factor_irreducible_over_Q() -> None:
    res = route_and_solve(r"x^2 + 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{Q}" in res.final_answer_latex


def test_poly_factor_irreducible_trinomial() -> None:
    res = route_and_solve(r"x^2 + x + 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{Q}" in res.final_answer_latex


def test_poly_factor_different_variable_t() -> None:
    res = route_and_solve(r"t^2 - 16")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "t - 4" in res.final_answer_latex and "t + 4" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Rational Polynomial Fraction Simplification
# ---------------------------------------------------------------------------

def test_poly_rational_cancel_diff_squares() -> None:
    res = route_and_solve(r"\frac{x^2 - 9}{x - 3}")
    assert res.status == "solved"
    assert res.domain == "polynomials"
    assert res.final_answer_latex is not None
    assert "x + 3" in res.final_answer_latex
    assert r"x \neq 3" in res.final_answer_latex


def test_poly_rational_cancel_quadratics() -> None:
    res = route_and_solve(r"\frac{x^2 - 5x + 6}{x^2 - 4}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{x - 3}{x + 2}" in res.final_answer_latex
    assert r"x \neq -2" in res.final_answer_latex and r"x \neq 2" in res.final_answer_latex


def test_poly_rational_cancel_cubes() -> None:
    res = route_and_solve(r"\frac{x^3 - 8}{x - 2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{2} + 2 x + 4" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Verifier Tampering Rejection, Linear Simplify & API Integration
# ---------------------------------------------------------------------------

def test_poly_linear_combine_like_terms() -> None:
    res = route_and_solve(r"3x + 2x - 5")
    assert res.status == "solved"
    assert res.domain == "polynomials"
    assert res.final_answer_latex is not None
    assert "5" in res.final_answer_latex


def test_poly_verifier_rejects_tampered_result() -> None:
    parsed = parse_polynomial_latex(r"(x + 3)^2")
    assert parsed is not None
    draft = PolynomialSolver().try_solve(parsed)
    assert draft is not None
    assert verify_polynomial_solution(parsed, draft) is True

    x = parsed.var
    bad_draft = PolynomialDraft(
        steps=draft.steps,
        original_expr=draft.original_expr,
        final_expr=x**2 + 9,  # missing 6x!
        final_answer_latex="x^2 + 9",
    )
    assert verify_polynomial_solution(parsed, bad_draft) is False


def test_poly_does_not_steal_arithmetic() -> None:
    res = route_and_solve(r"2 + 3 \times 4")
    assert res.status == "solved"
    assert res.domain == "arithmetic"


def test_api_solve_polynomial_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"x^2 - 9"))
    assert res.status == "solved"
    assert res.domain == "polynomials"
    assert res.final_answer_latex is not None
    assert "x - 3" in res.final_answer_latex
