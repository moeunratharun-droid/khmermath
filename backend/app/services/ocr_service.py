"""
Camera Scan (Photo-to-Math) OCR Service — KhmerMath

Uses Google's Gemini REST API over lightweight `httpx` strictly to transcribe a
cropped photo of a single Cambodian BacII / MoEYS math problem into clean LaTeX.

CRITICAL RULE:
The Vision API NEVER solves math problems. It only extracts the problem
statement as clean LaTeX so the student can review/edit it in MathLive and run
our deterministic SymPy solver (`POST /api/solve`).
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv

# Load local `backend/.env` if present (never overrides existing process env vars)
_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH, override=False)

DEFAULT_GEMINI_OCR_MODEL = "gemini-3.5-flash-lite"
GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
GEMINI_TIMEOUT_SECONDS = 12.0

ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/png",
        "image/webp",
    }
)
MAX_IMAGE_BYTES = 1_500_000  # 1.5 MB decoded payload ceiling

ConfidenceLevel = Literal["high", "medium", "low"]

# ---------------------------------------------------------------------------
# Bilingual Error / Status Messages
# ---------------------------------------------------------------------------
# TODO: Needs MoEYS verification (UI camera-scan messages)
MSG_MISSING_API_KEY_KM = "មុខងារស្កេនកាមេរ៉ាមិនទាន់បានបើកដំណើរការលើម៉ាស៊ីនមេទេ"
MSG_MISSING_API_KEY_EN = "Camera scan is not enabled on the server yet."

MSG_INVALID_MIME_KM = "ប្រភេទរូបភាពមិនត្រូវបានគាំទ្រទេ។ សូមប្រើ JPEG, PNG ឬ WebP។"
MSG_INVALID_MIME_EN = "Unsupported image type. Please use JPEG, PNG, or WebP."

MSG_INVALID_BASE64_KM = "ទិន្នន័យរូបភាពមិនត្រឹមត្រូវទេ សូមសាកល្បងថត ឬជ្រើសរើសម្តងទៀត។"
MSG_INVALID_BASE64_EN = "Invalid image data. Please try taking or choosing the photo again."

MSG_IMAGE_TOO_LARGE_KM = "ទំហំរូបភាពធំពេក (លើស 1.5 MB)។ សូមកាត់រូបឱ្យតូចជាងនេះ រួចសាកល្បងម្តងទៀត។"
MSG_IMAGE_TOO_LARGE_EN = "Image is too large (exceeds 1.5 MB). Please crop tighter and try again."

MSG_NO_MATH_KM = "មិនឃើញលំហាត់គណិតវិទ្យាក្នុងរូបភាពទេ សូមកាត់រូបឱ្យចំលំហាត់ ឬថតម្តងទៀត"
MSG_NO_MATH_EN = "No math expression detected. Please crop tightly around one problem and try again."

MSG_UPSTREAM_TIMEOUT_KM = "ការស្កេនប្រើពេលយូរពេក។ សូមពិនិត្យអ៊ីនធឺណិត រួចសាកល្បងម្តងទៀត។"
MSG_UPSTREAM_TIMEOUT_EN = "Scanning timed out. Please check your connection and try again."

MSG_UPSTREAM_ERROR_KM = "មិនអាចស្កេនរូបភាពបាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀតបន្តិចក្រោយ។"
MSG_UPSTREAM_ERROR_EN = "Could not scan the image right now. Please try again in a moment."

# ---------------------------------------------------------------------------
# Strict Cambodian BacII OCR System Prompt
# ---------------------------------------------------------------------------
OCR_SYSTEM_PROMPT = """You are a strict mathematical OCR transcriber for Cambodian MoEYS / BacII exam problems.

YOUR ONLY JOB:
Transcribe the single mathematical problem visible in the image into clean LaTeX and return ONLY valid JSON:
{"status": "ok" | "no_math", "latex": "<single_clean_latex_expression>", "confidence": "high" | "medium" | "low"}

