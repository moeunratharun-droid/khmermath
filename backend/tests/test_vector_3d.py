"""
Update 2A — Grade 12 3D Vectors & Space Geometry Test Suite (`backend/tests/test_vector_3d.py`)

Covers real Cambodian BacII Grade 12 3D vector exam problems:
  - Core 3D ops: dot product, cross product, angle, orthogonality, triangle area, unit vector (+ zero guard)
  - Scalar triple product, coplanarity (4 points & 3 vectors, both coplanar & non-coplanar), tetrahedron & parallelepiped volumes
  - Planes: point + normal, 3 non-collinear points, collinear guard, parallel / coincident / perpendicular / intersecting plane checks
  - 3D Lines: parametric & Cartesian/symmetric forms including 1-zero and 2-zero direction component edge cases
  - Distances & Intersections: point-to-plane, point-to-line, parallel planes distance, line-plane intersection (+ parallel & contained guards)
  - FastAPI contract: 2D backward compatibility + explicit 3D solve + Khmer MoEYS `អត្រាកំណែ` steps
  - 3D OCR parser normalization: Khmer digits, 3D coordinates, plane/line equations, and safe fallback
"""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.ocr_service import OcrServiceError
from app.services.vector_ocr_service import normalize_parsed_vector_ocr
from app.solvers.vectors_3d.mof_vector_engine import VectorInputError, run_vector_solve
from app.solvers.vectors_3d.schemas import VectorOperationInput, VectorSolveRequest


client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Core 3D Operations: Dot, Cross, Angle, Orthogonality, Triangle Area, Unit Vector
# ---------------------------------------------------------------------------

def test_3d_dot_cross_angle_orthogonality_and_triangle_area():
    # BacII classic: A(1, 0, 2), B(2, 2, 0), C(3, -1, 1)
    # AB = (1, 2, -2), AC = (2, -1, -1)
    # AB · AC = 2 - 2 + 2 = 2 (not orthogonal)
    # AB × AC = (-4, -3, -5), ||AB × AC|| = sqrt(50) = 5*sqrt(2)
    # Area(ABC) = 5*sqrt(2)/2
    req = VectorSolveRequest(
        dimension="3d",
        points={"A": [1, 0, 2], "B": [2, 2, 0], "C": [3, -1, 1]},
        operations=[
            VectorOperationInput(kind="dot", u="AB", v="AC"),
            VectorOperationInput(kind="cross", u="AB", v="AC"),
            VectorOperationInput(kind="triangle_area", points=["A", "B", "C"]),
        ],
    )
    res = run_vector_solve(req)
    assert res.status == "solved"
    assert res.dimension == 3
    assert res.verified is True
    assert res.results["dot"]["value_latex"] == "2"
    assert res.results["dot"]["is_orthogonal"] is False
    assert res.results["cross"]["vector"] == ["-4", "-3", "-5"]
    assert res.results["triangle_area"]["area_latex"] == r"\frac{5 \sqrt{2}}{2}"

    # Orthogonal pair & exact 60° angle
    req_angle = VectorSolveRequest(
        dimension="3d",
        vectors={"u": [1, 1, 0], "v": [1, 0, 1], "w": [1, -1, 0]},
        operations=[
            VectorOperationInput(kind="orthogonal", u="u", v="w"),
            VectorOperationInput(kind="angle", u="u", v="v"),
        ],
    )
    res_angle = run_vector_solve(req_angle)
    assert res_angle.status == "solved"
    assert res_angle.results["dot"]["is_orthogonal"] is True
    assert res_angle.results["angle"]["cos_latex"] == r"\frac{1}{2}"
    assert "60" in res_angle.results["angle"]["angle_latex"]


