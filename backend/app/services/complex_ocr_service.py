r"""
Grade 12 Complex Numbers (`ចំនួនកុំផ្លិច`) Read-Only OCR Service (`POST /api/complex/scan`) — KhmerMath

Reuses the existing Gemini Vision REST client utilities strictly as a READ-ONLY
transcriber: extracts complex expressions, equations (including `z` and `\overline{z}`),
chained variable definitions (`z_1`, `z_2`, `Z`), power/root queries, and
`requested_questions` from photographed Cambodian MoEYS / BacII exam problems.

CRITICAL READ-ONLY RULE:
The Vision API NEVER solves math, NEVER computes modulus/argument/roots/powers,
and NEVER simplifies complex products or equations. Every extracted field is
validated strictly through Pydantic schemas before returning.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Optional

import httpx
from dotenv import load_dotenv
from pydantic import ValidationError

from app.services.function_study_ocr_service import (
    MSG_UNREADABLE_EN,
    MSG_UNREADABLE_KM,
    _parse_gemini_json,
    validate_and_decode_fs_image,
)
from app.services.ocr_service import (
    DEFAULT_GEMINI_OCR_MODEL,
    GEMINI_API_BASE_URL,
    MSG_MISSING_API_KEY_EN,
    MSG_MISSING_API_KEY_KM,
    MSG_UPSTREAM_ERROR_EN,
    MSG_UPSTREAM_ERROR_KM,
    MSG_UPSTREAM_TIMEOUT_EN,
    MSG_UPSTREAM_TIMEOUT_KM,
    OcrServiceError,
)
from app.solvers.complex.schemas import (
    ComplexInputMode,
    ComplexPowerQuery,
    ComplexQuestionId,
    ComplexRootQuery,
    ComplexScanResponse,
    ComplexVariableDef,
    normalize_complex_question_id,
)

_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH, override=False)

COMPLEX_OCR_TIMEOUT_SECONDS = 22.0

# TODO: Needs MoEYS verification (UI complex numbers photo scan messages)
MSG_NO_COMPLEX_PROBLEM_KM = (
    "មិនឃើញលំហាត់ចំនួនកុំផ្លិចក្នុងរូបភាពទេ។ សូមថតឱ្យច្បាស់ ឬប្ដូរទៅវាយបញ្ចូលផ្ទាល់។"
)
MSG_NO_COMPLEX_PROBLEM_EN = (
    "No complex numbers problem detected in this image. Please retake a clearer photo or switch to manual input."
)

MSG_MALFORMED_COMPLEX_JSON_KM = (
    "មិនអាចបកប្រែទិន្នន័យលំហាត់ចំនួនកុំផ្លិចពីរូបភាពបានទេ។ សូមថតឱ្យច្បាស់ជាងនេះ រួចសាកល្បងម្តងទៀត។"
)
MSG_MALFORMED_COMPLEX_JSON_EN = (
    "Could not parse structured complex number data from this image. Please try a clearer photo."
)

_VAR_NAME_RE = re.compile(r"^[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?$")
_DISALLOWED_EXPR_RE = re.compile(r"(__|import|eval|exec|lambda)")

COMPLEX_OCR_SYSTEM_PROMPT = r"""You are a STRICT READ-ONLY JSON OCR parser for Cambodian MoEYS / BacII Grade 12 Complex Numbers (ចំនួនកុំផ្លិច) exam photos.

CRITICAL READ-ONLY RULE:
- NEVER solve any math. NEVER expand products, NEVER compute modulus/argument, NEVER find roots or powers.
- ONLY transcribe the givens and sub-questions visible in the photo into the exact JSON schema below.

Output ONLY valid JSON (no markdown fences, no commentary):
{
  "status": "ok" | "no_complex_problem" | "unreadable",
  "input_mode": "expression" | "equation" | "chained",
  "expression": "string or null (only when input_mode is 'expression')",
  "equation": "string or null (only when input_mode is 'equation', e.g. 'z^2 + 4z + 16 = 0' or '2z + (1+i)\\overline{z} = -1 + 5i')",
  "definitions": [
    {"name": "z_1", "expression": "\\sqrt{3} - i"},
    {"name": "z_2", "expression": "2(1 - i)"},
    {"name": "Z", "expression": "\\frac{z_1^7}{z_2^6}"}
  ],
  "power_queries": [
    {"target": "z_2", "exponent": 4},
    {"target": "z_2", "exponent": 6}
  ],
  "root_query": {"degree": 3, "target": "z"} | null,
  "target_variable": "string or null (e.g. 'Z' or 'z_2')",
  "requested_questions": [
    "algebraic_form",
    "conjugate",
    "reciprocal",
    "real_imag",
    "modulus_arg",
    "trig_form",
    "exp_form",
    "power",
    "nth_roots",
    "solve_equation",
    "chained_eval",
    "argand_graph"
  ],
  "notes": null
}

