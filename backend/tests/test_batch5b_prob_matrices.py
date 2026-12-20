r"""
Batch 5B Test Suite — Formula Probability (`probability`) & Matrix Algebra (`matrices`)

Covers:
  1. Formula Probability (`domain == "probability"`):
     - Combinatorial / hypergeometric ratios (`C_n^k`, `\binom{n}{k}`, `A_n^k`, `n!`)
     - Complement (`P(\bar{A})`, `P(\overline{A})`, decimal inputs)
     - Union & Intersection (`P(A \cup B)`, `P(A \cap B)`)
     - Conditional & Product Rule (`P(A|B)`, `P(A \mid B)`, explicit `លក្ខខណ្ឌ` step)
     - Total Probability & Bayes' Theorem (`P(B)`, `P(A|B)`, `P(\bar{A}|B)`)
     - Binomial Distribution (`X \sim B(n, p)` exact, cumulative, at-least-one shortcut, decimals)
     - Domain/range rejections & SymPy verifier tamper detection
  2. Matrix Algebra (`domain == "matrices"`):
     - Arithmetic (`A + B`, `A - B`, `kA`, `A \cdot B`, `A^T`, named & inline `pmatrix`/`bmatrix`)
     - Determinants (2x2 & 3x3 via `\det` and `vmatrix`, rational entries, zero determinant)
     - Matrix Inverse (2x2 & 3x3 exact rationals, singular `\det(A) = 0`)
     - Matrix Equation `AX = B` (2x2x1, 2x2x2, 3x3x1, singular `\det(A) = 0`)
     - Dimension/shape rejections & SymPy verifier tamper detection
  3. Security, Router Non-Interference, MoEYS `អត្រាកំណែ` Style, and FastAPI `/api/solve` integration.
"""

from __future__ import annotations

import re
import time

import pytest
import sympy as sp
from fastapi.testclient import TestClient

from app.core.router import route_and_solve
from app.core.verifier import verify_matrix_solution, verify_probability_solution
from app.main import app
from app.solvers.matrices.matrix_solver import MatricesSolver, parse_matrices_latex
from app.solvers.probability.prob_solver import (
    ProbabilitySolver,
    is_probability_latex,
    parse_probability_latex,
)
from app.templates.khmer_phrases import MOEYS_CONNECTORS

client = TestClient(app)

_RAW_FLOAT_RE = re.compile(r"\d+\.\d+")


# ===========================================================================
# 1. FORMULA PROBABILITY (`domain == "probability"`)
# ===========================================================================

@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (r"P(A) = \frac{C_5^2 \cdot C_3^1}{C_8^3}", r"P(A) = \frac{15}{28}"),
        (r"P(A) = \frac{\binom{5}{2} \cdot \binom{3}{1}}{\binom{8}{3}}", r"P(A) = \frac{15}{28}"),
        (r"P(E) = \frac{A_5^2}{A_6^2}", r"P(E) = \frac{2}{3}"),
        (r"P(B) = \frac{3! \cdot 2!}{5!}", r"P(B) = \frac{1}{10}"),
        (r"P(A) = \frac{C_4^2 + C_3^2}{C_7^2}", r"P(A) = \frac{3}{7}"),
    ],
)
def test_probability_combinatorial_ratios(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex or "")


