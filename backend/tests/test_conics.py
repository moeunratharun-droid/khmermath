r"""
Targeted Tests for Grade 12 Conics (`កោនិក`):
  - `POST /api/conics/solve` (Equation Mode + Conditions Mode + block filtering + graph payload)
  - `POST /api/conics/scan` (Mocked Gemini Vision Read-Only OCR — zero external network calls)
"""

from __future__ import annotations

import base64
import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.conics import reset_conics_scan_rate_limiter
from app.main import app


client = TestClient(app)

_TINY_JPEG_B64 = base64.b64encode(
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
).decode("ascii")


class _MockGeminiResponse:
    def __init__(self, status_code: int, body: Any) -> None:
        self.status_code = status_code
        self._body = body

    def json(self) -> Any:
        return self._body


def _patch_gemini_mock(
    monkeypatch: pytest.MonkeyPatch,
    *,
    raw_text: str,
    status_code: int = 200,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-mock-key-never-real")

    async def _fake_post(self, url: str, headers: dict, json: dict):  # noqa: A002
        return _MockGeminiResponse(
            status_code,
            {"candidates": [{"content": {"parts": [{"text": raw_text}]}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", _fake_post)


@pytest.fixture(autouse=True)
def _reset_limiter():
    reset_conics_scan_rate_limiter()
    yield
    reset_conics_scan_rate_limiter()


# ---------------------------------------------------------------------------
# 1. Equation Mode — Parabola (Horizontal/Vertical, General/Standard, Negative p)
# ---------------------------------------------------------------------------

def test_parabola_equation_general_form_negative_p_and_vertical():
    # Vertical parabola with negative p: x^2 - 4x + 12y - 20 = 0
    # => (x - 2)^2 = -12(y - 2) -> h=2, k=2, 4p=-12 => p=-3
    # Focus F(2, -1), Directrix y = 5, Axis x = 2
    res = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "x^2 - 4x + 12y - 20 = 0",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["verified"] is True
    assert body["conic_type"] == "parabola"
    assert body["orientation"] == "vertical"
    assert body["standard_equation_latex"] == "(x - 2)^2 = -12(y - 2)"
    assert body["parameters"]["h"] == "2"
    assert body["parameters"]["k"] == "2"
    assert body["parameters"]["p"] == "-3"
    assert body["parameters"]["directrix"] == "y = 5"
    assert body["parameters"]["axis_of_symmetry"] == "x = 2"

    # Graph payload verification
    g = body["graph"]
    assert g is not None
    assert g["conic_type"] == "parabola"
    assert g["orientation"] == "vertical"
    assert g["center"] == [2.0, 2.0]
    assert g["p"] == -3.0
    assert g["directrix"]["axis"] == "y"
    assert g["directrix"]["value"] == 5.0
    assert g["foci"][0]["x"] == 2.0 and g["foci"][0]["y"] == -1.0

    # Horizontal parabola standard form: (y + 1)^2 = 8(x - 3) -> h=3, k=-1, p=2
    res_h = client.post(
        "/api/conics/solve",
        json={"input_mode": "equation", "equation": "(y + 1)^2 = 8(x - 3)"},
    )
    assert res_h.status_code == 200
    bh = res_h.json()
    assert bh["orientation"] == "horizontal"
    assert bh["parameters"]["p"] == "2"
    assert bh["parameters"]["directrix"] == "x = 1"


# ---------------------------------------------------------------------------
# 2. Equation Mode — Ellipse & Hyperbola (General & Standard, Radical c)
# ---------------------------------------------------------------------------

def test_ellipse_general_form_vertical_with_radical_c():
    # 9x^2 + 4y^2 - 18x + 16y - 11 = 0
    # => 9(x - 1)^2 + 4(y + 2)^2 = 36 => (x-1)^2/4 + (y+2)^2/9 = 1
    # Vertical ellipse: h=1, k=-2, a=3, b=2, c=sqrt(5), e=sqrt(5)/3
    res = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "9x^2 + 4y^2 - 18x + 16y - 11 = 0",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["conic_type"] == "ellipse"
    assert body["orientation"] == "vertical"
    assert body["parameters"]["h"] == "1"
    assert body["parameters"]["k"] == "-2"
    assert body["parameters"]["a"] == "3"
    assert body["parameters"]["b"] == "2"
    assert body["parameters"]["c"] == r"\sqrt{5}"
    assert body["parameters"]["eccentricity"] == r"\frac{\sqrt{5}}{3}"
    assert body["standard_equation_latex"] == r"\frac{(x - 1)^2}{4} + \frac{(y + 2)^2}{9} = 1"
    assert len(body["graph"]["co_vertices"]) == 2


def test_hyperbola_horizontal_and_vertical_with_asymptotes_and_radical_c():
    # Horizontal standard form with radical c: x^2/9 - y^2/4 = 1 -> a=3, b=2, c=sqrt(13)
    res_h = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": r"\frac{x^2}{9} - \frac{y^2}{4} = 1",
        },
    )
    assert res_h.status_code == 200
    bh = res_h.json()
    assert bh["conic_type"] == "hyperbola"
    assert bh["orientation"] == "horizontal"
    assert bh["parameters"]["a"] == "3"
    assert bh["parameters"]["b"] == "2"
    assert bh["parameters"]["c"] == r"\sqrt{13}"
    assert bh["parameters"]["eccentricity"] == r"\frac{\sqrt{13}}{3}"
    assert len(bh["graph"]["asymptotes"]) == 2

    # Vertical general form: 4y^2 - 9x^2 - 16y - 18x - 29 = 0
    # => 4(y - 2)^2 - 9(x + 1)^2 = 36 => (y-2)^2/9 - (x+1)^2/4 = 1 -> h=-1, k=2, a=3, b=2, c=sqrt(13)
    res_v = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "4y^2 - 9x^2 - 16y - 18x - 29 = 0",
            "requested_questions": ["standard_equation", "directrix_or_asymptotes"],
        },
    )
    assert res_v.status_code == 200
    bv = res_v.json()
    assert bv["conic_type"] == "hyperbola"
    assert bv["orientation"] == "vertical"
    assert bv["parameters"]["h"] == "-1"
    assert bv["parameters"]["k"] == "2"
    assert [b["question_id"] for b in bv["blocks"]] == [
        "standard_equation",
        "directrix_or_asymptotes",
    ]
    # Graph omitted when 'graph' was filtered out of requested_questions
    assert bv["graph"] is None


# ---------------------------------------------------------------------------
# 3. Conditions Mode — BacII Parabola + Unknown Point Query + Ellipse/Hyperbola
# ---------------------------------------------------------------------------

def test_conditions_mode_bacii_parabola_vertex_passing_point_and_unknown_point():
    """
    Classic BacII example:
      Parabola with vertex (0, 0), horizontal axis (Ox), passing through A(2, 4) -> y^2 = 8x.
      Find x_1 such that B(x_1, -8) lies on the parabola -> x_1 = 8.
    """
    res = client.post(
        "/api/conics/solve",
        json={
            "conic_type": "parabola",
            "input_mode": "conditions",
            "conditions": {
                "orientation": "horizontal",
                "vertex": {"label": "O", "x": 0, "y": 0},
                "passing_point": {"label": "A", "x": 2, "y": 4},
                "unknown_point_queries": [
                    {"label": "B", "x": "x_1", "y": -8, "unknown_var": "x_1"}
                ],
            },
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["verified"] is True
    assert body["standard_equation_latex"] == "y^2 = 8x"
    assert body["parameters"]["p"] == "2"

    unk = body["parameters"]["unknown_points"]
    assert len(unk) == 1
    assert unk[0]["label"] == "B"
    assert unk[0]["unknown"] == "x_1"
    assert unk[0]["values_latex"] == ["8"]

    # Check MoEYS LaTeX connectors & boxed conclusion
    std_block = next(b for b in body["blocks"] if b["question_id"] == "standard_equation")
    all_step_tex = "\n".join(s["formal_latex"] for s in std_block["steps"])
    assert "ដោយកំពូលត្រង់" in all_step_tex
    assert r"\boxed{y^2 = 8x}" in all_step_tex

    # Check graph includes notable labeled points A(2,4) and B(8,-8)
    labels = {pt["label"]: (pt["x"], pt["y"]) for pt in body["graph"]["notable_points"]}
    assert labels["A"] == (2.0, 4.0)
    assert labels["B"] == (8.0, -8.0)


def test_conditions_mode_focus_directrix_and_ellipse_center_vertex_focus():
    # Parabola from focus F(1, 5) and directrix y = 1 -> vertex (1, 3), p = 2, (x-1)^2 = 8(y-3)
    res_p = client.post(
        "/api/conics/solve",
        json={
            "conic_type": "parabola",
            "input_mode": "conditions",
            "conditions": {
                "focus": {"x": 1, "y": 5},
                "directrix": {"axis": "y", "value": 1},
            },
        },
    )
    assert res_p.status_code == 200
    assert res_p.json()["standard_equation_latex"] == "(x - 1)^2 = 8(y - 3)"

    # Ellipse from center (1, -1), vertex (6, -1), focus (4, -1) -> a=5, c=3, b=4
    res_e = client.post(
        "/api/conics/solve",
        json={
            "conic_type": "ellipse",
            "input_mode": "conditions",
            "conditions": {
                "center": {"x": 1, "y": -1},
                "vertex": {"x": 6, "y": -1},
                "focus": {"x": 4, "y": -1},
            },
        },
    )
    assert res_e.status_code == 200
    be = res_e.json()
    assert be["standard_equation_latex"] == r"\frac{(x - 1)^2}{25} + \frac{(y + 1)^2}{16} = 1"
    assert be["parameters"]["b"] == "4"
    assert be["parameters"]["eccentricity"] == r"\frac{3}{5}"


# ---------------------------------------------------------------------------
# 4. Cross-Term (`xy`) Implicit Multiplication & Cancellation Regression Tests
# ---------------------------------------------------------------------------

def test_cancelling_xy_cross_term_solves_vertical_hyperbola():
    """(2x - 3y)^2 = 6(3y^2 - 2xy - 6) expands & cancels -12xy -> y^2/4 - x^2/9 = 1."""
    res = client.post(
        "/api/conics/solve",
        json={
            "conic_type": "hyperbola",
            "input_mode": "equation",
            "equation": "(2x - 3y)^2 = 6(3y^2 - 2xy - 6)",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["conic_type"] == "hyperbola"
    assert body["orientation"] == "vertical"
    assert body["verified"] is True
    assert body["standard_equation_latex"] == r"\frac{y^2}{4} - \frac{x^2}{9} = 1"
    assert body["parameters"]["a"] == "2"
    assert body["parameters"]["b"] == "3"
    assert body["parameters"]["c"] == r"\sqrt{13}"

    std_blk = next(b for b in body["blocks"] if b["question_id"] == "standard_equation")
    # Verify expansion step with -12xy on both sides is shown cleanly
    assert any(
        s["connector_km"] == "គេបាន" and "12 x y" in s["formal_latex"]
        for s in std_blk["steps"]
    )
    # Verify sequential step numbering (1, 2, 3, ...)
    assert [s["step_number"] for s in std_blk["steps"]] == list(
        range(1, len(std_blk["steps"]) + 1)
    )


def test_non_cancelling_xy_and_invalid_vars_rejected_cleanly():
    # Non-cancelling xy -> rejected as rotated conic (NOT unknown identifier 'xy')
    res_xy = client.post(
        "/api/conics/solve",
        json={"input_mode": "equation", "equation": "x^2 + xy + y^2 = 1"},
    )
    assert res_xy.status_code == 400
    body_xy = res_xy.json()
    assert "xy" in body_xy["message_km"]
    assert "rotated" in body_xy["message_en"].lower()

    # Non-cancelling yx -> also parsed as x*y and rejected as rotated conic
    res_yx = client.post(
        "/api/conics/solve",
        json={"input_mode": "equation", "equation": "x^2 + 2yx + y^2 = 1"},
    )
    assert res_yx.status_code == 400
    assert "rotated" in res_yx.json()["message_en"].lower()

    # Genuinely invalid variables (`a`, `z`, `t`, `k`) still rejected cleanly
    for bad_var_eq in ("x^2 + a*y^2 = 1", "x^2 + z^2 = 1", "t^2 - y^2 = 4", "kx^2 + y^2 = 1"):
        res_v = client.post(
            "/api/conics/solve",
            json={"input_mode": "equation", "equation": bad_var_eq},
        )
        assert res_v.status_code == 400
        assert res_v.json()["message_km"]
        assert "only use variables x and y" in res_v.json()["message_en"]


# ---------------------------------------------------------------------------
# 5. Invalid / Degenerate Conic Rejection (Bilingual HTTP 400 — Never 500)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "bad_eq",
    [
        "x^2 + y^2 + 5 = 0",          # Empty / imaginary conic
        "2x + 3y - 6 = 0",            # Line (degree 1)
        "x^3 + y^2 - 1 = 0",          # Cubic (degree 3)
        "x^2 - y^2 = 0",              # Degenerate intersecting lines
        "x^2 + xy + y^2 = 1",         # Rotated xy term
        "y^2 - 4y + 4 = 0",           # Degenerate parabola (no x term)
        "__import__('os').system('x') = 0",  # Unsafe code injection
    ],
)
def test_invalid_and_degenerate_conics_rejected_cleanly(bad_eq: str):
    res = client.post(
        "/api/conics/solve",
        json={"input_mode": "equation", "equation": bad_eq},
    )
    assert res.status_code == 400
    body = res.json()
    assert body["status"] == "error"
    assert body["message_km"]
    assert body["message_en"]


# ---------------------------------------------------------------------------
# 5. Mocked Read-Only OCR (`POST /api/conics/scan`) -> Direct `/api/conics/solve`
# ---------------------------------------------------------------------------

def test_conics_scan_mocked_ocr_conditions_and_equation_and_errors(
    monkeypatch: pytest.MonkeyPatch,
):
    # 5a. Conditions mode scan (BacII parabola + unknown point B(x_1, -8)) -> feeds directly into /solve
    mock_cond = json.dumps(
        {
            "status": "ok",
            "conic_type": "parabola",
            "input_mode": "conditions",
            "equation": None,
            "conditions": {
                "orientation": "horizontal",
                "vertex": {"label": "O", "x": "0", "y": "0"},
                "passing_point": {"label": "A", "x": "2", "y": "4"},
                "unknown_point_queries": [
                    {"label": "B", "x": "x_1", "y": "-8", "unknown_var": "x_1"}
                ],
            },
            "requested_questions": ["standard_equation", "unknown_points", "graph"],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_cond)

    scan_res = client.post(
        "/api/conics/scan",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert scan_res.status_code == 200
    scan_body = scan_res.json()
    assert scan_body["conic_type"] == "parabola"
    assert scan_body["input_mode"] == "conditions"
    assert scan_body["requested_questions"] == [
        "standard_equation",
        "unknown_points",
        "graph",
    ]

    # Pipe scan response directly into `/api/conics/solve`
    solve_res = client.post("/api/conics/solve", json=scan_body)
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["standard_equation_latex"] == "y^2 = 8x"
    assert sb["parameters"]["unknown_points"][0]["values_latex"] == ["8"]
    assert [b["question_id"] for b in sb["blocks"]] == [
        "standard_equation",
        "unknown_points",
    ]
    assert sb["graph"] is not None

    # 5b. Malformed JSON from Vision -> clean HTTP 422
    _patch_gemini_mock(monkeypatch, raw_text="not valid json {{{")
    bad_json = client.post(
        "/api/conics/scan",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert bad_json.status_code == 422
    assert bad_json.json()["status"] == "error"

    # 5c. Non-conic photo -> clean HTTP 400
    _patch_gemini_mock(
        monkeypatch,
        raw_text=json.dumps(
            {
                "status": "no_conic_problem",
                "conic_type": None,
                "input_mode": "equation",
                "equation": None,
                "conditions": None,
                "requested_questions": [],
            }
        ),
    )
    no_conic = client.post(
        "/api/conics/scan",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert no_conic.status_code == 400
    assert no_conic.json()["status"] == "error"


# ---------------------------------------------------------------------------
# 6. Grade 12 Conics Upgrade Regression Tests
#    (Axis Intersections, Eccentricity, Tangents, Scaled Hyperbola, Inverse Construct, Localized OCR)
# ---------------------------------------------------------------------------

def test_axis_intersections_exact_radicals_and_no_real_ox():
    # x^2 + 4y^2 - 2x + 16y + 13 = 0
    # Ox (y = 0): x^2 - 2x + 13 = 0 -> Delta = -48 < 0 (no real Ox intersection)
    # Oy (x = 0): 4y^2 + 16y + 13 = 0 -> y = -2 ± sqrt(3)/2
    res1 = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "x^2 + 4y^2 - 2x + 16y + 13 = 0",
            "requested_questions": ["standard_equation", "axis_intersections", "graph"],
        },
    )
    assert res1.status_code == 200
    b1 = res1.json()
    assert b1["status"] == "solved"
    assert b1["verified"] is True
    ax1 = b1["parameters"]["axis_intersections"]
    assert ax1["ox_coords_latex"] == []
    assert len(ax1["oy_coords_latex"]) == 2
    assert any(r"\sqrt{3}" in coord for coord in ax1["oy_coords_latex"])
    assert len(b1["graph"]["axis_intersections"]) == 2
    ax_block = next(b for b in b1["blocks"] if b["question_id"] == "axis_intersections")
    assert any(r"\Delta" in s["formal_latex"] for s in ax_block["steps"])

    # 25x^2 + 12y^2 = 300 -> Ox: (±2*sqrt(3), 0), Oy: (0, ±5)
    res2 = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "25x^2 + 12y^2 = 300",
            "requested_questions": ["axis_intersections", "graph"],
        },
    )
    assert res2.status_code == 200
    b2 = res2.json()
    ax2 = b2["parameters"]["axis_intersections"]
    assert ax2["ox_coords_latex"] == [r"- 2 \sqrt{3}", r"2 \sqrt{3}"]
    assert ax2["oy_coords_latex"] == ["-5", "5"]
    assert len(b2["graph"]["axis_intersections"]) == 4


def test_eccentricity_ellipse_hyperbola_and_parabola():
    # Ellipse x^2/25 + y^2/9 = 1 -> a=5, b=3, c=4, e = 4/5
    res_e = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": r"\frac{x^2}{25} + \frac{y^2}{9} = 1",
            "requested_questions": ["eccentricity"],
        },
    )
    assert res_e.status_code == 200
    be = res_e.json()
    assert be["parameters"]["eccentricity"] == r"\frac{4}{5}"
    ecc_blk_e = next(b for b in be["blocks"] if b["question_id"] == "eccentricity")
    assert ecc_blk_e["final_answer_latex"] == r"e = \frac{4}{5}"

    # Hyperbola x^2/9 - y^2/16 = 1 -> a=3, b=4, c=5, e = 5/3
    res_h = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": r"\frac{x^2}{9} - \frac{y^2}{16} = 1",
            "requested_questions": ["eccentricity"],
        },
    )
    assert res_h.status_code == 200
    bh = res_h.json()
    assert bh["parameters"]["eccentricity"] == r"\frac{5}{3}"
    ecc_blk_h = next(b for b in bh["blocks"] if b["question_id"] == "eccentricity")
    assert ecc_blk_h["final_answer_latex"] == r"e = \frac{5}{3}"

    # Parabola y^2 = 8x -> e = 1
    res_p = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "y^2 = 8x",
            "requested_questions": ["eccentricity"],
        },
    )
    assert res_p.status_code == 200
    assert res_p.json()["parameters"]["eccentricity"] == "1"


