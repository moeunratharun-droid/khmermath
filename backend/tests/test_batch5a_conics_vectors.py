r"""
Batch 5A Test Suite — Conic Sections (`conics`) & 3D Vectors (`vectors_3d`)

Covers:
  1. Conic Sections: Parabola, Ellipse, Hyperbola, Circle (standard + general completing-the-square),
     degenerate/empty rejections, rotated `xy` rejection, and SymPy verification.
  2. 3D Vectors & Space Geometry: Dot product (+ perpendicularity), Cross product (2x2 minors),
     Magnitude, Angle (special angles + arccos + zero-vector guard), Triangle Area (+ collinear),
     Plane Equations (Point+Normal & 3 Points + GCD + collinear guard), Point-to-Plane Distance.
  3. Security (no eval/unsafe sympify), Router non-interference, and MoEYS `អត្រាកំណែ` style.
"""

from __future__ import annotations

import pytest
import sympy as sp

from app.core.router import route_and_solve
from app.core.verifier import verify_conic_solution, verify_vectors_3d_solution
from app.solvers.conics.conic_solver import ConicSolver, parse_conic_latex
from app.solvers.vectors_3d.vec3d_solver import Vectors3DSolver, parse_vectors_3d_latex


# ===========================================================================
# 1. CONIC SECTIONS (`domain = "conics"`)
# ===========================================================================

@pytest.mark.parametrize(
    ("expr", "expected_snippets"),
    [
        # Parabolas (standard & general)
        (r"y^2 = 8x", ["S(0,\\; 0)", "p = 2", "F(2,\\; 0)", "x = -2"]),
        (r"x^2 = -12y", ["S(0,\\; 0)", "p = -3", "F(0,\\; -3)", "y = 3"]),
        (r"(y - 2)^2 = 8(x - 1)", ["S(1,\\; 2)", "p = 2", "F(3,\\; 2)", "x = -1"]),
        (r"(x - 1)^2 = 4(y + 2)", ["S(1,\\; -2)", "p = 1", "F(1,\\; -1)", "y = -3"]),
        (r"y^2 - 4y - 8x + 12 = 0", ["S(1,\\; 2)", "p = 2", "F(3,\\; 2)", "x = -1"]),
        (r"x^2 + 6x - 4y + 5 = 0", ["S(-3,\\; -1)", "p = 1", "F(-3,\\; 0)", "y = -2"]),
        # Ellipses (standard & general, horizontal & vertical)
        (r"\frac{x^2}{25} + \frac{y^2}{9} = 1", ["I(0,\\; 0)", "A_1(-5,\\; 0)", "F_2(4,\\; 0)", r"\frac{4}{5}"]),
        (r"\frac{x^2}{4} + \frac{y^2}{9} = 1", ["I(0,\\; 0)", "A_1(0,\\; -3)", r"\sqrt{5}"]),
        (
            r"\frac{(x - 1)^2}{16} + \frac{(y + 2)^2}{9} = 1",
            ["I(1,\\; -2)", "A_1(-3,\\; -2)", "A_2(5,\\; -2)", r"\sqrt{7}"],
        ),
        (
            r"4x^2 + 9y^2 - 16x + 18y - 11 = 0",
            ["I(2,\\; -1)", r"\frac{\left(x - 2\right)^{2}}{9}", r"\frac{\left(y + 1\right)^{2}}{4}", r"\frac{\sqrt{5}}{3}"],
        ),
        (
            r"9x^2 + 4y^2 - 36x + 8y + 4 = 0",
            ["I(2,\\; -1)", r"\frac{\left(x - 2\right)^{2}}{4}", r"\frac{\left(y + 1\right)^{2}}{9}", r"\frac{\sqrt{5}}{3}"],
        ),
        # Hyperbolas (standard & general, horizontal & vertical)
        (r"\frac{x^2}{9} - \frac{y^2}{16} = 1", ["I(0,\\; 0)", "A_1(-3,\\; 0)", "F_2(5,\\; 0)", r"\frac{5}{3}", r"\frac{4}{3}"]),
        (r"\frac{y^2}{4} - \frac{x^2}{9} = 1", ["I(0,\\; 0)", "A_1(0,\\; -2)", r"\sqrt{13}", r"\frac{2}{3}"]),
        (
            r"9x^2 - 4y^2 - 18x - 16y - 43 = 0",
            ["I(1,\\; -2)", r"\frac{\left(x - 1\right)^{2}}{4}", r"\frac{\left(y + 2\right)^{2}}{9}", r"\sqrt{13}", r"\frac{3}{2}"],
        ),
        (
            r"4y^2 - 9x^2 - 16y - 18x - 29 = 0",
            ["I(-1,\\; 2)", r"\frac{\left(y - 2\right)^{2}}{9}", r"\frac{\left(x + 1\right)^{2}}{4}", r"\sqrt{13}", r"\frac{3}{2}"],
        ),
        # Circles (standard & general)
        (r"x^2 + y^2 = 16", ["I(0,\\; 0)", "R = 4"]),
        (r"(x - 1)^2 + (y + 2)^2 = 9", ["I(1,\\; -2)", "R = 3"]),
        (r"x^2 + y^2 - 4x + 6y - 12 = 0", ["I(2,\\; -3)", "R = 5"]),
        (r"2x^2 + 2y^2 - 8x + 12y - 6 = 0", ["I(2,\\; -3)", "R = 4"]),
    ],
)
def test_conics_solved_and_verified(expr: str, expected_snippets: list[str]) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "conics"
    assert res.final_answer_latex is not None
    for snippet in expected_snippets:
        assert snippet in res.final_answer_latex, f"Expected {snippet!r} in {res.final_answer_latex!r}"
    # MOEYS style check
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[-1].connector_km == "ដូចនេះ"


