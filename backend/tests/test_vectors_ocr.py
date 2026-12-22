r"""
Mocked Unit & Integration Tests for `POST /api/vectors/ocr` — KhmerMath

CRITICAL: All Gemini Vision HTTP calls are strictly mocked via `monkeypatch`
(zero external network traffic during pytest).
"""

from __future__ import annotations

import base64
import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.vectors import reset_vector_ocr_rate_limiter
from app.main import app


client = TestClient(app)

# Valid minimal JPEG byte payload encoded as base64
_TINY_JPEG_B64 = base64.b64encode(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9").decode("ascii")


class _MockGeminiResponse:
    def __init__(self, status_code: int, body: Any) -> None:
        self.status_code = status_code
        self._body = body

    def json(self) -> Any:
        return self._body


def _gemini_payload_for_text(raw_text: str) -> dict[str, Any]:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": raw_text}],
                }
            }
        ]
    }


def _patch_gemini_mock(
    monkeypatch: pytest.MonkeyPatch,
    *,
    raw_text: str,
    status_code: int = 200,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-mock-key-never-real")

    async def _fake_post(self, url: str, headers: dict, json: dict):  # noqa: A002
        return _MockGeminiResponse(status_code, _gemini_payload_for_text(raw_text))

    monkeypatch.setattr(httpx.AsyncClient, "post", _fake_post)


@pytest.fixture(autouse=True)
def _reset_limiter():
    reset_vector_ocr_rate_limiter()
    yield
    reset_vector_ocr_rate_limiter()


# ---------------------------------------------------------------------------
# 1. MOF 2026 VI. A. End-to-End Mocked OCR -> Live `/api/vectors/solve`
# ---------------------------------------------------------------------------

def test_vector_ocr_mof_2026_vi_a_passes_directly_into_solve(monkeypatch: pytest.MonkeyPatch):
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "-2", "z": "0"},
                {"label": "B", "x": "-2", "y": "0", "z": "-1"},
                {"label": "C", "x": "-2", "y": "-1", "z": "2"},
                {"label": "D", "x": "-2", "y": "1", "z": "-2"},
                {"label": "E", "x": "2", "y": "5", "z": "-2"},
                {"label": "F", "x": "-1", "y": "0", "z": "-2"},
            ],
            "tasks": [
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
            "unsupported_questions": [],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["status"] == "ok"
    assert ocr_body["dimension"] == 3
    assert len(ocr_body["points"]) == 6
    assert len(ocr_body["tasks"]) == 2
    assert ocr_body["unsupported_questions"] == []

    # Feed OCR output directly into `POST /api/vectors/solve`
    solve_payload = {
        "points": {
            pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]
        },
        "operations": ocr_body["tasks"],
    }
    solve_res = client.post("/api/vectors/solve", json=solve_payload)
    assert solve_res.status_code == 200
    solve_body = solve_res.json()
    assert solve_body["status"] == "solved"
    assert solve_body["verified"] is True
    assert solve_body["results"]["vectors"]["AC"] == ["-3", "1", "2"]
    assert solve_body["results"]["vectors"]["AE"] == ["1", "7", "-2"]
    assert solve_body["results"]["vectors"]["BD"] == ["0", "1", "-1"]
    assert solve_body["results"]["vectors"]["BF"] == ["1", "0", "-1"]
    assert solve_body["results"]["vectors"]["DF"] == ["1", "-1", "0"]
    assert solve_body["results"]["right_triangle"]["is_right_triangle"] is True


# ---------------------------------------------------------------------------
# 2. Partial Scan with `unsupported_questions` + Undefined-Point Task Filter
# ---------------------------------------------------------------------------

def test_vector_ocr_partial_scan_keeps_supported_tasks_and_lists_unsupported(
    monkeypatch: pytest.MonkeyPatch,
):
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "-1/2", "z": "0"},
                {"label": "B", "x": "2", "y": "1", "z": "3"},
                {"label": "C", "x": "0", "y": "2", "z": "1"},
            ],
            "tasks": [
                {"kind": "point_vector", "pairs": [["A", "B"], ["A", "C"], ["A", "Z"]]},
                {"kind": "triangle_area", "points": ["A", "B", "C"]},
                # Malformed task referencing undefined point Z -> filtered cleanly
                {"kind": "dot", "u": "AB", "v": "AZ"},
            ],
            "unsupported_questions": ["រកបន្ទាត់ប្រសព្វរវាងប្លង់ (P) និងប្លង់ (Q)"],
            "notes": "សូមពិនិត្យសញ្ញា -1/2 នៃចំណុច A",
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/png"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["dimension"] == 3
    assert len(body["points"]) == 3
    assert body["points"][0]["y"] == "-1/2"
    # Invalid pair ["A", "Z"] and dot referencing AZ were stripped safely
    assert len(body["tasks"]) == 2
    assert body["tasks"][0]["pairs"] == [["A", "B"], ["A", "C"]]
    assert body["tasks"][1]["kind"] == "triangle_area"
    assert body["unsupported_questions"] == ["រកបន្ទាត់ប្រសព្វរវាងប្លង់ (P) និងប្លង់ (Q)"]
    assert body["notes"] is not None


