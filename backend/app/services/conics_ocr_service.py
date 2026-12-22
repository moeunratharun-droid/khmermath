r"""
Grade 12 Conics (`កោនិក`) Read-Only OCR Service (`POST /api/conics/scan`) — KhmerMath

Reuses the existing Gemini Vision REST client utilities strictly as a READ-ONLY
transcriber: extracts givens (`conic_type`, `input_mode`, `equation`, `conditions`,
`requested_questions`) from a photographed Cambodian MoEYS / BacII Conics problem.

CRITICAL READ-ONLY RULE:
The Vision API NEVER solves math, NEVER completes the square, and NEVER computes
`p`, `a`, `b`, `c`, foci, directrix, asymptotes, or unknown point coordinates.
Every extracted coordinate/parameter is validated via our whitelisted SymPy scalar
parser (NEVER raw `eval()` or unsafe `sympify()`).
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
from app.solvers.conics.conics_solver import ConicInputError, parse_exact_scalar
from app.solvers.conics.schemas import (
    ConicConditionsInput,
    ConicPointInput,
    ConicQuestionId,
    ConicScanResponse,
    ConicTangentSpec,
    ConicType,
    DirectrixInput,
    UnknownPointQuery,
    normalize_question_id,
)

_BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_BACKEND_ENV_PATH, override=False)

CONICS_OCR_TIMEOUT_SECONDS = 22.0

# TODO: Needs MoEYS verification (UI conics photo scan messages)
MSG_NO_CONIC_PROBLEM_KM = (
    "មិនឃើញលំហាត់កោនិក (ប៉ារ៉ាបូល អេលីប ឬអ៊ីពែបូល) ក្នុងរូបភាពទេ។ សូមថតឱ្យច្បាស់ ឬប្ដូរទៅវាយបញ្ចូលផ្ទាល់។"
)
MSG_NO_CONIC_PROBLEM_EN = (
    "No conic section problem (parabola, ellipse, or hyperbola) detected in this image. Please retake a clearer photo or switch to manual input."
)

MSG_MALFORMED_CONIC_JSON_KM = (
    "មិនអាចបកប្រែទិន្នន័យលំហាត់កោនិកពីរូបភាពបានទេ។ សូមថតឱ្យច្បាស់ជាងនេះ រួចសាកល្បងម្តងទៀត។"
)
MSG_MALFORMED_CONIC_JSON_EN = (
    "Could not parse structured conic data from this image. Please try a clearer photo."
)

# TODO: Needs MoEYS verification (UI conics OCR localized warning fallback)
MSG_CONIC_WARNING_FALLBACK_KM = (
    "សូមពិនិត្យសញ្ញា (+) / (-) និងទិន្នន័យដែលបានស្កេនឡើងវិញមុនចុចដោះស្រាយ។"
)
MSG_CONIC_WARNING_FALLBACK_EN = (
    "Please verify (+) / (-) signs and extracted givens before solving."
)

_KHMER_CHAR_RE = re.compile(r"[\u1780-\u17FF]")

CONICS_OCR_SYSTEM_PROMPT = r"""You are a STRICT READ-ONLY JSON OCR parser for Cambodian MoEYS / BacII Grade 12 Conic Sections (កោនិក: ប៉ារ៉ាបូល, អេលីប, អ៊ីពែបូល) exam photos.

CRITICAL READ-ONLY RULE:
- NEVER solve any math. NEVER complete the square. NEVER compute p, a, b, c, foci, vertices, directrix, asymptotes, eccentricity, tangent lines, or unknown point values.
- ONLY transcribe the givens written in the photo into the exact JSON schema below.