def test_conics_general_form_shows_completing_square_step() -> None:
    res = route_and_solve(r"4x^2 + 9y^2 - 16x + 18y - 11 = 0")
    assert res.status == "solved"
    notes = [s.inline_note_km or "" for s in res.steps]
    assert any("បំពេញជាការ៉េ" in n for n in notes)
    assert any("ទម្រង់ស្តង់ដា" in n for n in notes)


@pytest.mark.parametrize(
    ("expr", "expected_km_token"),
    [
        # Circle R^2 < 0 (empty)
        (r"x^2 + y^2 - 2x + 4y + 10 = 0", "R² ≤ 0"),
        # Circle R^2 == 0 (single point)
        (r"x^2 + y^2 - 2x + 4y + 5 = 0", "R² ≤ 0"),
        # Ellipse negative RHS
        (r"4x^2 + 9y^2 - 16x + 18y + 50 = 0", "អេលីប"),
        # Ellipse zero RHS (single point)
        (r"4x^2 + 9y^2 - 16x + 18y + 25 = 0", "អេលីប"),
        # Hyperbola zero RHS (degenerate intersecting lines)
        (r"9x^2 - 4y^2 - 18x - 16y - 7 = 0", "បាក់ទ្រង់ទ្រាយ"),
    ],
)
def test_conics_degenerate_rejected_with_clear_khmer(expr: str, expected_km_token: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "unsupported"
    assert res.domain == "conics"
    assert res.unsupported_reason_km is not None
    assert expected_km_token in res.unsupported_reason_km


def test_conics_rotated_xy_rejected_cleanly() -> None:
    res = route_and_solve(r"x^2 + xy + y^2 = 1")
    assert res.status == "unsupported"


def test_conics_verifier_rejects_tampered_parameters() -> None:
    parsed = parse_conic_latex(r"4x^2 + 9y^2 - 16x + 18y - 11 = 0")
    assert parsed is not None
    draft = ConicSolver().try_solve(parsed)
    assert draft is not None and not isinstance(draft, tuple)
    assert verify_conic_solution(draft) is True
    # Tamper focal distance c -> SymPy verifier MUST reject
    draft.c_val = sp.Integer(99)
    assert verify_conic_solution(draft) is False


# ===========================================================================
# 2. 3D VECTORS & SPACE GEOMETRY (`domain = "vectors_3d"`)
# ===========================================================================

@pytest.mark.parametrize(
    ("expr", "expected_snippets"),
    [
        # Dot Product
        (r"(1, 2, -1) \cdot (2, 0, 3)", ["= -1"]),
        (r"\vec{u} = (1, 2, -1), \vec{v} = (2, 0, 3), \vec{u} \cdot \vec{v}", ["= -1"]),
        (r"(1, 2, -1) \cdot (2, -1, 0)", ["= 0", r"\perp"]),
        (r"(\frac{1}{2}, 2, -1) \cdot (4, -\frac{1}{2}, 3)", ["= -2"]),
        # Cross Product
        (r"(1, 2, -1) \times (2, 0, 3)", ["6", "-5", "-4"]),
        (r"\vec{u} = (1, 2, -1), \vec{v} = (2, 0, 3), \vec{u} \times \vec{v}", ["6", "-5", "-4"]),
        (r"(1, 2, 3) \times (2, 4, 6)", ["0,\\; 0,\\; 0"]),
        # Magnitude
        (r"\vec{u} = (3, -4, 12), \|\vec{u}\|", ["= 13"]),
        (r"\vec{u} = (1, 2, 2), |\vec{u}|", ["= 3"]),
        (r"\|(1, 1, 1)\|", [r"\sqrt{3}"]),
        # Angle (special & arccos)
        (r"\vec{u} = (1, 0, 0), \vec{v} = (0, 1, 0), \angle(\vec{u}, \vec{v})", [r"\frac{\pi}{2}", r"90^\circ"]),
        (r"\vec{u} = (1, 0, 0), \vec{v} = (1, 1, 0), \angle(\vec{u}, \vec{v})", [r"\frac{\pi}{4}", r"45^\circ"]),
        (r"\vec{u} = (1, 1, 0), \vec{v} = (1, 0, 1), \angle(\vec{u}, \vec{v})", [r"\frac{\pi}{3}", r"60^\circ"]),
        (r"\vec{u} = (1, 1, 0), \vec{v} = (-1, 0, 1), \angle(\vec{u}, \vec{v})", [r"\frac{2\pi}{3}", r"120^\circ"]),
        (r"\vec{u} = (1, 2, 2), \vec{v} = (2, 1, 0), \angle(\vec{u}, \vec{v})", [r"\arccos"]),
        # Triangle Area
        (r"A(1, 0, 2), B(2, 1, 0), C(0, 3, 1), S_{ABC}", [r"\frac{5 \sqrt{2}}{2}"]),
        (r"A(1, 2, 3), B(2, 4, 6), C(3, 6, 9), S_{ABC}", ["S_{ABC} = 0", "រត់ត្រង់គ្នា"]),
        # Plane Equation (Point + Normal)
        (r"M(1, -2, 3), \vec{n} = (2, -1, 4), (P)", ["2x - y + 4z - 16 = 0"]),
        (r"M(1, 0, 2), \vec{n} = (2, -4, 6), (P)", ["x - 2y + 3z - 7 = 0"]),
        # Plane Equation (3 Non-Collinear Points)
        (r"A(1, 0, 2), B(2, 1, 0), C(0, 3, 1), (ABC)", ["5x + 3y + 4z - 13 = 0"]),
        (r"A(1, 0, 0), B(0, 2, 0), C(0, 0, 2), (ABC)", ["2x + y + z - 2 = 0"]),
        # Point-to-Plane Distance (both formats + rationalized + zero distance)
        (r"d(M(1, -2, 3), 2x - y + 2z - 5 = 0)", [r"\frac{5}{3}"]),
        (r"M(1, -2, 3), (P): 2x - y + 2z - 5 = 0, d(M, P)", [r"\frac{5}{3}"]),
        (r"d(M(1, 0, 1), x + y + z - 5 = 0)", [r"\sqrt{3}"]),
        (r"d(M(1, 0, 2), 5x + 3y + 4z - 13 = 0)", ["= 0"]),
    ],
)
def test_vectors_3d_solved_and_verified(expr: str, expected_snippets: list[str]) -> None:
    res = route_and_solve(expr)
    assert res.status == "solved", f"Failed on {expr}: {res.unsupported_reason_en}"
    assert res.domain == "vectors_3d"
    assert res.final_answer_latex is not None
    for snippet in expected_snippets:
        assert snippet in res.final_answer_latex, f"Expected {snippet!r} in {res.final_answer_latex!r}"
    # MOEYS style check
    assert res.steps[0].connector_km == "គេមាន"
    assert res.steps[-1].connector_km == "ដូចនេះ"


def test_vectors_3d_cross_product_uses_moeys_2x2_determinants() -> None:
    res = route_and_solve(r"(1, 2, -1) \times (2, 0, 3)")
    assert res.status == "solved"
    joined = " ".join(s.formal_latex for s in res.steps)
    assert r"\begin{vmatrix}" in joined


@pytest.mark.parametrize(
    ("expr", "expected_km_token"),
    [
        # Zero vector in angle
        (r"\vec{u} = (0, 0, 0), \vec{v} = (1, 2, 3), \angle(\vec{u}, \vec{v})", "វ៉ិចទ័រសូន្យ"),
        # Zero normal vector in plane
        (r"M(1, 0, 2), \vec{n} = (0, 0, 0), (P)", "វ៉ិចទ័រសូន្យ"),
        # Collinear 3 points for plane equation
        (r"A(1, 2, 3), B(2, 4, 6), C(3, 6, 9), (ABC)", "រត់ត្រង់គ្នា"),
    ],
)
def test_vectors_3d_edge_rejections(expr: str, expected_km_token: str) -> None:
    res = route_and_solve(expr)
    assert res.status == "unsupported"
    assert res.domain == "vectors_3d"
    assert res.unsupported_reason_km is not None
    assert expected_km_token in res.unsupported_reason_km


def test_vectors_3d_verifier_rejects_tampered_cross_and_plane() -> None:
    parsed = parse_vectors_3d_latex(r"(1, 2, -1) \times (2, 0, 3)")
    assert parsed is not None
    draft = Vectors3DSolver().try_solve(parsed)
    assert draft is not None
    assert verify_vectors_3d_solution(draft) is True
    draft.vector_result = (sp.Integer(1), sp.Integer(2), sp.Integer(3))
    assert verify_vectors_3d_solution(draft) is False

    parsed_pl = parse_vectors_3d_latex(r"A(1, 0, 2), B(2, 1, 0), C(0, 3, 1), (ABC)")
    assert parsed_pl is not None
    draft_pl = Vectors3DSolver().try_solve(parsed_pl)
    assert draft_pl is not None
    assert verify_vectors_3d_solution(draft_pl) is True
    draft_pl.plane_coeffs = (sp.Integer(5), sp.Integer(3), sp.Integer(4), sp.Integer(-99))
    assert verify_vectors_3d_solution(draft_pl) is False


# ===========================================================================
# 3. SECURITY & ROUTER NON-INTERFERENCE
# ===========================================================================

@pytest.mark.parametrize(
    "malicious",
    [
        r"(__import__('os').system('echo pwned'), 1, 2) \cdot (1, 0, 0)",
        r"x^2 + y^2 + __import__('os').system('echo pwned') = 0",
        r"(lambda x: x, 1, 2) \cdot (1, 0, 0)",
    ],
)
def test_batch5a_rejects_unsafe_code_injection_strings(malicious: str) -> None:
    res = route_and_solve(malicious)
    assert res.status == "unsupported"


def test_batch5a_router_non_interference_with_all_existing_domains() -> None:
    # 2x2 linear system MUST still route to equations (NOT vectors_3d or conics)
    sys_res = route_and_solve(r"2x + 3y = 5, x - y = 1")
    assert sys_res.status == "solved"
    assert sys_res.domain == "equations"

    # 1-variable quadratic MUST still route to equations (NOT conics)
    quad_res = route_and_solve(r"x^2 - 5x + 6 = 0")
    assert quad_res.status == "solved"
    assert quad_res.domain == "equations"

    # ODE + IVP MUST still route to diff_eq (NOT conics or vectors_3d)
    ode_res = route_and_solve(r"y' + 2y = 0, y(0) = 3")
    assert ode_res.status == "solved"
    assert ode_res.domain == "diff_eq"

    # Complex modulus MUST still route to complex_nums (NOT vectors_3d)
    cplx_res = route_and_solve(r"|3 + 4i|")
    assert cplx_res.status == "solved"
    assert cplx_res.domain == "complex_nums"

    # Combinatorics C_n^k MUST still route to combinatorics
    comb_res = route_and_solve(r"C_5^2")
    assert comb_res.status == "solved"
    assert comb_res.domain == "combinatorics"