def test_tangent_ellipse_from_external_point():
    # 4x^2 + y^2 = 4 through external point (3, 0) -> m = ±sqrt(2)/2
    res = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "4x^2 + y^2 = 4",
            "tangent_spec": {
                "mode": "from_point",
                "point": {"label": "M", "x": 3, "y": 0},
            },
            "requested_questions": ["standard_equation", "tangent", "graph"],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verified"] is True
    tan = body["parameters"]["tangents"]
    assert tan["mode"] == "from_point"
    assert len(tan["lines_latex"]) == 2
    assert tan["slopes_latex"] == [r"- \frac{\sqrt{2}}{2}", r"\frac{\sqrt{2}}{2}"]
    assert len(tan["contact_points_latex"]) == 2
    assert len(body["graph"]["tangents"]) == 2
    assert len(body["graph"]["tangent_contacts"]) == 2


def test_tangent_parabola_parallel_perpendicular_and_at_point():
    # 1) y^2 = 16x parallel to 3x - 2y + 6 = 0 -> y = (3/2)x + 8/3
    res_par = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "y^2 = 16x",
            "tangent_spec": {
                "mode": "parallel",
                "line_equation": "3x - 2y + 6 = 0",
            },
            "requested_questions": ["tangent", "graph"],
        },
    )
    assert res_par.status_code == 200
    b_par = res_par.json()
    tan_par = b_par["parameters"]["tangents"]
    assert tan_par["lines_latex"] == [r"y = \frac{3}{2}x + \frac{8}{3}"]
    assert len(b_par["graph"]["tangents"]) == 1

    # 2) y^2 = 8x perpendicular to 2x + 2y - 3 = 0 -> slope m = 1 -> y = x + 2
    res_perp = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "y^2 = 8x",
            "tangent_spec": {
                "mode": "perpendicular",
                "line_a": 2,
                "line_b": 2,
                "line_c": -3,
            },
            "requested_questions": ["tangent"],
        },
    )
    assert res_perp.status_code == 200
    assert res_perp.json()["parameters"]["tangents"]["lines_latex"] == ["y = x + 2"]

    # 3) y^2 = 8x at point M(2, 4) -> y = x + 2
    res_at = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "y^2 = 8x",
            "tangent_spec": {
                "mode": "at_point",
                "point": {"label": "M", "x": 2, "y": 4},
            },
            "requested_questions": ["tangent"],
        },
    )
    assert res_at.status_code == 200
    assert res_at.json()["parameters"]["tangents"]["lines_latex"] == ["y = x + 2"]