Output ONLY valid JSON (no markdown fences, no commentary):
{
  "status": "ok" | "no_conic_problem" | "unreadable",
  "conic_type": "parabola" | "ellipse" | "hyperbola" | null,
  "input_mode": "equation" | "conditions",
  "equation": "string or null (only when input_mode is 'equation')",
  "conditions": {
    "orientation": "horizontal" | "vertical" | null,
    "vertex": {"label": "S", "x": "0", "y": "0"} | null,
    "center": {"label": "I", "x": "0", "y": "0"} | null,
    "focus": {"label": "F", "x": "2", "y": "0"} | null,
    "vertices": [{"label": "A_1", "x": "-5", "y": "0"}, {"label": "A_2", "x": "5", "y": "0"}] | null,
    "foci": [{"label": "F_1", "x": "-3", "y": "0"}, {"label": "F_2", "x": "3", "y": "0"}] | null,
    "co_vertex": {"label": "B", "x": "0", "y": "4"} | null,
    "co_vertices": [{"label": "B_1", "x": "0", "y": "-4"}, {"label": "B_2", "x": "0", "y": "4"}] | null,
    "directrix": {"axis": "x" | "y", "value": "-2"} | null,
    "passing_point": {"label": "A", "x": "2", "y": "4"} | null,
    "a": "string or null",
    "b": "string or null",
    "c": "string or null",
    "p": "string or null",
    "eccentricity": "string or null",
    "major_axis_length": "string or null",
    "minor_axis_length": "string or null",
    "distance_sum": "string or null (2a for ellipse word problems)",
    "distance_diff": "string or null (2a for hyperbola word problems)",
    "x_intercepts": ["string", "string"] | null,
    "y_intercepts": ["string", "string"] | null,
    "asymptote_slope": "string or null",
    "asymptote_equation": "string or null (e.g. 'y = +-2(x - 4)')",
    "unknown_point_queries": [
      {"label": "B", "x": "x_1", "y": "-8", "unknown_var": "x_1"}
    ]
  } | null,
  "tangent_spec": {
    "mode": "at_point" | "from_point" | "parallel" | "perpendicular",
    "point": {"label": "M", "x": "3", "y": "0"} | null,
    "line_equation": "3x - 2y + 6 = 0" | null,
    "line_a": "3" | null,
    "line_b": "-2" | null,
    "line_c": "6" | null
  } | null,
  "requested_questions": [
    "standard_equation",
    "elements",
    "directrix_or_asymptotes",
    "axis_intersections",
    "eccentricity",
    "tangent",
    "unknown_points",
    "graph"
  ],
  "warnings_km": [],
  "warnings_en": [],
  "notes_km": null,
  "notes_en": null
}

RULES:
1. Double-check every minus sign (`-`) vs plus sign (`+`) and coordinate semicolons `A(2; 4)` -> `x="2", y="4"`.
2. Store exact numbers/fractions/radicals as clean strings (`"-8"`, `"-1/2"`, `"sqrt(3)"`). Never convert exact fractions/radicals to decimal approximations.
3. If the photo gives an explicit conic equation (general `Ax^2 + Cy^2 + Dx + Ey + F = 0` or standard form), set `"input_mode": "equation"` and put the exact clean LaTeX/text equation in `"equation"`.
4. If the photo asks an inverse / construct word problem ("រកសមីការអេលីប/អ៊ីពែបូល/ប៉ារ៉ាបូលដែលមាន...", "Find the equation of the ellipse/hyperbola/parabola with..."), set `"input_mode": "conditions"`, populate `"conditions"` (foci, vertices, vertex, center, directrix, passing_point, distance_sum, distance_diff, asymptote_slope/asymptote_equation, x_intercepts/y_intercepts, unknown_point_queries), and include `"standard_equation"` in `"requested_questions"`.
5. If the photo asks for tangent line(s) ("បន្ទាត់ប៉ះ", "រកសមីការបន្ទាត់ប៉ះ", "ស្របនឹងបន្ទាត់", "កែងនឹងបន្ទាត់", "គូសពីចំណុច", "ត្រង់ចំណុច"), populate `"tangent_spec"` with the exact mode (`at_point`, `from_point`, `parallel`, `perpendicular`), point or reference line, and add `"tangent"` to `"requested_questions"`.
6. Map asked sub-questions into `"requested_questions"` using ONLY these IDs:
   - `"standard_equation"` (សរសេរសមីការស្តង់ដា / រកសមីការប៉ារ៉ាបូល-អេលីប-អ៊ីពែបូល)
   - `"elements"` (រកកំពូល ផ្ចិត កំណុំ អ័ក្សឆ្លុះ)
   - `"directrix_or_asymptotes"` (រកបន្ទាត់ប្រាប់ទិស / សមីការអាស៊ីមតូត)
   - `"axis_intersections"` (រកចំណុចប្រសព្វជាមួយអ័ក្សកូអរដោនេ Ox, Oy)
   - `"eccentricity"` (រកអិចសង់ទ្រីស៊ីតេ e)
   - `"tangent"` (រកសមីការបន្ទាត់ប៉ះកោនិក)
   - `"unknown_points"` (រកកូអរដោនេអញ្ញាតនៃចំណុចលើកោនិក ឧ. B(x_1, -8))
   - `"graph"` (សង់ក្រាប / គូសក្រាប)
