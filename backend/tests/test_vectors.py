r"""
Tests for Grade 12 2D/3D Vector Solver (`វ៉ិចទ័រក្នុងលំហ` — MOF 2026 Classroom Exam Style)

Covers:
  - MOF 2026 VI. A. multi-vector computation & right-triangle ACE at A proof
  - Exact SymPy coordinate arithmetic (including B(-2,0,-1) vs B(-2,0,1) z-coordinate check)
  - Magnitude with exact radical simplification (3D & 2D)
  - Non-orthogonal right-triangle negative check
  - Dot product angle (standard angles + zero-vector guard)
  - Cross product, collinear vs non-collinear points, triangle & parallelogram area
  - Linear combinations, midpoint, parallelogram 4th vertex, and 2D vector support
  - Malformed, missing-label, dimension-mismatch, 2D-cross, and injection rejection
  - Non-regression `/api/solve` routing checks across non-vector domains
"""

from fastapi.testclient import TestClient

from app.core.router import route_and_solve
from app.main import app


client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. MOF 2026 VI. A. — Multi-vector Batch + Right-Triangle Proof
# ---------------------------------------------------------------------------

def test_mof_2026_vi_a_structured_api_exact():
    """
    MOF 2026 VI. A. with exact points A(1,-2,0), B(-2,0,-1), C(-2,-1,2),
    D(-2,1,-2), E(2,5,-2), F(-1,0,-2):
      AC = (-3, 1, 2), AE = (1, 7, -2), BD = (0, 1, -1), BF = (1, 0, -1), DF = (1, -1, 0)
      AC · AE = (-3)(1) + (1)(7) + (2)(-2) = 0 => right triangle ACE at A.
    """
    payload = {
        "points": {
            "A": [1, -2, 0],
            "B": [-2, 0, -1],
            "C": [-2, -1, 2],
            "D": [-2, 1, -2],
            "E": [2, 5, -2],
            "F": [-1, 0, -2],
        },
        "operations": [
            {
                "kind": "point_vector",
                "pairs": [["A", "C"], ["A", "E"], ["B", "D"], ["B", "F"], ["D", "F"]],
            },
            {
                "kind": "right_triangle",
                "points": ["A", "C", "E"],
                "at_vertex": "A",
            },
        ],
    }

    res = client.post("/api/vectors/solve", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["dimension"] == 3
    assert body["verified"] is True

    vecs = body["results"]["vectors"]
    assert vecs["AC"] == ["-3", "1", "2"]
    assert vecs["AE"] == ["1", "7", "-2"]
    assert vecs["BD"] == ["0", "1", "-1"]
    assert vecs["BF"] == ["1", "0", "-1"]
    assert vecs["DF"] == ["1", "-1", "0"]

    rt = body["results"]["right_triangle"]
    assert rt["triangle"] == "ACE"
    assert rt["at_vertex"] == "A"
    assert rt["dot_latex"] == "0"
    assert rt["is_right_triangle"] is True

    all_latex = "\n".join(step["formal_latex"] for step in body["steps"])
    assert r"\overrightarrow{AC} = (-2 - 1,\; -1 + 2,\; 2 - 0) = (-3, 1, 2)" in all_latex
    assert r"\overrightarrow{AC} \cdot \overrightarrow{AE} = (-3)(1) + (1)(7) + (2)(-2)" in all_latex
    assert r"\Rightarrow \overrightarrow{AC} \perp \overrightarrow{AE}" in all_latex
    assert r"\text{ត្រីកោណ } ACE \text{ កែងត្រង់ } A" in body["final_answer_latex"]


def test_mof_2026_vi_a_natural_khmer_latex_via_api_solve():
    query = (
        r"ចំណុច A(1,-2,0), B(-2,0,-1), C(-2,-1,2), D(-2,1,-2), E(2,5,-2), F(-1,0,-2); "
        r"គណនាវ៉ិចទ័រ \overrightarrow{AC}, \overrightarrow{AE}, \overrightarrow{BD}, "
        r"\overrightarrow{BF}, \overrightarrow{DF} និងបង្ហាញថាត្រីកោណ ACE កែងត្រង់ A"
    )
    res = client.post("/api/solve", json={"latex": query})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["domain"] == "vectors_3d"
    all_latex = "\n".join(s["formal_latex"] for s in body["steps"])
    assert "(-3, 1, 2)" in all_latex
    assert "(1, 7, -2)" in all_latex
    assert "(0, 1, -1)" in all_latex
    assert "(1, 0, -1)" in all_latex
    assert "(1, -1, 0)" in all_latex
    assert r"\overrightarrow{AC} \perp \overrightarrow{AE}" in all_latex
    assert r"កែងត្រង់ } A" in body["final_answer_latex"]


def test_exact_sympy_arithmetic_when_b_has_positive_z():
    """Confirm SymPy never fakes arithmetic: with B(-2,0,1), BD=(0,1,-3) and BF=(1,0,-3)."""
    res = client.post(
        "/api/vectors/solve",
        json={
            "points": {
                "A": [1, -2, 0],
                "B": [-2, 0, 1],
                "C": [-2, -1, 2],
                "D": [-2, 1, -2],
                "E": [2, 5, -2],
                "F": [-1, 0, -2],
            },
            "operations": [
                {
                    "kind": "point_vector",
                    "pairs": [["A", "C"], ["A", "E"], ["B", "D"], ["B", "F"], ["D", "F"]],
                }
            ],
        },
    )
    assert res.status_code == 200
    vecs = res.json()["results"]["vectors"]
    assert vecs["AC"] == ["-3", "1", "2"]
    assert vecs["AE"] == ["1", "7", "-2"]
    assert vecs["BD"] == ["0", "1", "-3"]
    assert vecs["BF"] == ["1", "0", "-3"]
    assert vecs["DF"] == ["1", "-1", "0"]


# ---------------------------------------------------------------------------
# 2. Magnitude with Exact Radical Simplification
# ---------------------------------------------------------------------------

def test_magnitude_exact_radicals():
    # ||AC|| = sqrt((-3)^2 + 1^2 + 2^2) = sqrt(14)
    res1 = client.post(
        "/api/solve",
        json={"latex": r"A(1,-2,0), C(-2,-1,2), \|\overrightarrow{AC}\|"},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["status"] == "solved"
    assert body1["domain"] == "vectors_3d"
    assert r"\sqrt{14}" in body1["final_answer_latex"]
    all_latex = "\n".join(s["formal_latex"] for s in body1["steps"])
    assert r"(-3)^2 + 1^2 + 2^2" in all_latex

    # Simplifies sqrt(12) -> 2*sqrt(3)
    res2 = client.post(
        "/api/vectors/solve",
        json={
            "vectors": {"u": [2, 2, 2]},
            "operations": [{"kind": "magnitude", "vec": "u"}],
        },
    )
    assert res2.status_code == 200
    assert res2.json()["results"]["magnitudes"]["u"] == r"2 \sqrt{3}"


# ---------------------------------------------------------------------------
# 3. Non-Orthogonal Right-Triangle Negative Case & Orthogonality Check
# ---------------------------------------------------------------------------

def test_non_orthogonal_right_triangle_negative_case():
    res = client.post(
        "/api/vectors/solve",
        json={
            "points": {
                "A": [1, -2, 0],
                "B": [-2, 0, -1],
                "C": [-2, -1, 2],
            },
            "operations": [
                {"kind": "right_triangle", "points": ["A", "B", "C"], "at_vertex": "A"}
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    rt = body["results"]["right_triangle"]
    assert rt["is_right_triangle"] is False
    assert rt["dot_latex"] == "9"
    all_latex = "\n".join(s["formal_latex"] for s in body["steps"])
    assert r"\neq 0" in all_latex
    assert "មិនកែងត្រង់" in body["final_answer_latex"]


# ---------------------------------------------------------------------------
# 4. Dot Product Angle (Standard Angle & Zero-Vector Guard)
# ---------------------------------------------------------------------------

def test_angle_standard_exact_and_zero_vector_guard():
    # u = (1, 1, 0), v = (1, 0, 1) -> u·v = 1, ||u||=||v||=sqrt(2), cos = 1/2 -> 60 deg
    res = client.post(
        "/api/vectors/solve",
        json={
            "vectors": {"u": [1, 1, 0], "v": [1, 0, 1]},
            "operations": [{"kind": "angle", "u": "u", "v": "v"}],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["results"]["angle"]["cos_latex"] == r"\frac{1}{2}"
    assert body["results"]["angle"]["angle_deg"] == 60
    assert r"60^\circ" in body["final_answer_latex"]

    # Zero-vector guard -> clean HTTP 400 error, never 500
    bad = client.post(
        "/api/vectors/solve",
        json={
            "vectors": {"u": [0, 0, 0], "v": [1, 2, 3]},
            "operations": [{"kind": "angle", "u": "u", "v": "v"}],
        },
    )
    assert bad.status_code == 400
    assert bad.json()["status"] == "error"
    assert bad.json()["message_km"]

    # Same zero-vector guard via `/api/solve` returns clean unsupported
    bad_solve = client.post(
        "/api/solve",
        json={"latex": r"\vec{u} = (0, 0, 0), \vec{v} = (1, 2, 3), \angle(\vec{u}, \vec{v})"},
    )
    assert bad_solve.status_code == 200
    assert bad_solve.json()["status"] == "unsupported"


# ---------------------------------------------------------------------------
# 5. Cross Product, Collinearity & Triangle / Parallelogram Area
# ---------------------------------------------------------------------------

def test_cross_product_collinear_and_areas():
    # Cross product of point-pair vectors via /api/solve with vec(...) shorthand
    cr_res = client.post(
        "/api/solve",
        json={"latex": r"A(1,0,0), B(1,2,0), C(1,0,3), vec(AB) \times vec(AC)"},
    )
    assert cr_res.status_code == 200
    cr_body = cr_res.json()
    assert cr_body["status"] == "solved"
    assert "(6, 0, 0)" in cr_body["final_answer_latex"]

    # Collinear 3D points: A(1,2,3), B(2,4,6), C(3,6,9)
    col_yes = client.post(
        "/api/solve",
        json={"latex": r"A(1,2,3), B(2,4,6), C(3,6,9), បង្ហាញថាចំណុច A, B, C រត់ត្រង់ជួរ"},
    )
    assert col_yes.status_code == 200
    assert col_yes.json()["status"] == "solved"
    assert "រត់ត្រង់ជួរ" in col_yes.json()["final_answer_latex"]
    assert "មិនរត់ត្រង់ជួរ" not in col_yes.json()["final_answer_latex"]

    # Non-collinear 3D points
    col_no = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [0, 0, 0], "B": [1, 0, 0], "C": [0, 1, 1]},
            "operations": [{"kind": "collinear", "points": ["A", "B", "C"]}],
        },
    )
    assert col_no.status_code == 200
    assert col_no.json()["results"]["collinear"]["is_collinear"] is False
    assert "មិនរត់ត្រង់ជួរ" in col_no.json()["final_answer_latex"]

    # Triangle area with exact fraction + radical: AB=(1,1,0), AC=(1,0,1) -> ABxAC=(1,-1,-1), norm=sqrt(3), S=sqrt(3)/2
    area_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [0, 0, 0], "B": [1, 1, 0], "C": [1, 0, 1]},
            "operations": [{"kind": "triangle_area", "points": ["A", "B", "C"]}],
        },
    )
    assert area_res.status_code == 200
    area_body = area_res.json()
    assert area_body["results"]["triangle_area"]["area_latex"] == r"\frac{\sqrt{3}}{2}"
    assert "ឯកតាផ្ទៃ" in area_body["final_answer_latex"]

    # Parallelogram area: ||(1, 2, 0) x (0, 1, 2)|| = ||(4, -2, 1)|| = sqrt(21)
    para_res = client.post(
        "/api/vectors/solve",
        json={
            "vectors": {"u": [1, 2, 0], "v": [0, 1, 2]},
            "operations": [{"kind": "parallelogram_area", "u": "u", "v": "v"}],
        },
    )
    assert para_res.status_code == 200
    assert para_res.json()["results"]["parallelogram_area"]["area_latex"] == r"\sqrt{21}"
    assert "ឯកតាផ្ទៃ" in para_res.json()["final_answer_latex"]


# ---------------------------------------------------------------------------
# 6. Linear Combinations, Midpoint, Parallelogram 4th Vertex & 2D Vectors
# ---------------------------------------------------------------------------

def test_linear_combination_midpoint_parallelogram_and_2d_vectors():
    # Linear combination via /api/solve: 2\vec{u} - 3\vec{v}
    lc_res = client.post(
        "/api/solve",
        json={"latex": r"\vec{u} = (1, -2, 3), \vec{v} = (2, 0, -1), 2\vec{u} - 3\vec{v}"},
    )
    assert lc_res.status_code == 200
    lc_body = lc_res.json()
    assert lc_body["status"] == "solved"
    assert "(-4, -4, 9)" in lc_body["final_answer_latex"]

    # Midpoint with exact rational coordinate: A(1, -2, 3), B(2, 4, 0) -> I(3/2, 1, 3/2)
    mid_res = client.post(
        "/api/solve",
        json={"latex": r"A(1, -2, 3), B(2, 4, 0), ចំណុចកណ្តាល AB"},
    )
    assert mid_res.status_code == 200
    assert mid_res.json()["status"] == "solved"
    assert r"\frac{3}{2}" in mid_res.json()["final_answer_latex"]

    # Parallelogram 4th vertex D for ABCD: A(1,2,0), B(3,1,2), C(4,5,1) -> D = A + C - B = (2, 6, -1)
    pv_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [1, 2, 0], "B": [3, 1, 2], "C": [4, 5, 1]},
            "operations": [
                {"kind": "parallelogram_vertex", "points": ["A", "B", "C"], "label": "D"}
            ],
        },
    )
    assert pv_res.status_code == 200
    assert pv_res.json()["results"]["parallelogram_vertex"]["coords"] == ["2", "6", "-1"]
    assert "D(2, 6, -1)" in pv_res.json()["final_answer_latex"]

    # 2D vector support: point-to-vector + magnitude + angle (45 deg)
    res_2d = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [1, 2], "B": [4, 6]},
            "vectors": {"u": [1, 0], "v": [1, 1]},
            "operations": [
                {"kind": "point_vector", "from_pt": "A", "to_pt": "B"},
                {"kind": "magnitude", "vec": "AB"},
                {"kind": "angle", "u": "u", "v": "v"},
            ],
        },
    )
    assert res_2d.status_code == 200
    b2 = res_2d.json()
    assert b2["dimension"] == 2
    assert b2["results"]["vectors"]["AB"] == ["3", "4"]
    assert b2["results"]["magnitudes"]["AB"] == "5"
    assert b2["results"]["angle"]["angle_deg"] == 45