def test_probability_combinatorial_steps_mention_nA_and_nOmega() -> None:
    res = route_and_solve(r"P(A) = \frac{C_5^2 \cdot C_3^1}{C_8^3}")
    assert res.status == "solved"
    assert res.domain == "probability"
    joined = " ".join(s.formal_latex for s in res.steps)
    assert "n(A)" in joined
    assert r"n(\Omega)" in joined
    assert r"\frac{n(A)}{n(\Omega)}" in joined


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (r"P(A) = \frac{1}{3}, P(\bar{A})", r"P(\bar{A}) = \frac{2}{3}"),
        (r"P(A) = \frac{2}{5}, P(\overline{A})", r"P(\bar{A}) = \frac{3}{5}"),
        (r"P(A) = 0.25, P(\bar{A})", r"P(\bar{A}) = \frac{3}{4}"),
        (r"P(\bar{A}) = \frac{1}{4}, P(A)", r"P(A) = \frac{3}{4}"),
    ],
)
def test_probability_complement(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex or "")


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (
            r"P(A) = \frac{1}{2}, P(B) = \frac{1}{3}, P(A \cap B) = \frac{1}{6}, P(A \cup B)",
            r"P(A \cup B) = \frac{2}{3}",
        ),
        (
            r"P(A) = 0.4, P(B) = 0.5, P(A \cap B) = 0.2, P(A \cup B)",
            r"P(A \cup B) = \frac{7}{10}",
        ),
        (
            r"P(A) = \frac{1}{2}, P(B) = \frac{2}{5}, P(A \cup B) = \frac{7}{10}, P(A \cap B)",
            r"P(A \cap B) = \frac{1}{5}",
        ),
        (
            r"P(A) = \frac{3}{5}, P(B) = \frac{1}{2}, P(A \cup B) = \frac{4}{5}, P(A \cap B)",
            r"P(A \cap B) = \frac{3}{10}",
        ),
    ],
)
def test_probability_union_and_intersection(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (r"P(A \cap B) = \frac{1}{6}, P(B) = \frac{1}{2}, P(A|B)", r"P(A \mid B) = \frac{1}{3}"),
        (r"P(A \cap B) = \frac{3}{10}, P(B) = \frac{3}{5}, P(A \mid B)", r"P(A \mid B) = \frac{1}{2}"),
        (r"P(B) = \frac{3}{4}, P(A|B) = \frac{2}{3}, P(A \cap B)", r"P(A \cap B) = \frac{1}{2}"),
        (r"P(A) = \frac{2}{5}, P(B \mid A) = \frac{1}{2}, P(A \cap B)", r"P(A \cap B) = \frac{1}{5}"),
    ],
)
def test_probability_conditional_and_product_rule(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final


@pytest.mark.parametrize(
    "expr",
    [
        r"P(A \cap B) = \frac{1}{6}, P(B) = \frac{1}{2}, P(A|B)",
        r"P(A \cap B) = \frac{3}{10}, P(B) = \frac{3}{5}, P(A \mid B)",
    ],
)
def test_probability_conditional_has_explicit_condition_step(expr: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved"
    assert res.domain == "probability"
    cond_steps = [s for s in res.steps if s.connector_km == "លក្ខខណ្ឌ"]
    assert len(cond_steps) >= 1
    assert "P(B)" in cond_steps[0].formal_latex
    assert "> 0" in cond_steps[0].formal_latex


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (
            r"P(A) = \frac{1}{3}, P(B|A) = \frac{1}{2}, P(B|\bar{A}) = \frac{1}{4}, P(B)",
            r"P(B) = \frac{1}{3}",
        ),
        (
            r"P(A) = \frac{1}{3}, P(B|A) = \frac{1}{2}, P(B|\bar{A}) = \frac{1}{4}, P(A|B)",
            r"P(A \mid B) = \frac{1}{2}",
        ),
        (
            r"P(A) = 0.4, P(B|A) = 0.5, P(B|\bar{A}) = 0.25, P(\bar{A}|B)",
            r"P(\bar{A} \mid B) = \frac{3}{7}",
        ),
    ],
)
def test_probability_total_and_bayes(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final


def test_probability_bayes_includes_condition_step() -> None:
    res = route_and_solve(
        r"P(A) = \frac{1}{3}, P(B|A) = \frac{1}{2}, P(B|\bar{A}) = \frac{1}{4}, P(A|B)"
    )
    assert res.status == "solved"
    cond_steps = [s for s in res.steps if s.connector_km == "លក្ខខណ្ឌ"]
    assert len(cond_steps) == 1
    assert "P(B)" in cond_steps[0].formal_latex
    assert "> 0" in cond_steps[0].formal_latex


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        (r"X \sim B(5, \frac{1}{3}), P(X = 2)", r"P(X = 2) = \frac{80}{243}"),
        (r"X \sim B(4, \frac{1}{2}), P(X = 0)", r"P(X = 0) = \frac{1}{16}"),
        (r"X \sim B(4, \frac{1}{2}), P(X \le 2)", r"P(X \le 2) = \frac{11}{16}"),
        (r"X \sim B(4, \frac{1}{2}), P(X < 2)", r"P(X < 2) = \frac{5}{16}"),
        (r"X \sim B(5, \frac{1}{3}), P(X \ge 1)", r"P(X \ge 1) = \frac{211}{243}"),
        (r"X \sim B(3, \frac{1}{2}), P(X > 0)", r"P(X > 0) = \frac{7}{8}"),
        (r"X \sim B(3, 0.2), P(X = 1)", r"P(X = 1) = \frac{48}{125}"),
    ],
)
def test_probability_binomial(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == expected_final
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex or "")


