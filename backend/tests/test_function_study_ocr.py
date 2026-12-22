"""
Unit & FastAPI TestClient tests for Function Study Exam Photo Parser
(`POST /api/ocr/function-study`) — KhmerMath (Batch 6C).

All Gemini REST API calls are mocked via `httpx.AsyncClient` monkeypatching so
ZERO live external network calls are made during `pytest`.
"""

from __future__ import annotations

import base64
import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.ocr import reset_function_study_ocr_rate_limiter, reset_ocr_rate_limiter
from app.main import app
from app.services import function_study_ocr_service as fs_ocr_service
from app.services.function_study_ocr_service import (
    FUNCTION_STUDY_OCR_TIMEOUT_SECONDS,
    MAX_FS_IMAGE_BYTES,
    resolve_function_study_ocr_model,
    sanitize_fs_latex,
)
from app.solvers.function_study.schemas import FunctionStudyRequest

client = TestClient(app)

SAMPLE_IMAGE_B64 = base64.b64encode(b"\xff\xd8\xff\xe0bacii-exam-photo-bytes").decode("ascii")
FAKE_SECRET_KEY = "AIzaSyFAKE_FS_TEST_SECRET_DO_NOT_LEAK_777"


@pytest.fixture(autouse=True)
def _reset_limiters_and_env(monkeypatch: pytest.MonkeyPatch):
    """Start every test with clean rate limiters and deterministic env vars."""
    reset_ocr_rate_limiter()
    reset_function_study_ocr_rate_limiter()
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_SECRET_KEY)
    monkeypatch.delenv("GEMINI_FUNCTION_STUDY_OCR_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_OCR_MODEL", raising=False)
    yield
    reset_ocr_rate_limiter()
    reset_function_study_ocr_rate_limiter()


class _MockResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict[str, Any]:
        return self._payload


def _gemini_json_body(obj: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(obj, ensure_ascii=False),
                        }
                    ]
                }
            }
        ]
    }


def _patch_fs_gemini(
    monkeypatch: pytest.MonkeyPatch,
    response: _MockResponse | Exception,
    captured: list[dict[str, Any]] | None = None,
) -> None:
    class _FakeAsyncClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.kwargs = kwargs

        async def __aenter__(self) -> "_FakeAsyncClient":
            return self

        async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> bool:
            return False

        async def post(
            self,
            url: str,
            headers: dict[str, str] | None = None,
            json: dict[str, Any] | None = None,
        ) -> _MockResponse:
            if captured is not None:
                captured.append(
                    {
                        "url": url,
                        "headers": headers or {},
                        "json": json or {},
                        "timeout": self.kwargs.get("timeout"),
                    }
                )
            if isinstance(response, Exception):
                raise response
            return response

    monkeypatch.setattr(fs_ocr_service.httpx, "AsyncClient", _FakeAsyncClient)


# ---------------------------------------------------------------------------
# 1. Model Precedence & Sanitizer Unit Tests
# ---------------------------------------------------------------------------
def test_model_env_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    assert resolve_function_study_ocr_model() == "gemini-3.5-flash-lite"

    monkeypatch.setenv("GEMINI_OCR_MODEL", "gemini-2.5-flash")
    assert resolve_function_study_ocr_model() == "gemini-2.5-flash"

    monkeypatch.setenv("GEMINI_FUNCTION_STUDY_OCR_MODEL", "gemini-3.5-pro")
    assert resolve_function_study_ocr_model() == "gemini-3.5-pro"


def test_sanitize_fs_latex_strips_wrappers_khmer_and_fn_lhs() -> None:
    raw_nl = "```latex\n$$\\displaystyle f(x) = -x + \\ln(1 + x e^x) \\text{ លើ } ។$$\n```"
    assert sanitize_fs_latex(raw_nl, strip_fn_lhs=True) == r"-x + \ln(1 + x e^x)"
    assert sanitize_fs_latex(r"$g(x) = x^2 + e^x - 1.$", strip_fn_lhs=True) == r"x^2 + e^x - 1"
    assert sanitize_fs_latex(r"$\displaystyle \lim\limits_{x \to -\infty} x e^x$", strip_fn_lhs=False) == r"\lim_{x \to -\infty} x e^x"
    assert sanitize_fs_latex(r"y = -x + 1.", strip_fn_lhs=False) == r"y = -x + 1"


