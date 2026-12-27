"""
Function Study Exam Photo Parser Service (`POST /api/ocr/function-study`) — KhmerMath

Uses Google's Gemini REST API over lightweight `httpx.AsyncClient` strictly to
transcribe and structure a multi-line Cambodian MoEYS / BacII Function Study
exam photo into a validated JSON draft matching `FunctionStudyRequest`.

CRITICAL PARSER-ONLY RULE:
The Vision API NEVER solves math, computes derivatives/limits, or builds
variation tables. It ONLY transcribes the photographed exercise (`f(x)`, optional
`g(x)`, `គេឱ្យ` hints, and ordered numbered sub-questions) so the student can
verify/edit them in `Pre-solve` and execute our deterministic SymPy solver
(`POST /api/function-study`).
"""

from __future__ import annotations

import base64
import binascii
import json
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Optional

import httpx
from dotenv import load_dotenv
from pydantic import ValidationError

from app.services.ocr_service import (
    ALLOWED_MIME_TYPES,
    DEFAULT_GEMINI_OCR_MODEL,
    GEMINI_API_BASE_URL,
    MSG_INVALID_BASE64_EN,
    MSG_INVALID_BASE64_KM,
    MSG_INVALID_MIME_EN,
    MSG_INVALID_MIME_KM,
    MSG_MISSING_API_KEY_EN,
    MSG_MISSING_API_KEY_KM,
    MSG_UPSTREAM_ERROR_EN,
    MSG_UPSTREAM_ERROR_KM,
    MSG_UPSTREAM_TIMEOUT_EN,
    MSG_UPSTREAM_TIMEOUT_KM,
    ConfidenceLevel,
    OcrServiceError,
    normalize_khmer_digits_and_symbols,
    normalize_subpart_label,
    repair_common_ocr_latex,
)
from app.solvers.function_study.schemas import (
    MAX_HINTS_PER_REQUEST,
    MAX_LATEX_LENGTH,
    MAX_TASKS_PER_REQUEST,
    FunctionDef,
    StudyHint,
    StudyTaskInput,
    validate_fn_name,
)

# Load local `backend/.env` if present (never overrides existing process env vars)
_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH, override=False)

FUNCTION_STUDY_OCR_TIMEOUT_SECONDS = 22.0
MAX_FS_IMAGE_BYTES = 2_500_000  # 2.5 MB decoded payload ceiling for dense exam photos

FunctionStudyOcrStatus = Literal["ok", "no_function_study", "unreadable"]

CANONICAL_TASK_TYPES: frozenset[str] = frozenset(
    {
        "domain",
        "rewrite_verify",
        "limits",
        "asymptotes",
        "relative_position",
        "derivative_verify",
        "variation_table",
        "tangent_line",
        "ivt_root",
        "evaluate_points",
        "parity",
        "sign_study",
        "auxiliary_derivative",
        "area",
        "symmetry",
        "inflection_point",
        "tangent_condition",
        "root_discussion",
    }
)

ALLOWED_HINT_KINDS: frozenset[str] = frozenset(
    {
        "positive_expr",
        "limit_given",
        "approx_value",
        "raw_note",
    }
)

# ---------------------------------------------------------------------------
# Bilingual Error / Status Messages
# ---------------------------------------------------------------------------
# TODO: Needs MoEYS verification (UI function-study photo scan messages)
MSG_FS_IMAGE_TOO_LARGE_KM = (
    "ទំហំរូបភាពធំពេក (លើស 2.5 MB)។ សូមជ្រើសរូបភាពតូចជាងនេះ រួចសាកល្បងម្តងទៀត។"
)
MSG_FS_IMAGE_TOO_LARGE_EN = (
    "Image is too large (exceeds 2.5 MB). Please choose a smaller photo and try again."
)

MSG_NO_FUNCTION_STUDY_KM = (
    "មិនឃើញលំហាត់សិក្សាអនុគមន៍ក្នុងរូបភាពទេ សូមថតឱ្យច្បាស់លំហាត់ f(x) ឬប្ដូរទៅវាយបញ្ចូលផ្ទាល់។"
)
MSG_NO_FUNCTION_STUDY_EN = (
    "No Function Study exercise detected in this photo. Please retake a clearer photo or switch to manual input."
)

MSG_UNREADABLE_KM = (
    "រូបភាពព្រិល ឬមិនច្បាស់គ្រប់គ្រាន់ដើម្បីអានរូបមន្ត។ សូមថតឡើងវិញឱ្យច្បាស់។"
)
MSG_UNREADABLE_EN = (
    "The photo is too blurry or unreadable to extract the exercise. Please retake a clearer photo."
)