def test_probability_binomial_at_least_one_uses_complement_step() -> None:
    res = route_and_solve(r"X \sim B(5, \frac{1}{3}), P(X \ge 1)")
    assert res.status == "solved"
    assert res.domain == "probability"
    joined = " ".join(s.formal_latex for s in res.steps)
    assert "1 - P(X = 0)" in joined


@pytest.mark.parametrize(
    "invalid_expr",
    [
        # p > 1
        r"P(A) = \frac{3}{2}, P(\bar{A})",
        # p < 0
        r"P(A) = -0.2, P(\bar{A})",
        # P(A \cap B) > min(P(A), P(B))
        r"P(A) = \frac{1}{3}, P(B) = \frac{1}{2}, P(A \cap B) = \frac{2}{5}, P(A \cup B)",
        # Computed P(A \cup B) > 1
        r"P(A) = \frac{4}{5}, P(B) = \frac{3}{5}, P(A \cap B) = \frac{1}{5}, P(A \cup B)",
        # Given P(A \cup B) > 1
        r"P(A) = \frac{1}{2}, P(B) = \frac{1}{2}, P(A \cup B) = \frac{6}{5}, P(A \cap B)",
        # P(B) = 0 in P(A|B)
        r"P(A \cap B) = 0, P(B) = 0, P(A|B)",
        # Binomial k > n
        r"X \sim B(5, \frac{1}{3}), P(X = 6)",
        # Binomial k < 0
        r"X \sim B(5, \frac{1}{3}), P(X = -1)",
        # Binomial n = 0
        r"X \sim B(0, \frac{1}{2}), P(X = 0)",
        # Combinatorial k > n
        r"P(A) = \frac{C_3^5}{C_8^3}",
        # Combinatorial ratio > 1
        r"P(A) = \frac{C_8^3}{C_5^2}",
    ],
)
def test_probability_invalid_inputs_rejected_cleanly(invalid_expr: str) -> None:
    res = route_and_solve(invalid_expr)
    assert res.status == "unsupported", f"Expected unsupported for {invalid_expr}"
    assert res.domain == "probability"
    assert res.unsupported_reason_km is not None and len(res.unsupported_reason_km.strip()) > 0
    assert res.unsupported_reason_en is not None and len(res.unsupported_reason_en.strip()) > 0


def test_probability_verifier_rejects_tampered_result() -> None:
    parsed = parse_probability_latex(r"X \sim B(5, \frac{1}{3}), P(X = 2)")
    assert parsed is not None
    draft = ProbabilitySolver().try_solve(parsed)
    assert draft is not None and hasattr(draft, "result_prob")
    assert verify_probability_solution(draft) is True
    draft.result_prob = sp.Rational(1, 2)
    assert verify_probability_solution(draft) is False


# ===========================================================================
# 2. MATRIX ALGEBRA (`domain == "matrices"`)
# ===========================================================================

