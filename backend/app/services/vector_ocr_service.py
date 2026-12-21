r"""
Grade 12 Vector Exercise OCR Service (`POST /api/vectors/ocr`) — KhmerMath

Uses Google's Gemini REST API over `httpx.AsyncClient` strictly to transcribe
and structure a photographed Cambodian MoEYS / MOF Grade 12 Vector (`វ៉ិចទ័រក្នុងលំហ`)
exercise into a validated `VectorOCRResponse` ready for Scan-to-Fill review.

CRITICAL PARSER-ONLY RULE:
The Vision API NEVER solves math or computes vector operations. It ONLY extracts
exact point coordinates and maps requested sub-questions onto the 13 supported
`/api/vectors/solve` task types (listing unsupported BacII sub-questions cleanly
in `unsupported_questions`). Every extracted coordinate is validated via our safe
SymPy scalar parser (NEVER raw `eval()` or unsafe `sympify()`).
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Literal, Optional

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
from app.solvers.vectors_3d.mof_vector_engine import (
    VectorInputError,
    parse_exact_scalar_input,
)
from app.solvers.vectors_3d.schemas import (
    MAX_DEFINED_ITEMS,
    MAX_VECTOR_OPS,
    LinearCombinationTerm,
    VectorOCRPoint,
    VectorOCRResponse,
    VectorOperationInput,
)

# Load local `backend/.env` if present (never overrides existing process env vars)
_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH, override=False)

VECTOR_OCR_TIMEOUT_SECONDS = 22.0

# ---------------------------------------------------------------------------
# Bilingual Error Messages
# ---------------------------------------------------------------------------
# TODO: Needs MoEYS verification (UI vector photo scan messages)
MSG_NO_VECTOR_PROBLEM_KM = (
    "មិនឃើញលំហាត់វ៉ិចទ័រ ឬកូអរដោនេចំណុចក្នុងរូបភាពទេ។ សូមថតឱ្យច្បាស់ចំណុច A, B, C... ឬប្ដូរទៅវាយបញ្ចូលផ្ទាល់។"
)
MSG_NO_VECTOR_PROBLEM_EN = (
    "No vector problem or point coordinates detected in this image. Please retake a clearer photo or switch to manual input."
)

MSG_MALFORMED_OCR_JSON_KM = (
    "មិនអាចបកប្រែទិន្នន័យលំហាត់វ៉ិចទ័រពីរូបភាពបានទេ។ សូមថតឱ្យច្បាស់ជាងនេះ រួចសាកល្បងម្តងទៀត។"
)
MSG_MALFORMED_OCR_JSON_EN = (
    "Could not parse structured vector data from this image. Please try a clearer photo."
)

_SUPPORTED_TASK_KINDS: frozenset[str] = frozenset(
    {
        "point_vector",
        "magnitude",
        "linear_combination",
        "midpoint",
        "parallelogram_vertex",
        "dot",
        "orthogonal",
        "right_triangle",
        "angle",
        "cross",
        "collinear",
        "triangle_area",
        "parallelogram_area",
    }
)

_POINT_LABEL_RE = re.compile(r"^[A-Z](?:_[0-9]+)?$")
_PAIR_REF_RE = re.compile(r"^([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)$")

# ---------------------------------------------------------------------------
# Strict Cambodian MoEYS / MOF Vector OCR System Prompt
# ---------------------------------------------------------------------------
VECTOR_OCR_SYSTEM_PROMPT = r"""You are a strict JSON OCR parser for Cambodian MoEYS / MOF Grade 12 Vector (វ៉ិចទ័រក្នុងលំហ) exam photos.

YOUR ONLY JOB:
Transcribe the photographed vector exercise's points and sub-questions into valid JSON matching the exact schema below.

CRITICAL RULES:
1. NEVER solve any math. NEVER compute vector components, dot products, cross products, magnitudes, or proofs. Transcribe ONLY what is written in the photo.
2. DOUBLE-CHECK EVERY MINUS SIGN (`-`) vs PLUS SIGN (`+`) on every point coordinate! Cambodian exam photos often have thin hyphens (`-1`, `-2`, `0`). Read each sign carefully.
3. Output ONLY valid JSON (no markdown fences, no commentary) with this exact top-level shape:
{
  "status": "ok" | "no_vector_problem" | "unreadable",
  "dimension": 3 | 2,
  "points": [
    {"label": "A", "x": "1", "y": "-2", "z": "0"}
  ],
  "tasks": [],
  "unsupported_questions": [],
  "notes": null
}
4. Points (`points`):
   - Extract every given point `A(x, y, z)` (3D) or `A(x, y)` (2D) in order (`ចំណុច A(...), B(...), ...`).
   - Set `"dimension"` to `3` if 3-tuples appear (default `3`), or `2` if only 2-tuples appear.
   - Store exact clean coordinate strings: integers (`"-2"`, `"0"`), simple fractions (`"-1/2"`), decimals (`"0.5"`), or radicals (`"sqrt(2)"`). Do NOT convert exact fractions/radicals to decimals. Omit `"z"` (or set `null`) when `dimension` is `2`.