# ---------------------------------------------------------------------------
# Strict Cambodian BacII Function Study Parser System Prompt
# ---------------------------------------------------------------------------
FUNCTION_STUDY_OCR_SYSTEM_PROMPT = """You are a strict JSON parser and OCR transcriber for Cambodian MoEYS / BacII Function Study (សិក្សាអនុគមន៍) exam photos.

YOUR ONLY JOB:
Transcribe the photographed Function Study exercise and structure it into valid JSON matching the exact schema below.

CRITICAL RULES:
1. NEVER solve any math. NEVER compute derivatives, limits, asymptotes, signs, or variation tables. Transcribe ONLY what is written in the photo.
2. Output ONLY valid JSON (no markdown fences, no commentary) with this exact top-level shape:
{
  "status": "ok" | "no_function_study" | "unreadable",
  "confidence": "high" | "medium" | "low",
  "function_name": "f",
  "primary_function": {"name": "f", "latex": "<RHS_ONLY>", "domain_override": null},
  "auxiliary_function": null,
  "hints": [],
  "tasks": [],
  "warnings": []
}
3. Function definitions:
   - `function_name` is the exact single lowercase letter of the primary studied function (`"f"`, `"g"`, `"h"`, etc., e.g. if the exam studies a single function `g(x) = \\ln\\left(\\frac{-x-3}{x-3}\\right)`, set `"function_name": "g"` and `"primary_function": {"name": "g", "latex": "..."}`).
   - Put ONLY the right-hand side LaTeX in `latex` (e.g. `-x + \\ln(1 + x e^x)`, NOT `f(x) = ...` or `g(x) = ...`). Always use `\\ln` for natural logarithm.
   - If the exam has a 2-function chain (e.g. `1. គេឱ្យអនុគមន៍ g(x) = ...` followed by `2. គេឱ្យអនុគមន៍ f(x) = ...`), set `"function_name": "f"`, `primary_function` to `f` (`name: "f"`), and `auxiliary_function` to `g` (`name: "g"`).
   - If the exam explicitly restricts the domain (e.g. `លើ (0, +\\infty)` or `x > 0` or `x \\neq 1`), set `domain_override` to a clean ASCII/LaTeX string (e.g. `(0, +oo)` or `x != 1`), otherwise `null`.
4. Given hints (`គេឱ្យ` / `ដោយដឹងថា` / numerical approximations):
   Extract each given fact into `hints` using ONLY these `kind` values:
   - `"positive_expr"`: e.g. `1 + x e^x > 0` -> `{"kind": "positive_expr", "expr_latex": "1 + x e^x", "text_km": null}`
   - `"limit_given"`: e.g. `\\lim_{x \\to -\\infty} x e^x = 0` -> `{"kind": "limit_given", "expr_latex": "x e^x", "target_latex": "-oo", "value": 0}`
   - `"approx_value"`: e.g. `\\ln(e+1) \\approx 1.3` or `e \\approx 2.7` -> `{"kind": "approx_value", "expr_latex": "\\ln(e+1)", "value": 1.3}`
   - `"raw_note"`: any other short exam note -> `{"kind": "raw_note", "text_km": "..."}`
5. Ordered sub-questions (`tasks`):
   Preserve the exam's exact order and numbering in `label` (e.g. `"1.ក"`, `"1.ខ"`, `"2.ក"`, `"ក."`, `"ខ."`).
   Set `target_fn` to the exact function letter that sub-question asks about (matching `primary_function.name` or `auxiliary_function.name`).
   Map each sub-question strictly to ONE of these 17 canonical `type` values and exact `params`:
   - `"domain"`: find domain (`រកដែនកំណត់`) -> `params: {}`
   - `"parity"`: study even/odd parity (`សិក្សាភាពគូ ឬសេស` / `បង្ហាញថា ... ជាអនុគមន៍សេស/គូ`) -> `params: {}`
   - `"symmetry"`: prove center of symmetry `I(a, b)` / `O(0, 0)` (`បង្ហាញថា I(a, b) ជាផ្ចិតឆ្លុះ` / `O(0,0) ជាផ្ចិតឆ្លុះ`) or axis of symmetry `x = a` (`បង្ហាញថា x = a ជាអ័ក្សឆ្លុះ`) -> `params: {"mode": "center", "a": "1", "b": "0"}` or `{"mode": "axis", "a": "2"}`
   - `"sign_study"`: study sign of the function (`សិក្សាសញ្ញា` / `កំណត់សញ្ញានៃ g(x)`) -> `params: {}`
   - `"rewrite_verify"`: show/verify equivalent form (`បង្ហាញថា f(x) = ...`) -> `params: {"target_latex": "<RHS_latex>"}`
   - `"limits"`: compute limits at boundaries (`គណនាលីមីតត្រង់ចុងដែនកំណត់` / specific targets) -> `params: {}` or `{"targets": ["+oo", "-oo", "1+", "1-"]}`
   - `"asymptotes"`: find or verify asymptotes (`ទាញរកអាស៊ីមតូត` / `បង្ហាញថាបន្ទាត់ y=... ជាអាស៊ីមតូត`) -> `params: {}` or `{"line_latex": "y = ...", "side": "both" | "+oo" | "-oo"}`
   - `"relative_position"`: relative position of curve vs asymptote, tangent, parabola, or auxiliary function (`សិក្សាទីតាំងធៀប`) -> `params: {"reference_expr": "y = ..."}` or `{"line_latex": "y = ..."}` or `{"compare_fn": "g"}` or `{}` (auto-uses detected asymptote)
   - `"derivative_verify"`: compute or verify derivative (`គណនាដេរីវេ` / `បង្ហាញថា f'(x) = ...` / `f'(x) = g(x)`) -> `params: {}` or `{"target_latex": "<latex>"}` or `{"target_fn_ref": "g"}`
   - `"auxiliary_derivative"`: derivative of an auxiliary function defined from the main function (e.g. `គេឱ្យ h(x) = x g(x) គណនា h'(x)`) -> `params: {"aux_name": "h", "expr_latex": "h(x) = x g(x)"}` (optional `"target_latex"` if proving a given formula)
   - `"variation_table"`: study sign & variation table (`សិក្សាអថេរភាព និងសង់តារាងអថេរភាព`) -> `params: {}`
   - `"inflection_point"`: find inflection point(s) & concavity (`រកចំណុចរបត់` / `សិក្សាភាពផត`) -> `params: {}`
   - `"tangent_line"`: tangent line at a given abscissa (`សរសេរសមីការបន្ទាត់ប៉ះត្រង់ x = ...`) -> `params: {"mode": "at_x", "x0": "0"}`
   - `"tangent_condition"`: tangent line with a given slope, parallel to a line, or perpendicular to a line (`បន្ទាត់ប៉ះមានមេគុណប្រាប់ទិស m = ...` / `ស្របនឹងបន្ទាត់` / `កែងនឹងបន្ទាត់`) -> `params: {"relation": "slope", "slope": "-5/3"}` or `{"relation": "parallel", "line_expr": "y = x"}` or `{"relation": "perpendicular", "line_expr": "y = 2x + 1"}`
   - `"ivt_root"`: prove equation has a unique root on interval (`បង្ហាញថាសមីការ ... មានឫសតែមួយក្នុងចន្លោះ ...`) -> `params: {"a": "0", "b": "1", "require_unique": true}`
   - `"root_discussion"`: discuss number of real roots of `f(x) = k` or `f(x) = m` (`ពិភាក្សាចំនួនឫសនៃសមីការ f(x) = k តាមតម្លៃនៃ k`) -> `params: {"param_name": "k"}` (or `"m"`)
   - `"evaluate_points"`: compute function values at given x (`គណនា f(0), f(1)`) -> `params: {"points": ["0", "1"]}`
   - `"area"`: compute bounded area (`គណនាផ្ទៃក្រឡា` between curve, x-axis or line `y = ...`, `x = a`, `x = b`) -> `params: {"a": "0", "b": "1"}` (plus optional `"line_latex": "y = ..."` if not the x-axis)
   If a sub-question asks only to sketch/draw the graph (`សង់ក្រាប (C)`), omit it from `tasks` (the app graphs automatically). If another sub-question does not fit any of the 17 types cleanly, omit it and add a short explanation in `warnings`.
6. LaTeX hygiene:
   - NEVER wrap LaTeX in `$`, `$$`, `\\[`, `\\]`, markdown fences, or `\\displaystyle`.
   - NEVER leave Khmer text inside any `latex`, `expr_latex`, `target_latex`, or `line_latex` field.
7. Non-matching / unreadable images:
   - If the photo does not contain a Function Study exercise, return `{"status": "no_function_study", "confidence": "low", "primary_function": null, "auxiliary_function": null, "hints": [], "tasks": [], "warnings": []}`.
   - If the photo is too blurry or dark to read reliably, return `{"status": "unreadable", "confidence": "low", "primary_function": null, "auxiliary_function": null, "hints": [], "tasks": [], "warnings": []}`.
"""