# ---------------------------------------------------------------------------
# 2. Single-Function BacII Parse Validated into FunctionStudyRequest
# ---------------------------------------------------------------------------
def test_single_function_bacii_parse_validates_into_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_parsed = {
        "status": "ok",
        "confidence": "high",
        "primary_function": {
            "name": "f",
            "latex": r"-x + \ln(1 + x e^x)",
            "domain_override": None,
        },
        "auxiliary_function": None,
        "hints": [
            {"kind": "positive_expr", "expr_latex": r"1 + x e^x"},
            {"kind": "limit_given", "expr_latex": r"x e^x", "target_latex": "-oo", "value": 0},
            {"kind": "approx_value", "expr_latex": r"\ln(e + 1)", "value": 1.3},
            {"kind": "approx_value", "expr_latex": "e", "value": 2.7},
        ],
        "tasks": [
            {"id": "t1", "label": "1.ក", "target_fn": "f", "type": "limits", "params": {}},
            {
                "id": "t2",
                "label": "1.ខ",
                "target_fn": "f",
                "type": "asymptotes",
                "params": {"line_latex": "y = -x", "side": "-oo"},
            },
            {
                "id": "t3",
                "label": "1.គ",
                "target_fn": "f",
                "type": "derivative_verify",
                "params": {"target_latex": r"\frac{e^x - 1}{1 + x e^x}"},
            },
            {"id": "t4", "label": "1.ឃ", "target_fn": "f", "type": "variation_table", "params": {}},
            {
                "id": "t5",
                "label": "1.ង",
                "target_fn": "f",
                "type": "tangent_line",
                "params": {"mode": "at_x", "x0": "0"},
            },
        ],
        "warnings": [],
    }

    captured: list[dict[str, Any]] = []
    _patch_fs_gemini(monkeypatch, _MockResponse(200, _gemini_json_body(mock_parsed)), captured=captured)

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["status"] == "ok"
    assert body["confidence"] == "high"
    assert body["primary_function"]["name"] == "f"
    assert body["primary_function"]["latex"] == r"-x + \ln(1 + x e^x)"
    assert "auxiliary_function" not in body  # response_model_exclude_none=True
    assert len(body["hints"]) == 4
    assert len(body["tasks"]) == 5
    assert body["warnings"] == []

    # Validate directly against the strict FunctionStudyRequest schema!
    req_model = FunctionStudyRequest(
        primary_function=body["primary_function"],
        auxiliary_function=body.get("auxiliary_function"),
        hints=body["hints"],
        tasks=body["tasks"],
    )
    assert req_model.primary_function.latex == r"-x + \ln(1 + x e^x)"
    assert [t.label for t in req_model.tasks] == ["1.ក", "1.ខ", "1.គ", "1.ឃ", "1.ង"]

    # Verify Gemini REST call parameters
    assert len(captured) == 1
    assert captured[0]["headers"]["x-goog-api-key"] == FAKE_SECRET_KEY
    assert FAKE_SECRET_KEY not in captured[0]["url"]
    assert captured[0]["timeout"] == FUNCTION_STUDY_OCR_TIMEOUT_SECONDS
    gen_cfg = captured[0]["json"]["generationConfig"]
    assert gen_cfg["temperature"] == 0.0
    assert gen_cfg["maxOutputTokens"] == 1536
    assert gen_cfg["responseMimeType"] == "application/json"