5. Supported Tasks (`tasks`) — map each requested sub-question strictly to one of these 13 kinds referencing ONLY extracted point labels:
   - `"point_vector"`: e.g. "គណនាវ៉ិចទ័រ \overrightarrow{AC}, \overrightarrow{AE}, \overrightarrow{BD}, \overrightarrow{BF}, \overrightarrow{DF}" ->
     {"kind": "point_vector", "pairs": [["A","C"], ["A","E"], ["B","D"], ["B","F"], ["D","F"]]}
   - `"magnitude"`: e.g. "គណនាប្រវែង AC" or "\|\overrightarrow{AC}\|" ->
     {"kind": "magnitude", "from_pt": "A", "to_pt": "C"}
   - `"dot"`: e.g. "ផលគុណស្កាលែ \overrightarrow{AC} \cdot \overrightarrow{AE}" ->
     {"kind": "dot", "u": "AC", "v": "AE"}
   - `"orthogonal"`: e.g. "បង្ហាញថា \overrightarrow{AC} កែងនឹង \overrightarrow{AE}" ->
     {"kind": "orthogonal", "u": "AC", "v": "AE"}
   - `"right_triangle"`: e.g. "បង្ហាញថាត្រីកោណ ACE កែងត្រង់ A" ->
     {"kind": "right_triangle", "points": ["A", "C", "E"], "at_vertex": "A"}
   - `"angle"`: e.g. "រកមុំរវាង \overrightarrow{AB} និង \overrightarrow{AC}" ->
     {"kind": "angle", "u": "AB", "v": "AC"}
   - `"cross"`: (3D ONLY) e.g. "ផលគុណវ៉ិចទ័រ \overrightarrow{AB} \times \overrightarrow{AC}" ->
     {"kind": "cross", "u": "AB", "v": "AC"}
   - `"collinear"`: e.g. "បង្ហាញថាចំណុច A, B, C រត់ត្រង់ជួរ" ->
     {"kind": "collinear", "points": ["A", "B", "C"]}
   - `"triangle_area"`: e.g. "គណនាផ្ទៃក្រឡាត្រីកោណ ABC" ->
     {"kind": "triangle_area", "points": ["A", "B", "C"]}
   - `"parallelogram_area"`: e.g. "គណនាផ្ទៃក្រឡាប្រលេឡូក្រាម ABCD" ->
     {"kind": "parallelogram_area", "points": ["A", "B", "C", "D"]}
   - `"linear_combination"`: e.g. "គណនា 2\overrightarrow{AB} - 3\overrightarrow{AC}" ->
     {"kind": "linear_combination", "terms": [{"coeff": "2", "vec": "AB"}, {"coeff": "-3", "vec": "AC"}]}
   - `"midpoint"`: e.g. "រកចំណុចកណ្តាល I នៃ AB" ->
     {"kind": "midpoint", "from_pt": "A", "to_pt": "B", "label": "I"}
   - `"parallelogram_vertex"`: e.g. "រកចំណុច D ដើម្បីឱ្យ ABCD ជាប្រលេឡូក្រាម" ->
     {"kind": "parallelogram_vertex", "points": ["A", "B", "C"], "label": "D"}
6. Unsupported Extra Sub-Questions (`unsupported_questions`):
   - If the photo includes extra BacII space-geometry questions not among the 13 types above (such as plane equation `សមីការប្លង់`, parametric line equation `សមីការប៉ារ៉ាម៉ែត្រនៃបន្ទាត់`, sphere equation `សមីការស្វ៊ែរ`, point-to-plane distance `ចម្ងាយពីចំណុចទៅប្លង់`, tetrahedron volume `មាឌតេត្រាអែត`), DO NOT fail the scan!
   - Instead, list each skipped sub-question concisely in Khmer inside `"unsupported_questions"` (e.g. `["រកសមីការប្លង់ (ABC)", "គណនាចម្ងាយពី D ទៅប្លង់ (ABC)"]`).
