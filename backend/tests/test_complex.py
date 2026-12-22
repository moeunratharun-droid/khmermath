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


# ===========================================================================
# Grade 12 Complex Numbers Dedicated API Tests (/api/complex/solve & /scan)
# ===========================================================================

import base64
import json
import math
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.complex import reset_complex_scan_rate_limiter
from app.main import app
from app.services.complex_ocr_service import normalize_parsed_complex_ocr

client = TestClient(app)

# Minimal valid 1x1 PNG image base64 for mocked OCR endpoint tests
_TINY_PNG_B64 = base64.b64encode(
    bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
    )
).decode("ascii")


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    reset_complex_scan_rate_limiter()
    yield
    reset_complex_scan_rate_limiter()


# ---------------------------------------------------------------------------
# BacII 2022: z_1 = i(3+2i)(2+i)^2, conj(z_1), z_2 = z_1 + 19, z_2^4, z_2^6
# ---------------------------------------------------------------------------


def test_bacii_2022_chained_and_powers():
    payload = {
        "input_mode": "chained",
        "definitions": [
            {"name": "z_1", "expression": "i(3 + 2i)(2 + i)^2"},
            {"name": "z_2", "expression": "z_1 + 19"},
        ],
        "target_variable": "z_2",
        "power_queries": [
            {"target": "z_2", "exponent": 4},
            {"target": "z_2", "exponent": 6},
        ],
        "requested_questions": [
            "chained_eval",
            "trig_form",
            "power",
            "argand_graph",
        ],
    }
    resp = client.post("/api/complex/solve", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "solved"
    assert body["verified"] is True

    # z_1 = -18 + i
    z1 = body["variables"]["z_1"]
    assert z1["re_latex"] == "-18"
    assert z1["im_latex"] == "1"
    assert z1["algebraic_latex"] == "-18 + i"

    # z_2 = 1 + i = sqrt(2)(cos(pi/4) + i sin(pi/4))
    z2 = body["variables"]["z_2"]
    assert z2["algebraic_latex"] == "1 + i"
    assert z2["modulus_latex"] == r"\sqrt{2}"
    assert z2["arg_latex"] == r"\frac{\pi}{4}"
    assert r"\sqrt{2}" in z2["trig_latex"]
    assert r"\frac{\pi}{4}" in z2["trig_latex"]

    # Power block: z_2^4 = -4 and z_2^6 = -8i
    power_blk = next(b for b in body["blocks"] if b["question_id"] == "power")
    assert "z_{2}^{4} = -4" in power_blk["final_answer_latex"]
    assert "z_{2}^{6} = -8i" in power_blk["final_answer_latex"]

    # Conjugate of z_1 = -18 - i (separate focused check)
    conj_resp = client.post(
        "/api/complex/solve",
        json={
            "input_mode": "expression",
            "expression": "i(3 + 2i)(2 + i)^2",
            "target_variable": "z_1",
            "requested_questions": ["algebraic_form", "conjugate"],
        },
    )
    assert conj_resp.status_code == 200
    conj_body = conj_resp.json()
    conj_blk = next(b for b in conj_body["blocks"] if b["question_id"] == "conjugate")
    assert conj_blk["final_answer_latex"] == r"\overline{z_{1}} = -18 - i"


# ---------------------------------------------------------------------------
# BacII 2023: z^2 + 4z + 16 = 0 -> z_1, z_2 and trig forms (r=4, +/- 2pi/3)
# ---------------------------------------------------------------------------


def test_bacii_2023_quadratic_and_trig_forms():
    payload = {
        "input_mode": "equation",
        "equation": "z^2 + 4z + 16 = 0",
        "requested_questions": ["solve_equation", "trig_form", "exp_form", "argand_graph"],
    }
    resp = client.post("/api/complex/solve", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "solved"
    assert body["verified"] is True

    z1 = body["variables"]["z_1"]
    z2 = body["variables"]["z_2"]
    assert z1["algebraic_latex"] == r"-2 + 2 \sqrt{3}i" or z1["algebraic_latex"] == r"-2 + 2\sqrt{3}i"
    assert z2["algebraic_latex"] == r"-2 - 2 \sqrt{3}i" or z2["algebraic_latex"] == r"-2 - 2\sqrt{3}i"
    assert z1["modulus_latex"] == "4"
    assert z2["modulus_latex"] == "4"
    assert z1["arg_latex"] == r"\frac{2 \pi}{3}" or z1["arg_latex"] == r"\frac{2\pi}{3}"
    assert z2["arg_latex"] == r"- \frac{2 \pi}{3}" or z2["arg_latex"] == r"-\frac{2 \pi}{3}" or z2["arg_latex"] == r"-\frac{2\pi}{3}"

    trig_blk = next(b for b in body["blocks"] if b["question_id"] == "trig_form")
    assert "z_{1} =" in trig_blk["final_answer_latex"]
    assert "z_{2} =" in trig_blk["final_answer_latex"]
    assert "4" in trig_blk["final_answer_latex"]

    # Argand graph contains both roots
    graph = body["argand_graph"]
    assert graph is not None
    assert len(graph["points"]) == 2
    for pt in graph["points"]:
        assert pt["role"] == "root"
        assert math.isclose(pt["re"], -2.0, abs_tol=1e-4)
        assert math.isclose(abs(pt["im"]), 2.0 * math.sqrt(3.0), abs_tol=1e-4)
        assert math.isclose(pt["modulus"], 4.0, abs_tol=1e-4)


# ---------------------------------------------------------------------------
# BacII 2024: 2z + (1+i)\bar{z} = -1+5i, i^2025, z_1=-4, z_2=3+i -> z_1+z_2
# ---------------------------------------------------------------------------


def test_bacii_2024_linear_z_and_conjugate():
    payload = {
        "input_mode": "equation",
        "equation": r"2z + (1 + i)\overline{z} = -1 + 5i",
        "requested_questions": ["solve_equation", "argand_graph"],
    }
    resp = client.post("/api/complex/solve", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "solved"
    assert body["verified"] is True

    z = body["variables"]["z"]
    assert z["re_latex"] == "-3"
    assert z["im_latex"] == "8"
    assert z["algebraic_latex"] == "-3 + 8i"

    eq_blk = body["blocks"][0]
    assert eq_blk["final_answer_latex"] == "z = -3 + 8i"
    # Verify MoEYS `តាង z = x + yi` step is present
    assert any(s["connector_km"] == "តាង" and "x + yi" in s["formal_latex"] for s in eq_blk["steps"])


def test_bacii_2024_high_powers_of_i():
    expected = {
        2024: ("1", "0", "1"),
        2025: ("0", "1", "i"),
        2026: ("-1", "0", "-1"),
        2027: ("0", "-1", "-i"),
    }
    for exp_n, (re_s, im_s, alg_s) in expected.items():
        resp = client.post(
            "/api/complex/solve",
            json={
                "input_mode": "expression",
                "expression": f"i^{{{exp_n}}}",
                "requested_questions": ["algebraic_form"],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["variables"]["z"]["re_latex"] == re_s
        assert body["variables"]["z"]["im_latex"] == im_s
        assert body["variables"]["z"]["algebraic_latex"] == alg_s
        blk = body["blocks"][0]
        assert f"i^{{{exp_n}}} = {alg_s}" in blk["final_answer_latex"]
        # Verify Euclidean division step `4(506)` is shown
        assert any("4(506)" in s["formal_latex"] for s in blk["steps"])


def test_bacii_2024_chained_sum_q2():
    payload = {
        "input_mode": "chained",
        "definitions": [
            {"name": "z_1", "expression": "-4"},
            {"name": "z_2", "expression": "3 + i"},
            {"name": "Z", "expression": "z_1 + z_2"},
        ],
        "target_variable": "Z",
        "requested_questions": ["chained_eval", "modulus_arg", "trig_form", "argand_graph"],
    }
    resp = client.post("/api/complex/solve", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    Z = body["variables"]["Z"]
    assert Z["algebraic_latex"] == "-1 + i"
    assert Z["modulus_latex"] == r"\sqrt{2}"
    assert Z["arg_latex"] == r"\frac{3 \pi}{4}" or Z["arg_latex"] == r"\frac{3\pi}{4}"


# ---------------------------------------------------------------------------
# BacII 2025: z_1 = sqrt(3)-i, z_2 = 2(1-i), Z = z_1^7 / z_2^6
# ---------------------------------------------------------------------------


def test_bacii_2025_chained_quotient_of_powers():
    payload = {
        "input_mode": "chained",
        "definitions": [
            {"name": "z_1", "expression": r"\sqrt{3} - i"},
            {"name": "z_2", "expression": "2(1 - i)"},
            {"name": "Z", "expression": r"\frac{z_1^7}{z_2^6}"},
        ],
        "target_variable": "Z",
        "requested_questions": ["chained_eval", "modulus_arg", "trig_form", "exp_form", "argand_graph"],
    }
    resp = client.post("/api/complex/solve", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "solved"
    assert body["verified"] is True

    Z = body["variables"]["Z"]
    assert Z["modulus_latex"] == r"\frac{1}{4}"
    assert Z["arg_latex"] == r"\frac{\pi}{3}"
    assert Z["re_latex"] == r"\frac{1}{8}"
    assert Z["im_latex"] == r"\frac{\sqrt{3}}{8}"
    assert Z["algebraic_latex"] == r"\frac{1}{8} + \frac{\sqrt{3}}{8}i"
    assert r"\frac{1}{4}" in Z["trig_latex"]
    assert r"\frac{\pi}{3}" in Z["trig_latex"]
    assert r"e^{i\frac{\pi}{3}}" in Z["exp_latex"]

    # Verify polar derivation steps appear in chained_eval
    chained_blk = next(b for b in body["blocks"] if b["question_id"] == "chained_eval")
    all_step_tex = " ".join(s["formal_latex"] for s in chained_blk["steps"])
    assert r"\left|Z\right|" in all_step_tex
    assert r"\arg(Z)" in all_step_tex


# ---------------------------------------------------------------------------
# All 4 Quadrants & 4 Half-Axes Principal Arguments
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "expr,expected_r,expected_arg_rad",
    [
        (r"\sqrt{3} + i", 2.0, math.pi / 6),          # Q1
        ("-1 + i", math.sqrt(2), 3 * math.pi / 4),    # Q2
        ("-1 - i", math.sqrt(2), -3 * math.pi / 4),   # Q3
        (r"\sqrt{3} - i", 2.0, -math.pi / 6),         # Q4
        ("3", 3.0, 0.0),                              # +Re axis
        ("2i", 2.0, math.pi / 2),                     # +Im axis
        ("-5", 5.0, math.pi),                         # -Re axis
        ("-4i", 4.0, -math.pi / 2),                   # -Im axis
    ],
)
def test_all_quadrants_and_axes_principal_argument(expr, expected_r, expected_arg_rad):
    resp = client.post(
        "/api/complex/solve",
        json={
            "input_mode": "expression",
            "expression": expr,
            "requested_questions": ["modulus_arg", "trig_form", "argand_graph"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    pt = body["argand_graph"]["points"][0]
    assert math.isclose(pt["modulus"], expected_r, abs_tol=1e-4)
    assert math.isclose(pt["arg_rad"], expected_arg_rad, abs_tol=1e-4)


# ---------------------------------------------------------------------------
# Division Rationalization, Reciprocal, Real/Imag, and n-th Roots
# ---------------------------------------------------------------------------


def test_division_reciprocal_and_real_imag():
    resp = client.post(
        "/api/complex/solve",
        json={
            "input_mode": "expression",
            "expression": r"\frac{1 + i}{1 - i}",
            "requested_questions": ["algebraic_form", "real_imag", "reciprocal", "conjugate"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["variables"]["z"]["algebraic_latex"] == "i"
    recip_blk = next(b for b in body["blocks"] if b["question_id"] == "reciprocal")
    assert recip_blk["final_answer_latex"] == r"\frac{1}{z} = -i"
    # Verify argand_graph is omitted when not in requested_questions
    assert body["argand_graph"] is None


def test_nth_roots_cube_roots_of_8i():
    resp = client.post(
        "/api/complex/solve",
        json={
            "input_mode": "equation",
            "equation": "z^3 = 8i",
            "requested_questions": ["solve_equation", "argand_graph"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verified"] is True
    assert set(body["variables"].keys()) == {"w_0", "w_1", "w_2"}

    # Check exact roots: sqrt(3)+i, -sqrt(3)+i, -2i
    algs = {v["algebraic_latex"] for v in body["variables"].values()}
    assert "-2i" in algs
    assert r"\sqrt{3} + i" in algs
    assert r"-\sqrt{3} + i" in algs

    graph = body["argand_graph"]
    assert graph is not None
    assert math.isclose(graph["unit_circle_radius"], 2.0, abs_tol=1e-4)
    assert len(graph["points"]) == 3
    vp = graph["viewport"]
    assert vp["x_min"] < -2.0 and vp["x_max"] > 2.0
    assert vp["y_min"] < -2.0 and vp["y_max"] > 2.0


def test_nth_roots_via_expression_mode():
    resp = client.post(
        "/api/complex/solve",
        json={
            "input_mode": "expression",
            "expression": "-16",
            "root_degree": 4,
            "requested_questions": ["nth_roots", "argand_graph"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    root_blk = next(b for b in body["blocks"] if b["question_id"] == "nth_roots")
    assert "w_{0}" in root_blk["final_answer_latex"]
    assert "w_{3}" in root_blk["final_answer_latex"]
    assert math.isclose(body["argand_graph"]["unit_circle_radius"], 2.0, abs_tol=1e-4)


# ---------------------------------------------------------------------------
# Safe Error Handling (ZERO HTTP 500s)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"input_mode": "expression", "expression": "__import__('os').system('ls')"},
        {"input_mode": "expression", "expression": "1 / (1 - 1)"},
        {"input_mode": "expression", "expression": ""},
        {"input_mode": "expression", "expression": "0", "requested_questions": ["reciprocal"]},
        {"input_mode": "equation", "equation": "z^2 + 4z + 16"},
        {
            "input_mode": "chained",
            "definitions": [{"name": "Z", "expression": "z_9 + 1"}],
        },
    ],
)
def test_malformed_inputs_return_clean_400(bad_payload):
    resp = client.post("/api/complex/solve", json=bad_payload)
    assert resp.status_code == 400
    body = resp.json()
    assert body["status"] == "error"
    assert body["message_km"]
    assert body["message_en"]


# ---------------------------------------------------------------------------
# Mocked OCR Tests (`POST /api/complex/scan`) — Zero Live API Calls
# ---------------------------------------------------------------------------


def _mock_gemini_http_response(json_payload: dict) -> MagicMock:
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": json.dumps(json_payload)}],
                }
            }
        ]
    }
    return mock_resp


def test_complex_scan_bacii_2025_roundtrips_into_solve(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-only")
    vision_output = {
        "status": "ok",
        "input_mode": "chained",
        "expression": None,
        "equation": None,
        "definitions": [
            {"name": "z_1", "expression": r"\sqrt{3} - i"},
            {"name": "z_2", "expression": "2(1 - i)"},
            {"name": "Z", "expression": r"\frac{z_1^7}{z_2^6}"},
        ],
        "power_queries": [],
        "root_query": None,
        "target_variable": "Z",
        "requested_questions": ["chained_eval", "modulus_arg", "trig_form", "argand_graph"],
        "notes": None,
    }

    with patch("app.services.complex_ocr_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = _mock_gemini_http_response(vision_output)
        mock_client_cls.return_value.__aenter__.return_value = mock_client

        scan_resp = client.post(
            "/api/complex/scan",
            json={"image_base64": _TINY_PNG_B64, "mime_type": "image/png"},
        )
        assert scan_resp.status_code == 200
        scanned = scan_resp.json()
        assert scanned["input_mode"] == "chained"
        assert len(scanned["definitions"]) == 3

    # Pipe OCR result directly into /api/complex/solve
    solve_resp = client.post("/api/complex/solve", json=scanned)
    assert solve_resp.status_code == 200
    solved = solve_resp.json()
    assert solved["variables"]["Z"]["algebraic_latex"] == r"\frac{1}{8} + \frac{\sqrt{3}}{8}i"


def test_complex_scan_bacii_2024_equation_roundtrips_into_solve(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-only")
    vision_output = {
        "status": "ok",
        "input_mode": "equation",
        "expression": None,
        "equation": r"2z + (1 + i)\overline{z} = -1 + 5i",
        "definitions": [],
        "power_queries": [],
        "root_query": None,
        "target_variable": None,
        "requested_questions": ["solve_equation", "argand_graph"],
        "notes": None,
    }

    with patch("app.services.complex_ocr_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = _mock_gemini_http_response(vision_output)
        mock_client_cls.return_value.__aenter__.return_value = mock_client

        scan_resp = client.post(
            "/api/complex/scan",
            json={"image_base64": _TINY_PNG_B64, "mime_type": "image/png"},
        )
        assert scan_resp.status_code == 200
        scanned = scan_resp.json()

    solve_resp = client.post("/api/complex/solve", json=scanned)
    assert solve_resp.status_code == 200
    assert solve_resp.json()["variables"]["z"]["algebraic_latex"] == "-3 + 8i"


def test_complex_scan_no_problem_returns_400(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-only")
    with patch("app.services.complex_ocr_service.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = _mock_gemini_http_response(
            {"status": "no_complex_problem"}
        )
        mock_client_cls.return_value.__aenter__.return_value = mock_client

        scan_resp = client.post(
            "/api/complex/scan",
            json={"image_base64": _TINY_PNG_B64, "mime_type": "image/png"},
        )
        assert scan_resp.status_code == 400
        assert scan_resp.json()["message_km"]


def test_complex_ocr_normalizer_rejects_disallowed_tokens():
    from app.services.ocr_service import OcrServiceError

    with pytest.raises(OcrServiceError) as exc_info:
        normalize_parsed_complex_ocr(
            {
                "status": "ok",
                "input_mode": "expression",
                "expression": "__import__('os').system('echo hi')",
            }
        )
    assert exc_info.value.status_code == 400
