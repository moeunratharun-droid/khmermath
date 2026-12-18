r"""
Wave 2 Pure-MoEYS Grade 12 BacII Upgrades Test Suite — KhmerMath

Covers:
  1. Trig Equations: double-angle, co-function, classical a*sin + b*cos = c, sum-to-product.
  2. Differential Equations: non-homogeneous 1st/2nd-order (poly, exp + resonance, trig + resonance)
     and Initial Value Problems (IVPs) with comma/semicolon conditions.
  3. Exponentials & Logarithms: quadratic exp inequalities, shifted-exponent quadratics,
     different-base exp equations via ln, mixed-base log eq/ineq, quadratic log inequalities.
  4. Complex Numbers: square roots (`z^2 = a + bi` & `sqrt(a + bi)` via MoEYS 3-eq system)
     and conjugate linear equations (`\bar{z}`, `\overline{z}`).
  5. Router non-interference & pure-MoEYS `អត្រាកំណែ` formatting checks.
"""

from __future__ import annotations

import pytest

from app.api.solve import solve_problem
from app.core.models import SolveRequest, SolveResponse

FORBIDDEN_SHORTCUTS = ("laplace", "l'hôpital", "l'hopital", "ឡូពីតាល់", "taylor", "maclaurin")


def _solve(latex: str) -> SolveResponse:
    return solve_problem(SolveRequest(latex=latex))


def _assert_moeys_ok(res: SolveResponse, expected_domain: str) -> None:
    assert res.status == "solved", f"Expected solved, got {res.status}: {res.unsupported_reason_en}"
    assert res.domain == expected_domain
    assert len(res.steps) >= 2
    assert res.final_answer_latex is not None
    # Confirm MOEYS_STYLE_GUIDE connector sync & zero forbidden university shortcuts
    assert any(s.connector_km and s.connector_en for s in res.steps)
    for step in res.steps:
        blob = " ".join(
            [
                step.formal_khmer_prefix or "",
                step.formal_latex or "",
                step.explanation_km or "",
                step.explanation_en or "",
            ]
        ).lower()
        for bad in FORBIDDEN_SHORTCUTS:
            assert bad not in blob, f"Forbidden shortcut {bad!r} found in step: {step}"


# ---------------------------------------------------------------------------
# 1. Trig Equations — Double-Angle, Co-Function, a*sin + b*cos = c, Sum-to-Product
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex",
    [
        r"\sin(2x) = \cos(x)",
        r"\cos(2x) = \sin(x)",
        r"\sin(2x) = \sin(x)",
        r"\cos(2x) = \cos(x)",
        r"\sin(2x) + \cos(x) = 0",
        r"\cos(2x) + \sin(x) = 0",
        r"2\sin(2x) - \cos(x) = 0",
        r"\sin(x) + \cos(x) = 1",
        r"\sqrt{3}\sin(x) - \cos(x) = 1",
        r"\sin(2x) + \sqrt{3}\cos(2x) = \sqrt{2}",
        r"\sin(3x) + \sin(x) = 0",
        r"\sin(3x) - \sin(x) = 0",
        r"\cos(3x) - \cos(x) = 0",
        r"\cos(3x) + \cos(x) = 0",
        r"\sin(3x) = \cos(x)",
    ],
)
def test_wave2_trig_eq_solved_and_verified(latex: str) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "trig_eq")
    assert r"k \in \mathbb{Z}" in (res.final_answer_latex or "")


def test_wave2_trig_linear_ab_impossible_empty_set() -> None:
    res = _solve(r"3\sin(x) + 4\cos(x) = 6")
    _assert_moeys_ok(res, "trig_eq")
    assert res.final_answer_latex == r"S = \emptyset"


def test_wave2_trig_sum_to_product_dedupes_overlapping_families() -> None:
    res = _solve(r"\sin(3x) + \sin(x) = 0")
    _assert_moeys_ok(res, "trig_eq")
    # Overlapping k*pi/2 and pi/2 + k*pi merge cleanly into a single family x = k*pi/2
    assert res.final_answer_latex is not None
    assert r"\frac{k\pi}{2}" in res.final_answer_latex
    assert ";" not in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. Differential Equations — Non-Homogeneous & Initial Value Problems (IVPs)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex",
    [
        r"y'' - y = 2x",
        r"y'' - 3y' + 2y = 2x^2 + 1",
        r"y'' + y = 5",
        r"y'' - 3y' + 2y = e^{3x}",
        r"y'' - 3y' + 2y = e^{x}",
        r"y'' - 2y' + y = e^{x}",
        r"y'' + y = \cos(2x)",
        r"y'' + y = \sin(x)",
        r"y' + 2y = e^x",
        r"y' - y = 2x",
    ],
)
def test_wave2_nonhomogeneous_odes(latex: str) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "diff_eq")
    assert res.final_answer_latex is not None and res.final_answer_latex.startswith("y = ")


def test_wave2_ode_ivp_first_order() -> None:
    res = _solve(r"y' + 2y = 0, y(0) = 3")
    _assert_moeys_ok(res, "diff_eq")
    assert res.final_answer_latex == r"y = 3 e^{- 2 x}"


def test_wave2_ode_ivp_second_order_semicolon_zero() -> None:
    res = _solve(r"y'' - y = 0; y(0) = 1, y'(0) = 0")
    _assert_moeys_ok(res, "diff_eq")
    assert res.final_answer_latex is not None
    assert "cosh" not in res.final_answer_latex  # Pure MoEYS exponential form
    assert "e^{x}" in res.final_answer_latex and "e^{- x}" in res.final_answer_latex