7. Notes (`notes`):
   - Keep `null` if the photo is clear. Otherwise add a short note if a coordinate sign or digit was slightly blurry.
8. Non-vector / unreadable images:
   - If the photo has no vector points or vector exercise, return `{"status": "no_vector_problem", "dimension": 3, "points": [], "tasks": [], "unsupported_questions": [], "notes": null}`.
   - If the photo is too blurry/dark to read, return `{"status": "unreadable", "dimension": 3, "points": [], "tasks": [], "unsupported_questions": [], "notes": null}`.
"""


def _clean_coord_str(raw: Any) -> Optional[str]:
    """Validate and normalize a coordinate scalar cleanly without eval/sympify."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        s = str(int(raw)) if isinstance(raw, float) and raw.is_integer() else str(raw)
    elif isinstance(raw, str):
        s = raw.strip()
    else:
        return None

    # Strip accidental wrapping $ or whitespace and normalize Unicode minus
    s = s.strip("$").replace("−", "-").replace("–", "-").replace(" ", "")
    if not s or len(s) > 64:
        return None

    # Convert simple LaTeX \frac{a}{b} -> a/b for clean editable text boxes
    m_frac = re.fullmatch(r"([+-]?)\\d?frac\{([+-]?[0-9]+)\}\{([0-9]+)\}", s)
    if m_frac:
        sign_prefix, num, den = m_frac.groups()
        s = f"{sign_prefix}{num}/{den}"

    try:
        parse_exact_scalar_input(s)
    except VectorInputError:
        return None
    return s


def _clean_point_label(raw: Any) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    lbl = raw.strip().upper()
    if not _POINT_LABEL_RE.fullmatch(lbl):
        return None
    return lbl


def _clean_pair_ref(raw: Any, valid_labels: set[str]) -> Optional[str]:
    """Validate a vector pair reference like `'AC'` or `\\overrightarrow{AC}`."""
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    s = re.sub(r"^(?:\\overrightarrow|\\vec)\s*\{([^}]+)\}$", r"\1", s).strip()
    s = re.sub(r"^vec\s*\(([^)]+)\)$", r"\1", s, flags=re.IGNORECASE).strip()
    s = s.replace(" ", "").upper()
    m = _PAIR_REF_RE.fullmatch(s)
    if not m:
        return None
    p1, p2 = m.group(1), m.group(2)
    if p1 not in valid_labels or p2 not in valid_labels:
        return None
    return f"{p1}{p2}"