@dataclass(frozen=True)
class FunctionStudyOcrResult:
    """Normalized & schema-validated Function Study OCR outcome."""

    status: FunctionStudyOcrStatus
    confidence: ConfidenceLevel
    function_name: str = "f"
    primary_function: Optional[FunctionDef] = None
    auxiliary_function: Optional[FunctionDef] = None
    hints: list[StudyHint] = field(default_factory=list)
    tasks: list[StudyTaskInput] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    warnings_km: list[str] = field(default_factory=list)
    warnings_en: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Deterministic Sanitizers
# ---------------------------------------------------------------------------
_DATA_URI_PREFIX_RE = re.compile(r"^data:[^;]+;base64,", re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"^```(?:json|latex|tex|math)?\s*([\s\S]*?)\s*```$", re.IGNORECASE)
_FN_LHS_PREFIX_RE = re.compile(
    r"^(?:[f-zF-Z]\s*\(\s*x\s*\)|y)\s*=\s*"
)
_DERIV_LHS_PREFIX_RE = re.compile(
    r"^[f-zF-Z]'\s*\(\s*x\s*\)\s*=\s*"
)
_KHMER_TEXT_CMD_RE = re.compile(
    r"\\(?:text|mathrm|textbf|textit)\s*\{[^}]*[\u1780-\u17FF][^}]*\}"
)
_KHMER_CHARS_RE = re.compile(r"[\u1780-\u17FF]+[\u1780-\u17FF\s\u17D4\u17D5.:;៖។,-]*")
_DISPLAY_STYLE_RE = re.compile(
    r"\\(?:displaystyle|textstyle|scriptstyle|scriptscriptstyle)(?![A-Za-z])"
)
_TRAILING_PUNCT_RE = re.compile(r"(?<!\\)[.,;:។៖]+$")


def _strip_math_delimiters(text: str) -> str:
    """Repeatedly strip wrapping `$`, `$$`, `\\[\\]`, `\\(\\)` delimiters."""
    s = text.strip()
    changed = True
    while changed and s:
        changed = False
        for left, right in (("$$", "$$"), (r"\[", r"\]"), (r"\(", r"\)"), ("$", "$")):
            if s.startswith(left) and s.endswith(right) and len(s) > len(left) + len(right):
                s = s[len(left) : len(s) - len(right)].strip()
                changed = True
                break
    return s