@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        # 2x2 addition (inline pmatrix)
        (
            r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix} + \begin{pmatrix} 5 & -1 \\ 0 & 2 \end{pmatrix}",
            r"A + B = \begin{pmatrix} 6 & 1 \\ 3 & 6 \end{pmatrix}",
        ),
        # 2x2 addition (inline bmatrix)
        (
            r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix} + \begin{bmatrix} 5 & 6 \\ 7 & 8 \end{bmatrix}",
            r"A + B = \begin{pmatrix} 6 & 8 \\ 10 & 12 \end{pmatrix}",
        ),
        # 3x3 addition
        (
            r"\begin{pmatrix} 1 & 0 & 2 \\ -1 & 3 & 1 \\ 0 & 2 & -2 \end{pmatrix} + \begin{pmatrix} 2 & 1 & -1 \\ 4 & -3 & 2 \\ 1 & 0 & 5 \end{pmatrix}",
            r"A + B = \begin{pmatrix} 3 & 1 & 1 \\ 3 & 0 & 3 \\ 1 & 2 & 3 \end{pmatrix}",
        ),
        # 2x2 subtraction
        (
            r"A = \begin{pmatrix} 4 & 1 \\ -2 & 5 \end{pmatrix}, B = \begin{pmatrix} 1 & 3 \\ -4 & 2 \end{pmatrix}, A - B",
            r"A - B = \begin{pmatrix} 3 & -2 \\ 2 & 3 \end{pmatrix}",
        ),
        # 3x3 subtraction
        (
            r"\begin{pmatrix} 5 & 2 & 1 \\ 0 & 4 & -1 \\ 3 & 1 & 2 \end{pmatrix} - \begin{pmatrix} 2 & -1 & 1 \\ 3 & 4 & 2 \\ 1 & 5 & -3 \end{pmatrix}",
            r"A - B = \begin{pmatrix} 3 & 3 & 0 \\ -3 & 0 & -3 \\ 2 & -4 & 5 \end{pmatrix}",
        ),
        # Rational scalar multiplication kA (inline)
        (
            r"\frac{1}{2} \begin{pmatrix} 2 & -4 \\ 6 & 1 \end{pmatrix}",
            r"\frac{1}{2}A = \begin{pmatrix} 1 & -2 \\ 3 & \frac{1}{2} \end{pmatrix}",
        ),
        # Scalar multiplication (named)
        (
            r"A = \begin{pmatrix} 1 & -2 \\ \frac{1}{3} & 4 \end{pmatrix}, -3A",
            r"-3A = \begin{pmatrix} -3 & 6 \\ -1 & -12 \end{pmatrix}",
        ),
        # 2x2 multiplication (named bindings)
        (
            r"A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}, B = \begin{pmatrix} 2 & 0 \\ 1 & -1 \end{pmatrix}, A \cdot B",
            r"A \cdot B = \begin{pmatrix} 4 & -2 \\ 10 & -4 \end{pmatrix}",
        ),
        # 3x3 multiplication
        (
            r"\begin{pmatrix} 1 & 0 & 2 \\ 0 & 1 & -1 \\ 2 & 1 & 0 \end{pmatrix} \cdot \begin{pmatrix} 1 & 2 & 0 \\ 0 & 1 & 1 \\ -1 & 0 & 2 \end{pmatrix}",
            r"A \cdot B = \begin{pmatrix} -1 & 2 & 4 \\ 1 & 1 & -1 \\ 2 & 5 & 1 \end{pmatrix}",
        ),
        # Rectangular 2x3 * 3x2 multiplication
        (
            r"\begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{pmatrix} \cdot \begin{pmatrix} 1 & 0 \\ 2 & -1 \\ 0 & 3 \end{pmatrix}",
            r"A \cdot B = \begin{pmatrix} 5 & 7 \\ 14 & 13 \end{pmatrix}",
        ),
        # Square 2x2 transpose
        (
            r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}^T",
            r"A^T = \begin{pmatrix} 1 & 3 \\ 2 & 4 \end{pmatrix}",
        ),
        # Rectangular 2x3 transpose
        (
            r"A = \begin{bmatrix} 1 & -2 & 3 \\ 4 & 0 & 5 \end{bmatrix}, A^T",
            r"A^T = \begin{pmatrix} 1 & 4 \\ -2 & 0 \\ 3 & 5 \end{pmatrix}",
        ),
    ],
)
def test_matrices_arithmetic_and_transpose(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "matrices"
    assert res.final_answer_latex == expected_final
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex or "")


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        # 2x2 det(A) named
        (r"A = \begin{pmatrix} 3 & 2 \\ 1 & 4 \end{pmatrix}, \det(A)", r"\det(A) = 10"),
        # 2x2 vmatrix
        (r"\begin{vmatrix} 2 & 3 \\ 1 & 4 \end{vmatrix}", r"\det(A) = 5"),
        # 2x2 zero determinant
        (r"\begin{vmatrix} 2 & 4 \\ 1 & 2 \end{vmatrix}", r"\det(A) = 0"),
        # 3x3 det(A) named
        (
            r"A = \begin{pmatrix} 1 & 2 & 3 \\ 0 & 1 & 4 \\ 5 & 6 & 0 \end{pmatrix}, \det(A)",
            r"\det(A) = 1",
        ),
        # 3x3 vmatrix
        (
            r"\begin{vmatrix} 2 & -1 & 0 \\ 1 & 3 & 2 \\ -1 & 0 & 4 \end{vmatrix}",
            r"\det(A) = 30",
        ),
        # 3x3 with rational entries
        (
            r"\det\begin{pmatrix} \frac{1}{2} & 1 & 0 \\ 0 & 2 & 1 \\ 1 & 0 & 3 \end{pmatrix}",
            r"\det(A) = 4",
        ),
        # 3x3 zero determinant (row 3 = row 1 + row 2)
        (
            r"\begin{vmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \\ 5 & 7 & 9 \end{vmatrix}",
            r"\det(A) = 0",
        ),
    ],
)
def test_matrices_determinants(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "matrices"
    assert res.final_answer_latex == expected_final


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        # Exact concrete example (det = 1)
        (
            r"\begin{pmatrix}2 & 1 \\ 5 & 3\end{pmatrix}^{-1}",
            r"A^{-1} = \begin{pmatrix} 3 & -1 \\ -5 & 2 \end{pmatrix}",
        ),
        # 2x2 non-unit determinant (det = -2 -> exact rational fractions)
        (
            r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}^{-1}",
            r"A^{-1} = \begin{pmatrix} -2 & 1 \\ \frac{3}{2} & - \frac{1}{2} \end{pmatrix}",
        ),
        # 3x3 invertible matrix (det = 1)
        (
            r"A = \begin{pmatrix} 1 & 0 & 2 \\ 2 & -1 & 3 \\ 4 & 1 & 8 \end{pmatrix}, A^{-1}",
            r"A^{-1} = \begin{pmatrix} -11 & 2 & 2 \\ -4 & 0 & 1 \\ 6 & -1 & -1 \end{pmatrix}",
        ),
        # 3x3 invertible matrix with non-unit determinant (det = 2)
        (
            r"\begin{pmatrix} 2 & 0 & 0 \\ 1 & 1 & 0 \\ 0 & 1 & 1 \end{pmatrix}^{-1}",
            r"A^{-1} = \begin{pmatrix} \frac{1}{2} & 0 & 0 \\ - \frac{1}{2} & 1 & 0 \\ \frac{1}{2} & -1 & 1 \end{pmatrix}",
        ),
    ],
)
def test_matrices_inverse_invertible(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "matrices"
    assert res.final_answer_latex == expected_final
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex or "")
    # Explicit det(A) != 0 condition step
    assert any(s.connector_km == "លក្ខខណ្ឌ" and r"\neq 0" in s.formal_latex for s in res.steps)


