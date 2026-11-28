r"""
Unit & API Tests for KhmerMath Arithmetic & Numeric Expressions (Topic #3).

Covers:
  - Basic operations (+, -, \times, \cdot, \div)
  - Trailing `=` stripping (`5 + 3 =`, `12 \div 4 =`)
  - Exact decimal arithmetic (`0.1 + 0.2 = 0.3`, `2.5 \times 4 = 10`)
  - Negative numbers & parentheses
  - PEMDAS order of operations (`2 + 3 \times 4`, `(10 - 4) \div 2 + 5`)
  - Exponents & square roots (`2^3`, `\sqrt{16}`, `\sqrt{8} + \sqrt{18}`)
  - Fractions (`\frac{1}{2} + \frac{1}{3}`, terminating & repeating decimal output)
  - Division by zero clean Khmer/English message (`5 \div 0`, `\frac{4}{3 - 3}`)
  - SymPy oracle verifier rejection of tampered steps & API endpoint integration

Run from `backend/`:
    pytest
"""

import sympy as sp

from app.api.solve import solve_problem
from app.core.models import SolutionStep, SolveRequest
from app.core.router import route_and_solve
from app.core.verifier import verify_arithmetic_solution
from app.solvers.base import ArithmeticDraft, ArithmeticDraftStep


# ---------------------------------------------------------------------------
# 1. Basic Operations (+, -, ×, ÷) & Trailing `=`
# ---------------------------------------------------------------------------

def test_basic_addition() -> None:
    res = route_and_solve("5 + 3")
    assert res.status == "solved"
    assert res.domain == "arithmetic"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")


def test_basic_subtraction() -> None:
    res = route_and_solve("15 - 9")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 6")


def test_basic_multiplication_times() -> None:
    res = route_and_solve(r"12 \times 4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 48")


def test_basic_multiplication_cdot() -> None:
    res = route_and_solve(r"7 \cdot 6")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 42")


def test_basic_division_exact_integer() -> None:
    res = route_and_solve(r"12 \div 4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_trailing_equals_addition() -> None:
    res = route_and_solve("5 + 3 =")
    assert res.status == "solved"
    assert res.domain == "arithmetic"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")


def test_trailing_equals_division() -> None:
    res = route_and_solve(r"12 \div 4 =")
    assert res.status == "solved"
    assert res.domain == "arithmetic"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 3")


def test_trailing_equals_pemdas() -> None:
    res = route_and_solve(r"(10 - 4) \div 2 + 5 =")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")


# ---------------------------------------------------------------------------
# 2. PEMDAS Order of Operations
# ---------------------------------------------------------------------------

def test_pemdas_mul_before_add() -> None:
    res = route_and_solve(r"2 + 3 \times 4")
    assert res.status == "solved"
    assert len(res.steps) == 3  # original, 2 + 12, 14
    assert "2 + 12" in res.steps[1].formal_latex
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 14")


def test_pemdas_parentheses_div_add() -> None:
    res = route_and_solve(r"(10 - 4) \div 2 + 5")
    assert res.status == "solved"
    assert len(res.steps) >= 3
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 8")


def test_pemdas_mathlive_left_right_parens() -> None:
    res = route_and_solve(r"\left(8 + 2\right) \times \left(6 - 1\right)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 50")


def test_pemdas_power_mul_add() -> None:
    res = route_and_solve(r"2^3 + 3 \times 4")
    assert res.status == "solved"
    assert len(res.steps) >= 3
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 20")


def test_pemdas_implicit_multiplication_with_parens() -> None:
    res = route_and_solve(r"3(4 + 2) - 5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 13")


# ---------------------------------------------------------------------------
# 3. Decimals & Negative Numbers
# ---------------------------------------------------------------------------

def test_decimals_exact_no_float_drift() -> None:
    """0.1 + 0.2 must evaluate cleanly to 3/10 = 0.3 without float inaccuracy."""
    res = route_and_solve("0.1 + 0.2")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert "0.3" in res.final_answer_latex


def test_decimals_multiplication_to_integer() -> None:
    res = route_and_solve(r"2.5 \times 4")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 10")


def test_negative_numbers() -> None:
    res = route_and_solve(r"-5 + 3 \times (-2)")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -11")


def test_negative_subtraction() -> None:
    res = route_and_solve("4 - 10")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= -6")


# ---------------------------------------------------------------------------
# 4. Fractions, Exponents & Square Roots
# ---------------------------------------------------------------------------

def test_fraction_addition_common_denominator() -> None:
    res = route_and_solve(r"\frac{1}{2} + \frac{1}{3}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{5}{6}" in res.final_answer_latex
    assert "0.8333" in res.final_answer_latex
    assert any(r"\frac{3 + 2}{6}" in s.formal_latex for s in res.steps)


def test_division_terminating_decimal() -> None:
    res = route_and_solve(r"7 \div 2")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"\frac{7}{2} = 3.5" in res.final_answer_latex


def test_fraction_subtraction_simplifies_to_integer() -> None:
    res = route_and_solve(r"\frac{5}{2} - \frac{1}{2}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 2")


def test_exponent_power() -> None:
    res = route_and_solve("2^5")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 32")


def test_sqrt_perfect_square() -> None:
    res = route_and_solve(r"\sqrt{16}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 4")


def test_sqrt_sum_simplification() -> None:
    res = route_and_solve(r"\sqrt{8} + \sqrt{18}")
    assert res.status == "solved"
    assert res.final_answer_latex is not None
    assert r"5 \sqrt{2}" in res.final_answer_latex
    assert "7.0711" in res.final_answer_latex


# ---------------------------------------------------------------------------
# 5. Division by Zero, SymPy Verifier & Endpoint Integration
# ---------------------------------------------------------------------------

def test_division_by_zero_direct() -> None:
    res = route_and_solve(r"5 \div 0")
    assert res.status == "unsupported"
    assert res.domain == "arithmetic"
    assert res.unsupported_reason_km == "មិនកំណត់ — មិនអាចចែកនឹង 0 បានទេ"
    assert res.unsupported_reason_en == "Undefined — cannot divide by 0"


def test_division_by_zero_in_fraction_expression() -> None:
    res = route_and_solve(r"\frac{4}{3 - 3}")
    assert res.status == "unsupported"
    assert res.domain == "arithmetic"
    assert res.unsupported_reason_km == "មិនកំណត់ — មិនអាចចែកនឹង 0 បានទេ"


def test_verifier_rejects_wrong_arithmetic_step() -> None:
    bad_draft = ArithmeticDraft(
        steps=[
            ArithmeticDraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_latex="2 + 3 \\times 4",
                    explanation_km="t",
                    explanation_en="t",
                ),
                sympy_expr=sp.Integer(20),  # wrong PEMDAS: (2+3)*4 = 20 instead of 14
            )
        ],
        original_sympy_expr=sp.Integer(2) + sp.Integer(3) * sp.Integer(4),
        final_sympy_expr=sp.Integer(20),
        final_answer_latex="2 + 3 \\times 4 = 20",
    )
    assert verify_arithmetic_solution(bad_draft) is False


def test_api_solve_arithmetic_endpoint() -> None:
    res = solve_problem(SolveRequest(latex=r"2 + 3 \times 4 ="))
    assert res.status == "solved"
    assert res.domain == "arithmetic"
    assert res.final_answer_latex is not None
    assert res.final_answer_latex.endswith("= 14")
    assert all(s.explanation_km and s.explanation_en for s in res.steps)