RULES:
1. Double-check every minus sign (`-`) vs plus sign (`+`), exponent (`^2`, `^4`, `^6`, `^7`, `^{2025}`), and conjugate bar (`\overline{z}` or `\overline{z_1}`).
2. Use clean standard LaTeX: `\sqrt{3}`, `\frac{a}{b}`, `\overline{z}`, `z_1`, `z_2`, `Z`.
3. Choose `"input_mode"` accurately:
   - `"equation"`: when asked to solve an equation in `z` (and optionally `\overline{z}`), e.g. `z^2 + 4z + 16 = 0`, `2z + (1+i)\overline{z} = -1+5i`, `z^3 = 8i`. Put the equation in `"equation"`.
   - `"chained"`: when two or more named complex variables are defined sequentially (e.g. `z_1`, `z_2`, `Z`, `w`). Put all definitions in order inside `"definitions"`.
   - `"expression"`: for a single complex expression (e.g. `i^{2025}`, `2\sqrt{3} + 2i`, `\frac{1+i}{1-i}`). Put it in `"expression"`.
4. If the problem asks to compute powers of a variable (e.g. "គណនា z_2^4 និង z_2^6"), add them to `"power_queries"` and include `"power"` in `"requested_questions"`.
5. If the problem asks for n-th roots (e.g. "រកឫសទី 3 នៃ ..."), populate `"root_query"` and include `"nth_roots"` in `"requested_questions"`.
6. Map asked Khmer/English sub-questions into `"requested_questions"` using ONLY these IDs:
   - `"algebraic_form"` (សរសេរជាទម្រង់ពិជគណិត a + bi / គណនា i^{2025})
   - `"conjugate"` (រកចំនួនកុំផ្លិចឆ្លាស់ \overline{z})
   - `"reciprocal"` (រក 1/z)
   - `"real_imag"` (រកផ្នែកពិត និងផ្នែកនិម្មិត)
   - `"modulus_arg"` (រកម៉ូឌុល និងអាគុយម៉ង់)
   - `"trig_form"` (សរសេរជាទម្រង់ត្រីកោណមាត្រ)
   - `"exp_form"` (សរសេរជាទម្រង់អ៊ិចស្ប៉ូណង់ស្យែល)
   - `"power"` (គណនា z^n / ទ្រឹស្តីបទដឺម័រ)
   - `"nth_roots"` (រកឫសទី n)
   - `"solve_equation"` (ដោះស្រាយសមីការក្នុង C)
   - `"chained_eval"` (គណនា z_1, z_2, Z តាមលំដាប់)
   - `"argand_graph"` (តំណាងលើប្លង់កុំផ្លិច)