# ---------------------------------------------------------------------------
# 3. Two-Function Chain (g -> f) with Aggressive LaTeX Sanitization
# ---------------------------------------------------------------------------
def test_two_function_chain_sanitizes_dirty_latex(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dirty_parsed = {
        "status": "ok",
        "confidence": "medium",
        "auxiliary_function": {
            "name": "g",
            "latex": r"$$\displaystyle g(x) = x^2 - 1 + 2\ln x ។$$",
            "domain_override": r"$(0, +\infty).$",
        },
        "primary_function": {
            "name": "f",
            "latex": r"$\displaystyle f(x) = x - 1 - \frac{2\ln x}{x},$",
            "domain_override": r"លើ $(0, +\infty)$",
        },
        "hints": [
            {"kind": "positive_expr", "expr_latex": r"$x > 0$"},
        ],
        "tasks": [
            {"id": "g1", "label": "1.ក", "target_fn": "g", "type": "variation_table", "params": {}},
            {
                "id": "g2",
                "label": "1.ខ",
                "target_fn": "g",
                "type": "ivt_root",
                "params": {"a": "$0.5$", "b": "$1.5$", "require_unique": True},
            },
            {
                "id": "f1",
                "label": "2.ក",
                "target_fn": "f",
                "type": "derivative_verify",
                "params": {"target_fn_ref": "g"},
            },
            {
                "id": "f2",
                "label": "2.ខ",
                "target_fn": "f",
                "type": "relative_position",
                "params": {"line_latex": r"$\displaystyle y = x - 1.$"},
            },
        ],
        "warnings": [],
    }

    _patch_fs_gemini(monkeypatch, _MockResponse(200, _gemini_json_body(dirty_parsed)))

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": f"data:image/png;base64,{SAMPLE_IMAGE_B64}", "mime_type": "image/png"},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["status"] == "ok"
    assert body["primary_function"]["latex"] == r"x - 1 - \frac{2\ln x}{x}"
    assert body["primary_function"]["domain_override"] == r"(0, +\infty)"
    assert body["auxiliary_function"]["name"] == "g"
    assert body["auxiliary_function"]["latex"] == r"x^2 - 1 + 2\ln x"
    assert body["auxiliary_function"]["domain_override"] == r"(0, +\infty)"
    assert body["tasks"][1]["params"] == {"a": "0.5", "b": "1.5", "require_unique": True}
    assert body["tasks"][2]["params"] == {"target_fn_ref": "g"}
    assert body["tasks"][3]["params"] == {"line_latex": "y = x - 1"}

    # Must validate directly into FunctionStudyRequest
    req_model = FunctionStudyRequest(
        primary_function=body["primary_function"],
        auxiliary_function=body["auxiliary_function"],
        hints=body["hints"],
        tasks=body["tasks"],
    )
    assert req_model.auxiliary_function is not None
    assert req_model.auxiliary_function.name == "g"


# ---------------------------------------------------------------------------
# 4. Unknown / Malformed Sub-tasks Isolated into Warnings
# ---------------------------------------------------------------------------
def test_unknown_and_malformed_tasks_isolated_into_warnings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mixed_parsed = {
        "status": "ok",
        "confidence": "medium",
        "primary_function": {"name": "f", "latex": "x^3 - 3x + 2"},
        "auxiliary_function": None,
        "hints": [
            {"kind": "unknown_hint_type", "expr_latex": "x"},
            {"kind": "approx_value", "expr_latex": "e", "value": 2.718},
        ],
        "tasks": [
            {"id": "ok1", "label": "1.ក", "target_fn": "f", "type": "domain", "params": {}},
            {"id": "bad1", "label": "1.ខ", "target_fn": "f", "type": "integral_area_curve", "params": {}},
            {"id": "bad2", "label": "1.គ", "target_fn": "f", "type": "rewrite_verify", "params": {}},
            {"id": "bad3", "label": "1.ឃ", "target_fn": "f", "type": "ivt_root", "params": {"a": "0"}},
            {"id": "ok2", "label": "1.ង", "target_fn": "f", "type": "variation_table", "params": {}},
        ],
        "warnings": [],
    }

    _patch_fs_gemini(monkeypatch, _MockResponse(200, _gemini_json_body(mixed_parsed)))

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/webp"},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["status"] == "ok"
    assert [t["label"] for t in body["tasks"]] == ["1.ក", "1.ង"]
    assert len(body["hints"]) == 1
    assert len(body["warnings"]) >= 4
    assert any("integral_area_curve" in w for w in body["warnings"])
    assert any("rewrite_verify" in w for w in body["warnings"])
    assert any("ivt_root" in w for w in body["warnings"])


# ---------------------------------------------------------------------------
# 5. Non-Function-Study, Empty Sanitization, Unreadable, Size & Error Tests
# ---------------------------------------------------------------------------
def test_no_function_study_returns_clean_bilingual_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(
            200,
            _gemini_json_body(
                {
                    "status": "no_function_study",
                    "confidence": "low",
                    "primary_function": None,
                    "auxiliary_function": None,
                    "hints": [],
                    "tasks": [],
                    "warnings": [],
                }
            ),
        ),
    )

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "no_function_study"
    assert body["message_km"]
    assert "No Function Study" in body["message_en"]


