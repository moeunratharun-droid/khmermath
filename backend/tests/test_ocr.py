"""
Unit & FastAPI TestClient tests for Camera Scan OCR (`POST /api/ocr`) — KhmerMath.

All Gemini REST API calls are mocked via `httpx.AsyncClient` monkeypatching so
zero real external API calls are made during `pytest`.
"""

from __future__ import annotations

import base64
import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.ocr import reset_ocr_rate_limiter
from app.main import app
from app.services import ocr_service
from app.services.ocr_service import MAX_IMAGE_BYTES, sanitize_ocr_latex

client = TestClient(app)

# Tiny valid 1x1 JPEG-like bytes for fast mocked tests
SAMPLE_IMAGE_B64 = base64.b64encode(b"\xff\xd8\xff\xe0test-image-bytes").decode("ascii")
FAKE_SECRET_KEY = "AIzaSyFAKE_TEST_SECRET_DO_NOT_LEAK_999"


@pytest.fixture(autouse=True)
def _reset_limiter_and_env(monkeypatch: pytest.MonkeyPatch):
    """Ensure every test starts with a clean rate limiter and deterministic env."""
    reset_ocr_rate_limiter()
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_SECRET_KEY)
    monkeypatch.setenv("GEMINI_OCR_MODEL", "gemini-3.5-flash-lite")
    yield
    reset_ocr_rate_limiter()


class _MockResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict[str, Any]:
        return self._payload


def _gemini_ok_body(status: str, latex: str, confidence: str = "high") -> dict[str, Any]:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "status": status,
                                    "latex": latex,
                                    "confidence": confidence,
                                },
                                ensure_ascii=False,
                            )
                        }
                    ]
                }
            }
        ]
    }


def _patch_gemini_response(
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

    monkeypatch.setattr(ocr_service.httpx, "AsyncClient", _FakeAsyncClient)


# ---------------------------------------------------------------------------
# 1. Deterministic LaTeX Post-Sanitizer Unit Tests
# ---------------------------------------------------------------------------
def test_sanitize_strips_dollar_and_double_dollar() -> None:
    assert sanitize_ocr_latex(r"$$\frac{x^2 - 4}{x - 2}$$") == r"\frac{x^2 - 4}{x - 2}"
    assert sanitize_ocr_latex(r"$x^2 + 3x - 4 = 0$") == r"x^2 + 3x - 4 = 0"


def test_sanitize_strips_bracket_and_paren_delimiters() -> None:
    assert sanitize_ocr_latex(r"\[\int_{0}^{1} 3x^2 dx\]") == r"\int_{0}^{1} 3x^2 dx"
    assert sanitize_ocr_latex(r"\(\sin x = \frac{1}{2}\)") == r"\sin x = \frac{1}{2}"


def test_sanitize_strips_markdown_fences_and_displaystyle() -> None:
    raw = "```latex\n\\displaystyle \\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2}\n```"
    assert sanitize_ocr_latex(raw) == r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}"


def test_sanitize_strips_khmer_text_and_trailing_punctuation() -> None:
    raw = r"\text{គណនា } \lim_{x \to 0} \frac{\sin x}{x} ។"
    assert sanitize_ocr_latex(raw) == r"\lim_{x \to 0} \frac{\sin x}{x}"
    assert sanitize_ocr_latex(r"2x + 5 = 11.") == r"2x + 5 = 11"
    assert sanitize_ocr_latex(r"C_{n}^{2} = 15,") == r"C_{n}^{2} = 15"


def test_sanitize_strips_decorative_calc_prefix_but_keeps_equations() -> None:
    assert sanitize_ocr_latex(r"L = \lim_{x \to 1} (x^2 + 1)") == r"\lim_{x \to 1} (x^2 + 1)"
    assert sanitize_ocr_latex(r"I = \int_{0}^{1} (3x^2 - 2x) dx") == r"\int_{0}^{1} (3x^2 - 2x) dx"
    assert sanitize_ocr_latex(r"f(x) = x^3 - 3x") == r"f(x) = x^3 - 3x"
    assert sanitize_ocr_latex(r"y'' - 3y' + 2y = 0") == r"y'' - 3y' + 2y = 0"
    assert sanitize_ocr_latex(r"C_{n}^{2} = 15") == r"C_{n}^{2} = 15"
    assert sanitize_ocr_latex(r"\text{lcm}(12, 18)") == r"\text{lcm}(12, 18)"


def test_sanitize_empty_or_khmer_only_returns_empty() -> None:
    assert sanitize_ocr_latex("") == ""
    assert sanitize_ocr_latex("   $$  $$  ") == ""
    assert sanitize_ocr_latex("គណនាលីមីតខាងក្រោម។") == ""


# ---------------------------------------------------------------------------
# 2. FastAPI POST /api/ocr Success Scenarios (Mocked Gemini REST)
# ---------------------------------------------------------------------------
def test_ocr_endpoint_valid_limit_uses_header_key_not_query(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[dict[str, Any]] = []
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}", "high")),
        captured=captured,
    )

    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "status": "ok",
        "latex": r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}",
        "confidence": "high",
    }

    assert len(captured) == 1
    assert captured[0]["headers"]["x-goog-api-key"] == FAKE_SECRET_KEY
    assert FAKE_SECRET_KEY not in captured[0]["url"]
    assert captured[0]["url"].endswith("/gemini-3.5-flash-lite:generateContent")
    assert captured[0]["json"]["generationConfig"]["temperature"] == 0.0
    assert captured[0]["json"]["generationConfig"]["responseMimeType"] == "application/json"


