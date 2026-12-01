"""
Unit & Regression Tests for Module 2 (Batch 4) — Trigonometric Equations (MoEYS Grade 11–12)
"""

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import parse_trig_eq_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_trig_eq_solution
from app.solvers.base import TrigEqDraft


# ---------------------------------------------------------------------------
# 1. Basic Sine Equations
# ---------------------------------------------------------------------------

def test_sin_half():
    res = route_and_solve(r"\sin x = \frac{1}{2}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{6}" in (res.final_answer_latex or "")
    assert r"\frac{5 \pi}{6}" in (res.final_answer_latex or "") or r"\frac{5\pi}{6}" in (res.final_answer_latex or "")


def test_sin_linear_rearrange():
    res = route_and_solve(r"2\sin x - 1 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"2k\pi" in (res.final_answer_latex or "")


def test_sin_double_angle():
    res = route_and_solve(r"\sin(2x) = \frac{\sqrt{3}}{2}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"k\pi" in (res.final_answer_latex or "")


def test_sin_special_zero():
    res = route_and_solve(r"\sin x = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"x = k\pi" in (res.final_answer_latex or "")


def test_sin_special_one():
    res = route_and_solve(r"\sin x = 1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{2} + 2k\pi" in (res.final_answer_latex or "")


def test_sin_special_neg_one():
    res = route_and_solve(r"\sin x = -1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"-\frac{\pi}{2} + 2k\pi" in (res.final_answer_latex or "")


def test_sin_out_of_domain_no_solution():
    res = route_and_solve(r"\sin x = 2")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert res.final_answer_latex == r"S = \emptyset"


# ---------------------------------------------------------------------------
# 2. Basic Cosine Equations
# ---------------------------------------------------------------------------

def test_cos_sqrt2_over_2():
    res = route_and_solve(r"\cos x = \frac{\sqrt{2}}{2}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{4}" in (res.final_answer_latex or "")


def test_cos_scaled_double_angle():
    res = route_and_solve(r"\sqrt{2}\cos(2x) = 1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{8}" in (res.final_answer_latex or "")


def test_cos_shifted_angle():
    res = route_and_solve(r"\cos\left(x + \frac{\pi}{3}\right) = -\frac{1}{2}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"2k\pi" in (res.final_answer_latex or "")


def test_cos_special_zero():
    res = route_and_solve(r"\cos x = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"x = \frac{\pi}{2} + k\pi" in (res.final_answer_latex or "")


def test_cos_special_one():
    res = route_and_solve(r"\cos x = 1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"x = 2k\pi" in (res.final_answer_latex or "")


def test_cos_special_neg_one():
    res = route_and_solve(r"\cos x = -1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"x = \pi + 2k\pi" in (res.final_answer_latex or "")


def test_cos_out_of_domain_no_solution():
    res = route_and_solve(r"\cos x = -3")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert res.final_answer_latex == r"S = \emptyset"


# ---------------------------------------------------------------------------
# 3. Basic Tangent, Cotangent & Homogeneous Linear Equations
# ---------------------------------------------------------------------------

def test_tan_shifted_sqrt3():
    res = route_and_solve(r"\tan\left(x - \frac{\pi}{4}\right) = \sqrt{3}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"k\pi" in (res.final_answer_latex or "")


def test_tan_double_angle_one():
    res = route_and_solve(r"\tan(2x) = 1")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{k\pi}{2}" in (res.final_answer_latex or "")


def test_tan_zero():
    res = route_and_solve(r"\tan x = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"x = k\pi" in (res.final_answer_latex or "")


def test_cot_sqrt3():
    res = route_and_solve(r"\cot x = \sqrt{3}")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{6} + k\pi" in (res.final_answer_latex or "")


def test_cot_double_angle_zero():
    res = route_and_solve(r"\cot(2x) = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{4}" in (res.final_answer_latex or "")


def test_homogeneous_sin_equals_cos():
    res = route_and_solve(r"\sin x = \cos x")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{4} + k\pi" in (res.final_answer_latex or "")


# ---------------------------------------------------------------------------
# 4. Quadratic-in-Trig Equations & Pythagorean Rewrites
# ---------------------------------------------------------------------------

def test_quadratic_in_sin():
    res = route_and_solve(r"2\sin^2 x - \sin x - 1 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert any("តាង" in s.formal_khmer_prefix for s in res.steps)


def test_quadratic_in_cos():
    res = route_and_solve(r"2\cos^2 x - 3\cos x + 1 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"2k\pi" in (res.final_answer_latex or "")


def test_quadratic_in_tan():
    res = route_and_solve(r"\tan^2 x - 1 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert r"\frac{\pi}{4}" in (res.final_answer_latex or "")


def test_quadratic_in_sin_rejects_out_of_range_root():
    # Roots are t = -1/2 (accept) and t = -2 (reject)
    res = route_and_solve(r"2\sin^2 x + 5\sin x + 2 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert any("មិនយក" in s.formal_latex for s in res.steps)


def test_quadratic_pythagorean_rewrite_sin2_to_cos():
    res = route_and_solve(r"2\sin^2 x + \cos x - 1 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert any(r"1 - \cos^2" in s.formal_latex for s in res.steps)


def test_quadratic_no_real_roots_delta_negative():
    res = route_and_solve(r"\sin^2 x + 2\sin x + 5 = 0")
    assert res.status == "solved"
    assert res.domain == "trig_eq"
    assert res.final_answer_latex == r"S = \emptyset"


# ---------------------------------------------------------------------------
# 5. Routing Regression & SymPy Oracle Tampering Guards
# ---------------------------------------------------------------------------

def test_mixed_transcendental_unsupported():
    res = route_and_solve(r"x + \sin x = 1")
    assert res.status == "unsupported"


def test_calculus_and_complex_never_misroute_to_trig_eq():
    assert route_and_solve(r"\lim_{x \to 0} \frac{\sin x}{x}").domain == "limits"
    assert route_and_solve(r"\int \sin(x) \, dx").domain == "integrals"
    assert route_and_solve(r"\frac{d}{dx}(\cos x)").domain == "derivatives"
    assert route_and_solve(r"trig(1 + i)").domain == "complex_nums"


def test_sympy_verifier_blocks_tampered_trig_draft():
    parsed = parse_trig_eq_latex(r"\sin x = \frac{1}{2}")
    assert parsed is not None
    k = sp.Symbol("k", integer=True)
    dummy = SolutionStep(
        step_number=1,
        formal_khmer_prefix="",
        formal_latex="",
        explanation_km="",
        explanation_en="",
    )
    # Wrong angle pi/3 instead of pi/6
    bad_family = TrigEqDraft(
        steps=[dummy],
        k_symbol=k,
        families=[sp.pi / 3 + 2 * k * sp.pi],
        no_solution=False,
        final_answer_latex=r"x = \frac{\pi}{3} + 2k\pi",
    )
    assert verify_trig_eq_solution(parsed, bad_family) is False

    # False no_solution claim on a solvable equation
    bad_empty = TrigEqDraft(
        steps=[dummy],
        k_symbol=k,
        families=[],
        no_solution=True,
        final_answer_latex=r"S = \emptyset",
    )
    assert verify_trig_eq_solution(parsed, bad_empty) is False