def _sanitize_vector_tasks(
    raw_tasks: Any,
    valid_labels: set[str],
    dimension: Literal[2, 3],
    unsupported: list[str],
) -> list[VectorOperationInput]:
    """Validate and filter extracted tasks strictly against `valid_labels` and `VectorOperationInput`."""
    if not isinstance(raw_tasks, list):
        return []

    validated: list[VectorOperationInput] = []

    for item in raw_tasks:
        if len(validated) >= MAX_VECTOR_OPS:
            break
        if not isinstance(item, dict):
            continue

        kind = str(item.get("kind", "")).strip()
        if kind not in _SUPPORTED_TASK_KINDS:
            desc = str(item.get("label") or item.get("description") or kind or "").strip()
            if desc:
                unsupported.append(desc[:140])
            continue

        if dimension == 2 and kind == "cross":
            unsupported.append("ផលគុណវ៉ិចទ័រ (គាំទ្រតែ 3D)")
            continue

        try:
            if kind == "point_vector":
                raw_pairs = item.get("pairs")
                clean_pairs: list[tuple[str, str]] = []
                if isinstance(raw_pairs, list):
                    for pair in raw_pairs:
                        if isinstance(pair, (list, tuple)) and len(pair) == 2:
                            p1 = _clean_point_label(pair[0])
                            p2 = _clean_point_label(pair[1])
                            if p1 in valid_labels and p2 in valid_labels:
                                tup = (p1, p2)
                                if tup not in clean_pairs:
                                    clean_pairs.append(tup)
                else:
                    p1 = _clean_point_label(item.get("from_pt"))
                    p2 = _clean_point_label(item.get("to_pt"))
                    if p1 in valid_labels and p2 in valid_labels:
                        clean_pairs.append((p1, p2))
                if clean_pairs:
                    validated.append(
                        VectorOperationInput(kind="point_vector", pairs=clean_pairs[:16])
                    )

            elif kind == "magnitude":
                pair_ref = _clean_pair_ref(item.get("vec"), valid_labels)
                if pair_ref:
                    m = _PAIR_REF_RE.fullmatch(pair_ref)
                    if m:
                        validated.append(
                            VectorOperationInput(
                                kind="magnitude",
                                from_pt=m.group(1),
                                to_pt=m.group(2),
                            )
                        )
                else:
                    p1 = _clean_point_label(item.get("from_pt"))
                    p2 = _clean_point_label(item.get("to_pt"))
                    if p1 in valid_labels and p2 in valid_labels:
                        validated.append(
                            VectorOperationInput(kind="magnitude", from_pt=p1, to_pt=p2)
                        )

            elif kind in ("dot", "orthogonal", "angle", "cross"):
                u_ref = _clean_pair_ref(item.get("u"), valid_labels)
                v_ref = _clean_pair_ref(item.get("v"), valid_labels)
                if u_ref and v_ref:
                    validated.append(
                        VectorOperationInput(kind=kind, u=u_ref, v=v_ref)  # type: ignore[arg-type]
                    )

            elif kind == "right_triangle":
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 3:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        at_v = _clean_point_label(item.get("at_vertex"))
                        if at_v not in clean_pts:
                            at_v = clean_pts[0]
                        validated.append(
                            VectorOperationInput(
                                kind="right_triangle",
                                points=clean_pts,
                                at_vertex=at_v,
                            )
                        )

            elif kind in ("collinear", "triangle_area", "parallelogram_vertex"):
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 3:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        lbl = _clean_point_label(item.get("label")) if kind == "parallelogram_vertex" else None
                        validated.append(
                            VectorOperationInput(
                                kind=kind,  # type: ignore[arg-type]
                                points=clean_pts,
                                label=lbl,
                            )
                        )

            elif kind == "parallelogram_area":
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) in (3, 4):
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        validated.append(
                            VectorOperationInput(
                                kind="parallelogram_area",
                                points=[p for p in pts if p is not None],
                            )
                        )
                else:
                    u_ref = _clean_pair_ref(item.get("u"), valid_labels)
                    v_ref = _clean_pair_ref(item.get("v"), valid_labels)
                    if u_ref and v_ref:
                        validated.append(
                            VectorOperationInput(kind="parallelogram_area", u=u_ref, v=v_ref)
                        )

            elif kind == "midpoint":
                p1 = _clean_point_label(item.get("from_pt"))
                p2 = _clean_point_label(item.get("to_pt"))
                if p1 in valid_labels and p2 in valid_labels:
                    lbl = _clean_point_label(item.get("label")) or "I"
                    validated.append(
                        VectorOperationInput(
                            kind="midpoint",
                            from_pt=p1,
                            to_pt=p2,
                            label=lbl,
                        )
                    )

            elif kind == "linear_combination":
                raw_terms = item.get("terms")
                clean_terms: list[LinearCombinationTerm] = []
                if isinstance(raw_terms, list):
                    for term in raw_terms[:8]:
                        if not isinstance(term, dict):
                            continue
                        coeff = _clean_coord_str(term.get("coeff", "1"))
                        v_ref = _clean_pair_ref(term.get("vec"), valid_labels)
                        if coeff is not None and v_ref is not None:
                            clean_terms.append(
                                LinearCombinationTerm(coeff=coeff, vec=v_ref)
                            )
                if clean_terms:
                    validated.append(
                        VectorOperationInput(
                            kind="linear_combination",
                            terms=clean_terms,
                        )
                    )
        except ValidationError:
            continue

    return validated


