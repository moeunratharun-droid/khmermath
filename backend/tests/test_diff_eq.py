r"""
Unit & API Tests for KhmerMath Differential Equations Solver (Topic #20 — Grade 12).

Covers:
  - 1st-order homogeneous: y' + ay = 0, ay' + by = 0, dy/dx notation, unsimplified y' = 3y
  - 1st-order constant RHS: y' + ay = b, ay' + by = c
  - 2nd-order homogeneous constant coefficients:
    - Δ > 0 (two real roots, including y'' = 4y and d²y/dx² notation)
    - Δ = 0 (repeated root)
    - Δ < 0 (complex roots α ± iβ and purely imaginary ±iβ)
  - SymPy substitution verifier rejection of wrong solutions & linearly dependent basis
  - Unsupported ODEs (nonlinear, non-homogeneous 2nd-order) & API endpoint integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolutionStep, SolveRequest
from app.core.parser import parse_ode_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_ode_solution
from app.solvers.base import ODEDraft


# ---------------------------------------------------------------------------
# 1. 1st-Order Linear Homogeneous & Constant RHS
# ---------------------------------------------------------------------------

def test_ode_first_order_hom_basic() -> None:
    res = route_and_solve(r"y' + 3y = 0")
    assert res.status == "solved"
    assert res.domain == "diff_eq"
    assert res.final_answer_latex is not None
    assert "e^{- 3 x}" in res.final_answer_latex or "e^{-3 x}" in res.final_answer_latex


def test_ode_first_order_hom_scaled() -> None:
    res = route_and_solve(r"2y' - 5y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{5 x}{2}" in res.final_answer_latex


def test_ode_first_order_unsimplified_rhs() -> None:
    res = route_and_solve(r"y' = 3y")
    assert res.status == "solved"
    assert res.domain == "diff_eq"
    assert res.final_answer_latex is not None
    assert "e^{3 x}" in res.final_answer_latex


def test_ode_first_order_leibniz_dydx() -> None:
    res = route_and_solve(r"\frac{dy}{dx} - 4y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{4 x}" in res.final_answer_latex


def test_ode_first_order_mathlive_prime() -> None:
    res = route_and_solve(r"y^{\prime} + 2y = 0")
    assert res.status == "solved"
    assert res.domain == "diff_eq"


def test_ode_first_order_const_rhs_basic() -> None:
    res = route_and_solve(r"y' + 2y = 6")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "+ 3" in res.final_answer_latex


def test_ode_first_order_const_rhs_negative() -> None:
    res = route_and_solve(r"y' - 3y = 9")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "- 3" in res.final_answer_latex


def test_ode_first_order_const_rhs_fractional() -> None:
    res = route_and_solve(r"2y' + 4y = 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{5}{4}" in res.final_answer_latex


def test_ode_first_order_zero_y_term() -> None:
    res = route_and_solve(r"y' = 4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "4 x + C" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. 2nd-Order Homogeneous Constant Coefficients (Δ > 0, Δ = 0, Δ < 0)
# ---------------------------------------------------------------------------

def test_ode_second_order_delta_pos() -> None:
    res = route_and_solve(r"y'' - 5y' + 6y = 0")
    assert res.status == "solved"
    assert res.domain == "diff_eq"
    assert any(s.formal_khmer_prefix == "សមីការសម្គាល់" for s in res.steps)
    assert res.final_answer_latex is not None
    assert "e^{2 x}" in res.final_answer_latex and "e^{3 x}" in res.final_answer_latex


def test_ode_second_order_unsimplified_ypp_eq_4y() -> None:
    res = route_and_solve(r"y'' = 4y")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{- 2 x}" in res.final_answer_latex or "e^{-2 x}" in res.final_answer_latex
    assert "e^{2 x}" in res.final_answer_latex


def test_ode_second_order_leibniz_d2ydx2() -> None:
    res = route_and_solve(r"\frac{d^2y}{dx^2} - y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{-x}" in res.final_answer_latex and "e^{x}" in res.final_answer_latex


def test_ode_second_order_delta_zero() -> None:
    res = route_and_solve(r"y'' - 6y' + 9y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "(C_1 x + C_2)" in res.final_answer_latex and "e^{3 x}" in res.final_answer_latex


def test_ode_second_order_delta_zero_negative_root() -> None:
    res = route_and_solve(r"y'' + 4y' + 4y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "(C_1 x + C_2)" in res.final_answer_latex


def test_ode_second_order_delta_neg_pure_imaginary() -> None:
    res = route_and_solve(r"y'' + 4y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\cos" in res.final_answer_latex and r"\sin" in res.final_answer_latex


def test_ode_second_order_delta_neg_complex_conjugate() -> None:
    res = route_and_solve(r"y'' - 2y' + 5y = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{x}" in res.final_answer_latex
    assert r"\cos" in res.final_answer_latex and r"\sin" in res.final_answer_latex


def test_ode_second_order_root_zero_and_nonzero() -> None:
    res = route_and_solve(r"y'' - 3y' = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{3 x}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Verifier Tampering Checks, Unsupported ODEs & Endpoint Integration
# ---------------------------------------------------------------------------

def test_verifier_rejects_wrong_ode_solution() -> None:
    parsed = parse_ode_latex(r"y' + 3y = 0")
    assert parsed is not None
    x = parsed.var
    C = sp.Symbol("C")
    bad_draft = ODEDraft(
        steps=[SolutionStep(step_number=1, formal_latex="y = C e^{3x}", explanation_km="t", explanation_en="t")],
        general_solution_expr=C * sp.exp(3 * x),  # wrong sign! true is C*e^(-3x)
        final_answer_latex="y = C e^{3x}",
        constants=[C],
    )
    assert verify_ode_solution(parsed, bad_draft) is False


def test_verifier_rejects_linearly_dependent_second_order_basis() -> None:
    parsed = parse_ode_latex(r"y'' - 4y = 0")
    assert parsed is not None
    x = parsed.var
    C1, C2 = sp.Symbol("C_1"), sp.Symbol("C_2")
    bad_draft = ODEDraft(
        steps=[SolutionStep(step_number=1, formal_latex="bad", explanation_km="t", explanation_en="t")],
        general_solution_expr=(C1 + C2) * sp.exp(2 * x),  # Wronskian == 0!
        final_answer_latex="bad",
        constants=[C1, C2],
    )
    assert verify_ode_solution(parsed, bad_draft) is False


def test_unsupported_nonlinear_ode() -> None:
    res = route_and_solve(r"y' + y^2 = 0")
    assert res.status == "unsupported"
    assert res.domain == "diff_eq"


def test_unsupported_nonhomogeneous_second_order_ode() -> None:
    res = route_and_solve(r"y'' + y = \tan(x)")
    assert res.status == "unsupported"
    assert res.domain == "diff_eq"


def test_api_solve_ode_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"y'' - 5y' + 6y = 0"))
    assert res.status == "solved"
    assert res.domain == "diff_eq"
    assert all(s.explanation_km and s.explanation_en for s in res.steps)