7. If the photo contains a separate non-complex section (e.g. Vectors or Conics), extract ONLY the Complex Numbers section.
8. If no complex numbers exercise is visible, return `{"status": "no_complex_problem", "input_mode": "expression", "expression": null, "equation": null, "definitions": [], "power_queries": [], "root_query": null, "target_variable": null, "requested_questions": [], "notes": null}`.
"""


def _clean_text(raw: Any, max_len: int = 380) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s or len(s) > max_len or _DISALLOWED_EXPR_RE.search(s):
        return None
    return s


def _clean_var_name(raw: Any) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    s = raw.strip().strip("$").replace(" ", "")
    m = re.fullmatch(r"([A-Za-z])_\{(\d+)\}", s)
    if m:
        s = f"{m.group(1)}_{m.group(2)}"
    m2 = re.fullmatch(r"([A-Za-z])(\d+)", s)
    if m2:
        s = f"{m2.group(1)}_{m2.group(2)}"
    if not _VAR_NAME_RE.fullmatch(s):
        return None
    return s


def normalize_parsed_complex_ocr(data: dict[str, Any]) -> ComplexScanResponse:
    """Validate and normalize raw Gemini Vision JSON into strict `ComplexScanResponse`."""
    raw_status = str(data.get("status", "")).strip().lower()
    if raw_status == "unreadable":
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_UNREADABLE_KM,
            message_en=MSG_UNREADABLE_EN,
        )
    if raw_status != "ok":
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_COMPLEX_PROBLEM_KM,
            message_en=MSG_NO_COMPLEX_PROBLEM_EN,
        )

    expression = _clean_text(data.get("expression"), max_len=380)
    equation = _clean_text(data.get("equation"), max_len=380)

    definitions: list[ComplexVariableDef] = []
    if isinstance(data.get("definitions"), list):
        for item in data["definitions"][:12]:
            if not isinstance(item, dict):
                continue
            vname = _clean_var_name(item.get("name"))
            vexpr = _clean_text(item.get("expression"), max_len=240)
            if vname and vexpr and vname.lower() not in ("i", "e"):
                definitions.append(ComplexVariableDef(name=vname, expression=vexpr))

    power_queries: list[ComplexPowerQuery] = []
    if isinstance(data.get("power_queries"), list):
        for item in data["power_queries"][:8]:
            if not isinstance(item, dict):
                continue
            tgt = _clean_text(item.get("target"), max_len=64) or "z"
            raw_exp = item.get("exponent")
            try:
                exp_int = int(raw_exp)
            except (TypeError, ValueError):
                continue
            if -100000 <= exp_int <= 100000:
                power_queries.append(ComplexPowerQuery(target=tgt, exponent=exp_int))

    root_query: Optional[ComplexRootQuery] = None
    raw_rq = data.get("root_query")
    if isinstance(raw_rq, dict):
        try:
            deg_int = int(raw_rq.get("degree"))
            if 2 <= deg_int <= 12:
                rtgt = _clean_text(raw_rq.get("target"), max_len=120)
                root_query = ComplexRootQuery(degree=deg_int, target=rtgt)
        except (TypeError, ValueError):
            root_query = None

    target_var = _clean_var_name(data.get("target_variable"))

    raw_mode = str(data.get("input_mode") or "").strip().lower()
    if raw_mode == "chained" and definitions:
        input_mode: ComplexInputMode = "chained"
    elif raw_mode == "equation" and equation:
        input_mode = "equation"
    elif raw_mode == "expression" and expression:
        input_mode = "expression"
    elif definitions:
        input_mode = "chained"
    elif equation and "=" in equation:
        input_mode = "equation"
    elif expression:
        input_mode = "expression"
    else:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_COMPLEX_PROBLEM_KM,
            message_en=MSG_NO_COMPLEX_PROBLEM_EN,
        )

    req_qs: list[ComplexQuestionId] = []
    if isinstance(data.get("requested_questions"), list):
        for item in data["requested_questions"]:
            qid = normalize_complex_question_id(item)
            if qid and qid not in req_qs:
                req_qs.append(qid)

    if not req_qs:
        if input_mode == "equation":
            req_qs = ["solve_equation", "argand_graph"]
        elif input_mode == "chained":
            req_qs = ["chained_eval", "modulus_arg", "trig_form", "argand_graph"]
        else:
            req_qs = ["algebraic_form", "modulus_arg", "trig_form", "argand_graph"]

    if power_queries and "power" not in req_qs:
        req_qs.append("power")
    if root_query and "nth_roots" not in req_qs:
        req_qs.append("nth_roots")

    notes = _clean_text(data.get("notes"), max_len=240)

    try:
        return ComplexScanResponse(
            input_mode=input_mode,
            expression=expression if input_mode == "expression" else None,
            equation=equation if input_mode == "equation" else None,
            definitions=definitions if input_mode == "chained" else [],
            power_queries=power_queries,
            root_query=root_query,
            target_variable=target_var,
            requested_questions=req_qs,
            notes=notes,
        )
    except ValidationError:
        raise OcrServiceError(
            status_code=422,
            message_km=MSG_MALFORMED_COMPLEX_JSON_KM,
            message_en=MSG_MALFORMED_COMPLEX_JSON_EN,
        ) from None


def resolve_complex_ocr_model() -> str:
    return (
        os.getenv("GEMINI_COMPLEX_OCR_MODEL", "").strip()
        or os.getenv("GEMINI_OCR_MODEL", "").strip()
        or DEFAULT_GEMINI_OCR_MODEL
    )


async def scan_complex_problem_from_image(
    image_base64: str,
    mime_type: str,
) -> ComplexScanResponse:
    """Validate uploaded complex numbers image and call Gemini Vision strictly read-only."""
    clean_b64, normalized_mime = validate_and_decode_fs_image(image_base64, mime_type)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise OcrServiceError(
            status_code=503,
            message_km=MSG_MISSING_API_KEY_KM,
            message_en=MSG_MISSING_API_KEY_EN,
        )

    model = resolve_complex_ocr_model()
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    payload = {
        "systemInstruction": {"parts": [{"text": COMPLEX_OCR_SYSTEM_PROMPT}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Extract the Cambodian Grade 12 Complex Numbers (ចំនួនកុំផ្លិច) "
                            "givens from this photo into strict JSON. READ-ONLY: transcribe "
                            "givens and sub-questions only; do NOT compute any answers."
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
            "maxOutputTokens": 1280,
            "responseMimeType": "application/json",
        },
    }

    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=COMPLEX_OCR_TIMEOUT_SECONDS) as client:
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
            status_code=422,
            message_km=MSG_MALFORMED_COMPLEX_JSON_KM,
            message_en=MSG_MALFORMED_COMPLEX_JSON_EN,
        ) from None

    return normalize_parsed_complex_ocr(parsed)