def test_scaled_standard_hyperbola_parses_cleanly():
    # (y - 1)^2 / 4 - 9(x - 2)^2 / 4 = 1 -> vertical hyperbola h=2, k=1, a=2, b=2/3
    res = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": r"\frac{(y-1)^2}{4} - \frac{9(x-2)^2}{4} = 1",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["verified"] is True
    assert body["conic_type"] == "hyperbola"
    assert body["orientation"] == "vertical"
    assert body["parameters"]["h"] == "2"
    assert body["parameters"]["k"] == "1"
    assert body["parameters"]["a"] == "2"
    assert body["parameters"]["b"] == r"\frac{2}{3}"


def test_inverse_construct_ellipse_foci_sum_and_center_focus_point():
    # Foci (0, 0), (4, 0) and 2a = 10 -> (x - 2)^2 / 25 + y^2 / 21 = 1
    res = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "ellipse",
            "conditions": {
                "foci": [{"x": 0, "y": 0}, {"x": 4, "y": 0}],
                "distance_sum": 10,
            },
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["verified"] is True
    assert body["standard_equation_latex"] == r"\frac{(x - 2)^2}{25} + \frac{y^2}{21} = 1"
    assert body["parameters"]["h"] == "2"
    assert body["parameters"]["k"] == "0"
    assert body["parameters"]["a"] == "5"
    assert body["parameters"]["b"] == r"\sqrt{21}"

    # Center (0, 0), focus (3, 0), passing point P(0, 4) -> a=5, b=4, x^2/25 + y^2/16 = 1
    res_cfp = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "ellipse",
            "conditions": {
                "center": {"x": 0, "y": 0},
                "focus": {"x": 3, "y": 0},
                "passing_point": {"label": "P", "x": 0, "y": 4},
            },
        },
    )
    assert res_cfp.status_code == 200
    assert res_cfp.json()["standard_equation_latex"] == r"\frac{x^2}{25} + \frac{y^2}{16} = 1"