def test_3d_unit_vector_and_zero_vector_guard():
    # u = (1, -2, 2) -> ||u|| = 3 -> u_hat = (1/3, -2/3, 2/3)
    req = VectorSolveRequest(
        dimension="3d",
        vectors={"u": [1, -2, 2]},
        operations=[VectorOperationInput(kind="unit_vector", u="u")],
    )
    res = run_vector_solve(req)
    assert res.status == "solved"
    assert res.verified is True
    uv = res.results["unit_vector"]
    assert uv["norm_latex"] == "3"
    assert uv["unit_vector"] == [r"\frac{1}{3}", r"- \frac{2}{3}", r"\frac{2}{3}"]
    connectors = [s.connector_km for s in res.steps if s.connector_km]
    assert "តាមរូបមន្ត" in connectors
    assert "ដូចនេះ" in connectors

    # Radical unit vector: v = (1, 1, 0) -> (sqrt(2)/2, sqrt(2)/2, 0)
    res_rad = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            vectors={"v": [1, 1, 0]},
            operations=[VectorOperationInput(kind="unit_vector", u="v")],
        )
    )
    assert res_rad.results["unit_vector"]["unit_vector"] == [
        r"\frac{\sqrt{2}}{2}",
        r"\frac{\sqrt{2}}{2}",
        "0",
    ]

    # Zero vector guard -> VectorInputError with Khmer message
    with pytest.raises(VectorInputError) as exc_info:
        run_vector_solve(
            VectorSolveRequest(
                dimension="3d",
                vectors={"z": [0, 0, 0]},
                operations=[VectorOperationInput(kind="unit_vector", u="z")],
            )
        )
    assert exc_info.value.message_km


# ---------------------------------------------------------------------------
# 2. Scalar Triple Product, Coplanarity (4 Points & 3 Vectors) & Volumes
# ---------------------------------------------------------------------------

def test_3d_scalar_triple_product_coplanarity_and_volumes():
    # Non-coplanar 4 points: A(1,0,0), B(2,1,0), C(1,2,1), D(1,0,3)
    # AB = (1,1,0), AC = (0,2,1), AD = (0,0,3)
    # (AB × AC) · AD = (1, -1, 2) · (0, 0, 3) = 6
    # V_tetrahedron = 6/6 = 1, V_parallelepiped = 6
    req_noncop = VectorSolveRequest(
        dimension="3d",
        points={"A": [1, 0, 0], "B": [2, 1, 0], "C": [1, 2, 1], "D": [1, 0, 3]},
        operations=[
            VectorOperationInput(kind="scalar_triple_product", points=["A", "B", "C", "D"]),
            VectorOperationInput(kind="coplanar", points=["A", "B", "C", "D"]),
            VectorOperationInput(kind="tetrahedron_volume", points=["A", "B", "C", "D"]),
            VectorOperationInput(kind="parallelepiped_volume", points=["A", "B", "C", "D"]),
        ],
    )
    res = run_vector_solve(req_noncop)
    assert res.status == "solved"
    assert res.verified is True
    assert res.results["scalar_triple_product"]["value_latex"] == "6"
    assert res.results["coplanar"]["is_coplanar"] is False
    assert res.results["tetrahedron_volume"]["volume_latex"] == "1"
    assert res.results["parallelepiped_volume"]["volume_latex"] == "6"

    # Coplanar 4 points: all lie on z = 1
    res_cop4 = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"A": [0, 0, 1], "B": [2, 0, 1], "C": [0, 3, 1], "D": [2, 3, 1]},
            operations=[VectorOperationInput(kind="coplanar", points=["A", "B", "C", "D"])],
        )
    )
    assert res_cop4.results["coplanar"]["is_coplanar"] is True
    assert res_cop4.results["coplanar"]["triple_product_latex"] == "0"

    # Coplanar 3 vectors: u=(1,2,3), v=(2,4,5), w=u+v=(3,6,8)
    res_cop3 = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            vectors={"u": [1, 2, 3], "v": [2, 4, 5], "w": [3, 6, 8]},
            operations=[
                VectorOperationInput(kind="coplanar", u="u", v="v", w="w"),
                VectorOperationInput(kind="parallelepiped_volume", u="u", v="v", w="w"),
            ],
        )
    )
    assert res_cop3.results["coplanar"]["is_coplanar"] is True
    assert res_cop3.results["parallelepiped_volume"]["volume_latex"] == "0"