def test_empty_primary_latex_after_sanitization_downgrades_to_no_function_study(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(
            200,
            _gemini_json_body(
                {
                    "status": "ok",
                    "confidence": "high",
                    "primary_function": {"name": "f", "latex": "សិក្សាអនុគមន៍។"},
                    "tasks": [{"id": "t1", "label": "1.ក", "target_fn": "f", "type": "domain", "params": {}}],
                }
            ),
        ),
    )

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "no_function_study"
    assert "primary_function" not in body


def test_unreadable_status_returns_clean_bilingual_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(200, _gemini_json_body({"status": "unreadable", "confidence": "low"})),
    )

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "unreadable"
    assert body["message_km"]
    assert "blurry" in body["message_en"]


def test_oversized_image_over_2_5mb_rejected_with_413() -> None:
    oversized_b64 = base64.b64encode(b"x" * (MAX_FS_IMAGE_BYTES + 2048)).decode("ascii")
    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": oversized_b64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 413
    body = resp.json()
    assert "2.5 MB" in body["message_km"]
    assert "2.5 MB" in body["message_en"]


def test_invalid_mime_and_base64_return_400() -> None:
    bad_mime = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/gif"},
    )
    assert bad_mime.status_code == 400
    assert bad_mime.json()["message_km"]

    bad_b64 = client.post(
        "/api/ocr/function-study",
        json={"image_base64": "!!!not-base64!!!", "mime_type": "image/jpeg"},
    )
    assert bad_b64.status_code == 400
    assert bad_b64.json()["message_km"]


def test_upstream_timeout_returns_504_without_leaking_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        httpx.ReadTimeout(f"timeout using {FAKE_SECRET_KEY}"),
    )
    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 504
    assert FAKE_SECRET_KEY not in resp.text
    assert "Traceback" not in resp.text
    assert resp.json()["message_km"]


def test_upstream_http_error_returns_502_without_leaking_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(500, {"error": {"message": f"Upstream failed {FAKE_SECRET_KEY}"}}),
    )
    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 502
    assert FAKE_SECRET_KEY not in resp.text
    assert resp.json()["message_km"]


def test_missing_api_key_returns_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 503
    assert resp.json()["message_km"]