def test_inverse_construct_hyperbola_foci_and_asymptotes():
    # Foci (0, 0), (8, 0) and asymptotes y = ±2(x - 4)
    # => h=4, k=0, c=4, m=2 => a^2 = 16/5, b^2 = 64/5
    res = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "hyperbola",
            "conditions": {
                "foci": [{"x": 0, "y": 0}, {"x": 8, "y": 0}],
                "asymptote_equation": r"y = \pm 2(x - 4)",
            },
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "solved"
    assert body["verified"] is True
    assert body["conic_type"] == "hyperbola"
    assert body["orientation"] == "horizontal"
    assert body["standard_equation_latex"] == r"\frac{(x - 4)^2}{\frac{16}{5}} - \frac{y^2}{\frac{64}{5}} = 1"
    assert body["parameters"]["h"] == "4"
    assert body["parameters"]["k"] == "0"
    assert body["parameters"]["c"] == "4"


def test_inverse_construct_parabola_vertex_point_and_focus_directrix():
    # 1) Vertex V(3, -5), passes through A(5, 3), vertical axis -> (x - 3)^2 = (1/2)(y + 5)
    res_vp = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "parabola",
            "conditions": {
                "orientation": "vertical",
                "vertex": {"label": "V", "x": 3, "y": -5},
                "passing_point": {"label": "A", "x": 5, "y": 3},
            },
        },
    )
    assert res_vp.status_code == 200
    b_vp = res_vp.json()
    assert b_vp["status"] == "solved"
    assert b_vp["verified"] is True
    assert b_vp["orientation"] == "vertical"
    assert b_vp["standard_equation_latex"] == r"(x - 3)^2 = \frac{1}{2}(y + 5)"
    assert b_vp["parameters"]["p"] == r"\frac{1}{8}"

    # 2) Focus F(3, 0) + directrix x = -3 -> vertex (0, 0), p = 3, y^2 = 12x
    res_fd = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "parabola",
            "conditions": {
                "focus": {"label": "F", "x": 3, "y": 0},
                "directrix": {"axis": "x", "value": -3},
            },
        },
    )
    assert res_fd.status_code == 200
    b_fd = res_fd.json()
    assert b_fd["standard_equation_latex"] == "y^2 = 12x"
    assert b_fd["parameters"]["p"] == "3"


