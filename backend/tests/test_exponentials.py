r"""
Unit & API Tests for KhmerMath Exponentials Solver (Topic #13 — MoEYS Grade 12).

Covers:
  1. Same-base & direct exponential equations (exact powers, fractions, ln/log_a, b <= 0)
  2. Quadratic-in-e^x and quadratic-in-a^x equations (t > 0 check, rejecting t <= 0)
  3. Exponential inequalities (a > 1 preserves sign, 0 < a < 1 flips sign, b <= 0)
  4. SymPy verifier tampering rejection & API integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_exponential_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_exponential_solution
from app.solvers.base import ExponentialDraft
from app.solvers.exponentials.exp_solver import ExponentialSolver


# ---------------------------------------------------------------------------
# 1. Same-Base & Direct Exponential Equations
# ---------------------------------------------------------------------------

def test_exp_eq_same_base_power_of_2() -> None:
    res = route_and_solve(r"2^{x + 1} = 16")
    assert res.status == "solved"
    assert res.domain == "exponentials"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_exp_eq_fractional_rhs_negative_exp() -> None:
    res = route_and_solve(r"3^{2x} = \frac{1}{9}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")


def test_exp_eq_rhs_equals_one() -> None:
    res = route_and_solve(r"5^{x - 4} = 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_exp_eq_base_e_natural_log() -> None:
    res = route_and_solve(r"e^{2x - 1} = 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_exp_eq_general_base_log_a() -> None:
    res = route_and_solve(r"2^x = 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\log_{2}" in res.final_answer_latex


def test_exp_eq_negative_rhs_no_solution() -> None:
    res = route_and_solve(r"2^x = -4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_exp_eq_zero_rhs_no_solution() -> None:
    res = route_and_solve(r"e^x = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_exp_eq_two_sides_same_base() -> None:
    res = route_and_solve(r"2^{2x - 1} = 2^{x + 3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_exp_eq_two_sides_related_bases_4_and_8() -> None:
    res = route_and_solve(r"4^{x} = 8^{x - 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_exp_eq_quadratic_exponent() -> None:
    res = route_and_solve(r"3^{x^2 - 2x} = 27")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-1" in res.final_answer_latex and "3" in res.final_answer_latex


def test_exp_eq_with_leading_coeff() -> None:
    res = route_and_solve(r"3 \cdot 2^x = 24")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


# ---------------------------------------------------------------------------
# 2. Quadratic-in-e^x / a^x (Classic BacII)
# ---------------------------------------------------------------------------

def test_exp_quad_ex_two_positive_t_roots() -> None:
    res = route_and_solve(r"e^{2x} - 3e^x + 2 = 0")
    assert res.status == "solved"
    assert res.domain == "exponentials"
    assert any("t = e^{x}" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "0" in res.final_answer_latex and r"\ln{\left(2 \right)}" in res.final_answer_latex


def test_exp_quad_ex_rejects_negative_t() -> None:
    """e^{2x} + e^x - 2 = 0 => t = -2 (reject), t = 1 (keep) => x = 0."""
    res = route_and_solve(r"e^{2x} + e^x - 2 = 0")
    assert res.status == "solved"
    assert any("មិនយក" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex == "x = 0"


def test_exp_quad_ex_all_negative_t_no_solution() -> None:
    res = route_and_solve(r"e^{2x} + 3e^x + 2 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_exp_quad_base_2_using_4x() -> None:
    """4^x - 5*2^x + 4 = 0 => t = 1, t = 4 => x = 0, x = 2."""
    res = route_and_solve(r"4^x - 5 \cdot 2^x + 4 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "0" in res.final_answer_latex and "2" in res.final_answer_latex


def test_exp_quad_base_3_using_9x() -> None:
    """9^x - 4*3^x + 3 = 0 => t = 1, t = 3 => x = 0, x = 1."""
    res = route_and_solve(r"9^x - 4 \cdot 3^x + 3 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "0" in res.final_answer_latex and "1" in res.final_answer_latex


def test_exp_quad_negative_discriminant_no_solution() -> None:
    res = route_and_solve(r"e^{2x} - e^x + 1 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Exponential Inequalities (Base Monotonicity)
# ---------------------------------------------------------------------------

def test_exp_ineq_base_gt_1_preserves_sign() -> None:
    """3^{2x - 1} > 9 => 2x - 1 > 2 => x ∈ (3/2, +∞)."""
    res = route_and_solve(r"3^{2x - 1} > 9")
    assert res.status == "solved"
    assert res.domain == "exponentials"
    assert res.final_answer_latex is not None
    assert r"\frac{3}{2}" in res.final_answer_latex and r"+\infty" in res.final_answer_latex


def test_exp_ineq_base_between_0_and_1_flips_sign() -> None:
    """(1/2)^x <= 8 = (1/2)^{-3} => x >= -3 => x ∈ [-3, +∞)."""
    res = route_and_solve(r"\left(\frac{1}{2}\right)^x \le 8")
    assert res.status == "solved"
    assert any("ប្ដូរទិសដៅ" in s.explanation_km for s in res.steps)
    assert res.final_answer_latex is not None
    assert "[-3" in res.final_answer_latex and r"+\infty" in res.final_answer_latex


def test_exp_ineq_base_1_over_3_strict() -> None:
    """(1/3)^{x + 1} > 1/9 => x + 1 < 2 => x ∈ (-∞, 1)."""
    res = route_and_solve(r"\left(\frac{1}{3}\right)^{x + 1} > \frac{1}{9}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\infty" in res.final_answer_latex and "1)" in res.final_answer_latex


def test_exp_ineq_base_e() -> None:
    res = route_and_solve(r"e^{x - 2} \ge 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "[2" in res.final_answer_latex and r"+\infty" in res.final_answer_latex


def test_exp_ineq_always_true_negative_rhs() -> None:
    res = route_and_solve(r"2^x > -5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{R}" in res.final_answer_latex


def test_exp_ineq_always_false_negative_rhs() -> None:
    res = route_and_solve(r"e^x \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_exp_ineq_two_sides_same_base() -> None:
    res = route_and_solve(r"2^{3x - 1} < 4^{x + 1}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\infty" in res.final_answer_latex and "3)" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Verifier Tampering Rejection & API Integration
# ---------------------------------------------------------------------------

def test_exp_verifier_rejects_wrong_root() -> None:
    parsed = parse_exponential_latex(r"2^{x + 1} = 16")
    assert parsed is not None
    draft = ExponentialSolver().try_solve(parsed)
    assert draft is not None
    assert verify_exponential_solution(parsed, draft) is True

    bad = ExponentialDraft(
        steps=draft.steps,
        is_inequality=False,
        roots=[sp.Integer(5)],  # true root is 3
        solution_set=None,
        final_answer_latex="x = 5",
    )
    assert verify_exponential_solution(parsed, bad) is False


def test_api_solve_exponential_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"e^{2x} - 3e^x + 2 = 0"))
    assert res.status == "solved"
    assert res.domain == "exponentials"
