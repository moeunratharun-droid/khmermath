"""
Unit & Regression Tests for Module 1 (Batch 4) — Combinatorics (MoEYS Grade 11–12 & BacII)
"""

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import is_combinatorics_latex, parse_combinatorics_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_combinatorics_solution
from app.solvers.base import CombinatoricsDraft


# ---------------------------------------------------------------------------
# 1. Factorials & Factorial Ratios
# ---------------------------------------------------------------------------

def test_factorial_zero():
    res = route_and_solve(r"0!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "1"


def test_factorial_one():
    res = route_and_solve(r"1!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "1"


def test_factorial_five():
    res = route_and_solve(r"5!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "120"


def test_factorial_seven():
    res = route_and_solve(r"7!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "5040"


def test_factorial_parenthesized_diff():
    res = route_and_solve(r"(5 - 2)!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "6"


def test_factorial_ratio_cancel_larger_num():
    res = route_and_solve(r"\frac{8!}{6!}")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "56"
    assert any(r"8 \cdot 7" in s.formal_latex for s in res.steps)


def test_factorial_ratio_cancel_larger_den():
    res = route_and_solve(r"\frac{5!}{7!}")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == r"\frac{1}{42}"


def test_factorial_ratio_equal():
    res = route_and_solve(r"\frac{6!}{6!}")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "1"


def test_factorial_sum():
    res = route_and_solve(r"5! + 3!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "126"


def test_factorial_difference():
    res = route_and_solve(r"6! - 4!")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "696"


# ---------------------------------------------------------------------------
# 2. Arrangements / Permutations (A_n^k, P(n, k))
# ---------------------------------------------------------------------------

def test_arrangement_moeys_notation():
    res = route_and_solve(r"A_5^2")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "20"


def test_arrangement_braced_notation():
    res = route_and_solve(r"A_{6}^{3}")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "120"


def test_arrangement_p_func_notation():
    res = route_and_solve(r"P(6, 2)")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "30"


def test_arrangement_k_zero():
    res = route_and_solve(r"A_5^0")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "1"


def test_arrangement_k_equals_n():
    res = route_and_solve(r"A_4^4")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "24"


# ---------------------------------------------------------------------------
# 3. Combinations (C_n^k, \binom{n}{k})
# ---------------------------------------------------------------------------

def test_combination_moeys_notation():
    res = route_and_solve(r"C_6^2")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "15"


def test_combination_binom_notation():
    res = route_and_solve(r"\binom{7}{3}")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "35"


def test_combination_func_notation():
    res = route_and_solve(r"C(8, 2)")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "28"


def test_combination_edge_zero_and_n():
    r0 = route_and_solve(r"C_5^0")
    rn = route_and_solve(r"C_{5}^{5}")
    assert r0.status == "solved" and r0.final_answer_latex == "1"
    assert rn.status == "solved" and rn.final_answer_latex == "1"


def test_compound_comb_expression():
    res = route_and_solve(r"C_5^2 + A_4^2")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "22"


# ---------------------------------------------------------------------------
# 4. Combinatorial Equations in n (Classic BacII)
# ---------------------------------------------------------------------------

def test_comb_equation_c_n_2():
    res = route_and_solve(r"C_n^2 = 15")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 6"
    assert any(r"\mathbb{N}" in s.formal_latex for s in res.steps)


def test_comb_equation_a_n_2():
    res = route_and_solve(r"A_n^2 = 20")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 5"


def test_comb_equation_a_n_3():
    res = route_and_solve(r"A_n^3 = 60")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 5"


def test_comb_equation_binom():
    res = route_and_solve(r"\binom{n}{2} = 10")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 5"


def test_comb_equation_factorial_ratio():
    res = route_and_solve(r"\frac{n!}{(n-2)!} = 30")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 6"


def test_comb_equation_sum_of_c_and_a():
    res = route_and_solve(r"C_n^2 + A_n^2 = 30")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == "n = 5"


def test_comb_equation_no_integer_solution():
    res = route_and_solve(r"C_n^2 = 7")
    assert res.status == "solved"
    assert res.domain == "combinatorics"
    assert res.final_answer_latex == r"S = \emptyset"


# ---------------------------------------------------------------------------
# 5. Invalid Inputs, Routing Safety & SymPy Oracle Tampering Guards
# ---------------------------------------------------------------------------

def test_invalid_k_greater_than_n_unsupported():
    assert route_and_solve(r"C_3^5").status == "unsupported"
    assert route_and_solve(r"A_2^5").status == "unsupported"


def test_not_equals_does_not_trigger_combinatorics():
    assert is_combinatorics_latex("x != 5") is False


def test_sympy_verifier_blocks_tampered_combinatorics_draft():
    parsed_num = parse_combinatorics_latex(r"C_6^2")
    assert parsed_num is not None
    dummy_step = SolutionStep(
        step_number=1,
        formal_khmer_prefix="",
        formal_latex="14",
        explanation_km="",
        explanation_en="",
    )
    bad_num = CombinatoricsDraft(
        steps=[dummy_step],
        kind="numeric",
        numeric_value=sp.Integer(14),  # Wrong! True value is 15
        accepted_roots=None,
        final_answer_latex="14",
    )
    assert verify_combinatorics_solution(parsed_num, bad_num) is False

    parsed_eq = parse_combinatorics_latex(r"C_n^2 = 15")
    assert parsed_eq is not None
    bad_eq_neg = CombinatoricsDraft(
        steps=[dummy_step],
        kind="equation",
        numeric_value=None,
        accepted_roots=[-5, 6],  # Negative root must be rejected!
        final_answer_latex="n = -5, 6",
    )
    assert verify_combinatorics_solution(parsed_eq, bad_eq_neg) is False