def test_conics_ocr_localized_warnings_and_tangent_extraction(
    monkeypatch: pytest.MonkeyPatch,
):
    # Raw English note must NEVER leak into warnings_km; Khmer fallback must be localized
    mock_payload = json.dumps(
        {
            "status": "ok",
            "conic_type": "parabola",
            "input_mode": "equation",
            "equation": "y^2 = 16x",
            "conditions": None,
            "tangent_spec": {
                "mode": "parallel",
                "line_equation": "3x - 2y + 6 = 0",
            },
            "requested_questions": ["standard_equation", "tangent", "axis_intersections"],
            "notes": "Handwritten minus sign on line equation was slightly faint.",
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_payload)

    res = client.post(
        "/api/conics/scan",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["tangent_spec"]["mode"] == "parallel"
    assert body["tangent_spec"]["line_equation"] == "3x - 2y + 6 = 0"
    assert "tangent" in body["requested_questions"]
    assert "axis_intersections" in body["requested_questions"]
    assert len(body["warnings_en"]) >= 1
    assert "faint" in body["warnings_en"][0]
    assert len(body["warnings_km"]) >= 1
    assert "faint" not in body["warnings_km"][0]
    assert any("\u1780" <= ch <= "\u17ff" for ch in body["warnings_km"][0])


def test_construct_fractional_and_radical_mathlive_inputs():
    # 1) Ellipse with center (0, 0) and intercepts (2, 0) & (0, 1/3) via MathLive `\frac{1}{3}`
    res_e = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "ellipse",
            "conditions": {
                "center": {"label": "I", "x": "0", "y": "0"},
                "x_intercepts": ["2"],
                "y_intercepts": [r"\frac{1}{3}"],
            },
        },
    )
    assert res_e.status_code == 200
    be = res_e.json()
    assert be["status"] == "solved"
    assert be["verified"] is True
    assert be["parameters"]["a"] == "2"
    assert be["parameters"]["b"] == r"\frac{1}{3}"
    assert be["standard_equation_latex"] == r"\frac{x^2}{4} + \frac{y^2}{\frac{1}{9}} = 1"

    # 2) Ellipse with compact MathLive `\frac13` and `\sqrt{2}` coordinates
    res_e2 = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "ellipse",
            "conditions": {
                "center": {"label": "I", "x": "0", "y": "0"},
                "x_intercepts": [r"-\sqrt{2}", r"\sqrt{2}"],
                "y_intercepts": [r"-\frac13", r"\frac13"],
            },
        },
    )
    assert res_e2.status_code == 200
    be2 = res_e2.json()
    assert be2["parameters"]["a"] == r"\sqrt{2}"
    assert be2["parameters"]["b"] == r"\frac{1}{3}"


