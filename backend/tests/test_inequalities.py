r"""
Unit & API Tests for KhmerMath Inequalities Solver (Topic #6 — Grades 8–12).

Covers:
  - Linear inequalities (positive coeff, negative coeff sign flip, <=, >=, <, >,
    degenerate always-true R and always-false ∅)
  - Quadratic inequalities (Δ > 0 inside/outside, Δ = 0 strict/inclusive,
    Δ < 0 all reals / empty set, negative leading coeff, unarranged RHS)
  - Rational inequalities (linear/linear, quadratic/linear, pole exclusion on <= / >=,
    unarranged RHS != 0)
  - SymPy solveset verifier tampering check, unsupported inputs & endpoint integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolutionStep, SolveRequest
from app.core.parser import parse_inequality_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_inequality_solution
from app.solvers.base import InequalityDraft


# ---------------------------------------------------------------------------
# 1. Linear Inequalities
# ---------------------------------------------------------------------------

def test_linear_ineq_positive_coeff_gt() -> None:
    res = route_and_solve(r"2x - 4 > 0")
    assert res.status == "solved"
    assert res.domain == "inequalities"
    assert res.final_answer_latex is not None
    assert r"(2,\; +\infty)" in res.final_answer_latex


def test_linear_ineq_positive_coeff_le() -> None:
    res = route_and_solve(r"3x + 6 \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; -2]" in res.final_answer_latex


def test_linear_ineq_negative_coeff_flips_sign() -> None:
    res = route_and_solve(r"-2x + 6 \ge 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; 3]" in res.final_answer_latex
    assert any("ប្ដូរទិសសញ្ញា" in s.explanation_km for s in res.steps)


def test_linear_ineq_both_sides() -> None:
    res = route_and_solve(r"5x - 3 < 2x + 9")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; 4)" in res.final_answer_latex


def test_linear_ineq_negative_both_sides() -> None:
    res = route_and_solve(r"x - 5 > 4x + 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; -2)" in res.final_answer_latex


def test_linear_ineq_degenerate_all_reals() -> None:
    res = route_and_solve(r"2x + 5 > 2x + 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{R}" in res.final_answer_latex


def test_linear_ineq_degenerate_empty() -> None:
    res = route_and_solve(r"2x + 1 > 2x + 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. Quadratic Inequalities
# ---------------------------------------------------------------------------

def test_quad_ineq_outside_strict() -> None:
    res = route_and_solve(r"x^2 + x - 2 > 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; -2) \cup (1,\; +\infty)" in res.final_answer_latex


def test_quad_ineq_inside_closed() -> None:
    res = route_and_solve(r"x^2 - 5x + 6 \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"[2,\; 3]" in res.final_answer_latex


def test_quad_ineq_inside_open() -> None:
    res = route_and_solve(r"x^2 - 4 < 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-2,\; 2)" in res.final_answer_latex


def test_quad_ineq_negative_leading_coeff() -> None:
    res = route_and_solve(r"-x^2 + 4x - 3 \ge 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"[1,\; 3]" in res.final_answer_latex


def test_quad_ineq_unarranged_rhs() -> None:
    res = route_and_solve(r"x^2 \le 9")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"[-3,\; 3]" in res.final_answer_latex


def test_quad_ineq_delta_zero_ge_all_reals() -> None:
    res = route_and_solve(r"x^2 - 4x + 4 \ge 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{R}" in res.final_answer_latex


def test_quad_ineq_delta_zero_gt_excludes_root() -> None:
    res = route_and_solve(r"x^2 - 4x + 4 > 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; 2) \cup (2,\; +\infty)" in res.final_answer_latex


def test_quad_ineq_delta_zero_le_single_point() -> None:
    res = route_and_solve(r"x^2 - 4x + 4 \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\left\{2\right\}" in res.final_answer_latex or r"\{2\}" in res.final_answer_latex


def test_quad_ineq_delta_zero_lt_empty() -> None:
    res = route_and_solve(r"x^2 - 4x + 4 < 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


def test_quad_ineq_delta_neg_all_reals() -> None:
    res = route_and_solve(r"x^2 + 2x + 5 > 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\mathbb{R}" in res.final_answer_latex


def test_quad_ineq_delta_neg_empty() -> None:
    res = route_and_solve(r"x^2 + 2x + 5 \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\emptyset" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Rational Inequalities (Pole Exclusion!)
# ---------------------------------------------------------------------------

def test_rational_ineq_strict_gt() -> None:
    res = route_and_solve(r"\frac{x - 1}{x + 2} > 0")
    assert res.status == "solved"
    assert any(s.formal_khmer_prefix == "លក្ខខណ្ឌ" for s in res.steps)
    assert res.final_answer_latex is not None
    assert r"(-\infty,\; -2) \cup (1,\; +\infty)" in res.final_answer_latex


def test_rational_ineq_inclusive_excludes_pole() -> None:
    """(x - 1)/(x + 2) <= 0 must include x = 1 (closed) and EXCLUDE pole x = -2 (open)!"""
    res = route_and_solve(r"\frac{x - 1}{x + 2} \le 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(-2,\; 1]" in res.final_answer_latex


def test_rational_ineq_nonzero_rhs() -> None:
    """1 / (x - 1) >= 1 <=> (2 - x)/(x - 1) >= 0 <=> x in (1, 2]."""
    res = route_and_solve(r"\frac{1}{x - 1} \ge 1")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"(1,\; 2]" in res.final_answer_latex


def test_rational_ineq_quadratic_over_linear() -> None:
    res = route_and_solve(r"\frac{x^2 - 4}{x - 1} \ge 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"[-2,\; 1) \cup [2,\; +\infty)" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. SymPy Verifier Tampering Check, Unsupported Inputs & API Endpoint
# ---------------------------------------------------------------------------

def test_verifier_rejects_wrong_interval_including_pole() -> None:
    parsed = parse_inequality_latex(r"\frac{x - 1}{x + 2} \le 0")
    assert parsed is not None
    # Wrongly closes the pole -2: [-2, 1] instead of (-2, 1]
    bad_draft = InequalityDraft(
        steps=[SolutionStep(step_number=1, formal_latex="bad", explanation_km="t", explanation_en="t")],
        solution_set=sp.Interval(-2, 1),
        final_answer_latex=r"x \in [-2, 1]",
    )
    assert verify_inequality_solution(parsed, bad_draft) is False


def test_unsupported_chained_inequality() -> None:
    res = route_and_solve(r"1 < x < 5")
    assert res.status == "unsupported"
    assert res.domain == "inequalities"


def test_unsupported_trig_inequality() -> None:
    res = route_and_solve(r"\sin(x) > 0")
    assert res.status == "unsupported"
    assert res.domain == "inequalities"


def test_api_solve_inequality_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"x^2 - 5x + 6 \le 0"))
    assert res.status == "solved"
    assert res.domain == "inequalities"
    assert res.final_answer_latex is not None
    assert r"[2,\; 3]" in res.final_answer_latex