# ---------------------------------------------------------------------------
# 6. Rate Limiter (10 req / 60s, Respecting X-Forwarded-For)
# ---------------------------------------------------------------------------
def test_function_study_ocr_rate_limiter_triggers_429_after_10_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(
            200,
            _gemini_json_body(
                {
                    "status": "ok",
                    "confidence": "high",
                    "primary_function": {"name": "f", "latex": "x^2 - 1"},
                    "tasks": [{"id": "t1", "label": "1.ក", "target_fn": "f", "type": "domain", "params": {}}],
                }
            ),
        ),
    )

    headers_a = {"X-Forwarded-For": "198.51.100.42, 10.0.0.1"}
    for _ in range(10):
        r = client.post(
            "/api/ocr/function-study",
            headers=headers_a,
            json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
        )
        assert r.status_code == 200

    blocked = client.post(
        "/api/ocr/function-study",
        headers=headers_a,
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["message_km"]
    assert "Too many scans" in blocked.json()["message_en"]

    # Different IP must remain unblocked
    other = client.post(
        "/api/ocr/function-study",
        headers={"X-Forwarded-For": "198.51.100.99"},
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert other.status_code == 200


# ---------------------------------------------------------------------------
# 7. Batch A: function_name="g", 4 New BacII Tasks & Localized Khmer Warnings
# ---------------------------------------------------------------------------
def test_ocr_preserves_function_name_g_new_tasks_and_localizes_warnings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(
            200,
            _gemini_json_body(
                {
                    "status": "ok",
                    "confidence": "high",
                    "function_name": "g",
                    "primary_function": {
                        "name": "g",
                        "latex": r"g(x) = \ln\left(\frac{-x - 3}{x - 3}\right)",
                        "domain_override": None,
                    },
                    "auxiliary_function": None,
                    "hints": [],
                    "tasks": [
                        {"id": "t1", "label": "1", "target_fn": "g", "type": "domain", "params": {}},
                        {"id": "t2", "label": "2", "target_fn": "g", "type": "parity", "params": {}},
                        {"id": "t3", "label": "3", "target_fn": "g", "type": "sign_study", "params": {}},
                        {
                            "id": "t4",
                            "label": "4",
                            "target_fn": "g",
                            "type": "auxiliary_derivative",
                            "params": {"aux_name": "h", "expr_latex": "h(x) = x g(x)"},
                        },
                        {
                            "id": "t5",
                            "label": "5",
                            "target_fn": "g",
                            "type": "area",
                            "params": {"a": "0", "b": "1"},
                        },
                        {
                            "id": "t6",
                            "label": "6",
                            "target_fn": "g",
                            "type": "unsupported_mystery_task",
                            "params": {},
                        },
                    ],
                    "warnings": ["Skipped an extra graph sketch question."],
                }
            ),
        ),
    )

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["function_name"] == "g"
    assert body["primary_function"]["name"] == "g"
    assert [t["type"] for t in body["tasks"]] == [
        "domain",
        "parity",
        "sign_study",
        "auxiliary_derivative",
        "area",
    ]
    # All Khmer warnings must contain Khmer characters (never leak raw English!)
    assert len(body["warnings_km"]) >= 2
    for w_km in body["warnings_km"]:
        assert any("\u1780" <= ch <= "\u17FF" for ch in w_km)

    # Pipe OCR output straight into POST /api/function-study -> 200 solved!
    solve_resp = client.post(
        "/api/function-study",
        json={
            "function_name": body["function_name"],
            "primary_function": body["primary_function"],
            "auxiliary_function": body.get("auxiliary_function"),
            "hints": body["hints"],
            "tasks": body["tasks"],
        },
    )
    assert solve_resp.status_code == 200
    solved = solve_resp.json()
    assert solved["status"] == "solved"
    assert solved["function_name"] == "g"
    assert r"\\log" not in json.dumps(solved)


# ---------------------------------------------------------------------------
# 8. Batch B: OCR Mapping for Symmetry, Relative Position, Inflection, Tangent Condition
# ---------------------------------------------------------------------------
def test_ocr_maps_batch_b_tasks_and_pipes_to_solver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_fs_gemini(
        monkeypatch,
        _MockResponse(
            200,
            _gemini_json_body(
                {
                    "status": "ok",
                    "confidence": "high",
                    "function_name": "f",
                    "primary_function": {
                        "name": "f",
                        "latex": r"1 + (x - 2)e^x",
                        "domain_override": None,
                    },
                    "auxiliary_function": None,
                    "hints": [],
                    "tasks": [
                        {
                            "id": "b1",
                            "label": "1",
                            "target_fn": "f",
                            "type": "symmetry",
                            "params": {"mode": "center", "a": "0", "b": "0"},
                        },
                        {
                            "id": "b2",
                            "label": "2",
                            "target_fn": "f",
                            "type": "relative_position",
                            "params": {},
                        },
                        {
                            "id": "b3",
                            "label": "3",
                            "target_fn": "f",
                            "type": "inflection_point",
                            "params": {},
                        },
                        {
                            "id": "b4",
                            "label": "4",
                            "target_fn": "f",
                            "type": "tangent_condition",
                            "params": {"relation": "parallel", "line_expr": "y = -x"},
                        },
                    ],
                    "warnings": [],
                }
            ),
        ),
    )

    resp = client.post(
        "/api/ocr/function-study",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert [t["type"] for t in body["tasks"]] == [
        "symmetry",
        "relative_position",
        "inflection_point",
        "tangent_condition",
    ]
    assert body["tasks"][3]["params"] == {"relation": "parallel", "line_expr": "y = -x"}

    solve_resp = client.post(
        "/api/function-study",
        json={
            "function_name": body["function_name"],
            "primary_function": body["primary_function"],
            "auxiliary_function": body.get("auxiliary_function"),
            "hints": body["hints"],
            "tasks": body["tasks"],
        },
    )
    assert solve_resp.status_code == 200
    solved = solve_resp.json()
    assert solved["status"] == "solved"
    by_id = {r["id"]: r for r in solved["results"]}
    assert by_id["b3"]["data"]["inflection_points"][0]["x_latex"] == "0"
    assert by_id["b3"]["data"]["inflection_points"][0]["y_latex"] == "-1"