def test_construct_hyperbola_fractional_asymptote_and_radical_tangent():
    # Hyperbola vertices (-4, 0), (4, 0) + asymptote slope `\frac{3}{4}` -> a=4, b=3, c=5
    res_h = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "hyperbola",
            "conditions": {
                "vertices": [{"x": "-4", "y": "0"}, {"x": "4", "y": "0"}],
                "asymptote_equation": r"\frac{3}{4}",
            },
        },
    )
    assert res_h.status_code == 200
    bh = res_h.json()
    assert bh["status"] == "solved"
    assert bh["verified"] is True
    assert bh["parameters"]["a"] == "4"
    assert bh["parameters"]["b"] == "3"
    assert bh["parameters"]["c"] == "5"
    assert bh["standard_equation_latex"] == r"\frac{x^2}{16} - \frac{y^2}{9} = 1"

    # Same with plain `3/4`
    res_h2 = client.post(
        "/api/conics/construct",
        json={
            "conic_type": "hyperbola",
            "conditions": {
                "vertices": [{"x": "-4", "y": "0"}, {"x": "4", "y": "0"}],
                "asymptote_equation": "3/4",
            },
        },
    )
    assert res_h2.status_code == 200
    assert res_h2.json()["standard_equation_latex"] == r"\frac{x^2}{16} - \frac{y^2}{9} = 1"

    # Tangent at point with MathLive radical coordinate on y^2 = 8x: M(1/2, 2) -> y = 2x + 1
    res_t = client.post(
        "/api/conics/solve",
        json={
            "input_mode": "equation",
            "equation": "y^2 = 8x",
            "tangent_spec": {
                "mode": "at_point",
                "point": {"label": "M", "x": r"\frac{1}{2}", "y": "2"},
            },
            "requested_questions": ["tangent"],
        },
    )
    assert res_t.status_code == 200
    assert res_t.json()["parameters"]["tangents"]["lines_latex"] == ["y = 2x + 1"]