@pytest.mark.parametrize(
    "expr",
    [
        r"\begin{pmatrix} 1 & 2 \\ 2 & 4 \end{pmatrix}^{-1}",
        r"A = \begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \\ 7 & 8 & 9 \end{pmatrix}, A^{-1}",
    ],
)
def test_matrices_inverse_singular_verified_conclusion(expr: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Expected verified singular conclusion for {expr}"
    assert res.domain == "matrices"
    assert res.final_answer_latex is not None
    assert "គ្មានម៉ាទ្រីសច្រាស ព្រោះ" in res.final_answer_latex
    assert r"\det(A) = 0" in res.final_answer_latex


@pytest.mark.parametrize(
    ("expr", "expected_final"),
    [
        # 2x2 with 2x1 RHS
        (
            r"A = \begin{pmatrix} 2 & 1 \\ 5 & 3 \end{pmatrix}, B = \begin{pmatrix} 4 \\ 11 \end{pmatrix}, AX = B",
            r"X = \begin{pmatrix} 1 \\ 2 \end{pmatrix}",
        ),
        # 2x2 with 2x2 RHS
        (
            r"A = \begin{pmatrix} 2 & 1 \\ 5 & 3 \end{pmatrix}, B = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}, AX = B",
            r"X = \begin{pmatrix} 3 & -1 \\ -5 & 2 \end{pmatrix}",
        ),
        # 3x3 with 3x1 RHS
        (
            r"A = \begin{pmatrix} 1 & 0 & 2 \\ 2 & -1 & 3 \\ 4 & 1 & 8 \end{pmatrix}, B = \begin{pmatrix} 5 \\ 7 \\ 21 \end{pmatrix}, AX = B",
            r"X = \begin{pmatrix} 1 \\ 1 \\ 2 \end{pmatrix}",
        ),
    ],
)
def test_matrices_linear_system_ax_eq_b(expr: str, expected_final: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "matrices"
    assert res.final_answer_latex == expected_final


def test_matrices_linear_system_singular_verified_conclusion() -> None:
    expr = r"A = \begin{pmatrix} 1 & 2 \\ 2 & 4 \end{pmatrix}, B = \begin{pmatrix} 3 \\ 6 \end{pmatrix}, AX = B"
    res = route_and_solve(expr)
    assert res.status == "solved"
    assert res.domain == "matrices"
    assert res.final_answer_latex is not None
    assert "គ្មានចម្លើយតែមួយ ព្រោះ" in res.final_answer_latex
    assert r"\det(A) = 0" in res.final_answer_latex


@pytest.mark.parametrize(
    "invalid_expr",
    [
        # Addition dimension mismatch (2x2 + 2x3)
        r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix} + \begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{pmatrix}",
        # Multiplication dimension mismatch (2x2 * 3x2)
        r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix} \cdot \begin{pmatrix} 1 & 2 \\ 3 & 4 \\ 5 & 6 \end{pmatrix}",
        # Non-square determinant
        r"\det\begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{pmatrix}",
        # Non-square inverse
        r"\begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \end{pmatrix}^{-1}",
        # AX = B row mismatch (2x2 A with 3x1 B)
        r"A = \begin{pmatrix} 2 & 1 \\ 5 & 3 \end{pmatrix}, B = \begin{pmatrix} 1 \\ 2 \\ 3 \end{pmatrix}, AX = B",
    ],
)
def test_matrices_invalid_dimensions_rejected_cleanly(invalid_expr: str) -> None:
    res = route_and_solve(invalid_expr)
    assert res.status == "unsupported", f"Expected unsupported for {invalid_expr}"
    assert res.domain == "matrices"
    assert res.unsupported_reason_km is not None and len(res.unsupported_reason_km.strip()) > 0
    assert res.unsupported_reason_en is not None and len(res.unsupported_reason_en.strip()) > 0