def test_ocr_endpoint_valid_integral(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", r"I = \int_{0}^{1} (3x^2 - 2x) dx", "high")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["latex"] == r"\int_{0}^{1} (3x^2 - 2x) dx"


def test_ocr_endpoint_valid_fraction_sanitizes_wrappers(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", r"$$\displaystyle \frac{3}{4} + \frac{5}{6}.$$", "medium")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/png"},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "ok",
        "latex": r"\frac{3}{4} + \frac{5}{6}",
        "confidence": "medium",
    }


def test_ocr_endpoint_valid_system_of_equations(monkeypatch: pytest.MonkeyPatch) -> None:
    sys_latex = r"\begin{cases} 2x + y = 7 \\ x - y = 2 \end{cases}"
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", sys_latex, "high")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/webp"},
    )
    assert resp.status_code == 200
    assert resp.json()["latex"] == sys_latex


def test_ocr_endpoint_valid_combinatorics(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", r"C_{n}^{2} + A_{n}^{2} = 30", "high")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": f"data:image/jpeg;base64,{SAMPLE_IMAGE_B64}", "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    assert resp.json()["latex"] == r"C_{n}^{2} + A_{n}^{2} = 30"


# ---------------------------------------------------------------------------
# 3. No-Math & Empty Output Handling
# ---------------------------------------------------------------------------
def test_ocr_endpoint_no_math_returns_clean_bilingual_message(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("no_math", "", "low")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "no_math"
    assert body["latex"] == ""
    assert "មិនឃើញលំហាត់គណិតវិទ្យា" in body["message_km"]
    assert "No math expression detected" in body["message_en"]


def test_ocr_endpoint_sanitized_empty_converts_to_no_math(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", "គណនា។", "low")),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "no_math"
    assert body["latex"] == ""
    assert body["message_km"]


# ---------------------------------------------------------------------------
# 4. Configuration & Input Validation Errors
# ---------------------------------------------------------------------------
def test_ocr_endpoint_missing_api_key_returns_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 503
    body = resp.json()
    assert "មិនទាន់បានបើកដំណើរការ" in body["message_km"]
    assert body["message_en"]


def test_ocr_endpoint_invalid_mime_gif_returns_400() -> None:
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/gif"},
    )
    assert resp.status_code == 400
    assert resp.json()["message_km"]
    assert "Unsupported image type" in resp.json()["message_en"]


def test_ocr_endpoint_invalid_mime_text_returns_400() -> None:
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "text/plain"},
    )
    assert resp.status_code == 400
    assert resp.json()["message_km"]


def test_ocr_endpoint_invalid_base64_returns_400() -> None:
    resp = client.post(
        "/api/ocr",
        json={"image_base64": "!!!not-valid-base64!!!", "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 400
    assert resp.json()["message_km"]


def test_ocr_endpoint_oversized_image_returns_413() -> None:
    oversized_b64 = base64.b64encode(b"x" * (MAX_IMAGE_BYTES + 1024)).decode("ascii")
    resp = client.post(
        "/api/ocr",
        json={"image_base64": oversized_b64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 413
    body = resp.json()
    assert "1.5 MB" in body["message_km"]
    assert "1.5 MB" in body["message_en"]


# ---------------------------------------------------------------------------
# 5. Rate Limiting & Upstream Failure Resilience
# ---------------------------------------------------------------------------
def test_ocr_endpoint_rate_limiter_triggers_429_after_15_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(200, _gemini_ok_body("ok", "x + 1 = 2", "high")),
    )

    headers_ip_a = {"X-Forwarded-For": "203.0.113.10, 10.0.0.1"}
    for _ in range(15):
        r = client.post(
            "/api/ocr",
            headers=headers_ip_a,
            json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
        )
        assert r.status_code == 200

    # 16th rapid request from same IP must hit HTTP 429 cleanly
    blocked = client.post(
        "/api/ocr",
        headers=headers_ip_a,
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert blocked.status_code == 429
    body = blocked.json()
    assert "អ្នកបានស្កេនញឹកញាប់ពេក" in body["message_km"]
    assert "Too many scans" in body["message_en"]

    # A different client IP should still be allowed
    other_ip = client.post(
        "/api/ocr",
        headers={"X-Forwarded-For": "203.0.113.99"},
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert other_ip.status_code == 200


def test_ocr_endpoint_upstream_timeout_does_not_leak_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_gemini_response(
        monkeypatch,
        httpx.ReadTimeout(f"timeout calling with {FAKE_SECRET_KEY}"),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 504
    raw_text = resp.text
    assert FAKE_SECRET_KEY not in raw_text
    assert "Traceback" not in raw_text
    assert resp.json()["message_km"]


def test_ocr_endpoint_upstream_http_500_does_not_leak_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_gemini_response(
        monkeypatch,
        _MockResponse(500, {"error": {"message": f"Internal error {FAKE_SECRET_KEY}"}}),
    )
    resp = client.post(
        "/api/ocr",
        json={"image_base64": SAMPLE_IMAGE_B64, "mime_type": "image/jpeg"},
    )
    assert resp.status_code == 502
    raw_text = resp.text
    assert FAKE_SECRET_KEY not in raw_text
    assert "Traceback" not in raw_text
    assert resp.json()["message_km"]
