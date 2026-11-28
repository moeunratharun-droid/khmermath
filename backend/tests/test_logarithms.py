r"""
Unit & API Tests for KhmerMath Logarithms Solver (Topic #14 — MoEYS Grade 12).

Covers:
  1. Numeric simplification (\log_2(8) + \log_2(4), \ln(e^3) - \ln(e), \log_3(27), \log(100))
  2. Basic, equal-base, and product-rule log equations (with domain u(x) > 0 & extraneous rejection)
  3. Quadratic-in-\ln x / \log_a x equations (\ln^2 x, (\ln x)^2, \log_2^2(x))
  4. Logarithmic inequalities (a > 1 keeps sign, 0 < a < 1 flips sign, domain intersection)
  5. SymPy verifier tampering rejection & API integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_logarithm_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_logarithm_solution
from app.solvers.base import LogarithmDraft
from app.solvers.logarithms.log_solver import LogarithmSolver


# ---------------------------------------------------------------------------
# 1. Numeric Log Simplification
# ---------------------------------------------------------------------------

def test_log_numeric_sum_base_2() -> None:
    res = route_and_solve(r"\log_2(8) + \log_2(4)")
    assert res.status == "solved"
    assert res.domain == "logarithms"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 5")


def test_log_numeric_ln_powers_of_e() -> None:
    res = route_and_solve(r"\ln(e^3) - \ln(e)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_log_numeric_single_base_3() -> None:
    res = route_and_solve(r"\log_{3}(27)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_log_numeric_common_log_base_10() -> None:
    res = route_and_solve(r"\log(100) + \log(10)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_log_numeric_quotient_rule() -> None:
    res = route_and_solve(r"\log_2(16) - \log_2(2)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_log_numeric_fractional_base() -> None:
    res = route_and_solve(r"\log_{\frac{1}{2}}(8)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -3")


# ---------------------------------------------------------------------------
# 2. Basic, Equal-Base & Product-Rule Log Equations
# ---------------------------------------------------------------------------

def test_log_eq_basic_base_2() -> None:
    res = route_and_solve(r"\log_2(x - 1) = 3")
    assert res.status == "solved"
    assert res.domain == "logarithms"
    assert any("លក្ខខណ្ឌ" in s.formal_khmer_prefix for s in res.steps)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 9")


def test_log_eq_basic_ln_zero() -> None:
    res = route_and_solve(r"\ln(2x + 1) = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 0")


def test_log_eq_basic_ln_rhs_2() -> None:
    res = route_and_solve(r"\ln(x - 3) = 2")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{2}" in res.final_answer_latex and "3" in res.final_answer_latex


def test_log_eq_equal_base_both_sides() -> None:
    res = route_and_solve(r"\log_3(x + 2) = \log_3(2x - 1)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_log_eq_equal_base_extraneous_rejected() -> None:
    """ln(x - 5) = ln(2x - 12) => x = 7 (valid), whereas ln(x - 5) = ln(2x - 4) => x = -1 (reject!)."""
    res = route_and_solve(r"\ln(x - 5) = \ln(2x - 4)")
    assert res.status == "solved"
    assert any("មិនយក" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_log_eq_product_rule_rejects_negative_root() -> None:
    """log_2(x) + log_2(x - 2) = 3 => x(x-2) = 8 => x = -2 (reject), x = 4 (keep)."""
    res = route_and_solve(r"\log_2(x) + \log_2(x - 2) = 3")
    assert res.status == "solved"
    assert any("មិនយក" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex == "x = 4"


def test_log_eq_product_rule_ln() -> None:
    """ln(x) + ln(x + 1) = ln(6) => x = -3 (reject), x = 2 (keep)."""
    res = route_and_solve(r"\ln(x) + \ln(x + 1) = \ln(6)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex == "x = 2"


def test_log_eq_quotient_rule() -> None:
    """log_2(x + 3) - log_2(x - 1) = 1 => (x + 3)/(x - 1) = 2 => x = 5."""
    res = route_and_solve(r"\log_2(x + 3) - \log_2(x - 1) = 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex == "x = 5"


# ---------------------------------------------------------------------------
# 3. Quadratic-in-ln(x) / log_a(x) (Classic BacII)
# ---------------------------------------------------------------------------

def test_log_quad_ln_parens() -> None:
    res = route_and_solve(r"(\ln x)^2 - 3\ln x + 2 = 0")
    assert res.status == "solved"
    assert res.domain == "logarithms"
    assert any("t = \\ln" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "e" in res.final_answer_latex and "e^{2}" in res.final_answer_latex


def test_log_quad_ln_caret_notation() -> None:
    """\\ln^2 x - \\ln x - 2 = 0 => t = -1, t = 2 => x = 1/e, x = e^2."""
    res = route_and_solve(r"\ln^2 x - \ln x - 2 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{2}" in res.final_answer_latex


def test_log_quad_base_2_caret_notation() -> None:
    """\\log_2^2(x) - 3\\log_2(x) + 2 = 0 => t = 1, 2 => x = 2, 4."""
    res = route_and_solve(r"\log_2^2(x) - 3\log_2(x) + 2 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "4" in res.final_answer_latex


def test_log_quad_negative_discriminant_no_solution() -> None:
    res = route_and_solve(r"(\ln x)^2 + \ln x + 1 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Logarithmic Inequalities (Base Monotonicity + Domain Intersection)
# ---------------------------------------------------------------------------

def test_log_ineq_base_gt_1_upper_bound_with_domain() -> None:
    """log_2(x - 1) < 3 => x > 1 AND x - 1 < 8 => x ∈ (1, 9)."""
    res = route_and_solve(r"\log_2(x - 1) < 3")
    assert res.status == "solved"
    assert res.domain == "logarithms"
    assert res.final_answer_latex is not None
    assert "(1" in res.final_answer_latex and "9)" in res.final_answer_latex


def test_log_ineq_base_gt_1_lower_bound() -> None:
    """ln(2x - 4) >= 0 => x > 2 AND 2x - 4 >= 1 => x ∈ [5/2, +∞)."""
    res = route_and_solve(r"\ln(2x - 4) \ge 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{5}{2}" in res.final_answer_latex and r"+\infty" in res.final_answer_latex


def test_log_ineq_base_between_0_and_1_flips_sign() -> None:
    """log_{1/2}(2x - 4) >= -1 => x > 2 AND 2x - 4 <= 2 => x ∈ (2, 3]."""
    res = route_and_solve(r"\log_{\frac{1}{2}}(2x - 4) \ge -1")
    assert res.status == "solved"
    assert any("ប្ដូរទិសដៅ" in s.explanation_km for s in res.steps)
    assert res.final_answer_latex is not None
    assert "(2" in res.final_answer_latex and "3]" in res.final_answer_latex


def test_log_ineq_equal_base_both_sides_ln() -> None:
    """ln(x + 1) > ln(2x - 3) => x > 3/2 AND x + 1 > 2x - 3 => x ∈ (3/2, 4)."""
    res = route_and_solve(r"\ln(x + 1) > \ln(2x - 3)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex and "4)" in res.final_answer_latex


def test_log_ineq_base_half_both_sides() -> None:
    """log_{1/2}(x + 1) < log_{1/2}(2x - 3) => x > 3/2 AND x + 1 > 2x - 3 => x ∈ (3/2, 4)."""
    res = route_and_solve(r"\log_{\frac{1}{2}}(x + 1) < \log_{\frac{1}{2}}(2x - 3)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex and "4)" in res.final_answer_latex


def test_log_ineq_empty_after_domain_intersection() -> None:
    """log_2(x - 5) < log_2(x - 10) => x > 10 AND -5 < -10 (false) => ∅."""
    res = route_and_solve(r"\log_2(x - 5) < \log_2(x - 10)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 5. Verifier Tampering Rejection & API Integration
# ---------------------------------------------------------------------------

def test_log_verifier_rejects_domain_violating_root() -> None:
    parsed = parse_logarithm_latex(r"\log_2(x) + \log_2(x - 2) = 3")
    assert parsed is not None
    draft = LogarithmSolver().try_solve(parsed)
    assert draft is not None
    assert verify_logarithm_solution(parsed, draft) is True

    bad = LogarithmDraft(
        steps=draft.steps,
        kind="equation",
        numeric_value=None,
        roots=[sp.Integer(-2), sp.Integer(4)],  # -2 violates x > 0!
        solution_set=None,
        domain_conditions=draft.domain_conditions,
        final_answer_latex="x_1 = -2, x_2 = 4",
    )
    assert verify_logarithm_solution(parsed, bad) is False


def test_api_solve_logarithm_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"\log_2(x - 1) = 3"))
    assert res.status == "solved"
    assert res.domain == "logarithms"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 9")