def test_matrices_verifier_rejects_tampered_inverse_and_system() -> None:
    parsed_inv = parse_matrices_latex(r"\begin{pmatrix}2 & 1 \\ 5 & 3\end{pmatrix}^{-1}")
    assert parsed_inv is not None
    draft_inv = MatricesSolver().try_solve(parsed_inv)
    assert draft_inv is not None and hasattr(draft_inv, "result_matrix")
    assert verify_matrix_solution(draft_inv) is True
    draft_inv.result_matrix = sp.Matrix([[1, 0], [0, 1]])
    assert verify_matrix_solution(draft_inv) is False

    parsed_sys = parse_matrices_latex(
        r"A = \begin{pmatrix} 2 & 1 \\ 5 & 3 \end{pmatrix}, B = \begin{pmatrix} 4 \\ 11 \end{pmatrix}, AX = B"
    )
    assert parsed_sys is not None
    draft_sys = MatricesSolver().try_solve(parsed_sys)
    assert draft_sys is not None and hasattr(draft_sys, "result_matrix")
    assert verify_matrix_solution(draft_sys) is True
    draft_sys.result_matrix = sp.Matrix([[9], [9]])
    assert verify_matrix_solution(draft_sys) is False


# ===========================================================================
# 3. SECURITY, ROUTER NON-INTERFERENCE & MOEYS STYLE
# ===========================================================================

@pytest.mark.parametrize(
    "malicious",
    [
        r"P(A) = __import__('os').system('echo pwned'), P(\bar{A})",
        r"X \sim B(5, __import__('os').system('echo pwned')), P(X = 2)",
        r"\begin{pmatrix} __import__('os').system('echo pwned') & 1 \\ 0 & 1 \end{pmatrix}^{-1}",
    ],
)
def test_batch5b_rejects_code_injection_strings(malicious: str) -> None:
    res = route_and_solve(malicious)
    assert res.status == "unsupported"


