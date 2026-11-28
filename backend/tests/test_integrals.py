r"""
Unit & API Tests for KhmerMath Integrals Solver (Topic #19 — MoEYS Grade 12).

Covers:
  - Basic primitives: constants, power rule, linearity, 1/x -> ln|x|, radicals,
    trig (sin, cos, 1/cos^2, 1/sin^2), exponentials (e^x, a^x)
  - Differential normalization (`\mathrm{d}x`, `\text{d}x`, `\,`, compact `dx`)
  - u-Substitution: linear shifts (ax+b)^n, e^(ax+b), sin(ax+b), 1/(ax+b) and
    u'*f(u) forms (u'/u, tan x, u'*e^u, u'*u^n, sin^2 x cos x, ln(x)/x)
  - Integration by Parts: P(x)*e^(ax), P(x)*sin(ax), P(x)*cos(ax), P(x)*ln(ax), ln(x)
  - Definite integrals via Newton-Leibniz [F(x)]_a^b + rejection of improper/discontinuous integrals
  - SymPy oracle verifier tampering checks & API endpoint integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolutionStep, SolveRequest
from app.core.parser import parse_integral_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_integral_solution
from app.solvers.base import IntegralDraft


# ---------------------------------------------------------------------------
# 1. Basic Indefinite Integrals & Normalization
# ---------------------------------------------------------------------------

def test_int_power_x2() -> None:
    res = route_and_solve(r"\int x^2 \, dx")
    assert res.status == "solved"
    assert res.domain == "integrals"
    assert res.final_answer_latex is not None
    assert "+ C" in res.final_answer_latex
    assert "x^{3}" in res.final_answer_latex


def test_int_constant() -> None:
    res = route_and_solve(r"\int 5 \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "5 x + C" in res.final_answer_latex


def test_int_polynomial_linearity() -> None:
    res = route_and_solve(r"\int (3x^2 - 4x + 7) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{3}" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_int_reciprocal_ln_abs() -> None:
    res = route_and_solve(r"\int \frac{1}{x} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_int_radical_sqrt_x() -> None:
    res = route_and_solve(r"\int \sqrt{x} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "+ C" in res.final_answer_latex


def test_int_trig_sin_cos() -> None:
    r1 = route_and_solve(r"\int \sin(x) \, dx")
    r2 = route_and_solve(r"\int \cos(x) \, dx")
    assert r1.status == "solved" and r1.final_answer_latex is not None and r"\cos" in r1.final_answer_latex
    assert r2.status == "solved" and r2.final_answer_latex is not None and r"\sin" in r2.final_answer_latex


def test_int_trig_inv_cos2_and_sin2() -> None:
    r1 = route_and_solve(r"\int \frac{1}{\cos^2(x)} \, dx")
    r2 = route_and_solve(r"\int \frac{1}{\sin^2(x)} \, dx")
    assert r1.status == "solved" and r1.final_answer_latex is not None and r"\tan" in r1.final_answer_latex
    assert r2.status == "solved" and r2.final_answer_latex is not None and r"\cot" in r2.final_answer_latex


def test_int_exp_ex_and_ax() -> None:
    r1 = route_and_solve(r"\int e^x \, dx")
    r2 = route_and_solve(r"\int 2^x \, dx")
    assert r1.status == "solved" and r1.final_answer_latex is not None and "e^{x} + C" in r1.final_answer_latex
    assert r2.status == "solved" and r2.final_answer_latex is not None and r"\ln" in r2.final_answer_latex


def test_int_normalization_mathrm_and_text_dx() -> None:
    for variant in (
        r"\int x^3 \mathrm{d}x",
        r"\int x^3 \text{d}x",
        r"\int \left(x^3\right) dx",
        r"\int x^3dx",
    ):
        res = route_and_solve(variant)
        assert res.status == "solved", f"Failed on {variant}"


# ---------------------------------------------------------------------------
# 2. u-Substitution (Linear Shifts & u' * f(u))
# ---------------------------------------------------------------------------

def test_sub_linear_power() -> None:
    res = route_and_solve(r"\int (2x + 1)^3 \, dx")
    assert res.status == "solved"
    assert any("u = 2 x + 1" in s.formal_latex for s in res.steps)


def test_sub_linear_reciprocal() -> None:
    res = route_and_solve(r"\int \frac{1}{3x - 2} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_sub_linear_exp() -> None:
    res = route_and_solve(r"\int e^{2x + 5} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{2 x + 5}" in res.final_answer_latex


def test_sub_linear_trig() -> None:
    res = route_and_solve(r"\int \cos(3x - 1) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sin" in res.final_answer_latex


def test_sub_u_prime_over_u() -> None:
    res = route_and_solve(r"\int \frac{2x}{x^2 + 1} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex and "x^{2} + 1" in res.final_answer_latex


def test_sub_u_prime_over_u_scaled() -> None:
    res = route_and_solve(r"\int \frac{x}{x^2 + 4} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_sub_tan_x() -> None:
    res = route_and_solve(r"\int \tan(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\cos" in res.final_answer_latex


def test_sub_u_prime_e_u() -> None:
    res = route_and_solve(r"\int 2x e^{x^2} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{x^{2}}" in res.final_answer_latex


def test_sub_u_prime_u_n_poly() -> None:
    res = route_and_solve(r"\int x(x^2 + 1)^3 \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "+ C" in res.final_answer_latex


def test_sub_sin2_cos() -> None:
    res = route_and_solve(r"\int \sin^2(x)\cos(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sin^{3}" in res.final_answer_latex


def test_sub_ln_x_over_x() -> None:
    res = route_and_solve(r"\int \frac{\ln(x)}{x} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Integration by Parts (Classic BacII Forms)
# ---------------------------------------------------------------------------

def test_by_parts_x_exp_x() -> None:
    res = route_and_solve(r"\int x e^x \, dx")
    assert res.status == "solved"
    assert any("uv - \\int v" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "e^{x}" in res.final_answer_latex


def test_by_parts_x_exp_2x() -> None:
    res = route_and_solve(r"\int (2x + 1) e^{2x} \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "e^{2 x}" in res.final_answer_latex


def test_by_parts_x_sin_x() -> None:
    res = route_and_solve(r"\int x \sin(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\cos" in res.final_answer_latex and r"\sin" in res.final_answer_latex


def test_by_parts_x_cos_2x() -> None:
    res = route_and_solve(r"\int x \cos(2x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sin" in res.final_answer_latex


def test_by_parts_ln_x() -> None:
    res = route_and_solve(r"\int \ln(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex


def test_by_parts_x_ln_x() -> None:
    res = route_and_solve(r"\int x \ln(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "x^{2}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Definite Integrals (Newton-Leibniz) & Improper Rejection
# ---------------------------------------------------------------------------

def test_definite_polynomial() -> None:
    res = route_and_solve(r"\int_{0}^{2} 3x^2 \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")


def test_definite_trig_sin() -> None:
    res = route_and_solve(r"\int_{0}^{\pi} \sin(x) \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_definite_exp() -> None:
    res = route_and_solve(r"\int_{0}^{1} e^x \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-1 + e" in res.final_answer_latex or "e - 1" in res.final_answer_latex


def test_definite_by_parts() -> None:
    res = route_and_solve(r"\int_{0}^{1} x e^x \, dx")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")


def test_definite_improper_pole_inside_unsupported() -> None:
    res = route_and_solve(r"\int_{-1}^{1} \frac{1}{x} \, dx")
    assert res.status == "unsupported"
    assert res.domain == "integrals"


def test_definite_improper_pole_at_endpoint_unsupported() -> None:
    res = route_and_solve(r"\int_{0}^{1} \frac{1}{x^2} \, dx")
    assert res.status == "unsupported"
    assert res.domain == "integrals"


# ---------------------------------------------------------------------------
# 5. SymPy Oracle Verifier & Endpoint Integration
# ---------------------------------------------------------------------------

def test_verifier_rejects_wrong_antiderivative() -> None:
    parsed = parse_integral_latex(r"\int x^2 \, dx")
    assert parsed is not None
    bad_draft = IntegralDraft(
        steps=[SolutionStep(step_number=1, formal_latex="x^2 + C", explanation_km="t", explanation_en="t")],
        antiderivative_expr=parsed.var**2,  # wrong (true is x^3 / 3)
        final_sympy_expr=parsed.var**2,
        final_answer_latex=r"\int x^2 dx = x^2 + C",
        is_definite=False,
    )
    assert verify_integral_solution(parsed, bad_draft) is False


def test_verifier_rejects_missing_plus_C() -> None:
    parsed = parse_integral_latex(r"\int x^2 \, dx")
    assert parsed is not None
    bad_draft = IntegralDraft(
        steps=[SolutionStep(step_number=1, formal_latex=r"\frac{x^3}{3}", explanation_km="t", explanation_en="t")],
        antiderivative_expr=parsed.var**3 / 3,
        final_sympy_expr=parsed.var**3 / 3,
        final_answer_latex=r"\int x^2 dx = \frac{x^3}{3}",  # missing + C!
        is_definite=False,
    )
    assert verify_integral_solution(parsed, bad_draft) is False


def test_api_solve_integral_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"\int_{0}^{2} 3x^2 \, dx"))
    assert res.status == "solved"
    assert res.domain == "integrals"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")
