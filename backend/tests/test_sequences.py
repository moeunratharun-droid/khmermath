"""
Unit & Regression Tests for Module 3 (Batch 4) — Sequences & Finite Sums (MoEYS Grade 11–12)
"""

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import parse_sequence_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_sequence_solution
from app.solvers.base import SequenceDraft


# ---------------------------------------------------------------------------
# 1. Finite Sigma Sums
# ---------------------------------------------------------------------------

def test_sigma_constant_from_one():
    res = route_and_solve(r"\sum_{k=1}^{5} 3")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "15"


def test_sigma_constant_shifted_bounds():
    res = route_and_solve(r"\sum_{k=2}^{6} 4")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "20"


def test_sigma_linear_k_sum():
    res = route_and_solve(r"\sum_{k=1}^{10} k")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "55"


def test_sigma_linear_affine():
    res = route_and_solve(r"\sum_{k=1}^{5} (2k + 1)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "35"


def test_sigma_linear_shifted_lower_bound():
    res = route_and_solve(r"\sum_{k=3}^{8} (2k - 1)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "60"


def test_sigma_squares_from_one():
    res = route_and_solve(r"\sum_{k=1}^{5} k^2")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "55"


def test_sigma_quadratic_in_n():
    res = route_and_solve(r"\sum_{n=1}^{4} (n^2 + n)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "40"


def test_sigma_squares_shifted_bounds():
    res = route_and_solve(r"\sum_{k=3}^{6} k^2")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "86"


def test_sigma_index_i_does_not_misroute_to_complex():
    res = route_and_solve(r"\sum_{i=1}^{4} i^2")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "30"


def test_sigma_geometric_from_zero():
    res = route_and_solve(r"\sum_{k=0}^{4} 2^k")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "31"


def test_sigma_geometric_scaled():
    res = route_and_solve(r"\sum_{k=1}^{4} 3 \cdot 2^{k-1}")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "45"


def test_sigma_geometric_fraction_ratio():
    res = route_and_solve(r"\sum_{k=0}^{3} \left(\frac{1}{2}\right)^k")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == r"\frac{15}{8}"


def test_sigma_small_general_harmonic_expansion():
    res = route_and_solve(r"\sum_{k=1}^{4} \frac{1}{k}")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == r"\frac{25}{12}"
    assert res.steps[0].formal_khmer_prefix == "គេបាន"
    assert r"\frac{1}{2}" in res.steps[0].formal_latex


def test_sigma_small_general_cubes_expansion():
    res = route_and_solve(r"\sum_{k=1}^{4} k^3")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "100"


# ---------------------------------------------------------------------------
# 2. Arithmetic Sequences
# ---------------------------------------------------------------------------

def test_arith_func_form():
    res = route_and_solve(r"arith(2, 3, 10)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert "u_{10} = 29" in (res.final_answer_latex or "")
    assert "S_{10} = 155" in (res.final_answer_latex or "")


def test_arith_moeys_find_un():
    res = route_and_solve(r"u_1 = 2, d = 3, u_{10}")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "u_{10} = 29"


def test_arith_moeys_find_sn():
    res = route_and_solve(r"u_1 = 2, d = 3, S_{10}")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "S_{10} = 155"


def test_arith_negative_difference():
    res = route_and_solve(r"u_1 = 10, d = -2, u_6")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "u_{6} = 0"


def test_arith_fractional_terms():
    res = route_and_solve(r"u_1 = \frac{1}{2}, d = \frac{1}{2}, S_4")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "S_{4} = 5"


# ---------------------------------------------------------------------------
# 3. Geometric Sequences
# ---------------------------------------------------------------------------

def test_geom_func_form():
    res = route_and_solve(r"geom(3, 2, 5)")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert "u_{5} = 48" in (res.final_answer_latex or "")
    assert "S_{5} = 93" in (res.final_answer_latex or "")


def test_geom_moeys_find_un():
    res = route_and_solve(r"u_1 = 3, q = 2, u_5")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "u_{5} = 48"


def test_geom_moeys_find_sn():
    res = route_and_solve(r"u_1 = 3, q = 2, S_5")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "S_{5} = 93"


def test_geom_special_case_q_equals_one():
    res = route_and_solve(r"u_1 = 5, q = 1, S_6")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "S_{6} = 30"


def test_geom_fractional_ratio():
    res = route_and_solve(r"u_1 = 8, q = \frac{1}{2}, u_4")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "u_{4} = 1"


def test_geom_negative_ratio():
    res = route_and_solve(r"u_1 = 2, q = -2, S_4")
    assert res.status == "solved"
    assert res.domain == "sequences"
    assert res.final_answer_latex == "S_{4} = -10"


# ---------------------------------------------------------------------------
# 4. Unsupported Edge Cases, Routing Regression & Tampering Guards
# ---------------------------------------------------------------------------

def test_infinite_sigma_sum_unsupported():
    res = route_and_solve(r"\sum_{k=1}^{\infty} \frac{1}{k^2}")
    assert res.status == "unsupported"
    assert res.domain == "sequences"


def test_reversed_sigma_bounds_unsupported():
    res = route_and_solve(r"\sum_{k=5}^{2} k")
    assert res.status == "unsupported"
    assert res.domain == "sequences"


def test_system_2x2_never_misroutes_to_sequences():
    res = route_and_solve("2x + 3y = 5, x - y = 1")
    assert res.status == "solved"
    assert res.domain == "equations"


def test_sympy_verifier_blocks_tampered_sequence_draft():
    dummy = SolutionStep(
        step_number=1,
        formal_khmer_prefix="",
        formal_latex="",
        explanation_km="",
        explanation_en="",
    )
    parsed_sigma = parse_sequence_latex(r"\sum_{k=1}^{10} k")
    assert parsed_sigma is not None
    bad_sigma = SequenceDraft(
        steps=[dummy],
        kind="sigma",
        sigma_value=sp.Integer(54),  # Wrong! True value is 55
        un_value=None,
        sn_value=None,
        final_answer_latex="54",
    )
    assert verify_sequence_solution(parsed_sigma, bad_sigma) is False

    parsed_geom = parse_sequence_latex(r"geom(3, 2, 5)")
    assert parsed_geom is not None
    bad_geom = SequenceDraft(
        steps=[dummy],
        kind="geom",
        sigma_value=None,
        un_value=sp.Integer(48),
        sn_value=sp.Integer(90),  # Wrong! True S_5 is 93
        final_answer_latex="u_5 = 48, S_5 = 90",
    )
    assert verify_sequence_solution(parsed_geom, bad_geom) is False