@pytest.mark.parametrize(
    ("expr", "expected_domain"),
    [
        # P(x) = x^2 - 1 MUST route to equations (NOT probability)
        (r"P(x) = x^2 - 1", "equations"),
        # P(5, 2) MUST route to combinatorics (NOT probability)
        (r"P(5, 2)", "combinatorics"),
        # C_5^2 MUST route to combinatorics (NOT probability)
        (r"C_5^2", "combinatorics"),
        # 3D cross product MUST route to vectors_3d (NOT matrices)
        (r"(1, 2, -1) \times (2, 0, 3)", "vectors_3d"),
        # 3D point-to-plane distance MUST route to vectors_3d (NOT matrices)
        (r"d(M(1,-2,3), 2x-y+2z-5=0)", "vectors_3d"),
        # 2x2 linear system with \begin{cases} MUST route to equations (NOT matrices)
        (r"\begin{cases} x + y = 3 \\ x - y = 1 \end{cases}", "equations"),
    ],
)
def test_batch5b_router_non_interference(expr: str, expected_domain: str) -> None:
    res = route_and_solve(expr)
    assert res.domain == expected_domain, (
        f"Expected domain={expected_domain!r} for {expr!r}, got {res.domain!r} (status={res.status})"
    )
    assert res.domain not in ("probability", "matrices")