def test_wave2_ode_ivp_second_order_ln2_bacii() -> None:
    res = _solve(r"y'' - y = 0, y(\ln 2) = \frac{3}{4}, y'(\ln 2) = \frac{5}{4}")
    _assert_moeys_ok(res, "diff_eq")
    assert res.final_answer_latex is not None
    assert "sinh" not in res.final_answer_latex  # Pure MoEYS exponential form
    assert "e^{x}" in res.final_answer_latex and "e^{- x}" in res.final_answer_latex


def test_wave2_ode_ivp_nonhomogeneous_second_order() -> None:
    res = _solve(r"y'' - 3y' + 2y = 2x, y(0) = 1, y'(0) = 2")
    _assert_moeys_ok(res, "diff_eq")
    assert res.final_answer_latex is not None
    assert "C_{1}" not in res.final_answer_latex and "C_{2}" not in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Exponentials & Logarithms — Quad Inequalities, Shifted, Diff-Base, Mixed-Base
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex",
    [
        r"e^{2x} - 3e^x + 2 > 0",
        r"4^x - 5 \cdot 2^x + 4 \le 0",
        r"(\frac{1}{2})^{2x} - 3(\frac{1}{2})^x + 2 < 0",
        r"e^{2x+1} - 3e^{x+1} + 2 = 0",
        r"2^{2x+1} - 5 \cdot 2^x + 2 = 0",
        r"2^{x+1} = 3^{x-1}",
        r"5^x = 2 \cdot 3^x",
    ],
)
def test_wave2_exponentials(latex: str) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "exponentials")


def test_wave2_exp_shifted_quad_exact_roots() -> None:
    res = _solve(r"2^{2x+1} - 5 \cdot 2^x + 2 = 0")
    _assert_moeys_ok(res, "exponentials")
    assert res.final_answer_latex == r"x_1 = -1,\; x_2 = 1"


@pytest.mark.parametrize(
    "latex,expected_sub",
    [
        (r"\log_2(x) + \log_4(x) = 3", "x = 4"),
        (r"\log_2(x) + \log_4(x) \le 3", r"(0,\; 4]"),
        (r"\log_3(x) + \log_9(x) = 3", "x = 9"),
        (r"(\ln x)^2 - 3\ln x + 2 < 0", r"(e,\; e^{2})"),
        (r"\log_2^2(x) - 3\log_2(x) + 2 \ge 0", r"[4,\; +\infty)"),
        (r"(\log_{\frac{1}{2}}(x))^2 - \log_{\frac{1}{2}}(x) - 2 > 0", r"(2,\; +\infty)"),
    ],
)
def test_wave2_logarithms(latex: str, expected_sub: str) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "logarithms")
    assert res.final_answer_latex is not None
    assert expected_sub in res.final_answer_latex, res.final_answer_latex


# ---------------------------------------------------------------------------
# 4. Complex Numbers — Square Roots (`z^2 = a+bi`, `\sqrt{a+bi}`) & Conjugate Eq
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex,expected_roots",
    [
        (r"z^2 = 3 + 4i", ("2 + i", "-2 - i")),
        (r"z^2 = 5 - 12i", ("3 - 2i", "-3 + 2i")),
        (r"z^2 = -8 + 6i", ("1 + 3i", "-1 - 3i")),
        (r"z^2 = 2i", ("1 + i", "-1 - i")),
        (r"\sqrt{3 + 4i}", ("2 + i", "-2 - i")),
        (r"\sqrt{5 - 12i}", ("3 - 2i", "-3 + 2i")),
        (r"\sqrt{-8 + 6i}", ("1 + 3i", "-1 - 3i")),
    ],
)
def test_wave2_complex_square_roots(latex: str, expected_roots: tuple[str, str]) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "complex_nums")
    assert res.final_answer_latex is not None
    for rt in expected_roots:
        assert rt in res.final_answer_latex, res.final_answer_latex
    # Confirm MoEYS 3-equation system is explicitly shown
    assert any("x^2 - y^2" in s.formal_latex and "2xy" in s.formal_latex for s in res.steps)


@pytest.mark.parametrize(
    "latex,expected_ans",
    [
        (r"2z + \bar{z} = 3 + i", "z = 1 + i"),
        (r"(1 + i)z - 2\overline{z} = 4 - 3i", r"\frac{9}{2}"),
        (r"3\bar{z} - z = 4 + 8i", "z = 2 - 2i"),
    ],
)
def test_wave2_complex_conjugate_linear_equations(latex: str, expected_ans: str) -> None:
    res = _solve(latex)
    _assert_moeys_ok(res, "complex_nums")
    assert res.final_answer_latex is not None
    assert expected_ans in res.final_answer_latex, res.final_answer_latex
    assert any(r"\overline{z}" in s.formal_latex for s in res.steps)


# ---------------------------------------------------------------------------
# 5. Router Non-Interference Regressions
# ---------------------------------------------------------------------------
def test_router_non_interference_systems_and_real_radicals() -> None:
    sys_res = _solve(r"2x + y = 5, x - y = 1")
    assert sys_res.status == "solved" and sys_res.domain == "equations"

    arith_res = _solve(r"\sqrt{16}")
    assert arith_res.status == "solved" and arith_res.domain == "arithmetic"

    lim_res = _solve(r"\lim_{x \to 0} \frac{\sin(3x)}{x}")
    assert lim_res.status == "solved" and lim_res.domain == "limits"
