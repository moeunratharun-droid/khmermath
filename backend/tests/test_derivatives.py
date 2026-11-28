"""
Unit & API Tests for KhmerMath Derivatives Solver (Topic #18 — MoEYS Grade 11–12).

Covers:
  - Input formats: \\frac{d}{dx}(...), \\frac{d}{dx}[...], prime (...)', \\frac{d}{dt}(...)
  - Constant, Power, and Sum/Difference rules
  - Product rule (u·v)' = u'v + uv' with explicit u, v, u', v'
  - Quotient rule (u/v)' = (u'v - uv') / v² with explicit u, v, u', v'
  - Chain power rule (u^n)' = n·u^(n-1)·u' and Square-root rule (√u)' = u'/(2√u)
  - Transcendental rules: sin u, cos u, tan u (1/cos²u), e^u, a^u, ln u
  - Independent SymPy diff() oracle verifier rejection of tampered drafts
  - Unsupported variations & FastAPI endpoint integration

Run from `backend/`:
    pytest
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_derivative_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_derivative_solution
from app.solvers.base import DerivativeDraft
from app.solvers.derivatives.rules import DerivativeRulesSolver


# ---------------------------------------------------------------------------
# 1. Input Format Detection (Leibniz (), Leibniz [], Prime ', Variable t)
# ---------------------------------------------------------------------------

def test_input_leibniz_parentheses() -> None:
    res = route_and_solve(r"\frac{d}{dx}(x^3)")
    assert res.status == "solved"
    assert res.domain == "derivatives"
    assert res.final_answer_latex is not None
    assert "3 x^{2}" in res.final_answer_latex


def test_input_leibniz_brackets() -> None:
    res = route_and_solve(r"\frac{d}{dx}[x^4 + 2x]")
    assert res.status == "solved"
    assert res.domain == "derivatives"
    assert res.final_answer_latex is not None
    assert "4 x^{3} + 2" in res.final_answer_latex


def test_input_prime_notation() -> None:
    res = route_and_solve(r"(x^3 + 2x^2 - 5)'")
    assert res.status == "solved"
    assert res.domain == "derivatives"
    assert res.final_answer_latex is not None
    assert "3 x^{2} + 4 x" in res.final_answer_latex


def test_input_mathlive_prime_superscript() -> None:
    res = route_and_solve(r"\left(5x^2 - 3x\right)^{\prime}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "10 x - 3" in res.final_answer_latex


def test_input_different_variable_dt() -> None:
    res = route_and_solve(r"\frac{d}{dt}(t^3 - 4t)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "f'(t)" in res.final_answer_latex
    assert "3 t^{2} - 4" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. Constant, Power, and Sum / Difference Rules
# ---------------------------------------------------------------------------

def test_constant_rule() -> None:
    res = route_and_solve(r"\frac{d}{dx}(7)")
    assert res.status == "solved"
    assert res.final_answer_latex == "f'(x) = 0"


def test_linear_rule() -> None:
    res = route_and_solve(r"\frac{d}{dx}(5x)")
    assert res.status == "solved"
    assert res.final_answer_latex == "f'(x) = 5"


def test_power_rule_single_monomial() -> None:
    res = route_and_solve(r"\frac{d}{dx}(4x^5)")
    assert res.status == "solved"
    assert res.final_answer_latex == "f'(x) = 20 x^{4}"


def test_polynomial_sum_difference() -> None:
    res = route_and_solve(r"\frac{d}{dx}(3x^4 - 2x^2 + 5x - 9)")
    assert res.status == "solved"
    assert len(res.steps) >= 3
    assert res.final_answer_latex == "f'(x) = 12 x^{3} - 4 x + 5"
    assert all(s.explanation_km and s.explanation_en for s in res.steps)


def test_mixed_sum_transcendental_and_poly() -> None:
    res = route_and_solve(r"\frac{d}{dx}(x^2 + \sin(x) + e^x)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x" in res.final_answer_latex
    assert r"\cos" in res.final_answer_latex
    assert "e^{x}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Product Rule: (u·v)' = u'v + uv'
# ---------------------------------------------------------------------------

def test_product_rule_x2_exp_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}(x^2 e^x)")
    assert res.status == "solved"
    assert any("u'v + uv'" in s.formal_latex for s in res.steps)
    assert any(s.formal_khmer_prefix == "ដោយ" for s in res.steps)
    assert res.final_answer_latex is not None
    assert "e^{x}" in res.final_answer_latex


def test_product_rule_poly_times_sin() -> None:
    res = route_and_solve(r"\frac{d}{dx}((2x + 1)\sin(x))")
    assert res.status == "solved"
    assert any("u'v + uv'" in s.formal_latex for s in res.steps)


def test_product_rule_x_ln_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}(x \ln(x))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_product_rule_two_polynomials() -> None:
    res = route_and_solve(r"\frac{d}{dx}((x^2 + 1)(3x - 2))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "9 x^{2} - 4 x + 3" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Quotient Rule: (u/v)' = (u'v - uv') / v²
# ---------------------------------------------------------------------------

def test_quotient_rule_linear_over_linear() -> None:
    res = route_and_solve(r"\frac{d}{dx}\left(\frac{2x + 1}{x - 3}\right)")
    assert res.status == "solved"
    assert any("u'v - uv'" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "-7" in res.final_answer_latex or r"-\frac{7}" in res.final_answer_latex.replace(" ", "")


def test_quotient_rule_quadratic_over_linear() -> None:
    res = route_and_solve(r"\frac{d}{dx}\left(\frac{x^2 + 1}{x - 1}\right)")
    assert res.status == "solved"
    assert any("u'v - uv'" in s.formal_latex for s in res.steps)


def test_quotient_rule_sin_over_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}\left(\frac{\sin(x)}{x}\right)")
    assert res.status == "solved"
    assert any("u'v - uv'" in s.formal_latex for s in res.steps)


def test_quotient_rule_ln_over_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}\left(\frac{\ln(x)}{x}\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_quotient_rule_constant_over_linear() -> None:
    res = route_and_solve(r"\left(\frac{1}{x + 2}\right)'")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x + 2" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 5. Chain Power Rule (u^n)' & Square Root Rule (√u)'
# ---------------------------------------------------------------------------

def test_chain_power_rule_linear_base() -> None:
    res = route_and_solve(r"\frac{d}{dx}((2x + 3)^4)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "8" in res.final_answer_latex
    assert "2 x + 3" in res.final_answer_latex


def test_chain_power_rule_quadratic_base() -> None:
    res = route_and_solve(r"\frac{d}{dx}((x^2 - 1)^3)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "6 x" in res.final_answer_latex


def test_sqrt_rule_simple() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\sqrt{x})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"2 \sqrt{x}" in res.final_answer_latex


def test_sqrt_rule_composite_quadratic() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\sqrt{x^2 + 1})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sqrt{x^{2} + 1}" in res.final_answer_latex


def test_sqrt_rule_linear_inside() -> None:
    res = route_and_solve(r"(\sqrt{3x + 2})'")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "3" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 6. Grade 12 Transcendental Functions (sin, cos, tan, e^u, a^u, ln u)
# ---------------------------------------------------------------------------

def test_trig_sin_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\sin(3x))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"3 \cos" in res.final_answer_latex


def test_trig_cos_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\cos(x^2))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "- 2 x" in res.final_answer_latex or "-2 x" in res.final_answer_latex
    assert r"\sin" in res.final_answer_latex


def test_trig_tan_u_moeys_cos2_form() -> None:
    """MoEYS convention: (tan u)' = u' / cos²(u)."""
    res = route_and_solve(r"\frac{d}{dx}(\tan(2x))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\cos^{2}" in res.final_answer_latex


def test_exp_e_to_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(e^{2x + 1})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 e^{2 x + 1}" in res.final_answer_latex


def test_exp_e_to_x2() -> None:
    res = route_and_solve(r"\frac{d}{dx}(e^{x^2})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x e^{x^{2}}" in res.final_answer_latex


def test_exp_base_a_to_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(2^{3x})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex
    assert "2^{3 x}" in res.final_answer_latex


def test_ln_u_composite() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\ln(x^2 + 1))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x" in res.final_answer_latex
    assert "x^{2} + 1" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 7. SymPy Oracle Verifier & Unsupported / API Endpoint Tests
# ---------------------------------------------------------------------------

def test_verifier_passes_valid_derivative_draft() -> None:
    parsed = parse_derivative_latex(r"\frac{d}{dx}(\tan(2x))")
    assert parsed is not None
    draft = DerivativeRulesSolver().try_solve(parsed)
    assert draft is not None
    assert verify_derivative_solution(parsed, draft) is True


def test_verifier_rejects_tampered_derivative() -> None:
    parsed = parse_derivative_latex(r"\frac{d}{dx}(x^3)")
    assert parsed is not None
    draft = DerivativeRulesSolver().try_solve(parsed)
    assert draft is not None

    bad_draft = DerivativeDraft(
        steps=draft.steps,
        final_sympy_expr=2 * parsed.var**2,  # wrong coefficient (true is 3x^2)
        final_answer_latex=r"f'(x) = 2x^2",
    )
    assert verify_derivative_solution(parsed, bad_draft) is False


def test_unsupported_third_derivative_triple_prime() -> None:
    res = route_and_solve(r"(x^3)'''")
    assert res.status == "unsupported"
    assert res.domain == "derivatives"


def test_unsupported_malformed_derivative() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\frac{x^2}{)")
    assert res.status == "unsupported"
    assert res.domain == "derivatives"


def test_api_solve_derivative_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"\frac{d}{dx}(x^2 e^x)"))
    assert res.status == "solved"
    assert res.domain == "derivatives"
    assert res.final_answer_latex is not None
    assert "e^{x}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 8. Full MoEYS Coverage — cot, log_a, nth root, ln|u|, 2nd deriv, trig powers
# ---------------------------------------------------------------------------

def test_deriv_cot_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\cot(2x))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sin^{2}" in res.final_answer_latex


def test_deriv_log_base_a() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\log_{2}(x^2 + 1))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_deriv_nth_root_cube_root() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\sqrt[3]{2x + 1})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2 x + 1" in res.final_answer_latex


def test_deriv_ln_abs_u() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\ln|3x - 1|)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "3 x - 1" in res.final_answer_latex


def test_second_derivative_leibniz_parens() -> None:
    res = route_and_solve(r"\frac{d^2}{dx^2}(x^4 - 3x^2 + 5)")
    assert res.status == "solved"
    assert res.final_answer_latex == "f''(x) = 12 x^{2} - 6"


def test_second_derivative_leibniz_brackets() -> None:
    res = route_and_solve(r"\frac{d^2}{dx^2}[\sin(2x)]")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "f''(x)" in res.final_answer_latex
    assert "- 4" in res.final_answer_latex or "-4" in res.final_answer_latex


def test_second_derivative_double_prime() -> None:
    res = route_and_solve(r"(x^3 + 2x^2)''")
    assert res.status == "solved"
    assert res.final_answer_latex == "f''(x) = 6 x + 4"


def test_nested_trig_power_sin3() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\sin^3(2x))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sin^{2}" in res.final_answer_latex
    assert r"\cos" in res.final_answer_latex


def test_nested_exp_sin_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}(e^{\sin(x)})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\cos" in res.final_answer_latex


def test_nested_ln_cos_x() -> None:
    res = route_and_solve(r"\frac{d}{dx}(\ln(\cos(x)))")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\tan" in res.final_answer_latex or r"\sin" in res.final_answer_latex