# ---------------------------------------------------------------------------
# 3. 2D Scan + Filtering 3D-Only Cross Product Cleanly
# ---------------------------------------------------------------------------

def test_vector_ocr_2d_points_filters_cross_to_unsupported(
    monkeypatch: pytest.MonkeyPatch,
):
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 2,
            "points": [
                {"label": "A", "x": "1", "y": "2"},
                {"label": "B", "x": "4", "y": "6"},
                {"label": "C", "x": "0", "y": "5"},
            ],
            "tasks": [
                {"kind": "magnitude", "from_pt": "A", "to_pt": "B"},
                {"kind": "cross", "u": "AB", "v": "AC"},
            ],
            "unsupported_questions": [],
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/webp"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["dimension"] == 2
    assert all(pt["z"] is None for pt in body["points"])
    assert len(body["tasks"]) == 1
    assert body["tasks"][0]["kind"] == "magnitude"
    assert len(body["unsupported_questions"]) == 1


# ---------------------------------------------------------------------------
# 4. Invalid File Type, Non-Vector Image, Malformed JSON & Injection Rejection
# ---------------------------------------------------------------------------

def test_vector_ocr_rejects_invalid_mime_non_vector_and_malformed_json(
    monkeypatch: pytest.MonkeyPatch,
):
    # 4a. Invalid MIME type -> clean HTTP 400 (no Vision call needed)
    bad_mime = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "application/pdf"},
    )
    assert bad_mime.status_code == 400
    assert bad_mime.json()["status"] == "error"
    assert bad_mime.json()["message_km"]

    # 4b. Non-vector image -> clean HTTP 400
    _patch_gemini_mock(
        monkeypatch,
        raw_text=json.dumps(
            {
                "status": "no_vector_problem",
                "dimension": 3,
                "points": [],
                "tasks": [],
                "unsupported_questions": [],
            }
        ),
    )
    no_vec = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert no_vec.status_code == 400
    assert no_vec.json()["status"] == "error"
    assert no_vec.json()["message_km"]

    # 4c. Malformed non-JSON Vision response -> clean HTTP 422 (never 500)
    _patch_gemini_mock(monkeypatch, raw_text="not valid json {{{")
    bad_json = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert bad_json.status_code == 422
    assert bad_json.json()["status"] == "error"
    assert bad_json.json()["message_km"]

    # 4d. Unsafe code injection in Vision coordinate output -> stripped -> clean HTTP 400
    _patch_gemini_mock(
        monkeypatch,
        raw_text=json.dumps(
            {
                "status": "ok",
                "dimension": 3,
                "points": [
                    {"label": "A", "x": "__import__('os').system('ls')", "y": "0", "z": "0"},
                    {"label": "B", "x": "1", "y": "2", "z": "3"},
                ],
                "tasks": [],
                "unsupported_questions": [],
            }
        ),
    )
    inj = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert inj.status_code == 400
    assert inj.json()["status"] == "error"


# ---------------------------------------------------------------------------
# 5. Live-Scan Regression: Negated Collinearity + 3-Point Plane Equation
# ---------------------------------------------------------------------------

