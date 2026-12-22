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