def sanitize_fs_latex(
    raw: Any,
    *,
    strip_fn_lhs: bool = False,
    strip_deriv_lhs: bool = False,
    max_len: int = MAX_LATEX_LENGTH,
) -> str:
    """
    Deterministically sanitize a LaTeX field extracted for Function Study.

    Strips markdown fences, `$`/`$$`/`\\[`/`\\]`/`\\(`/`\\)` delimiters,
    `\\displaystyle`, `\\limits`, stray Khmer text, trailing punctuation, and
    optionally accidental `f(x) =` / `g(x) =` / `f'(x) =` left-hand sides.
    Preserves decimal numbers (e.g. `0.5`, `1.5`) intact.
    """
    if raw is None:
        return ""
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        if not math.isfinite(raw):
            return ""
        text = str(int(raw)) if isinstance(raw, float) and raw.is_integer() else str(raw)
    elif isinstance(raw, str):
        text = raw.strip()
    else:
        return ""

    if not text:
        return ""

    # 1. Strip wrapping markdown code fences
    fence_match = _CODE_FENCE_RE.match(text)
    if fence_match:
        text = fence_match.group(1).strip()

    # 2. Strip wrapping math delimiters before & after removing Khmer text
    text = _strip_math_delimiters(text)

    # 3. Remove display-style directives and unnecessary `\limits`
    text = _DISPLAY_STYLE_RE.sub("", text)
    text = re.sub(r"\\limits(?![A-Za-z])", "", text)

    # 4. Normalize Khmer digits, superscripts, and Unicode math operators
    text = normalize_khmer_digits_and_symbols(text)

    # 5. Remove Khmer `\text{...}` leftovers and bare Khmer prose
    text = _KHMER_TEXT_CMD_RE.sub(" ", text)
    text = _KHMER_CHARS_RE.sub(" ", text)

    # 6. Re-strip math delimiters in case Khmer text preceded `$ ... $`
    text = _strip_math_delimiters(text)

    # 7. Strip accidental function / derivative LHS prefixes when requested
    if strip_fn_lhs:
        text = _FN_LHS_PREFIX_RE.sub("", text).strip()
    if strip_deriv_lhs:
        text = _DERIV_LHS_PREFIX_RE.sub("", text).strip()

    # 8. Repair common OCR fraction, function, and bracket misreads
    text = repair_common_ocr_latex(text)

    # 9. Strip trailing prose punctuation (preserving decimal digits inside numbers)
    text = _TRAILING_PUNCT_RE.sub("", text).strip()
    text = _strip_math_delimiters(text)

    # 10. Collapse repeated whitespace
    text = re.sub(r"[ \t\r\n]+", " ", text).strip()

    if not text or not re.search(r"[0-9A-Za-z\\]", text):
        return ""

    return text[:max_len].strip()


def sanitize_domain_override(raw: Any) -> Optional[str]:
    """Sanitize optional domain restriction string (e.g. `(0, +oo)` or `x != 1`)."""
    if not raw or not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None

    fence = _CODE_FENCE_RE.match(text)
    if fence:
        text = fence.group(1).strip()

    text = _strip_math_delimiters(text)
    text = _DISPLAY_STYLE_RE.sub("", text)
    text = re.sub(r"\\limits(?![A-Za-z])", "", text)
    text = _KHMER_TEXT_CMD_RE.sub(" ", text)
    text = _KHMER_CHARS_RE.sub(" ", text)
    text = _strip_math_delimiters(text)
    text = _TRAILING_PUNCT_RE.sub("", text).strip()
    text = _strip_math_delimiters(text)
    text = re.sub(r"[ \t\r\n]+", " ", text).strip()

    if not text or not re.search(r"[0-9A-Za-z\\()\[\]∞]", text):
        return None
    return text[:120]