# ---------------------------------------------------------------------------
# 3. Planes: 3 Points + Collinear Guard + Parallel / Perpendicular Checks
# ---------------------------------------------------------------------------

def test_3d_plane_through_three_points_and_collinear_guard():
    # BacII plane through A(1, 0, 0), B(0, 2, 0), C(0, 0, 3) -> 6x + 3y + 2z - 6 = 0
    res = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"A": [1, 0, 0], "B": [0, 2, 0], "C": [0, 0, 3]},
            operations=[VectorOperationInput(kind="plane_equation", points=["A", "B", "C"], label="P")],
        )
    )
    assert res.status == "solved"
    assert res.verified is True
    assert res.results["plane_equation"]["coeffs"] == ["6", "3", "2", "-6"]

    # Collinear points A(1,2,3), B(2,4,6), C(3,6,9) -> clean Khmer guard
    with pytest.raises(VectorInputError) as exc_info:
        run_vector_solve(
            VectorSolveRequest(
                dimension="3d",
                points={"A": [1, 2, 3], "B": [2, 4, 6], "C": [3, 6, 9]},
                operations=[VectorOperationInput(kind="plane_equation", points=["A", "B", "C"])],
            )
        )
    assert "រត់ត្រង់ជួរ" in exc_info.value.message_km or "ប្លង់" in exc_info.value.message_km


def test_3d_plane_relations_parallel_coincident_perpendicular_intersecting():
    # Parallel: 2x - y + 2z - 3 = 0 and 4x - 2y + 4z + 5 = 0
    res_par = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="plane_relation",
                    plane_coeffs=[2, -1, 2, -3],
                    plane2_coeffs=[4, -2, 4, 5],
                    label="P",
                    plane2_label="Q",
                )
            ]
        )
    )
    assert res_par.status == "solved"
    assert res_par.dimension == 3
    assert res_par.results["plane_relation"]["relation"] == "parallel"
    assert res_par.results["plane_relation"]["is_parallel"] is True

    # Coincident: x + y - z + 2 = 0 and -2x - 2y + 2z - 4 = 0
    res_coinc = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="plane_relation",
                    plane_coeffs=[1, 1, -1, 2],
                    plane2_coeffs=[-2, -2, 2, -4],
                )
            ]
        )
    )
    assert res_coinc.results["plane_relation"]["relation"] == "coincident"
    assert res_coinc.results["plane_relation"]["is_coincident"] is True

    # Perpendicular: x + 2y - z + 1 = 0 and 2x - y + 0z - 3 = 0 (n1 · n2 = 2 - 2 + 0 = 0)
    res_perp = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="plane_relation",
                    plane_coeffs=[1, 2, -1, 1],
                    plane2_coeffs=[2, -1, 0, -3],
                )
            ]
        )
    )
    assert res_perp.results["plane_relation"]["relation"] == "perpendicular"
    assert res_perp.results["plane_relation"]["is_perpendicular"] is True
    assert res_perp.results["plane_relation"]["dot_latex"] == "0"

    # Intersecting (neither parallel nor perpendicular)
    res_int = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="plane_relation",
                    plane_coeffs=[1, 1, 1, -1],
                    plane2_coeffs=[1, 0, 1, -2],
                )
            ]
        )
    )
    assert res_int.results["plane_relation"]["relation"] == "intersecting"


# ---------------------------------------------------------------------------
# 4. 3D Lines: Parametric & Cartesian Forms (including zero direction component)
# ---------------------------------------------------------------------------