STRICT RULES:
1. NEVER solve the problem. NEVER simplify, evaluate, or write the final answer. Transcribe ONLY the problem statement as shown.
2. Strip Khmer instructions, headers, question letters, and numbering such as:
   "គណនា", "គណនាលីមីត", "គណនាអាំងតេក្រាល", "គណនាដេរីវេ", "ដោះស្រាយសមីការ", "ដោះស្រាយវិសមីការ",
   "រកតម្លៃ", "ក.", "ខ.", "គ.", "ឃ.", "១.", "២.", "I.", "II.", "1)", "a)".
3. Strip decorative single-letter prefix labels like "L =", "I =", "J =", "K =", "A =", "B =", "E =" when immediately followed by \\lim, \\int, \\sum, or a standalone numeric/algebraic expression to evaluate.
   KEEP meaningful equation left-hand sides intact: e.g. f(x) = ..., y' + 2y = ..., y'' - 3y' + 2y = 0, z = ..., C_n^2 = 15, A_n^2 = 20, or equations in x/y.
4. Normalize Cambodian BacII math notation cleanly into standard LaTeX:
   - Limits: \\lim_{x \\to a} ... (use \\infty, +\\infty, -\\infty, a^+, a^-)
   - Integrals: \\int ... dx and \\int_{a}^{b} ... dx
   - Derivatives & ODEs: \\frac{d}{dx}(...), \\frac{d^2}{dx^2}(...), y', y''
   - Combinatorics: n!, A_{n}^{k} (or P(n,k)), C_{n}^{k} (or \\binom{n}{k})
   - Sequences & Sums: \\sum_{k=a}^{b} ...
   - Systems of 2 equations: \\begin{cases} eq1 \\\\ eq2 \\end{cases}
   - Standard operators: \\frac{}{}, \\sqrt{}, \\sqrt[n]{}, \\times, \\div, \\le, \\ge, \\ln, \\log_{a}, \\sin, \\cos, \\tan, \\cot, i, z.
5. Special Khmer directive mapping (ONLY when explicitly written in the image):
   - Complex number + "ទម្រង់ត្រីកោណមាត្រ" -> trig(...)
   - Integer + "កត្តាបឋម" -> factor(...)
6. Do NOT wrap latex in $, $$, \\[, \\], markdown fences, or \\displaystyle.
7. If no readable mathematical expression is present in the image, return:
   {"status": "no_math", "latex": "", "confidence": "low"}
