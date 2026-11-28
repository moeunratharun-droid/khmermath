r"""
Unit & API Tests for KhmerMath Complex Numbers Solver (Topic #16 — MoEYS Grade 12 BacII).

Covers:
  1. Algebraic form (add/sub, multiply with i^2 = -1, conjugate division)
  2. Powers of i (mod 4) and powers (a + bi)^n via De Moivre's theorem
  3. Modulus |a + bi|, argument \arg(a + bi), and trigonometric form trig(a + bi) / polar(a + bi)
  4. Linear and quadratic complex equations in z over C
  5. Zero false-positive regression tests (\lim, \sin, \pi, \infty, \div, \right, prime)
  6. SymPy verifier tampering rejection & API integration
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import is_complex_latex, parse_complex_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_complex_solution
from app.solvers.base import ComplexDraft
from app.solvers.complex_nums.complex_solver import ComplexSolver


# ---------------------------------------------------------------------------
# 1. Algebraic Operations (Add, Sub, Multiply, Conjugate Division)
# ---------------------------------------------------------------------------

def test_complex_addition() -> None:
    res = route_and_solve(r"(2 + 3i) + (4 - 5i)")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 6 - 2i")


def test_complex_subtraction() -> None:
    res = route_and_solve(r"(5 - 2i) - (3 + 4i)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2 - 6i")


def test_complex_multiplication() -> None:
    """(2 + 3i)(1 - 4i) = 2 - 8i + 3i - 12i^2 = 14 - 5i."""
    res = route_and_solve(r"(2 + 3i)(1 - 4i)")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 14 - 5i")


def test_complex_division_conjugate() -> None:
    """(3 + 2i)/(1 - i) = (1 + 5i)/2 = 1/2 + 5/2 i."""
    res = route_and_solve(r"\frac{3 + 2i}{1 - i}")
    assert res.status == "solved"
    assert len(res.steps) >= 3  # conjugate multiplication step shown
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2} + \frac{5}{2}i" in res.final_answer_latex


def test_complex_division_exact_integer_result() -> None:
    """(1 + 3i)/(1 - i) = -1 + 2i."""
    res = route_and_solve(r"\frac{1 + 3i}{1 - i}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1 + 2i")


def test_complex_square_small_power() -> None:
    res = route_and_solve(r"(1 + 2i)^2")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -3 + 4i")


# ---------------------------------------------------------------------------
# 2. Powers of i & De Moivre's Theorem
# ---------------------------------------------------------------------------

def test_complex_power_of_i_mod_1() -> None:
    res = route_and_solve(r"i^{2025}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= i")


def test_complex_power_of_i_mod_2() -> None:
    res = route_and_solve(r"i^{18}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -1")


def test_complex_power_of_i_mod_3() -> None:
    res = route_and_solve(r"i^{7}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -i")


def test_complex_power_of_i_mod_0() -> None:
    res = route_and_solve(r"i^{12}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 1")


def test_complex_demoivre_1_plus_i_power_6() -> None:
    """(1 + i)^6 = -8i via De Moivre."""
    res = route_and_solve(r"(1 + i)^6")
    assert res.status == "solved"
    assert any(r"\cos" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -8i")


def test_complex_demoivre_1_plus_i_sqrt3_power_3() -> None:
    """(1 + i*sqrt(3))^3 = -8 via De Moivre."""
    res = route_and_solve(r"(1 + i\sqrt{3})^3")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -8")


# ---------------------------------------------------------------------------
# 3. Modulus, Argument & Trigonometric Form
# ---------------------------------------------------------------------------

def test_complex_modulus_3_4_5() -> None:
    res = route_and_solve(r"|3 - 4i|")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 5")


def test_complex_modulus_radical() -> None:
    res = route_and_solve(r"|1 + i|")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sqrt{2}" in res.final_answer_latex


def test_complex_argument_1_plus_i() -> None:
    res = route_and_solve(r"\arg(1 + i)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{\pi}{4}" in res.final_answer_latex


def test_complex_argument_sqrt3_minus_i() -> None:
    res = route_and_solve(r"\arg(\sqrt{3} - i)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"-\frac{\pi}{6}" in res.final_answer_latex.replace(" ", "")


def test_complex_argument_zero_unsupported() -> None:
    res = route_and_solve(r"\arg(0)")
    assert res.status == "unsupported"
    assert res.domain == "complex_nums"


def test_complex_trig_form_1_plus_i() -> None:
    res = route_and_solve(r"trig(1 + i)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\sqrt{2}" in res.final_answer_latex and r"\frac{\pi}{4}" in res.final_answer_latex


def test_complex_polar_form_1_plus_i_sqrt3() -> None:
    res = route_and_solve(r"polar(1 + i\sqrt{3})")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and r"\frac{\pi}{3}" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Complex Equations in z (Linear & Quadratic over C)
# ---------------------------------------------------------------------------

def test_complex_eq_linear_with_conjugate() -> None:
    """(1 + i)z = 2 - i => z = 1/2 - 3/2 i."""
    res = route_and_solve(r"(1 + i)z = 2 - i")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.final_answer_latex is not None
    assert r"\frac{1}{2} - \frac{3}{2}i" in res.final_answer_latex


def test_complex_eq_linear_with_constant_term() -> None:
    """(2 - i)z + 1 + 3i = 0 => z = (1 - 7i)/5."""
    res = route_and_solve(r"(2 - i)z + 1 + 3i = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "i" in res.final_answer_latex


def test_complex_eq_quadratic_delta_negative() -> None:
    """z^2 - 2z + 5 = 0 => Δ = -16 = (4i)^2 => z_1 = 1 - 2i, z_2 = 1 + 2i."""
    res = route_and_solve(r"z^2 - 2z + 5 = 0")
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert any(r"\left(4i\right)^2" in s.formal_latex for s in res.steps)
    assert res.final_answer_latex is not None
    assert "1 - 2i" in res.final_answer_latex and "1 + 2i" in res.final_answer_latex


def test_complex_eq_quadratic_pure_imaginary_roots() -> None:
    """z^2 + 4 = 0 => z_1 = -2i, z_2 = 2i."""
    res = route_and_solve(r"z^2 + 4 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "-2i" in res.final_answer_latex and "2i" in res.final_answer_latex


def test_complex_eq_quadratic_real_roots_still_valid_in_C() -> None:
    res = route_and_solve(r"z^2 - 5z + 6 = 0")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2" in res.final_answer_latex and "3" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 5. Zero False-Positive Regression Tests (\lim, \sin, \pi, \infty, \div, \right)
# ---------------------------------------------------------------------------

def test_complex_detector_zero_false_positives() -> None:
    non_complex_inputs = [
        r"\lim_{x \to 0} \frac{\sin(x)}{x}",
        r"\int_{0}^{\pi} \sin(x) \, dx",
        r"\frac{d}{dx}(\sin(2x))",
        r"12 \div 4 + 3",
        r"\left(x + 1\right)^2",
        r"prime(17)",
        r"\lim_{x \to +\infty} \frac{2x^2 + 1}{x^2 - 3}",
        r"x^2 - 5x + 6 = 0",
    ]
    for sample in non_complex_inputs:
        assert is_complex_latex(sample) is False, f"False positive on {sample}"


def test_sin_pi_div_still_route_correctly() -> None:
    r_lim = route_and_solve(r"\lim_{x \to 0} \frac{\sin(x)}{x}")
    r_div = route_and_solve(r"12 \div 4")
    r_int = route_and_solve(r"\int_{0}^{\pi} \sin(x) \, dx")
    assert r_lim.status == "solved" and r_lim.domain == "limits"
    assert r_div.status == "solved" and r_div.domain == "arithmetic"
    assert r_int.status == "solved" and r_int.domain == "integrals"


# ---------------------------------------------------------------------------
# 6. SymPy Verifier Rejection & API Integration
# ---------------------------------------------------------------------------

def test_complex_verifier_rejects_wrong_product() -> None:
    parsed = parse_complex_latex(r"(2 + 3i)(1 - 4i)")
    assert parsed is not None
    draft = ComplexSolver().try_solve(parsed)
    assert draft is not None
    assert verify_complex_solution(parsed, draft) is True

    bad = ComplexDraft(
        steps=draft.steps,
        kind="algebraic",
        final_expr=sp.Integer(14) + 5 * sp.I,  # wrong sign (true is 14 - 5i)
        roots=None,
        r_val=None,
        theta_val=None,
        final_answer_latex="14 + 5i",
    )
    assert verify_complex_solution(parsed, bad) is False


def test_api_solve_complex_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"(2 + 3i)(1 - 4i)"))
    assert res.status == "solved"
    assert res.domain == "complex_nums"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 14 - 5i")