def test_vector_ocr_live_scan_non_collinear_and_plane_solves_end_to_end(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    Mock Vision returning the scanned BacII problem:
      A(1,0,1), B(2,1,2), C(2,3,1)
      1) ទាញថាបីចំណុច A, B, C រត់មិនត្រង់ជួរទេ
      2) សរសេរសមីការប្លង់មួយដែលកាត់តាម A, B, C
    Verify BOTH map into `tasks`, `unsupported_questions == []`, and feed
    straight into `POST /api/vectors/solve` with HTTP 200.
    """
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "0", "z": "1"},
                {"label": "B", "x": "2", "y": "1", "z": "2"},
                {"label": "C", "x": "2", "y": "3", "z": "1"},
            ],
            "tasks": [
                {"kind": "collinear", "points": ["A", "B", "C"]},
                {"kind": "plane_equation", "points": ["A", "B", "C"], "label": "P"},
            ],
            "unsupported_questions": [],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert [t["kind"] for t in ocr_body["tasks"]] == ["collinear", "plane_equation"]

    solve_payload = {
        "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
        "operations": ocr_body["tasks"],
    }
    solve_res = client.post("/api/vectors/solve", json=solve_payload)
    assert solve_res.status_code == 200
    solve_body = solve_res.json()
    assert solve_body["status"] == "solved"
    assert solve_body["verified"] is True
    assert solve_body["results"]["collinear"]["is_collinear"] is False
    assert solve_body["results"]["plane_equation"]["equation_latex"] == "3x - y - 2z - 1 = 0"
    assert "រត់មិនត្រង់ជួរទេ" in solve_body["final_answer_latex"]


def test_vector_ocr_rescues_negated_collinearity_and_plane_from_unsupported(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    Even if Gemini Vision mistakenly places negated Khmer collinearity or a 3-point
    plane equation into `unsupported_questions`, post-processing rescues BOTH cleanly
    into `tasks` with `unsupported_questions == []` and solves with HTTP 200.
    """
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "0", "z": "1"},
                {"label": "B", "x": "2", "y": "1", "z": "2"},
                {"label": "C", "x": "2", "y": "3", "z": "1"},
            ],
            "tasks": [],
            "unsupported_questions": [
                "ទាញថាបីចំណុច A, B, C រត់មិនត្រង់ជួរទេ",
                "សរសេរសមីការប្លង់មួយដែលកាត់តាម A, B, C",
            ],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert [t["kind"] for t in ocr_body["tasks"]] == ["collinear", "plane_equation"]

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    assert solve_res.json()["results"]["plane_equation"]["equation_latex"] == "3x - y - 2z - 1 = 0"


def test_vector_ocr_maps_line_distance_and_sphere_tasks_cleanly(
    monkeypatch: pytest.MonkeyPatch,
):
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "O", "x": "0", "y": "0", "z": "0"},
                {"label": "A", "x": "1", "y": "0", "z": "1"},
                {"label": "B", "x": "2", "y": "1", "z": "2"},
                {"label": "C", "x": "2", "y": "3", "z": "1"},
            ],
            "tasks": [
                {"kind": "line_equation", "from_pt": "A", "to_pt": "B", "label": "d"},
                {
                    "kind": "point_to_plane_distance",
                    "point": "O",
                    "plane_coeffs": ["3", "-1", "-2", "-1"],
                    "label": "P",
                },
                {"kind": "sphere_equation", "diameter": ["A", "B"], "label": "S"},
            ],
            "unsupported_questions": ["គណនាមុំរវាងបន្ទាត់ (d) និងប្លង់ (P)"],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert [t["kind"] for t in ocr_body["tasks"]] == [
        "line_equation",
        "point_to_plane_distance",
        "sphere_equation",
    ]
    # Genuinely unsupported angle-between-line-and-plane stays in unsupported_questions
    assert ocr_body["unsupported_questions"] == ["គណនាមុំរវាងបន្ទាត់ (d) និងប្លង់ (P)"]

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["verified"] is True
    assert sb["results"]["point_to_plane_distance"]["distance_latex"] == r"\frac{\sqrt{14}}{14}"
    assert "line_equation" in sb["results"]
    assert "sphere_equation" in sb["results"]


# ---------------------------------------------------------------------------
# 6. MOF 2026 VI. A. Blurry Equilateral (`សម្ភ័ធ`) Rescue + BacII Proof OCR
# ---------------------------------------------------------------------------