"""


@dataclass(frozen=True)
class OcrResult:
    """Normalized OCR service outcome returned to the FastAPI route."""

    status: Literal["ok", "no_math"]
    latex: str
    confidence: ConfidenceLevel


class OcrServiceError(Exception):
    """Structured bilingual error raised by the OCR service."""

    def __init__(self, status_code: int, message_km: str, message_en: str) -> None:
        super().__init__(message_en)
        self.status_code = status_code
        self.message_km = message_km
        self.message_en = message_en


# ---------------------------------------------------------------------------
# Deterministic Post-Sanitizer
# ---------------------------------------------------------------------------
_DATA_URI_PREFIX_RE = re.compile(r"^data:[^;]+;base64,", re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"^```(?:latex|tex|math|json)?\s*([\s\S]*?)\s*```$", re.IGNORECASE)
_KHMER_TEXT_CMD_RE = re.compile(
    r"\\(?:text|mathrm|textbf|textit)\s*\{[^}]*[\u1780-\u17FF][^}]*\}"
)
_KHMER_CHARS_RE = re.compile(r"[\u1780-\u17FF]+[\u1780-\u17FF\s\u17D4\u17D5.:;៖។,-]*")
_LEADING_QNUM_RE = re.compile(
    r"^(?:[ក-អ]\s*[\.)]|[០-៩]+\s*[\.)]|[IVX]+\s*[\.)]|[0-9]+\s*[\.)])\s*"
)
_DECORATIVE_CALC_PREFIX_RE = re.compile(
    r"^[A-Z]\s*=\s*(?=\\(?:lim|int|sum)(?![A-Za-z]))"
)
_DISPLAY_STYLE_RE = re.compile(
    r"\\(?:displaystyle|textstyle|scriptstyle|scriptscriptstyle)(?![A-Za-z])"
)
_TRAILING_PUNCT_RE = re.compile(r"(?<!\\)[.,;:។៖]+$")


def sanitize_ocr_latex(raw: str) -> str:
    """
    Deterministically clean OCR-extracted LaTeX before sending to MathLive.

    Strips markdown fences, wrapping `$`/`$$`/`\\[`/`\\]`/`\\(`/`\\)`,
    `\\displaystyle`, Khmer `\\text{...}` leftovers, leading question numbering,
    decorative `L =` / `I =` before `\\lim`/`\\int`/`\\sum`, trailing punctuation,
    and excess spaces.
    """
    if not raw or not isinstance(raw, str):
        return ""

    text = raw.strip()
    if not text:
        return ""

    # 1. Strip wrapping markdown code fences (```latex ... ```)
    fence_match = _CODE_FENCE_RE.match(text)
    if fence_match:
        text = fence_match.group(1).strip()

    # 2. Strip wrapping math delimiters repeatedly (handles nested `$$ ... $$` etc.)
    changed = True
    while changed and text:
        changed = False
        for left, right in (("$$", "$$"), (r"\[", r"\]"), (r"\(", r"\)"), ("$", "$")):
            if text.startswith(left) and text.endswith(right) and len(text) > len(left) + len(right):
                text = text[len(left) : len(text) - len(right)].strip()
                changed = True
                break

    # 3. Remove display-style directives and unnecessary `\limits`
    text = _DISPLAY_STYLE_RE.sub("", text)
    text = re.sub(r"\\limits(?![A-Za-z])", "", text)

    # 4. Remove Khmer `\text{...}` leftovers and bare Khmer instruction words
    text = _KHMER_TEXT_CMD_RE.sub(" ", text)
    text = _KHMER_CHARS_RE.sub(" ", text)

    # 5. Strip leading numbering/labels like "1." / "I." if any remain
    text = text.strip()
    text = _LEADING_QNUM_RE.sub("", text).strip()

    # 6. Strip decorative `L = \lim...` / `I = \int...` / `S = \sum...`
    text = _DECORATIVE_CALC_PREFIX_RE.sub("", text).strip()

    # 7. Strip trailing prose punctuation (`.`, `។`, `,`, `;`, `:`)
    #    Preserve `\\` line breaks and LaTeX commands.
    text = _TRAILING_PUNCT_RE.sub("", text).strip()

    # 8. Collapse repeated whitespace while preserving single spaces
    text = re.sub(r"[ \t\r\n]+", " ", text).strip()

    # Guard against leftover empty delimiters or pure punctuation
    if not text or not re.search(r"[0-9A-Za-z\\]", text):
        return ""

    return text


def validate_and_decode_image(image_base64: str, mime_type: str) -> tuple[str, str]:
    """
    Validate MIME type, base64 encoding, and decoded payload size (<= 1.5 MB).

    Returns `(clean_base64, normalized_mime_type)` or raises `OcrServiceError`.
    """
    normalized_mime = (mime_type or "").strip().lower()
    if normalized_mime not in ALLOWED_MIME_TYPES:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_INVALID_MIME_KM,
            message_en=MSG_INVALID_MIME_EN,
        )

    raw_b64 = (image_base64 or "").strip()
    raw_b64 = _DATA_URI_PREFIX_RE.sub("", raw_b64)
    # Remove any embedded newlines/spaces from base64 payload
    clean_b64 = re.sub(r"\s+", "", raw_b64)
    if not clean_b64:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_INVALID_BASE64_KM,
            message_en=MSG_INVALID_BASE64_EN,
        )

    # Fast pre-check before allocating memory for huge payloads
    estimated_bytes = (len(clean_b64) * 3) // 4
    if estimated_bytes > MAX_IMAGE_BYTES + 4:
        raise OcrServiceError(
            status_code=413,
            message_km=MSG_IMAGE_TOO_LARGE_KM,
            message_en=MSG_IMAGE_TOO_LARGE_EN,
        )

    try:
        decoded = base64.b64decode(clean_b64, validate=True)
    except (binascii.Error, ValueError):
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_INVALID_BASE64_KM,
            message_en=MSG_INVALID_BASE64_EN,
        ) from None

    if len(decoded) == 0:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_INVALID_BASE64_KM,
            message_en=MSG_INVALID_BASE64_EN,
        )

    if len(decoded) > MAX_IMAGE_BYTES:
        raise OcrServiceError(
            status_code=413,
            message_km=MSG_IMAGE_TOO_LARGE_KM,
            message_en=MSG_IMAGE_TOO_LARGE_EN,
        )

    return clean_b64, normalized_mime


def _parse_gemini_json(text: str) -> dict[str, object]:
    """Parse JSON returned by Gemini, stripping accidental markdown fences."""
    cleaned = text.strip()
    fence_match = _CODE_FENCE_RE.match(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Gemini OCR response is not a JSON object")
    return parsed


async def extract_latex_from_image(image_base64: str, mime_type: str) -> OcrResult:
    """
    Validate an uploaded image and call the Gemini REST API to transcribe LaTeX.

    Never solves math; only returns sanitized LaTeX or `"no_math"`.
    """
    clean_b64, normalized_mime = validate_and_decode_image(image_base64, mime_type)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise OcrServiceError(
            status_code=503,
            message_km=MSG_MISSING_API_KEY_KM,
            message_en=MSG_MISSING_API_KEY_EN,
        )

    model = os.getenv("GEMINI_OCR_MODEL", "").strip() or DEFAULT_GEMINI_OCR_MODEL
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    payload = {
        "systemInstruction": {
            "parts": [{"text": OCR_SYSTEM_PROMPT}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Transcribe the single math problem in this image into "
                            "clean LaTeX JSON. Do NOT solve it."
                        )
                    },
                    {
                        "inlineData": {
                            "mimeType": normalized_mime,
                            "data": clean_b64,
                        }
                    },
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 256,
            "responseMimeType": "application/json",
        },
    }

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT_SECONDS) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException:
        raise OcrServiceError(
            status_code=504,
            message_km=MSG_UPSTREAM_TIMEOUT_KM,
            message_en=MSG_UPSTREAM_TIMEOUT_EN,
        ) from None
    except httpx.HTTPError:
        raise OcrServiceError(
            status_code=502,
            message_km=MSG_UPSTREAM_ERROR_KM,
            message_en=MSG_UPSTREAM_ERROR_EN,
        ) from None

    if response.status_code != 200:
        raise OcrServiceError(
            status_code=502,
            message_km=MSG_UPSTREAM_ERROR_KM,
            message_en=MSG_UPSTREAM_ERROR_EN,
        )

    try:
        body = response.json()
        candidates = body.get("candidates") or []
        parts = candidates[0]["content"]["parts"]
        raw_text = "".join(
            part.get("text", "") for part in parts if isinstance(part, dict)
        )
        data = _parse_gemini_json(raw_text)
    except (ValueError, KeyError, IndexError, TypeError):
        raise OcrServiceError(
            status_code=502,
            message_km=MSG_UPSTREAM_ERROR_KM,
            message_en=MSG_UPSTREAM_ERROR_EN,
        ) from None

    raw_status = str(data.get("status", "")).strip().lower()
    raw_confidence = str(data.get("confidence", "medium")).strip().lower()
    confidence: ConfidenceLevel = (
        raw_confidence if raw_confidence in ("high", "medium", "low") else "medium"
    )

    if raw_status != "ok":
        return OcrResult(status="no_math", latex="", confidence="low")

    sanitized = sanitize_ocr_latex(str(data.get("latex", "")))
    if not sanitized:
        return OcrResult(status="no_math", latex="", confidence="low")

    return OcrResult(status="ok", latex=sanitized, confidence=confidence)