def test_3d_line_parametric_and_zero_direction_component_safe_cartesian():
    # Case 1: 1 zero direction component: M(1, 5, -2), u = (0, 2, -3)
    res1 = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"M": [1, 5, -2]},
            operations=[
                VectorOperationInput(kind="line_equation", point="M", direction=[0, 2, -3], label="d")
            ],
        )
    )
    assert res1.status == "solved"
    ln1 = res1.results["line_equation"]
    assert "x = 1" in ln1["parametric_latex"]
    assert "y = 5 + 2t" in ln1["parametric_latex"]
    assert "z = -2 - 3t" in ln1["parametric_latex"]
    assert ln1["symmetric_latex"] is None
    # Safe Cartesian form handles a = 0 -> x = 1 without dividing by zero
    assert r"\begin{cases}" in ln1["cartesian_latex"]
    assert "x = 1" in ln1["cartesian_latex"]
    assert r"\frac{y - 5}{2} = \frac{z + 2}{-3}" in ln1["cartesian_latex"]
    assert "/0" not in ln1["cartesian_latex"]
    assert "{0}" not in ln1["cartesian_latex"]

    # Case 2: 2 zero direction components: M(2, -1, 4), u = (0, 0, 5)
    res2 = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"M": [2, -1, 4]},
            operations=[
                VectorOperationInput(kind="line_equation", point="M", direction=[0, 0, 5], label="d")
            ],
        )
    )
    ln2 = res2.results["line_equation"]
    assert "x = 2" in ln2["cartesian_latex"]
    assert "y = -1" in ln2["cartesian_latex"]
    assert r"\frac" not in ln2["cartesian_latex"]


# ---------------------------------------------------------------------------
# 5. Distances & Intersections (Point-to-Plane, Point-to-Line, Parallel Planes, Line-Plane)
# ---------------------------------------------------------------------------

def test_3d_distances_point_to_plane_point_to_line_and_parallel_planes():
    # Point-to-plane: M(1, -2, 3), (P): 2x - 2y + z + 6 = 0
    # |2 + 4 + 3 + 6| / sqrt(4 + 4 + 1) = 15 / 3 = 5
    res_p2p = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"M": [1, -2, 3]},
            operations=[
                VectorOperationInput(
                    kind="point_to_plane_distance",
                    point="M",
                    plane_coeffs=[2, -2, 1, 6],
                    label="P",
                )
            ],
        )
    )
    assert res_p2p.results["point_to_plane_distance"]["distance_latex"] == "5"

    # Point-to-line: M(1, 2, 3), line through A(0, 0, 0) with u = (1, 0, 0)
    # AM = (1, 2, 3), AM × u = (0, 3, -2), ||AM × u|| = sqrt(13), ||u|| = 1 -> d = sqrt(13)
    res_p2l = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"M": [1, 2, 3], "A": [0, 0, 0]},
            operations=[
                VectorOperationInput(
                    kind="point_to_line_distance",
                    point="M",
                    line_point="A",
                    direction=[1, 0, 0],
                    label="d",
                )
            ],
        )
    )
    assert res_p2l.status == "solved"
    assert res_p2l.verified is True
    assert res_p2l.results["point_to_line_distance"]["distance_latex"] == r"\sqrt{13}"

    # Parallel planes distance: (P): 2x - y + 2z - 3 = 0 and (Q): 4x - 2y + 4z + 12 = 0
    # Divide (Q) by 2 -> 2x - y + 2z + 6 = 0 -> d = |-3 - 6| / sqrt(9) = 9 / 3 = 3
    res_pp = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="parallel_planes_distance",
                    plane_coeffs=[2, -1, 2, -3],
                    plane2_coeffs=[4, -2, 4, 12],
                    label="P",
                    plane2_label="Q",
                )
            ]
        )
    )
    assert res_pp.status == "solved"
    assert res_pp.results["parallel_planes_distance"]["is_parallel"] is True
    assert res_pp.results["parallel_planes_distance"]["distance_latex"] == "3"

    # Non-parallel planes -> clean guard with distance 0
    res_nonpar = run_vector_solve(
        VectorSolveRequest(
            operations=[
                VectorOperationInput(
                    kind="parallel_planes_distance",
                    plane_coeffs=[1, 0, 0, -1],
                    plane2_coeffs=[0, 1, 0, -2],
                )
            ]
        )
    )
    assert res_nonpar.results["parallel_planes_distance"]["is_parallel"] is False
    assert res_nonpar.results["parallel_planes_distance"]["distance_latex"] == "0"