def test_vector_ocr_rescues_blurry_equilateral_typo_in_mof_2026_vi_a(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    Mock Vision returning MOF 2026 VI. A. with A..F, 5 vectors, right triangle ACE at A,
    and blurry Khmer typo `បង្ហាញថាត្រីកោណ BDF សម្ភ័ធ` placed in `unsupported_questions`.
    Verify `សម្ភ័ធ` is rescued into `triangle_type(expected='equilateral')`,
    `unsupported_questions == []`, and passes directly into `/api/vectors/solve` with HTTP 200.
    """
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "-2", "z": "0"},
                {"label": "B", "x": "-2", "y": "0", "z": "-1"},
                {"label": "C", "x": "-2", "y": "-1", "z": "2"},
                {"label": "D", "x": "-2", "y": "1", "z": "-2"},
                {"label": "E", "x": "2", "y": "5", "z": "-2"},
                {"label": "F", "x": "-1", "y": "0", "z": "-2"},
            ],
            "tasks": [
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
            "unsupported_questions": ["បង្ហាញថាត្រីកោណ BDF សម្ភ័ធ"],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert [t["kind"] for t in ocr_body["tasks"]] == [
        "point_vector",
        "right_triangle",
        "triangle_type",
    ]
    assert ocr_body["tasks"][2]["points"] == ["B", "D", "F"]
    assert ocr_body["tasks"][2]["expected"] == "equilateral"

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["verified"] is True
    assert sb["results"]["right_triangle"]["is_right_triangle"] is True
    assert sb["results"]["triangle_type"]["actual_type"] == "equilateral"
    assert sb["results"]["triangle_type"]["matches_expected"] is True
    assert "ជាត្រីកោណសម័ង្ស" in sb["final_answer_latex"]


def test_vector_ocr_rescues_coplanar_tetrahedron_volume_and_quadrilateral(
    monkeypatch: pytest.MonkeyPatch,
):
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "0", "y": "0", "z": "0"},
                {"label": "B", "x": "1", "y": "0", "z": "0"},
                {"label": "C", "x": "1", "y": "2", "z": "0"},
                {"label": "D", "x": "0", "y": "2", "z": "0"},
                {"label": "E", "x": "0", "y": "0", "z": "3"},
            ],
            "tasks": [],
            "unsupported_questions": [
                "បង្ហាញថាបួនចំណុច A, B, C, D នៅក្នុងប្លង់តែមួយ",
                "គណនាមាឌតេត្រាអែត ABCE",
                "បង្ហាញថាចតុកោណ ABCD ជាចតុកោណកែង",
            ],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert [t["kind"] for t in ocr_body["tasks"]] == [
        "coplanar",
        "tetrahedron_volume",
        "quadrilateral_type",
    ]
    assert ocr_body["tasks"][2]["expected"] == "rectangle"

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["results"]["coplanar"]["is_coplanar"] is True
    assert sb["results"]["tetrahedron_volume"]["volume_latex"] == "1"
    assert sb["results"]["quadrilateral_type"]["actual_type"] == "rectangle"


# ---------------------------------------------------------------------------
# 7. BacII 2021–2025 OCR Regression: Radicals, Auto Right-Angle, Swapped Area & Bulk Magnitudes
# ---------------------------------------------------------------------------

def test_vector_ocr_bacii_non_collinear_unnamed_right_triangle_and_pronoun_area(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    BacII exam phrasing rescue:
      - `មិននៅលើបន្ទាត់តែមួយ` -> collinear
      - `បង្ហាញថា BCD ជាត្រីកោណកែង` (unnamed vertex) -> right_triangle(at_vertex=None)
      - `រកក្រឡាផ្ទៃរបស់វា` (swapped word order + pronoun) -> triangle_area(BCD)
    Verify `unsupported_questions == []` and end-to-end `/api/vectors/solve` HTTP 200.
    """
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "5", "y": "-5", "z": "2"},
                {"label": "B", "x": "-1", "y": "1", "z": "0"},
                {"label": "C", "x": "0", "y": "1", "z": "2"},
                {"label": "D", "x": "6", "y": "6", "z": "-1"},
            ],
            "tasks": [],
            "unsupported_questions": [
                "បង្ហាញថា A, B, C មិននៅលើបន្ទាត់តែមួយ",
                "បង្ហាញថា BCD ជាត្រីកោណកែង",
                "រកក្រឡាផ្ទៃរបស់វា",
            ],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert [t["kind"] for t in ocr_body["tasks"]] == [
        "collinear",
        "right_triangle",
        "triangle_area",
    ]
    assert ocr_body["tasks"][1]["points"] == ["B", "C", "D"]
    assert ocr_body["tasks"][1]["at_vertex"] is None
    assert ocr_body["tasks"][2]["points"] == ["B", "C", "D"]

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["verified"] is True
    assert sb["results"]["collinear"]["is_collinear"] is False
    assert sb["results"]["right_triangle"]["at_vertex"] == "C"
    assert sb["results"]["triangle_area"]["area_latex"] == r"\frac{5 \sqrt{14}}{2}"