def normalize_parsed_vector_ocr(data: dict[str, Any]) -> VectorOCRResponse:
    """
    Validate and sanitize raw Gemini JSON output into a strict `VectorOCRResponse`.
    Raises `OcrServiceError(400)` if unreadable or no valid vector points exist.
    """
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
            message_km=MSG_NO_VECTOR_PROBLEM_KM,
            message_en=MSG_NO_VECTOR_PROBLEM_EN,
        )

    raw_points = data.get("points")
    if not isinstance(raw_points, list):
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_VECTOR_PROBLEM_KM,
            message_en=MSG_NO_VECTOR_PROBLEM_EN,
        )

    # Infer dimension: 3 if any point has a valid non-empty z, else respect explicit 2/3 (default 3)
    has_any_z = any(
        isinstance(p, dict) and _clean_coord_str(p.get("z")) is not None
        for p in raw_points
    )
    raw_dim = data.get("dimension")
    if has_any_z:
        dimension: Literal[2, 3] = 3
    elif raw_dim == 2 or str(raw_dim).strip() == "2":
        dimension = 2
    else:
        dimension = 3

    clean_points: list[VectorOCRPoint] = []
    seen_labels: set[str] = set()

    for item in raw_points:
        if len(clean_points) >= MAX_DEFINED_ITEMS:
            break
        if not isinstance(item, dict):
            continue
        label = _clean_point_label(item.get("label"))
        x_val = _clean_coord_str(item.get("x"))
        y_val = _clean_coord_str(item.get("y"))
        if not label or label in seen_labels or x_val is None or y_val is None:
            continue

        if dimension == 3:
            z_val = _clean_coord_str(item.get("z"))
            if z_val is None:
                continue
            clean_points.append(VectorOCRPoint(label=label, x=x_val, y=y_val, z=z_val))
        else:
            clean_points.append(VectorOCRPoint(label=label, x=x_val, y=y_val, z=None))
        seen_labels.add(label)

    if len(clean_points) < 2:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_VECTOR_PROBLEM_KM,
            message_en=MSG_NO_VECTOR_PROBLEM_EN,
        )

    unsupported: list[str] = []
    raw_unsup = data.get("unsupported_questions")
    if isinstance(raw_unsup, list):
        for entry in raw_unsup[:10]:
            if isinstance(entry, str) and entry.strip():
                text = entry.strip()[:160]
                if text not in unsupported:
                    unsupported.append(text)

    tasks = _sanitize_vector_tasks(
        data.get("tasks"),
        valid_labels=seen_labels,
        dimension=dimension,
        unsupported=unsupported,
    )

    # If valid points were extracted without explicit tasks, default to computing the first vector
    if not tasks and not unsupported:
        tasks = [
            VectorOperationInput(
                kind="point_vector",
                pairs=[(clean_points[0].label, clean_points[1].label)],
            )
        ]

    raw_notes = data.get("notes")
    notes = (
        raw_notes.strip()[:240]
        if isinstance(raw_notes, str) and raw_notes.strip()
        else None
    )

    try:
        return VectorOCRResponse(
            status="ok",
            dimension=dimension,
            points=clean_points,
            tasks=tasks,
            unsupported_questions=unsupported[:10],
            notes=notes,
        )
    except ValidationError:
        raise OcrServiceError(
            status_code=422,
            message_km=MSG_MALFORMED_OCR_JSON_KM,
            message_en=MSG_MALFORMED_OCR_JSON_EN,
        ) from None


def resolve_vector_ocr_model() -> str:
    """Model env precedence: GEMINI_VECTOR_OCR_MODEL -> GEMINI_OCR_MODEL -> default."""
    return (
        os.getenv("GEMINI_VECTOR_OCR_MODEL", "").strip()
        or os.getenv("GEMINI_OCR_MODEL", "").strip()
        or DEFAULT_GEMINI_OCR_MODEL
    )


async def extract_vector_problem_from_image(
    image_base64: str,
    mime_type: str,
) -> VectorOCRResponse:
    """
    Validate an uploaded vector exercise photo and call Gemini Vision REST API
    to extract structured points, tasks, and optional unsupported sub-questions.
    """
    clean_b64, normalized_mime = validate_and_decode_fs_image(image_base64, mime_type)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise OcrServiceError(
            status_code=503,
            message_km=MSG_MISSING_API_KEY_KM,
            message_en=MSG_MISSING_API_KEY_EN,
        )

    model = resolve_vector_ocr_model()
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    payload = {
        "systemInstruction": {
            "parts": [{"text": VECTOR_OCR_SYSTEM_PROMPT}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Parse this Cambodian Grade 12 Vector (វ៉ិចទ័រក្នុងលំហ) exam "
                            "photo into the required JSON structure. Double-check every "
                            "minus sign on point coordinates. Transcribe only; do NOT solve."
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
        async with httpx.AsyncClient(timeout=VECTOR_OCR_TIMEOUT_SECONDS) as client:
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
            message_km=MSG_MALFORMED_OCR_JSON_KM,
            message_en=MSG_MALFORMED_OCR_JSON_EN,
        ) from None

    return normalize_parsed_vector_ocr(parsed)
