"""
Wave 1 Pure-MoEYS Grade 12 BacII Limits & Integrals Test Suite — KhmerMath

Verifies:
  1. All 18 Limits and all 6 Integrals from `GAPS_AUDIT.md` (24/24 solved & SymPy-verified).
  2. Additional Grade 12 MoEYS forms: double conjugates, hybrid radical+trig,
     two-radical and general radical limits at ±∞, sum-to-product, log combining,
     tan²/cot²/sin²/cos² integrals, cot(ax), u'sin(u), u'/√u, partial fractions,
     polynomial long division, cyclic integration by parts, and mixed linearity sums.
  3. Strict rejection of true improper/discontinuous definite integrals.
  4. Strict Pure-MoEYS enforcement: ZERO L'Hôpital / Taylor shortcuts anywhere.
"""

from __future__ import annotations

import pytest

from app.api.solve import solve_problem
from app.core.models import SolveRequest, SolveResponse

FORBIDDEN_NON_MOEYS_TERMS = ("l'hôpital", "l'hopital", "hopital", "ឡូពីតាល់", "taylor", "maclaurin")


def _solve(latex: str) -> SolveResponse:
    return solve_problem(SolveRequest(latex=latex))


def _assert_pure_moeys(res: SolveResponse) -> None:
    """Assert every visible step and explanation obeys pure Grade 12 MoEYS rules."""
    assert res.status == "solved"
    assert len(res.steps) >= 2
    assert res.final_answer_latex is not None
    for s in res.steps:
        combined = " ".join(
            [
                s.formal_khmer_prefix or "",
                s.formal_latex or "",
                s.explanation_km or "",
                s.explanation_en or "",
            ]
        ).lower()
        for bad in FORBIDDEN_NON_MOEYS_TERMS:
            assert bad not in combined, f"Forbidden non-MoEYS term {bad!r} found in step: {s}"