def test_vector_ocr_radicals_and_bulk_magnitude_expansion(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    Verify:
      - Radical normalization (`√3` -> `sqrt(3)`, `-√3` -> `-sqrt(3)`)
      - Bulk magnitude expansion (`ប្រវែងវ៉ិចទ័រទាំងបួននេះ` following `MN, NP, NQ, PQ`)
    """
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "M", "x": "2", "y": "0", "z": "0"},
                {"label": "N", "x": "-1", "y": "√3", "z": "0"},
                {"label": "P", "x": "-1", "y": "-√3", "z": "0"},
                {"label": "Q", "x": "0", "y": "0", "z": "3"},
            ],
            "tasks": [
                {
                    "kind": "point_vector",
                    "pairs": [["M", "N"], ["N", "P"], ["N", "Q"], ["P", "Q"]],
                }
            ],
            "unsupported_questions": ["គណនាប្រវែងវ៉ិចទ័រទាំងបួននេះ"],
            "notes": None,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    ocr_res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert ocr_res.status_code == 200
    ocr_body = ocr_res.json()
    assert ocr_body["unsupported_questions"] == []
    assert ocr_body["points"][1]["y"] == "sqrt(3)"
    assert ocr_body["points"][2]["y"] == "-sqrt(3)"

    assert [t["kind"] for t in ocr_body["tasks"]] == [
        "point_vector",
        "magnitude",
        "magnitude",
        "magnitude",
        "magnitude",
    ]
    mag_pairs = [(t["from_pt"], t["to_pt"]) for t in ocr_body["tasks"][1:]]
    assert mag_pairs == [("M", "N"), ("N", "P"), ("N", "Q"), ("P", "Q")]

    solve_res = client.post(
        "/api/vectors/solve",
        json={
            "points": {pt["label"]: [pt["x"], pt["y"], pt["z"]] for pt in ocr_body["points"]},
            "operations": ocr_body["tasks"],
        },
    )
    assert solve_res.status_code == 200
    sb = solve_res.json()
    assert sb["verified"] is True
    assert sb["results"]["magnitudes"]["MN"] == r"2 \sqrt{3}"
    assert sb["results"]["magnitudes"]["NP"] == r"2 \sqrt{3}"


# ---------------------------------------------------------------------------
# 7. Bilingual Warning & Note Localization (Zero English Leaks in Khmer Mode)
# ---------------------------------------------------------------------------

def test_vector_ocr_localizes_english_notes_and_warnings_bilingually(
    monkeypatch: pytest.MonkeyPatch,
):
    """
    When Gemini Vision emits a raw English note (e.g. excluding a Part B conic
    parabola section), verify:
      - `notes` is preserved for backward compatibility
      - `notes_km`, `warnings`, and `warnings_km` contain natural Khmer text
        (Khmer Unicode `\u1780-\u17FF`, zero raw English sentences)
      - `notes_en` and `warnings_en` preserve the English message cleanly
    """
    english_note = (
        "Part b is a conic section (parabola) and is correctly excluded "
        "from the 3D vector points."
    )
    mock_json = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "-2", "z": "0"},
                {"label": "B", "x": "-2", "y": "0", "z": "-1"},
            ],
            "tasks": [{"kind": "point_vector", "pairs": [["A", "B"]]}],
            "unsupported_questions": [],
            "notes": english_note,
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_json)

    res = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert res.status_code == 200
    body = res.json()

    # Backward-compatible field preserved
    assert body["notes"] == english_note
    assert body["notes_en"] == english_note
    assert body["warnings_en"] == [english_note]

    # Khmer fields contain natural Khmer (zero raw English leakage)
    assert body["notes_km"] is not None
    assert "parabola" not in body["notes_km"].lower()
    assert any("\u1780" <= ch <= "\u17ff" for ch in body["notes_km"])
    assert len(body["warnings_km"]) == 1
    assert body["warnings_km"][0] == body["notes_km"]
    assert body["warnings"] == body["warnings_km"]

    # Explicit bilingual warnings returned by Vision are preserved accurately
    mock_bilingual = json.dumps(
        {
            "status": "ok",
            "dimension": 3,
            "points": [
                {"label": "A", "x": "1", "y": "2", "z": "3"},
                {"label": "B", "x": "4", "y": "5", "z": "6"},
            ],
            "tasks": [{"kind": "point_vector", "pairs": [["A", "B"]]}],
            "unsupported_questions": [],
            "notes": None,
            "warnings_km": ["សញ្ញាដកនៅចំណុច B មិនសូវច្បាស់ សូមពិនិត្យឡើងវិញ។"],
            "warnings_en": ["Minus sign on point B was faint; please double-check."],
        }
    )
    _patch_gemini_mock(monkeypatch, raw_text=mock_bilingual)

    res2 = client.post(
        "/api/vectors/ocr",
        json={"image_base64": _TINY_JPEG_B64, "mime_type": "image/jpeg"},
    )
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["warnings_km"] == ["សញ្ញាដកនៅចំណុច B មិនសូវច្បាស់ សូមពិនិត្យឡើងវិញ។"]
    assert body2["warnings_en"] == ["Minus sign on point B was faint; please double-check."]
    assert body2["warnings"] == body2["warnings_km"]