7. Provide any scan caveats in BOTH `"warnings_km"` (natural Khmer ONLY) and `"warnings_en"` (English ONLY). Never put English text inside `"warnings_km"` or `"notes_km"`.
8. If the photo contains a separate non-conic section (e.g. Part A 3D Vectors), extract ONLY the Conics section.
9. If no conic exercise is visible, return `{"status": "no_conic_problem", "conic_type": null, "input_mode": "equation", "equation": null, "conditions": null, "tangent_spec": null, "requested_questions": [], "warnings_km": [], "warnings_en": []}`.
"""


def _clean_scalar(raw: Any) -> Optional[str]:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        s = str(int(raw)) if isinstance(raw, float) and raw.is_integer() else str(raw)
    elif isinstance(raw, str):
        s = raw.strip()
    else:
        return None

    s = s.strip("$").replace("−", "-").replace("–", "-").replace(" ", "")
    if not s or len(s) > 64:
        return None
    s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"√\s*\(([^()]+)\)", r"sqrt(\1)", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    try:
        parse_exact_scalar(s)
    except ConicInputError:
        return None
    return s


def _clean_label(raw: Any, default: Optional[str] = None) -> Optional[str]:
    if not isinstance(raw, str) or not raw.strip():
        return default
    cleaned = raw.strip()[:12]
    if not re.fullmatch(r"[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?'?", cleaned):
        return default
    return cleaned


def _clean_point(raw: Any) -> Optional[ConicPointInput]:
    if not isinstance(raw, dict):
        return None
    x = _clean_scalar(raw.get("x"))
    y = _clean_scalar(raw.get("y"))
    if x is None or y is None:
        return None
    return ConicPointInput(label=_clean_label(raw.get("label")), x=x, y=y)


def _clean_unknown_query(raw: Any) -> Optional[UnknownPointQuery]:
    if not isinstance(raw, dict):
        return None
    raw_x = raw.get("x")
    raw_y = raw.get("y")
    x_num = _clean_scalar(raw_x)
    y_num = _clean_scalar(raw_y)
    # Exactly one coordinate must be numeric and the other an unknown variable string
    if (x_num is None) == (y_num is None):
        return None
    lbl = _clean_label(raw.get("label"), "B") or "B"
    if x_num is None:
        u_str = str(raw_x or "x_1").strip().strip("$")
        if not re.fullmatch(r"(\?|[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?)", u_str):
            u_str = "x_1"
        return UnknownPointQuery(label=lbl, x=u_str, y=y_num, unknown_var=u_str if u_str != "?" else "x_1")
    u_str = str(raw_y or "y_1").strip().strip("$")
    if not re.fullmatch(r"(\?|[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?)", u_str):
        u_str = "y_1"
    return UnknownPointQuery(label=lbl, x=x_num, y=u_str, unknown_var=u_str if u_str != "?" else "y_1")


def _clean_scalar_list(raw: Any, max_len: int = 2) -> Optional[list[str]]:
    if not isinstance(raw, list):
        return None
    out = [s for s in (_clean_scalar(item) for item in raw[:max_len]) if s is not None]
    return out if out else None


def _sanitize_tangent_spec(raw: Any) -> Optional[ConicTangentSpec]:
    if not isinstance(raw, dict):
        return None
    mode = str(raw.get("mode") or "").strip().lower()
    if mode not in ("at_point", "from_point", "parallel", "perpendicular"):
        return None
    pt = _clean_point(raw.get("point"))
    line_a = _clean_scalar(raw.get("line_a"))
    line_b = _clean_scalar(raw.get("line_b"))
    line_c = _clean_scalar(raw.get("line_c"))
    raw_eq = raw.get("line_equation")
    line_eq = raw_eq.strip()[:160] if isinstance(raw_eq, str) and raw_eq.strip() else None

    if mode in ("at_point", "from_point") and pt is None:
        return None
    if mode in ("parallel", "perpendicular") and not (line_eq or line_a is not None or line_b is not None):
        return None
    return ConicTangentSpec(
        mode=mode,  # type: ignore[arg-type]
        point=pt,
        line_a=line_a,
        line_b=line_b,
        line_c=line_c,
        line_equation=line_eq,
    )


def _localize_warnings(
    raw_warnings_km: Any,
    raw_warnings_en: Any,
    raw_warnings: Any,
    raw_notes_km: Any,
    raw_notes_en: Any,
    raw_notes: Any,
) -> tuple[list[str], list[str], Optional[str], Optional[str]]:
    """Build strictly localized `warnings_km`/`warnings_en` and `notes_km`/`notes_en` with zero English leakage into Khmer."""
    w_km: list[str] = []
    w_en: list[str] = []

    if isinstance(raw_warnings_km, list):
        for item in raw_warnings_km[:6]:
            if isinstance(item, str) and item.strip():
                s = item.strip()[:240]
                if _KHMER_CHAR_RE.search(s) and s not in w_km:
                    w_km.append(s)

    if isinstance(raw_warnings_en, list):
        for item in raw_warnings_en[:6]:
            if isinstance(item, str) and item.strip():
                s = item.strip()[:240]
                if s not in w_en:
                    w_en.append(s)

    if isinstance(raw_warnings, list):
        for item in raw_warnings[:6]:
            if isinstance(item, str) and item.strip():
                s = item.strip()[:240]
                if _KHMER_CHAR_RE.search(s):
                    if s not in w_km:
                        w_km.append(s)
                else:
                    if s not in w_en:
                        w_en.append(s)

    notes_km: Optional[str] = None
    notes_en: Optional[str] = None
    if isinstance(raw_notes_km, str) and raw_notes_km.strip() and _KHMER_CHAR_RE.search(raw_notes_km):
        notes_km = raw_notes_km.strip()[:240]
    if isinstance(raw_notes_en, str) and raw_notes_en.strip():
        notes_en = raw_notes_en.strip()[:240]
    if isinstance(raw_notes, str) and raw_notes.strip():
        s = raw_notes.strip()[:240]
        if _KHMER_CHAR_RE.search(s):
            notes_km = notes_km or s
        else:
            notes_en = notes_en or s
            if s not in w_en:
                w_en.append(s)

    # Guarantee Khmer warning exists whenever English warning/note exists (never leak raw English into km)
    if (w_en or notes_en) and not w_km:
        w_km.append(MSG_CONIC_WARNING_FALLBACK_KM)
    if (w_km or notes_km) and not w_en:
        w_en.append(MSG_CONIC_WARNING_FALLBACK_EN)
    if notes_en and not notes_km:
        notes_km = MSG_CONIC_WARNING_FALLBACK_KM

    return w_km, w_en, notes_km, notes_en


def _sanitize_conditions(raw: Any) -> Optional[ConicConditionsInput]:
    if not isinstance(raw, dict):
        return None

    raw_ori = str(raw.get("orientation") or "").strip().lower()
    orientation = raw_ori if raw_ori in ("horizontal", "vertical") else None

    vertex = _clean_point(raw.get("vertex"))
    center = _clean_point(raw.get("center"))
    focus = _clean_point(raw.get("focus"))
    co_vertex = _clean_point(raw.get("co_vertex"))
    passing_point = _clean_point(raw.get("passing_point"))

    vertices = None
    if isinstance(raw.get("vertices"), list):
        pts = [p for p in (_clean_point(item) for item in raw["vertices"][:2]) if p is not None]
        if len(pts) == 2:
            vertices = pts

    foci = None
    if isinstance(raw.get("foci"), list):
        pts = [p for p in (_clean_point(item) for item in raw["foci"][:2]) if p is not None]
        if len(pts) == 2:
            foci = pts

    co_vertices = None
    if isinstance(raw.get("co_vertices"), list):
        pts = [p for p in (_clean_point(item) for item in raw["co_vertices"][:2]) if p is not None]
        if len(pts) == 2:
            co_vertices = pts

    directrix = None
    raw_dir = raw.get("directrix")
    if isinstance(raw_dir, dict):
        axis = str(raw_dir.get("axis") or "").strip().lower()
        val = _clean_scalar(raw_dir.get("value"))
        if axis in ("x", "y") and val is not None:
            directrix = DirectrixInput(axis=axis, value=val)  # type: ignore[arg-type]

    unk_queries: list[UnknownPointQuery] = []
    if isinstance(raw.get("unknown_point_queries"), list):
        for item in raw["unknown_point_queries"][:8]:
            q = _clean_unknown_query(item)
            if q is not None:
                unk_queries.append(q)

    raw_asym_eq = raw.get("asymptote_equation")
    asym_eq = raw_asym_eq.strip()[:160] if isinstance(raw_asym_eq, str) and raw_asym_eq.strip() else None

    cond = ConicConditionsInput(
        orientation=orientation,  # type: ignore[arg-type]
        vertex=vertex,
        center=center,
        focus=focus,
        vertices=vertices,
        foci=foci,
        co_vertex=co_vertex,
        co_vertices=co_vertices,
        directrix=directrix,
        passing_point=passing_point,
        a=_clean_scalar(raw.get("a")),
        b=_clean_scalar(raw.get("b")),
        c=_clean_scalar(raw.get("c")),
        p=_clean_scalar(raw.get("p")),
        eccentricity=_clean_scalar(raw.get("eccentricity")),
        major_axis_length=_clean_scalar(raw.get("major_axis_length")),
        minor_axis_length=_clean_scalar(raw.get("minor_axis_length")),
        distance_sum=_clean_scalar(raw.get("distance_sum")),
        distance_diff=_clean_scalar(raw.get("distance_diff")),
        x_intercepts=_clean_scalar_list(raw.get("x_intercepts")),
        y_intercepts=_clean_scalar_list(raw.get("y_intercepts")),
        asymptote_slope=_clean_scalar(raw.get("asymptote_slope")),
        asymptote_equation=asym_eq,
        unknown_point_queries=unk_queries,
    )

    has_any = any(
        [
            cond.vertex,
            cond.center,
            cond.focus,
            cond.vertices,
            cond.foci,
            cond.co_vertex,
            cond.co_vertices,
            cond.directrix,
            cond.passing_point,
            cond.a,
            cond.b,
            cond.c,
            cond.p,
            cond.eccentricity,
            cond.major_axis_length,
            cond.minor_axis_length,
            cond.distance_sum,
            cond.distance_diff,
            cond.x_intercepts,
            cond.y_intercepts,
            cond.asymptote_slope,
            cond.asymptote_equation,
            cond.unknown_point_queries,
        ]
    )
    return cond if has_any else None


def normalize_parsed_conic_ocr(data: dict[str, Any]) -> ConicScanResponse:
    """Validate and normalize raw Gemini Vision JSON into strict `ConicScanResponse`."""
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
            message_km=MSG_NO_CONIC_PROBLEM_KM,
            message_en=MSG_NO_CONIC_PROBLEM_EN,
        )

    raw_ctype = str(data.get("conic_type") or "").strip().lower()
    conic_type: Optional[ConicType] = (
        raw_ctype if raw_ctype in ("parabola", "ellipse", "hyperbola") else None  # type: ignore[assignment]
    )

    raw_eq = data.get("equation")
    equation = raw_eq.strip()[:300] if isinstance(raw_eq, str) and raw_eq.strip() else None
    conditions = _sanitize_conditions(data.get("conditions"))
    tangent_spec = _sanitize_tangent_spec(data.get("tangent_spec"))

    raw_mode = str(data.get("input_mode") or "").strip().lower()
    if raw_mode in ("conditions", "construct") and conditions is not None:
        input_mode = "conditions"
    elif raw_mode == "equation" and equation is not None:
        input_mode = "equation"
    elif equation is not None and "=" in equation:
        input_mode = "equation"
    elif conditions is not None:
        input_mode = "conditions"
    else:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_CONIC_PROBLEM_KM,
            message_en=MSG_NO_CONIC_PROBLEM_EN,
        )

    req_qs: list[ConicQuestionId] = []
    if isinstance(data.get("requested_questions"), list):
        for item in data["requested_questions"]:
            qid = normalize_question_id(item)
            if qid and qid not in req_qs:
                req_qs.append(qid)
    if not req_qs:
        req_qs = ["standard_equation", "elements", "directrix_or_asymptotes", "graph"]
    if conditions and conditions.unknown_point_queries and "unknown_points" not in req_qs:
        req_qs.append("unknown_points")
    if tangent_spec is not None and "tangent" not in req_qs:
        req_qs.append("tangent")

    warnings_km, warnings_en, notes_km, notes_en = _localize_warnings(
        data.get("warnings_km"),
        data.get("warnings_en"),
        data.get("warnings"),
        data.get("notes_km"),
        data.get("notes_en"),
        data.get("notes"),
    )

    try:
        return ConicScanResponse(
            conic_type=conic_type,
            input_mode=input_mode,  # type: ignore[arg-type]
            equation=equation if input_mode == "equation" else None,
            conditions=conditions,
            tangent_spec=tangent_spec,
            requested_questions=req_qs,
            notes=notes_en or notes_km,
            notes_km=notes_km,
            notes_en=notes_en,
            warnings=warnings_en,
            warnings_km=warnings_km,
            warnings_en=warnings_en,
        )
    except ValidationError:
        raise OcrServiceError(
            status_code=422,
            message_km=MSG_MALFORMED_CONIC_JSON_KM,
            message_en=MSG_MALFORMED_CONIC_JSON_EN,
        ) from None


def resolve_conics_ocr_model() -> str:
    return (
        os.getenv("GEMINI_CONICS_OCR_MODEL", "").strip()
        or os.getenv("GEMINI_OCR_MODEL", "").strip()
        or DEFAULT_GEMINI_OCR_MODEL
    )


async def scan_conic_problem_from_image(
    image_base64: str,
    mime_type: str,
) -> ConicScanResponse:
    """Validate uploaded conic image and call Gemini Vision strictly read-only."""
    clean_b64, normalized_mime = validate_and_decode_fs_image(image_base64, mime_type)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise OcrServiceError(
            status_code=503,
            message_km=MSG_MISSING_API_KEY_KM,
            message_en=MSG_MISSING_API_KEY_EN,
        )

    model = resolve_conics_ocr_model()
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    payload = {
        "systemInstruction": {"parts": [{"text": CONICS_OCR_SYSTEM_PROMPT}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Extract the Cambodian Grade 12 Conics (កោនិក) givens from "
                            "this photo into strict JSON. READ-ONLY: transcribe givens "
                            "only; do NOT compute any answers."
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
        async with httpx.AsyncClient(timeout=CONICS_OCR_TIMEOUT_SECONDS) as client:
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
            message_km=MSG_MALFORMED_CONIC_JSON_KM,
            message_en=MSG_MALFORMED_CONIC_JSON_EN,
        ) from None

    return normalize_parsed_conic_ocr(parsed)