# ---------------------------------------------------------------------------
# 1. All 18 Classic BacII Limits from GAPS_AUDIT.md (18/18)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex,expected_suffix",
    [
        (r"\lim_{x \to \frac{\pi}{2}} (\pi^2 - 4x^2) \tan x", r"= 4 \pi"),
        (r"\lim_{x \to \frac{\pi}{4}} \frac{\cos(2x)}{\cos(x) - \sin(x)}", r"= \sqrt{2}"),
        (r"\lim_{x \to 0} \frac{x \sin(3x)}{\sqrt{4x^2 + 1} - 1}", r"= \frac{3}{2}"),
        (
            r"\lim_{x \to +\infty} \left(\ln(2x^2 - 1) - \ln(x^2 + 3) + \frac{1}{2x - 1}\right)",
            r"= \ln{\left(2 \right)}",
        ),
        (r"\lim_{x \to 0} \frac{1 - \cos(2x)}{x^2}", r"= 2"),
        (r"\lim_{x \to 0} \frac{\tan(x) - \sin(x)}{x^3}", r"= \frac{1}{2}"),
        (r"\lim_{x \to \pi} \frac{\sin(x)}{\pi - x}", r"= 1"),
        (r"\lim_{x \to \frac{\pi}{2}} \frac{\cos(x)}{2x - \pi}", r"= - \frac{1}{2}"),
        (r"\lim_{x \to \frac{\pi}{3}} \frac{2\sin(x) - \sqrt{3}}{\pi - 3x}", r"= - \frac{1}{3}"),
        (r"\lim_{x \to \frac{\pi}{4}} \frac{1 - \tan(x)}{\cos(2x)}", r"= 1"),
        (r"\lim_{x \to 0} \frac{\cos(3x) - \cos(x)}{x^2}", r"= -4"),
        (r"\lim_{x \to 1} \frac{\sin(\pi x)}{x - 1}", r"= - \pi"),
        (r"\lim_{x \to 0} \frac{e^{2x} - e^x}{\sin(3x)}", r"= \frac{1}{3}"),
        (r"\lim_{x \to 0} \frac{\ln(1 + 2x)}{\tan(3x)}", r"= \frac{2}{3}"),
        (r"\lim_{x \to +\infty} \left(\sqrt{x^2 + 3x} - \sqrt{x^2 - x}\right)", r"= 2"),
        (r"\lim_{x \to -\infty} \frac{\sqrt{4x^2 + 1} + x}{x - 2}", r"= -1"),
        (r"\lim_{x \to 2} \frac{(1 + x)^2 - 9}{x - 2}", r"= 6"),
        (r"\lim_{x \to 0} (1 + 2x)^{\frac{1}{x}}", r"= e^{2}"),
    ],
)
def test_gaps_audit_all_18_bacii_limits(latex: str, expected_suffix: str) -> None:
    res = _solve(latex)
    assert res.domain == "limits"
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith(expected_suffix), res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. All 6 Classic BacII Integrals from GAPS_AUDIT.md (6/6)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex,expected_fragment",
    [
        (r"\int_{0}^{\frac{\pi}{2}} \frac{\cos(x)(1 - \cos(2x))}{\sin(x)} dx", r"= 1"),
        (r"\int_{2}^{3} \left(\frac{\ln(x)}{1 - \ln(x)} + \frac{1}{\ln(x) - 1}\right) dx", r"= -1"),
        (r"\int_{0}^{1} \left(3(x - 1)^2 - 4x^3\right) dx", r"= 0"),
        (r"\int_{0}^{\frac{\pi}{4}} \tan^2(x) dx", r"1 - \frac{\pi}{4}"),
        (r"\int_{1}^{e} \frac{\ln(x)}{x} dx", r"= \frac{1}{2}"),
        (r"\int \frac{2x + 1}{x^2 + x + 1} dx", r"\ln"),
    ],
)
def test_gaps_audit_all_6_bacii_integrals(latex: str, expected_fragment: str) -> None:
    res = _solve(latex)
    assert res.domain == "integrals"
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None
    assert expected_fragment in res.final_answer_latex, res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. Additional Wave 1 Limits Coverage (Pure MoEYS Grade 12)