def test_3d_line_plane_intersection_and_parallel_contained_guards():
    # Unique intersection: line through A(1, 2, -1) with u = (2, -1, 1), plane (P): x + y + z - 6 = 0
    # (1+2t) + (2-t) + (-1+t) - 6 = 2t - 4 = 0 -> t = 2 -> I(5, 0, 1)
    res_int = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"A": [1, 2, -1]},
            operations=[
                VectorOperationInput(
                    kind="line_plane_intersection",
                    line_point="A",
                    direction=[2, -1, 1],
                    plane_coeffs=[1, 1, 1, -6],
                    label="d",
                    plane2_label="P",
                )
            ],
        )
    )
    assert res_int.status == "solved"
    assert res_int.verified is True
    lpi = res_int.results["line_plane_intersection"]
    assert lpi["relation"] == "intersecting"
    assert lpi["parameter_t_latex"] == "2"
    assert lpi["intersection_point"] == ["5", "0", "1"]

    # Parallel guard: A(1, 0, 0), u = (1, -1, 0), plane x + y + z - 5 = 0 (n·u = 0, val0 = -4 != 0)
    res_par = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"A": [1, 0, 0]},
            operations=[
                VectorOperationInput(
                    kind="line_plane_intersection",
                    line_point="A",
                    direction=[1, -1, 0],
                    plane_coeffs=[1, 1, 1, -5],
                )
            ],
        )
    )
    assert res_par.results["line_plane_intersection"]["relation"] == "parallel"
    assert res_par.results["line_plane_intersection"]["intersection_point"] is None

    # Contained guard: A(1, 2, 2) lies on x + y + z - 5 = 0, u = (1, -1, 0) (n·u = 0, val0 = 0)
    res_cont = run_vector_solve(
        VectorSolveRequest(
            dimension="3d",
            points={"A": [1, 2, 2]},
            operations=[
                VectorOperationInput(
                    kind="line_plane_intersection",
                    line_point="A",
                    direction=[1, -1, 0],
                    plane_coeffs=[1, 1, 1, -5],
                )
            ],
        )
    )
    assert res_cont.results["line_plane_intersection"]["relation"] == "contained"
    assert res_cont.results["line_plane_intersection"]["intersection_point"] is None


# ---------------------------------------------------------------------------
# 6. FastAPI Endpoint Contract Tests (2D Backward Compatibility + 3D Solve)
# ---------------------------------------------------------------------------