# ---------------------------------------------------------------------------
# 7. Malformed, Missing Label, Dimension Mismatch & Security Rejection
# ---------------------------------------------------------------------------

def test_error_handling_dimension_mismatch_missing_point_and_injection():
    # Dimension mismatch (2D + 3D) -> clean HTTP 400 on /api/vectors/solve
    dim_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [1, 2], "B": [1, 2, 3]},
            "operations": [{"kind": "point_vector", "from_pt": "A", "to_pt": "B"}],
        },
    )
    assert dim_res.status_code == 400
    assert dim_res.json()["status"] == "error"
    assert "2D" in dim_res.json()["message_en"]

    # Dimension mismatch via /api/solve -> clean unsupported (no 500)
    dim_solve = client.post(
        "/api/solve",
        json={"latex": r"A(1, 2), B(1, 2, 3), \overrightarrow{AB}"},
    )
    assert dim_solve.status_code == 200
    assert dim_solve.json()["status"] == "unsupported"
    assert dim_solve.json()["domain"] == "vectors_3d"

    # Missing point label -> clean HTTP 400
    miss_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [1, 2, 3]},
            "operations": [{"kind": "point_vector", "from_pt": "A", "to_pt": "Z"}],
        },
    )
    assert miss_res.status_code == 400
    assert "Z" in miss_res.json()["message_en"]

    # 2D cross product cleanly rejected
    cross_2d = client.post(
        "/api/vectors/solve",
        json={
            "vectors": {"u": [1, 2], "v": [3, 4]},
            "operations": [{"kind": "cross", "u": "u", "v": "v"}],
        },
    )
    assert cross_2d.status_code == 400
    assert "3D" in cross_2d.json()["message_en"]

    # Injection attempt in scalar coordinate rejected safely
    inj_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": ["__import__('os').system('echo pwn')", 0, 0], "B": [1, 2, 3]},
            "operations": [{"kind": "point_vector", "from_pt": "A", "to_pt": "B"}],
        },
    )
    assert inj_res.status_code == 400
    assert inj_res.json()["status"] == "error"


# ---------------------------------------------------------------------------
# 8. Non-Regression Routing Checks (No Misrouting of Non-Vector Queries)
# ---------------------------------------------------------------------------

def test_non_vector_queries_never_misroute_to_vectors():
    samples = [
        (r"x^2 - 5x + 6 = 0", "equations"),
        (r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}", "limits"),
        (r"\frac{d}{dx}(x^3 + 2x)", "derivatives"),
        (r"\int_0^1 x^2 \, dx", "integrals"),
        (r"(2 + 3i)(1 - i)", "complex_nums"),
        (r"\begin{cases} 2x + y = 5 \\ x - y = 1 \end{cases}", "equations"),
        (r"x^2 + y^2 = 25", "conics"),
    ]
    for expr, expected_domain in samples:
        resp = route_and_solve(expr)
        assert resp.status == "solved", f"Failed on {expr}"
        assert resp.domain == expected_domain, f"Misrouted {expr} to {resp.domain}"