# ---------------------------------------------------------------------------
def test_limit_double_conjugate_at_one() -> None:
    res = _solve(r"\lim_{x \to 1} \frac{\sqrt{x + 3} - 2}{\sqrt{x + 8} - 3}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith(r"= \frac{3}{2}")


def test_limit_double_conjugate_at_zero() -> None:
    res = _solve(r"\lim_{x \to 0} \frac{\sqrt{1 + x} - 1}{\sqrt{1 + 2x} - 1}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith(r"= \frac{1}{2}")


def test_limit_hybrid_radical_tan_handoff() -> None:
    res = _solve(r"\lim_{x \to 0} \frac{\tan(2x)}{\sqrt{x + 1} - 1}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= 4")


def test_limit_two_radical_diff_coeff_4() -> None:
    res = _solve(r"\lim_{x \to +\infty} \left(\sqrt{4x^2 + 5x} - \sqrt{4x^2 - 3x}\right)")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= 2")


def test_limit_general_radical_quotient_pos_inf() -> None:
    res = _solve(r"\lim_{x \to +\infty} \frac{\sqrt{9x^2 + 1} - x}{2x + 3}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= 1")


def test_limit_general_radical_quotient_neg_inf() -> None:
    res = _solve(r"\lim_{x \to -\infty} \frac{\sqrt{9x^2 + 1} - x}{2x + 3}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= -2")


def test_limit_sum_to_product_sin_diff() -> None:
    res = _solve(r"\lim_{x \to 0} \frac{\sin(5x) - \sin(x)}{2x}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= 2")


def test_limit_mixed_exp_over_sin() -> None:
    res = _solve(r"\lim_{x \to 0} \frac{e^{3x} - 1}{\sin(2x)}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith(r"= \frac{3}{2}")


def test_limit_mixed_ln_over_exp() -> None:
    res = _solve(r"\lim_{x \to 0} \frac{\ln(1 + 4x)}{e^{2x} - 1}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith("= 2")


def test_limit_log_difference_at_infinity() -> None:
    res = _solve(r"\lim_{x \to +\infty} \left(\ln(3x + 1) - \ln(x + 2)\right)")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\ln" in res.final_answer_latex and "3" in res.final_answer_latex


def test_limit_shifted_trig_pi_over_6() -> None:
    res = _solve(r"\lim_{x \to \frac{\pi}{6}} \frac{2\sin(x) - 1}{6x - \pi}")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith(r"= \frac{\sqrt{3}}{6}")


# ---------------------------------------------------------------------------
# 4. Additional Wave 1 Integrals Coverage (Trig, Rational, Cyclic, Linearity)
# ---------------------------------------------------------------------------
def test_integral_sin_squared_indefinite() -> None:
    res = _solve(r"\int \sin^2(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and "+ C" in res.final_answer_latex


def test_integral_sin_squared_definite() -> None:
    res = _solve(r"\int_{0}^{\frac{\pi}{2}} \sin^2(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and res.final_answer_latex.endswith(r"= \frac{\pi}{4}")


def test_integral_cos_squared_indefinite() -> None:
    res = _solve(r"\int \cos^2(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and "+ C" in res.final_answer_latex


def test_integral_cot_squared_indefinite() -> None:
    res = _solve(r"\int \cot^2(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\cot" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_tan_squared_2x() -> None:
    res = _solve(r"\int \tan^2(2x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\tan" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_cot_2x() -> None:
    res = _solve(r"\int \cot(2x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\ln" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_u_prime_sin_u() -> None:
    res = _solve(r"\int 2x \sin(x^2) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\cos" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_u_prime_cos_u() -> None:
    res = _solve(r"\int 2x \cos(x^2) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\sin" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_u_prime_over_sqrt_u() -> None:
    res = _solve(r"\int \frac{2x}{\sqrt{x^2 + 1}} dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\sqrt{x^{2} + 1}" in res.final_answer_latex


def test_integral_partial_fractions_x2_minus_1() -> None:
    res = _solve(r"\int \frac{1}{x^2 - 1} dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None
    assert r"\ln" in res.final_answer_latex and "x - 1" in res.final_answer_latex and "x + 1" in res.final_answer_latex


def test_integral_polynomial_long_division() -> None:
    res = _solve(r"\int \frac{x^2 + 1}{x - 1} dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\frac{x^{2}}{2}" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_cyclic_by_parts_exp_sin() -> None:
    res = _solve(r"\int e^x \sin(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None
    assert r"\sin" in res.final_answer_latex and r"\cos" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_cyclic_by_parts_exp_cos() -> None:
    res = _solve(r"\int e^{2x} \cos(x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and "5" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_mixed_linearity_exp_and_trig() -> None:
    res = _solve(r"\int (e^{2x} + \sin(3x)) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and r"\frac{e^{2 x}}{2}" in res.final_answer_latex and "+ C" in res.final_answer_latex


def test_integral_mixed_linearity_by_parts_and_basic() -> None:
    res = _solve(r"\int (x e^x + 2x) dx")
    _assert_pure_moeys(res)
    assert res.final_answer_latex is not None and "x^{2}" in res.final_answer_latex and "+ C" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 5. Strict Improper / Discontinuous Pole Regression Guards
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "latex",
    [
        r"\int_{-1}^{1} \frac{1}{x} dx",
        r"\int_{0}^{2} \frac{1}{x - 1} dx",
        r"\int_{0}^{\pi} \tan^2(x) dx",
    ],
)
def test_improper_pole_integrals_remain_strictly_unsupported(latex: str) -> None:
    res = _solve(latex)
    assert res.status == "unsupported"
    assert res.domain == "integrals"