def test_api_vectors_solve_2d_backward_compatibility_and_3d_contract():
    # 2D request without `dimension` field stays 100% backward compatible
    res_2d = client.post(
        "/api/vectors/solve",
        json={
            "points": {"A": [1, 2], "B": [4, 6]},
            "operations": [{"kind": "magnitude", "from_pt": "A", "to_pt": "B"}],
        },
    )
    assert res_2d.status_code == 200
    body_2d = res_2d.json()
    assert body_2d["status"] == "solved"
    assert body_2d["dimension"] == 2
    assert body_2d["verified"] is True
    assert body_2d["results"]["magnitudes"]["AB"] == "5"

    # Explicit `dimension: "3d"` with new 3D ops via FastAPI
    res_3d = client.post(
        "/api/vectors/solve",
        json={
            "dimension": "3d",
            "points": {"M": [1, 2, 3], "A": [0, 0, 0]},
            "operations": [
                {
                    "kind": "point_to_line_distance",
                    "point": "M",
                    "line_point": "A",
                    "direction": [1, 0, 0],
                    "label": "d",
                }
            ],
        },
    )
    assert res_3d.status_code == 200
    body_3d = res_3d.json()
    assert body_3d["status"] == "solved"
    assert body_3d["dimension"] == 3
    assert body_3d["verified"] is True
    assert body_3d["results"]["point_to_line_distance"]["distance_latex"] == r"\sqrt{13}"
    assert len(body_3d["steps"]) >= 4

    # Explicit dimension mismatch (dimension="3d" with 2D points) -> clean HTTP 400
    res_bad = client.post(
        "/api/vectors/solve",
        json={
            "dimension": "3d",
            "points": {"A": [1, 2], "B": [3, 4]},
            "operations": [{"kind": "magnitude", "from_pt": "A", "to_pt": "B"}],
        },
    )
    assert res_bad.status_code == 400
    assert res_bad.json()["status"] == "error"


# ---------------------------------------------------------------------------
# 7. 3D OCR Parser Normalization Tests (Khmer Digits + Plane/Line Equations)
# ---------------------------------------------------------------------------

def test_3d_ocr_parser_khmer_digits_and_plane_line_equations():
    # Khmer digits in 3D coordinates + line-plane intersection & parallel planes distance
    parsed = normalize_parsed_vector_ocr(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "១", "y": "-២", "z": "០"},
                {"label": "M", "x": "៣", "y": "៤", "z": "-៥"},
            ],
            "tasks": [
                {
                    "kind": "line_plane_intersection",
                    "line_point": "A",
                    "direction": ["២", "-១", "១"],
                    "plane_coeffs": ["១", "១", "១", "-៦"],
                    "label": "d",
                    "plane2_label": "P",
                },
                {
                    "kind": "point_to_line_distance",
                    "point": "M",
                    "line_point": "A",
                    "direction": ["១", "០", "០"],
                    "label": "d",
                },
            ],
            "unsupported_questions": [],
        }
    )
    assert parsed.dimension == 3
    assert parsed.points[0].x == "1"
    assert parsed.points[0].y == "-2"
    assert parsed.points[0].z == "0"
    assert parsed.points[1].z == "-5"
    assert len(parsed.tasks) == 2
    assert parsed.tasks[0].kind == "line_plane_intersection"
    assert parsed.tasks[0].plane_coeffs == ["1", "1", "1", "-6"]
    assert parsed.tasks[1].kind == "point_to_line_distance"

    # Equation-only 3D OCR (two parallel planes, 0 named points) succeeds cleanly
    parsed_planes = normalize_parsed_vector_ocr(
        {
            "status": "ok",
            "dimension": 3,
            "points": [],
            "tasks": [
                {
                    "kind": "parallel_planes_distance",
                    "plane_coeffs": ["២", "-១", "២", "-៣"],
                    "plane2_coeffs": ["៤", "-២", "៤", "១២"],
                    "label": "P",
                    "plane2_label": "Q",
                }
            ],
        }
    )
    assert parsed_planes.dimension == 3
    assert len(parsed_planes.tasks) == 1
    assert parsed_planes.tasks[0].plane2_coeffs == ["4", "-2", "4", "12"]

    # Unsafe code injection in coordinates is still rejected safely with HTTP 400
    with pytest.raises(OcrServiceError) as exc_info:
        normalize_parsed_vector_ocr(
            {
                "status": "ok",
                "dimension": 3,
                "points": [
                    {"label": "A", "x": "__import__('os').system('ls')", "y": "1", "z": "2"},
                    {"label": "B", "x": "1", "y": "2", "z": "3"},
                ],
                "tasks": [],
            }
        )
    assert exc_info.value.status_code == 400