@pytest.mark.parametrize(
    "expr",
    [
        r"P(A) = \frac{C_5^2 \cdot C_3^1}{C_8^3}",
        r"P(A) = 0.25, P(\bar{A})",
        r"P(A \cap B) = \frac{1}{6}, P(B) = \frac{1}{2}, P(A|B)",
        r"P(A) = \frac{1}{3}, P(B|A) = \frac{1}{2}, P(B|\bar{A}) = \frac{1}{4}, P(A|B)",
        r"X \sim B(5, \frac{1}{3}), P(X = 2)",
        r"X \sim B(3, 0.2), P(X = 1)",
        r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix} + \begin{pmatrix} 5 & -1 \\ 0 & 2 \end{pmatrix}",
        r"\begin{pmatrix}2 & 1 \\ 5 & 3\end{pmatrix}^{-1}",
        r"A = \begin{pmatrix} 2 & 1 \\ 5 & 3 \end{pmatrix}, B = \begin{pmatrix} 4 \\ 11 \end{pmatrix}, AX = B",
    ],
)
def test_batch5b_moeys_style_official_connectors_and_no_raw_floats(expr: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert len(res.steps) >= 2
    for step in res.steps:
        if step.connector_km:
            assert step.connector_km in MOEYS_CONNECTORS, (
                f"Non-official connector {step.connector_km!r} in {expr!r}"
            )
            assert step.connector_en is not None
        assert not _RAW_FLOAT_RE.search(step.formal_latex), (
            f"Raw float found in step LaTeX for {expr!r}: {step.formal_latex!r}"
        )
    assert res.final_answer_latex is not None
    assert not _RAW_FLOAT_RE.search(res.final_answer_latex)


# ===========================================================================
# 4. FASTAPI `/api/solve` INTEGRATION TESTS
# ===========================================================================

def test_api_solve_binomial_probability_example() -> None:
    resp = client.post("/api/solve", json={"latex": r"X \sim B(5, \frac{1}{3}), P(X = 2)"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "solved"
    assert data["domain"] == "probability"
    assert data["final_answer_latex"] == r"P(X = 2) = \frac{80}{243}"
    assert len(data["steps"]) >= 3


def test_api_solve_matrix_inverse_example() -> None:
    resp = client.post(
        "/api/solve", json={"latex": r"\begin{pmatrix}2 & 1 \\ 5 & 3\end{pmatrix}^{-1}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "solved"
    assert data["domain"] == "matrices"
    assert data["final_answer_latex"] == r"A^{-1} = \begin{pmatrix} 3 & -1 \\ -5 & 2 \end{pmatrix}"
    assert len(data["steps"]) >= 4


# ===========================================================================
# 5. TARGETED REGRESSION TESTS (DoS POWER-TOWER, COMPLEMENT CONSISTENCY,
#    NON-TAUTOLOGICAL COMBINATORIAL VERIFICATION, ROUTING & ASCII BINOMIAL)
# ===========================================================================

@pytest.mark.parametrize(
    "dos_expr",
    [
        r"P(A) = \frac{1}{2^{99999999}}",
        r"P(A) = 2^{99999999}, P(\bar{A})",
        r"\det\begin{pmatrix} 9^{9^9} & 1 \\ 0 & 1 \end{pmatrix}",
    ],
)
def test_regression_unbounded_exponentiation_dos_rejected_quickly(dos_expr: str) -> None:
    t0 = time.perf_counter()
    res = route_and_solve(dos_expr)
    elapsed = time.perf_counter() - t0
    assert res.status == "unsupported", f"Expected unsupported for DoS input {dos_expr}"
    assert elapsed < 1.0, f"DoS input took too long ({elapsed:.3f}s): {dos_expr}"


@pytest.mark.parametrize(
    "contradictory_expr",
    [
        r"P(A) = 0.3, P(\bar{A}) = 0.4, P(B|A) = 0.5, P(B|\bar{A}) = 0.2, P(B)",
        r"P(A) = 0.3, P(\bar{A}) = 0.4, P(B|A) = 0.5, P(B|\bar{A}) = 0.2, P(A|B)",
    ],
)
def test_regression_contradictory_complement_givens_rejected_cleanly(
    contradictory_expr: str,
) -> None:
    res = route_and_solve(contradictory_expr)
    assert res.status == "unsupported"
    assert res.domain == "probability"
    assert res.unsupported_reason_km is not None and len(res.unsupported_reason_km.strip()) > 0
    assert res.unsupported_reason_en is not None and len(res.unsupported_reason_en.strip()) > 0


def test_regression_non_tautological_combinatorial_verification_binomial() -> None:
    parsed = parse_probability_latex(r"P(A) = \frac{C_5^2 \cdot C_3^1}{C_8^3}")
    assert parsed is not None
    draft = ProbabilitySolver().try_solve(parsed)
    assert draft is not None and hasattr(draft, "combinatorial_num_expr")
    assert draft.combinatorial_num_expr is not None
    assert draft.combinatorial_den_expr is not None
    assert len(draft.combinatorial_num_expr.atoms(sp.binomial)) >= 2
    assert len(draft.combinatorial_den_expr.atoms(sp.binomial)) >= 1
    assert verify_probability_solution(draft) is True
    # Tampering result_prob MUST fail independent verifier re-evaluation
    draft.result_prob = sp.Rational(1, 2)
    assert verify_probability_solution(draft) is False


def test_regression_non_tautological_combinatorial_verification_factorial() -> None:
    parsed = parse_probability_latex(r"P(B) = \frac{3! \cdot 2!}{5!}")
    assert parsed is not None
    draft = ProbabilitySolver().try_solve(parsed)
    assert draft is not None and hasattr(draft, "combinatorial_num_expr")
    assert draft.combinatorial_num_expr is not None
    assert draft.combinatorial_den_expr is not None
    assert len(draft.combinatorial_num_expr.atoms(sp.factorial)) >= 2
    assert len(draft.combinatorial_den_expr.atoms(sp.factorial)) >= 1
    assert verify_probability_solution(draft) is True
    # Tampering result_prob MUST fail independent verifier re-evaluation
    draft.result_prob = sp.Rational(1, 5)
    assert verify_probability_solution(draft) is False


def test_regression_polynomial_in_uppercase_A_does_not_route_to_probability() -> None:
    assert is_probability_latex(r"P(A) = A^2 - 1") is False
    res = route_and_solve(r"P(A) = A^2 - 1")
    assert res.domain != "probability"


def test_regression_binomial_ascii_tilde_le_full_support_equals_one() -> None:
    res = route_and_solve("X ~ B(12, 0.3), P(X <= 12)")
    assert res.status == "solved", f"Failed: {res.unsupported_reason_en}"
    assert res.domain == "probability"
    assert res.final_answer_latex == r"P(X \le 12) = 1"