def validate_and_decode_fs_image(image_base64: str, mime_type: str) -> tuple[str, str]:
    """
    Validate MIME type, base64 encoding, and decoded size (<= 2.5 MB).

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
    clean_b64 = re.sub(r"\s+", "", raw_b64)
    if not clean_b64:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_INVALID_BASE64_KM,
            message_en=MSG_INVALID_BASE64_EN,
        )

    estimated_bytes = (len(clean_b64) * 3) // 4
    if estimated_bytes > MAX_FS_IMAGE_BYTES + 4:
        raise OcrServiceError(
            status_code=413,
            message_km=MSG_FS_IMAGE_TOO_LARGE_KM,
            message_en=MSG_FS_IMAGE_TOO_LARGE_EN,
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

    if len(decoded) > MAX_FS_IMAGE_BYTES:
        raise OcrServiceError(
            status_code=413,
            message_km=MSG_FS_IMAGE_TOO_LARGE_KM,
            message_en=MSG_FS_IMAGE_TOO_LARGE_EN,
        )

    return clean_b64, normalized_mime


def _parse_gemini_json(text: str) -> dict[str, Any]:
    """Parse JSON returned by Gemini, stripping accidental markdown fences."""
    cleaned = text.strip()
    fence_match = _CODE_FENCE_RE.match(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Gemini Function Study OCR response is not a JSON object")
    return parsed


def _coerce_finite_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _add_warning(
    warnings_km: list[str],
    warnings_en: list[str],
    km_msg: str,
    en_msg: str,
) -> None:
    if km_msg and km_msg not in warnings_km:
        warnings_km.append(km_msg)
    if en_msg and en_msg not in warnings_en:
        warnings_en.append(en_msg)


def _localize_external_warning(raw_warning: str) -> tuple[str, str]:
    """Ensure external OCR warnings never leak raw English into Khmer mode."""
    cleaned = raw_warning.strip()[:220]
    if _KHMER_CHARS_RE.search(cleaned):
        return cleaned, cleaned
    # Raw English warning from Vision -> provide crisp localized Khmer equivalent
    return (
        "សំណួររងខ្លះត្រូវបានរំលង ឬត្រូវការពិនិត្យឡើងវិញតាមរយៈ «កែសម្រួល» មុនដោះស្រាយ។",
        cleaned,
    )


def _sanitize_function_def(
    raw: Any,
    fallback_name: str,
) -> Optional[FunctionDef]:
    if not isinstance(raw, dict):
        return None
    latex = sanitize_fs_latex(raw.get("latex"), strip_fn_lhs=True)
    if not latex:
        return None
    domain_override = sanitize_domain_override(raw.get("domain_override"))
    try:
        fn_name = validate_fn_name(raw.get("name"), fallback_name)
    except ValueError:
        fn_name = fallback_name
    try:
        return FunctionDef(
            name=fn_name,
            latex=latex,
            domain_override=domain_override,
        )
    except ValidationError:
        return None


def _sanitize_hints(
    raw_hints: Any,
    warnings_km: list[str],
    warnings_en: list[str],
) -> list[StudyHint]:
    if not isinstance(raw_hints, list):
        return []

    validated: list[StudyHint] = []
    for idx, item in enumerate(raw_hints):
        if len(validated) >= MAX_HINTS_PER_REQUEST:
            break
        if not isinstance(item, dict):
            _add_warning(
                warnings_km,
                warnings_en,
                f"បានរំលងទិន្នន័យគេឱ្យទី {idx + 1} ដែលមិនត្រឹមត្រូវ។",
                f"Skipped malformed hint #{idx + 1}.",
            )
            continue

        kind = str(item.get("kind", "")).strip()
        if kind not in ALLOWED_HINT_KINDS:
            _add_warning(
                warnings_km,
                warnings_en,
                "បានរំលងទិន្នន័យគេឱ្យដែលមិនទាន់គាំទ្រ។",
                f"Skipped unsupported hint kind '{kind or 'unknown'}'.",
            )
            continue

        expr_latex = sanitize_fs_latex(item.get("expr_latex")) or None
        target_latex = sanitize_fs_latex(item.get("target_latex")) or None
        value = _coerce_finite_float(item.get("value"))
        raw_text = item.get("text_km")
        text_km = (
            raw_text.strip()[:240]
            if isinstance(raw_text, str) and raw_text.strip()
            else None
        )

        # Ensure hint carries actual data for its kind
        if kind == "raw_note" and not text_km and not expr_latex:
            continue
        if kind in ("positive_expr", "limit_given", "approx_value") and not expr_latex:
            _add_warning(
                warnings_km,
                warnings_en,
                "បានរំលងទិន្នន័យគេឱ្យដែលខ្វះកន្សោមគណិតវិទ្យា។",
                f"Skipped incomplete '{kind}' hint without expression.",
            )
            continue
        if kind == "approx_value" and value is None:
            _add_warning(
                warnings_km,
                warnings_en,
                "បានរំលងតម្លៃប្រហែលដែលខ្វះតម្លៃលេខ។",
                "Skipped 'approx_value' hint missing numeric value.",
            )
            continue

        try:
            validated.append(
                StudyHint(
                    kind=kind,  # type: ignore[arg-type]
                    expr_latex=expr_latex,
                    target_latex=target_latex,
                    value=value,
                    text_km=text_km,
                )
            )
        except ValidationError:
            _add_warning(
                warnings_km,
                warnings_en,
                f"បានរំលងទិន្នន័យគេឱ្យទី {idx + 1} ដែលមិនត្រឹមត្រូវ។",
                f"Skipped invalid hint #{idx + 1}.",
            )

    return validated


def _sanitize_task_params(
    task_type: str,
    raw_params: Any,
    has_auxiliary: bool,
    target_fn: str,
    primary_fn_name: str = "f",
    aux_fn_name: Optional[str] = None,
) -> tuple[Optional[dict[str, Any]], Optional[tuple[str, str]]]:
    """
    Validate and sanitize per-task `params` dict against backend task contracts.

    Returns `(clean_params, (warning_km, warning_en) | None)`.
    """
    params = raw_params if isinstance(raw_params, dict) else {}

    if task_type in ("domain", "parity", "sign_study", "inflection_point"):
        return {}, None

    if task_type == "root_discussion":
        raw_p = str(params.get("param_name", params.get("param", "k"))).strip().lower()
        clean_p = raw_p if re.fullmatch(r"[a-z]", raw_p) and raw_p not in ("x", "e", "i") else "k"
        return {"param_name": clean_p}, None

    if task_type == "symmetry":
        raw_mode = str(params.get("mode", "")).strip().lower()
        a_val = sanitize_fs_latex(
            params.get("a", params.get("x0", params.get("axis_x"))),
            max_len=64,
        )
        b_val = sanitize_fs_latex(
            params.get("b", params.get("y0")),
            max_len=64,
        )
        if raw_mode in ("axis", "line") or ("axis_x" in params and not b_val):
            return {"mode": "axis", "a": a_val or "0"}, None
        return {"mode": "center", "a": a_val or "0", "b": b_val or "0"}, None

    if task_type == "rewrite_verify":
        target = sanitize_fs_latex(params.get("target_latex"), strip_fn_lhs=True)
        if not target:
            return None, ("ខ្វះកន្សោមគោលដៅសម្រាប់ផ្ទៀងផ្ទាត់", "missing target expression for rewrite_verify")
        return {"target_latex": target}, None

    if task_type == "limits":
        raw_targets = params.get("targets")
        if isinstance(raw_targets, list):
            clean_targets = [
                s
                for s in (sanitize_fs_latex(t, max_len=40) for t in raw_targets)
                if s
            ][:10]
            if clean_targets:
                return {"targets": clean_targets}, None
        return {}, None

    if task_type == "asymptotes":
        clean: dict[str, Any] = {}
        line = sanitize_fs_latex(params.get("line_latex"))
        if line:
            clean["line_latex"] = line
        side = str(params.get("side", "both")).strip()
        if side in ("both", "+oo", "-oo"):
            clean["side"] = side
        return clean, None

    if task_type == "relative_position":
        compare_fn = str(params.get("compare_fn", "")).strip().lower()
        valid_fns = {primary_fn_name, *([aux_fn_name] if has_auxiliary and aux_fn_name else [])}
        if compare_fn in valid_fns and compare_fn != target_fn:
            return {"compare_fn": compare_fn}, None
        ref_expr = sanitize_fs_latex(params.get("reference_expr"))
        if ref_expr:
            return {"reference_expr": ref_expr}, None
        line = sanitize_fs_latex(params.get("line_latex"))
        if line:
            return {"line_latex": line}, None
        # Empty params is now supported: solver auto-uses the detected asymptote
        return {}, None

    if task_type == "derivative_verify":
        ref = str(params.get("target_fn_ref", "")).strip().lower()
        valid_fns = {primary_fn_name, *([aux_fn_name] if has_auxiliary and aux_fn_name else [])}
        if ref in valid_fns and ref != target_fn:
            return {"target_fn_ref": ref}, None
        target = sanitize_fs_latex(params.get("target_latex"), strip_deriv_lhs=True)
        if target:
            return {"target_latex": target}, None
        return {}, None

    if task_type == "auxiliary_derivative":
        raw_aux_expr = params.get("expr_latex")
        # Keep `h(x) = x g(x)` intact without stripping `h(x) =`
        aux_expr = sanitize_fs_latex(raw_aux_expr, strip_fn_lhs=False)
        if not aux_expr:
            return None, ("ខ្វះកន្សោមអនុគមន៍ជំនួយ", "missing expr_latex for auxiliary_derivative")
        clean_aux: dict[str, Any] = {"expr_latex": aux_expr}
        raw_aux_name = str(params.get("aux_name", "")).strip().lower()
        if re.fullmatch(r"[f-z]", raw_aux_name):
            clean_aux["aux_name"] = raw_aux_name
        aux_target = sanitize_fs_latex(params.get("target_latex"), strip_deriv_lhs=True)
        if aux_target:
            clean_aux["target_latex"] = aux_target
        return clean_aux, None

    if task_type == "area":
        a = sanitize_fs_latex(params.get("a"), max_len=64)
        b = sanitize_fs_latex(params.get("b"), max_len=64)
        if not a or not b:
            return None, ("ខ្វះព្រំដែន [a, b] សម្រាប់គណនាផ្ទៃក្រឡា", "missing bounds [a, b] for area")
        clean_area: dict[str, Any] = {"a": a, "b": b}
        line = sanitize_fs_latex(params.get("line_latex"))
        if line:
            clean_area["line_latex"] = line
        return clean_area, None

    if task_type == "variation_table":
        clean_vt: dict[str, Any] = {}
        if isinstance(params.get("skip_endpoint_limits"), bool):
            clean_vt["skip_endpoint_limits"] = params["skip_endpoint_limits"]
        return clean_vt, None

    if task_type == "tangent_line":
        mode = str(params.get("mode", "")).strip()
        if not mode:
            mode = "at_x" if "x0" in params and params.get("x0") is not None else "parallel_to"
        if mode == "at_x":
            x0 = sanitize_fs_latex(params.get("x0"), max_len=64)
            if not x0:
                return None, ("ខ្វះតម្លៃអាប់ស៊ីស x₀ សម្រាប់បន្ទាត់ប៉ះ", "missing x0 for tangent_line")
            return {"mode": "at_x", "x0": x0}, None
        if mode == "parallel_to":
            slope = sanitize_fs_latex(params.get("slope"), max_len=64)
            if slope:
                return {"mode": "parallel_to", "slope": slope}, None
            line = sanitize_fs_latex(params.get("line_latex"))
            if line:
                return {"mode": "parallel_to", "line_latex": line}, None
            return None, ("ខ្វះមេគុណប្រាប់ទិស ឬបន្ទាត់ស្របសម្រាប់បន្ទាត់ប៉ះ", "missing slope or parallel line for tangent_line")
        return None, ("ទម្រង់បន្ទាត់ប៉ះមិនគាំទ្រ", f"unsupported tangent_line mode '{mode}'")

    if task_type == "tangent_condition":
        raw_rel = str(params.get("relation", "")).strip().lower()
        slope = sanitize_fs_latex(params.get("slope"), max_len=64)
        line = sanitize_fs_latex(params.get("line_expr") or params.get("line_latex"))
        if raw_rel in ("parallel", "perpendicular") and line:
            return {"relation": raw_rel, "line_expr": line}, None
        if slope:
            return {"relation": "slope", "slope": slope}, None
        if line:
            return {"relation": "parallel", "line_expr": line}, None
        return None, ("ខ្វះមេគុណប្រាប់ទិស ឬសមីការបន្ទាត់យោងសម្រាប់បន្ទាត់ប៉ះ", "missing slope or reference line for tangent_condition")

    if task_type == "ivt_root":
        a = sanitize_fs_latex(params.get("a"), max_len=64)
        b = sanitize_fs_latex(params.get("b"), max_len=64)
        if not a or not b:
            return None, ("ខ្វះចន្លោះ [a, b] សម្រាប់ផ្ទៀងផ្ទាត់ឫស", "missing interval endpoints [a, b] for ivt_root")
        require_unique = (
            params["require_unique"]
            if isinstance(params.get("require_unique"), bool)
            else True
        )
        return {"a": a, "b": b, "require_unique": require_unique}, None

    if task_type == "evaluate_points":
        raw_points = params.get("points")
        if not isinstance(raw_points, list):
            return None, ("ខ្វះបញ្ជីចំណុចសម្រាប់គណនាតម្លៃ", "missing points list for evaluate_points")
        clean_pts = [
            s
            for s in (sanitize_fs_latex(p, max_len=48) for p in raw_points)
            if s
        ][:12]
        if not clean_pts:
            return None, ("បញ្ជីចំណុចទទេ", "empty points list for evaluate_points")
        return {"points": clean_pts}, None

    return None, ("ប្រភេទសំណួររងមិនទាន់គាំទ្រ", f"unknown task type '{task_type}'")


def _sanitize_tasks(
    raw_tasks: Any,
    has_auxiliary: bool,
    warnings_km: list[str],
    warnings_en: list[str],
    primary_fn_name: str = "f",
    aux_fn_name: Optional[str] = None,
) -> list[StudyTaskInput]:
    if not isinstance(raw_tasks, list):
        return []

    validated: list[StudyTaskInput] = []
    seen_ids: set[str] = set()

    for idx, item in enumerate(raw_tasks):
        if len(validated) >= MAX_TASKS_PER_REQUEST:
            break
        if not isinstance(item, dict):
            _add_warning(
                warnings_km,
                warnings_en,
                f"បានរំលងសំណួររងទី {idx + 1} ដែលមិនត្រឹមត្រូវ។",
                f"Skipped malformed sub-question #{idx + 1}.",
            )
            continue

        raw_label = normalize_subpart_label(item.get("label", ""), idx + 1)
        display_label = raw_label or f"#{idx + 1}"
        task_type = str(item.get("type", "")).strip()

        if task_type not in CANONICAL_TASK_TYPES:
            _add_warning(
                warnings_km,
                warnings_en,
                f"សំណួររង {display_label} មិនទាន់គាំទ្រដោយស្វ័យប្រវត្តិទេ ដូចនេះត្រូវបានរំលង។",
                f"Sub-question {display_label} ('{task_type or 'unknown'}') is not supported automatically and was skipped.",
            )
            continue

        raw_target_fn = str(item.get("target_fn", primary_fn_name)).strip().lower()
        if has_auxiliary and aux_fn_name and raw_target_fn == aux_fn_name:
            target_fn = aux_fn_name
        else:
            target_fn = primary_fn_name

        clean_params, param_err = _sanitize_task_params(
            task_type=task_type,
            raw_params=item.get("params"),
            has_auxiliary=has_auxiliary,
            target_fn=target_fn,
            primary_fn_name=primary_fn_name,
            aux_fn_name=aux_fn_name,
        )
        if clean_params is None:
            err_km, err_en = param_err or ("ទិន្នន័យមិនពេញលេញ", "invalid parameters")
            _add_warning(
                warnings_km,
                warnings_en,
                f"សំណួររង {display_label} ត្រូវបានរំលង ({err_km})។",
                f"Sub-question {display_label} skipped ({err_en}).",
            )
            continue

        raw_id = str(item.get("id", "")).strip()
        raw_id = re.sub(r"[^A-Za-z0-9_-]", "-", raw_id)[:56].strip("-")
        task_id = raw_id or f"ocr-{task_type}-{idx + 1}"
        if task_id in seen_ids:
            task_id = f"{task_id[:48]}-{idx + 1}"
        seen_ids.add(task_id)

        try:
            validated.append(
                StudyTaskInput(
                    id=task_id,
                    label=raw_label or f"{idx + 1}",
                    target_fn=target_fn,
                    type=task_type,
                    params=clean_params,
                )
            )
        except ValidationError:
            _add_warning(
                warnings_km,
                warnings_en,
                f"សំណួររង {display_label} មិនអាចផ្ទៀងផ្ទាត់បានទេ ដូចនេះត្រូវបានរំលង។",
                f"Sub-question {display_label} failed validation and was skipped.",
            )

    return validated


def normalize_parsed_function_study(data: dict[str, Any]) -> FunctionStudyOcrResult:
    """
    Sanitize and validate raw Gemini JSON output into a `FunctionStudyOcrResult`.

    Exposed cleanly so both live HTTP parsing and deterministic unit tests share
    the exact same sanitization pipeline.
    """
    raw_status = str(data.get("status", "")).strip().lower()
    raw_confidence = str(data.get("confidence", "medium")).strip().lower()
    confidence: ConfidenceLevel = (
        raw_confidence if raw_confidence in ("high", "medium", "low") else "medium"
    )

    if raw_status == "unreadable":
        return FunctionStudyOcrResult(status="unreadable", confidence="low")
    if raw_status != "ok":
        return FunctionStudyOcrResult(status="no_function_study", confidence="low")

    raw_top_fn_name = data.get("function_name")
    try:
        top_fn_name = validate_fn_name(raw_top_fn_name, "f")
    except ValueError:
        top_fn_name = "f"

    primary_fn = _sanitize_function_def(data.get("primary_function"), top_fn_name)
    if primary_fn is None:
        return FunctionStudyOcrResult(status="no_function_study", confidence="low")

    resolved_fn_name = (
        top_fn_name
        if isinstance(raw_top_fn_name, str) and raw_top_fn_name.strip()
        else primary_fn.name
    )
    if primary_fn.name != resolved_fn_name:
        primary_fn = primary_fn.model_copy(update={"name": resolved_fn_name})

    warnings_km: list[str] = []
    warnings_en: list[str] = []
    raw_warnings = data.get("warnings")
    if isinstance(raw_warnings, list):
        for w in raw_warnings[:8]:
            if isinstance(w, str) and w.strip():
                w_km, w_en = _localize_external_warning(w)
                _add_warning(warnings_km, warnings_en, w_km, w_en)

    aux_raw = data.get("auxiliary_function")
    default_aux_name = "h" if resolved_fn_name == "g" else "g"
    aux_fn = _sanitize_function_def(aux_raw, default_aux_name)
    if aux_raw is not None and aux_fn is None and isinstance(aux_raw, dict) and str(aux_raw.get("latex", "")).strip():
        _add_warning(
            warnings_km,
            warnings_en,
            f"មិនអាចអានអនុគមន៍ជំនួយ {default_aux_name}(x) បានច្បាស់លាស់ទេ។",
            f"Auxiliary function {default_aux_name}(x) could not be sanitized cleanly.",
        )

    hints = _sanitize_hints(data.get("hints"), warnings_km, warnings_en)
    tasks = _sanitize_tasks(
        data.get("tasks"),
        has_auxiliary=aux_fn is not None,
        warnings_km=warnings_km,
        warnings_en=warnings_en,
        primary_fn_name=resolved_fn_name,
        aux_fn_name=aux_fn.name if aux_fn is not None else None,
    )

    return FunctionStudyOcrResult(
        status="ok",
        confidence=confidence,
        function_name=resolved_fn_name,
        primary_function=primary_fn,
        auxiliary_function=aux_fn,
        hints=hints,
        tasks=tasks,
        warnings=warnings_en[:12],
        warnings_km=warnings_km[:12],
        warnings_en=warnings_en[:12],
    )


def resolve_function_study_ocr_model() -> str:
    """Model env precedence: GEMINI_FUNCTION_STUDY_OCR_MODEL -> GEMINI_OCR_MODEL -> default."""
    return (
        os.getenv("GEMINI_FUNCTION_STUDY_OCR_MODEL", "").strip()
        or os.getenv("GEMINI_OCR_MODEL", "").strip()
        or DEFAULT_GEMINI_OCR_MODEL
    )


async def extract_function_study_from_image(
    image_base64: str,
    mime_type: str,
) -> FunctionStudyOcrResult:
    """
    Validate an uploaded exam photo and call Gemini REST API to transcribe and
    structure the Function Study exercise into validated schema objects.

    Never solves the math; returns clean JSON draft for `Pre-solve` review.
    """
    clean_b64, normalized_mime = validate_and_decode_fs_image(image_base64, mime_type)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise OcrServiceError(
            status_code=503,
            message_km=MSG_MISSING_API_KEY_KM,
            message_en=MSG_MISSING_API_KEY_EN,
        )

    model = resolve_function_study_ocr_model()
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    payload = {
        "systemInstruction": {
            "parts": [{"text": FUNCTION_STUDY_OCR_SYSTEM_PROMPT}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Parse this Cambodian BacII Function Study exam photo into "
                            "the required JSON structure. Transcribe only; do NOT solve."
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
            "maxOutputTokens": 1536,
            "responseMimeType": "application/json",
        },
    }

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=FUNCTION_STUDY_OCR_TIMEOUT_SECONDS) as client:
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
        parsed = _parse_gemini_json(raw_text)
    except (ValueError, KeyError, IndexError, TypeError):
        raise OcrServiceError(
            status_code=502,
            message_km=MSG_UPSTREAM_ERROR_KM,
            message_en=MSG_UPSTREAM_ERROR_EN,
        ) from None

    return normalize_parsed_function_study(parsed)
