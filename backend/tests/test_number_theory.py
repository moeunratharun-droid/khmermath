r"""
Unit & API Tests for KhmerMath Number Theory Solver (Topic #23 — MoEYS Grades 7–8).

Covers:
  1. Prime Factorization (`factor(n)`, `prime(n)`) — composite numbers, prime powers, primes
  2. GCD (`gcd`, `\gcd`, `PGCD`) — 2 arguments, 3 arguments, coprime numbers
  3. LCM (`lcm`, `\operatorname{lcm}`, `\text{lcm}`, `PPCM`) — 2 arguments, 3 arguments
  4. SymPy Verifier tampering rejection & unsupported inputs (0, negative, decimal, non-int)
"""

from app.api.solve import solve_problem
from app.core.models import SolveRequest
from app.core.parser import parse_number_theory_latex
from app.core.router import route_and_solve
from app.core.verifier import verify_number_theory_solution
from app.solvers.base import NumberTheoryDraft
from app.solvers.number_theory.nt_solver import NumberTheorySolver


# ---------------------------------------------------------------------------
# 1. Prime Factorization (បំបែកជាផលគុណកត្តាបឋម)
# ---------------------------------------------------------------------------

def test_nt_factor_360() -> None:
    res = route_and_solve(r"factor(360)")
    assert res.status == "solved"
    assert res.domain == "number_theory"
    assert res.final_answer_latex is not None
    assert r"2^{3} \times 3^{2} \times 5" in res.final_answer_latex
    assert all(s.explanation_km and s.explanation_en for s in res.steps)


def test_nt_prime_keyword_72() -> None:
    res = route_and_solve(r"prime(72)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"2^{3} \times 3^{2}" in res.final_answer_latex


def test_nt_factor_power_of_two() -> None:
    res = route_and_solve(r"factor(64)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "2^{6}" in res.final_answer_latex


def test_nt_factor_already_prime_17() -> None:
    res = route_and_solve(r"factor(17)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "17" in res.final_answer_latex
    assert "ចំនួនបឋម" in res.final_answer_latex


def test_nt_prime_already_prime_2() -> None:
    res = route_and_solve(r"prime(2)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "ចំនួនបឋម" in res.final_answer_latex


def test_nt_factor_large_composite() -> None:
    res = route_and_solve(r"factor(2520)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"2^{3} \times 3^{2} \times 5 \times 7" in res.final_answer_latex


def test_nt_factor_latex_text_wrapper() -> None:
    res = route_and_solve(r"\text{factor}\left(84\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"2^{2} \times 3 \times 7" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 2. GCD (តួចែករួមធំបំផុត — ត.រ.ធ / PGCD)
# ---------------------------------------------------------------------------

def test_nt_gcd_48_36() -> None:
    res = route_and_solve(r"gcd(48, 36)")
    assert res.status == "solved"
    assert res.domain == "number_theory"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 12")


def test_nt_gcd_latex_command() -> None:
    res = route_and_solve(r"\gcd\left(60, 45\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 15")


def test_nt_pgcd_french_khmer_alias() -> None:
    res = route_and_solve(r"PGCD(54, 72)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 18")


def test_nt_gcd_three_numbers() -> None:
    res = route_and_solve(r"gcd(24, 36, 60)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 12")


def test_nt_gcd_coprime_numbers() -> None:
    res = route_and_solve(r"gcd(14, 15)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "= 1" in res.final_answer_latex
    assert "ចំនួនបឋមនឹងគ្នា" in res.final_answer_latex


def test_nt_gcd_with_one() -> None:
    res = route_and_solve(r"gcd(1, 25)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "= 1" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 3. LCM (ពហុគុណរួមតូចបំផុត — ព.រ.ត / PPCM)
# ---------------------------------------------------------------------------

def test_nt_lcm_12_18() -> None:
    res = route_and_solve(r"lcm(12, 18)")
    assert res.status == "solved"
    assert res.domain == "number_theory"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 36")


def test_nt_lcm_three_numbers() -> None:
    res = route_and_solve(r"lcm(12, 18, 24)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 72")


def test_nt_lcm_operatorname() -> None:
    res = route_and_solve(r"\operatorname{lcm}(15, 20)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 60")


def test_nt_lcm_text_wrapper() -> None:
    res = route_and_solve(r"\text{lcm}\left(8, 12\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 24")


def test_nt_ppcm_alias() -> None:
    res = route_and_solve(r"PPCM(9, 12)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 36")


def test_nt_lcm_coprime_numbers() -> None:
    res = route_and_solve(r"lcm(7, 11)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 77")


# ---------------------------------------------------------------------------
# 4. SymPy Verifier Rejection & Unsupported Inputs
# ---------------------------------------------------------------------------

def test_nt_verifier_rejects_wrong_gcd() -> None:
    parsed = parse_number_theory_latex(r"gcd(48, 36)")
    assert parsed is not None
    draft = NumberTheorySolver().try_solve(parsed)
    assert draft is not None
    assert verify_number_theory_solution(parsed, draft) is True

    bad_draft = NumberTheoryDraft(
        steps=draft.steps,
        op="gcd",
        args=draft.args,
        result_value=6,  # true GCD is 12
        prime_factors={2: 1, 3: 1},
        final_answer_latex=r"\gcd(48, 36) = 6",
    )
    assert verify_number_theory_solution(parsed, bad_draft) is False


def test_nt_unsupported_zero_argument() -> None:
    res = route_and_solve(r"gcd(0, 12)")
    assert res.status == "unsupported"
    assert res.domain == "number_theory"


def test_nt_unsupported_negative_argument() -> None:
    res = route_and_solve(r"gcd(-12, 18)")
    assert res.status == "unsupported"
    assert res.domain == "number_theory"


def test_nt_unsupported_decimal_argument() -> None:
    res = route_and_solve(r"lcm(4.5, 6)")
    assert res.status == "unsupported"
    assert res.domain == "number_theory"


def test_nt_unsupported_factor_one() -> None:
    res = route_and_solve(r"factor(1)")
    assert res.status == "unsupported"
    assert res.domain == "number_theory"


def test_api_solve_number_theory_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"\gcd(48, 36)"))
    assert res.status == "solved"
    assert res.domain == "number_theory"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 12")
