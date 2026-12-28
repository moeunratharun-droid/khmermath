r"""
Grade 12 Vector Exercise OCR Service (`POST /api/vectors/ocr`) — KhmerMath

Uses Google's Gemini REST API over `httpx.AsyncClient` strictly to transcribe
and structure a photographed Cambodian MoEYS / MOF Grade 12 Vector (`វ៉ិចទ័រក្នុងលំហ`)
exercise into a validated `VectorOCRResponse` ready for Scan-to-Fill review.

CRITICAL PARSER-ONLY RULE:
The Vision API NEVER solves math or computes vector operations. It ONLY extracts
exact point coordinates and maps requested sub-questions onto the 21 supported
`/api/vectors/solve` task types (listing genuinely unsupported BacII sub-questions
cleanly in `unsupported_questions`). Every extracted coordinate is validated via our
safe SymPy scalar parser (NEVER raw `eval()` or unsafe `sympify()`).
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
        "plane_equation",
        "line_equation",
        "point_to_plane_distance",
        "sphere_equation",
        "triangle_type",
        "coplanar",
        "tetrahedron_volume",
        "quadrilateral_type",
        "unit_vector",
        "scalar_triple_product",
        "parallelepiped_volume",
        "plane_relation",
        "point_to_line_distance",
        "parallel_planes_distance",
        "line_plane_intersection",
    }
)

_TASK_KIND_ALIASES: dict[str, str] = {
    "collinearity": "collinear",
    "coplanarity": "coplanar",
    "unit": "unit_vector",
    "triple_product": "scalar_triple_product",
}

_3D_ONLY_TASK_KINDS: frozenset[str] = frozenset(
    {
        "cross",
        "plane_equation",
        "point_to_plane_distance",
        "sphere_equation",
        "coplanar",
        "tetrahedron_volume",
        "scalar_triple_product",
        "parallelepiped_volume",
        "plane_relation",
        "point_to_line_distance",
        "parallel_planes_distance",
        "line_plane_intersection",
    }
)

_KHMER_DIGIT_TRANS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")

_TRIANGLE_EXPECTED_VALUES: frozenset[str] = frozenset(
    {"equilateral", "isosceles", "right_isosceles", "right", "auto"}
)
_QUAD_EXPECTED_VALUES: frozenset[str] = frozenset(
    {"parallelogram", "rectangle", "rhombus", "square", "auto"}
)

_POINT_LABEL_RE = re.compile(r"^[A-Z](?:_[0-9]+)?$")
_PAIR_REF_RE = re.compile(r"^([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)$")
_GEOM_LABEL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_']{0,9}$")
_KHMER_CHARS_RE = re.compile(r"[\u1780-\u17FF]")

_NON_VECTOR_EXCLUDE_KW: tuple[str, ...] = (
    "conic",
    "parabola",
    "ellipse",
    "hyperbola",
    "complex",
    "function",
    "excluded",
    "ignored",
    "omitted",
    "skipped",
    "part b",
    "section b",
)

_BLUR_SIGN_KW: tuple[str, ...] = (
    "blur",
    "unclear",
    "faint",
    "minus",
    "sign",
    "digit",
    "check",
    "verify",
    "hard to read",
)


def _localize_vector_ocr_note(raw_note: str) -> tuple[str, str]:
    """
    Ensure OCR notes/warnings NEVER leak raw English sentences into Khmer UI.
    Returns `(khmer_message, english_message)`.
    """
    cleaned = raw_note.strip()[:240]
    if _KHMER_CHARS_RE.search(cleaned):
        return cleaned, cleaned

    lowered = cleaned.lower()
    if any(kw in lowered for kw in _NON_VECTOR_EXCLUDE_KW):
        return (
            "ផ្នែកមិនមែនវ៉ិចទ័រ (ដូចជាកោនិក ឬអនុគមន៍) ត្រូវបានដកចេញដោយស្វ័យប្រវត្តិ។ សូមពិនិត្យសញ្ញា (+) / (-) នៃចំណុចមុនដោះស្រាយ។",
            cleaned,
        )
    if any(kw in lowered for kw in _BLUR_SIGN_KW):
        return (
            "តួលេខ ឬសញ្ញាខ្លះក្នុងរូបភាពមិនសូវច្បាស់ — សូមពិនិត្យសញ្ញា (+) / (-) នៃចំណុចឡើងវិញមុនដោះស្រាយ។",
            cleaned,
        )
    return (
        "សូមពិនិត្យសញ្ញា (+) / (-) និងកូអរដោនេចំណុចឡើងវិញមុនដោះស្រាយ។",
        cleaned,
    )

# ---------------------------------------------------------------------------
# Strict Cambodian MoEYS / MOF Vector OCR System Prompt
# ---------------------------------------------------------------------------
VECTOR_OCR_SYSTEM_PROMPT = r"""You are a strict JSON OCR parser for Cambodian MoEYS / MOF Grade 12 Vector & Space Geometry (វ៉ិចទ័រក្នុងលំហ) exam photos.

YOUR ONLY JOB:
Transcribe the photographed vector/space-geometry exercise's points and sub-questions into valid JSON matching the exact schema below.

CRITICAL RULES:
1. NEVER solve any math. NEVER compute vector components, dot products, cross products, magnitudes, plane/line/sphere equations, distances, or proofs. Transcribe ONLY what is written in the photo.
2. DOUBLE-CHECK EVERY MINUS SIGN (`-`) vs PLUS SIGN (`+`) on every point coordinate and equation coefficient! Cambodian exam photos often have thin hyphens (`-1`, `-2`, `0`). Read each sign carefully.
3. Output ONLY valid JSON (no markdown fences, no commentary) with this exact top-level shape:
{
  "status": "ok" | "no_vector_problem" | "unreadable",
  "dimension": 3 | 2,
  "points": [
    {"label": "A", "x": "1", "y": "-2", "z": "0"}
  ],
  "tasks": [],
  "unsupported_questions": [],
  "notes": null,
  "warnings_km": [],
  "warnings_en": []
}
4. Points (`points`) & Multi-Part Exam Guard:
   - Extract every given point `A(x, y, z)` / `A(x; y; z)` (3D) or `A(x, y)` / `A(x; y)` (2D) in order (`ចំណុច A(...), B(...), ...`), including origin `O(0, 0, 0)` if a sub-question asks about `O`. Note: Cambodian/French BacII exams often use semicolons `A(5; -5; 2)` — parse them cleanly as `x="5", y="-5", z="2"`.
   - MULTI-PART EXAM GUARD: If the photo shows a separate non-vector section (such as `B. ប៉ារ៉ាបូល` / `អេលីប` / `អ៊ីពែបូល` / `កោនិច` / `ចំនួនកុំផ្លិច`), extract ONLY the points and sub-questions from the Vector / Space Geometry section! NEVER let a Part B 2D point like `A(2, 4)` overwrite or pollute Part A's 3D points `A..F`.
   - Set `"dimension"` to `3` if 3-tuples appear (default `3`), or `2` if only 2-tuples appear.
   - Store exact clean coordinate strings: integers (`"-2"`, `"0"`), simple fractions (`"-1/2"`), decimals (`"0.5"`), or radicals (`"sqrt(3)"`, `"-sqrt(3)"`, `"2*sqrt(3)"`, `"sqrt(3)/2"`). Do NOT convert exact fractions/radicals to decimals. Omit `"z"` (or set `null`) when `dimension` is `2`.
5. Supported Tasks (`tasks`) — map each requested sub-question strictly to one of these 21 kinds referencing ONLY extracted point labels:
   - `"point_vector"`: e.g. "គណនាវ៉ិចទ័រ \overrightarrow{AC}, \overrightarrow{AE}, \overrightarrow{BD}, \overrightarrow{BF}, \overrightarrow{DF}" ->
     {"kind": "point_vector", "pairs": [["A","C"], ["A","E"], ["B","D"], ["B","F"], ["D","F"]]}
   - `"magnitude"`: e.g. "គណនាប្រវែង AC" or "\|\overrightarrow{AC}\|" ->
     {"kind": "magnitude", "from_pt": "A", "to_pt": "C"}
     * BULK MAGNITUDE RULE: If a photo asks "រកវ៉ិចទ័រ MN, NP, NQ, PQ និងប្រវែងវ៉ិចទ័រទាំងបួននេះ" (find multiple vectors AND the lengths of all of them), emit BOTH the `"point_vector"` task with all pairs AND one individual `"magnitude"` task for EVERY listed vector (`MN`, `NP`, `NQ`, `PQ`)!
   - `"dot"`: e.g. "ផលគុណស្កាលែ \overrightarrow{AC} \cdot \overrightarrow{AE}" ->
     {"kind": "dot", "u": "AC", "v": "AE"}
   - `"orthogonal"`: e.g. "បង្ហាញថា \overrightarrow{AC} កែងនឹង \overrightarrow{AE}" ->
     {"kind": "orthogonal", "u": "AC", "v": "AE"}
   - `"right_triangle"`:
     * Named vertex ("បង្ហាញថាត្រីកោណ ACE កែងត្រង់ A"): {"kind": "right_triangle", "points": ["A", "C", "E"], "at_vertex": "A"}
     * Unnamed vertex ("បង្ហាញថាត្រីកោណ BCD ជាត្រីកោណកែង" / "BCD ជាត្រីកោណកែង"): set `"at_vertex": null` so the solver auto-detects the 90° vertex — NEVER guess a vertex! -> {"kind": "right_triangle", "points": ["B", "C", "D"], "at_vertex": null}
   - `"angle"`: e.g. "រកមុំរវាង \overrightarrow{AB} និង \overrightarrow{AC}" ->
     {"kind": "angle", "u": "AB", "v": "AC"}
   - `"cross"`: (3D ONLY) e.g. "ផលគុណវ៉ិចទ័រ \overrightarrow{AB} \times \overrightarrow{AC}" ->
     {"kind": "cross", "u": "AB", "v": "AC"}
   - `"collinear"`: MUST be used for BOTH affirmative AND negative collinearity phrasing — NEVER put these in `unsupported_questions`:
     * "បង្ហាញថាចំណុច A, B, C រត់ត្រង់ជួរ" / "នៅលើបន្ទាត់តែមួយ"
     * "ទាញថាបីចំណុច A, B, C រត់មិនត្រង់ជួរទេ" / "មិនរត់ត្រង់ជួរ" / "មិននៅលើបន្ទាត់តែមួយ"
     * "បង្ហាញថា A, B, C បង្កើតបានជាត្រីកោណ"
     * "បង្ហាញថា A, B, C កំណត់បានប្លង់តែមួយ"
     -> {"kind": "collinear", "points": ["A", "B", "C"]}
   - `"triangle_area"`: e.g. "គណនាផ្ទៃក្រឡាត្រីកោណ ABC" / "គណនាក្រឡាផ្ទៃត្រីកោណ BCD" / pronoun reference "រកក្រឡាផ្ទៃរបស់វា" or "រកផ្ទៃក្រឡារបស់ត្រីកោណនេះ" (resolve to the 3 points of the referenced triangle!) ->
     {"kind": "triangle_area", "points": ["A", "B", "C"]}
   - `"parallelogram_area"`: e.g. "គណនាផ្ទៃក្រឡាប្រលេឡូក្រាម ABCD" / "ក្រឡាផ្ទៃប្រលេឡូក្រាម ABCD" ->
     {"kind": "parallelogram_area", "points": ["A", "B", "C", "D"]}
   - `"linear_combination"`: e.g. "គណនា 2\overrightarrow{AB} - 3\overrightarrow{AC}" ->
     {"kind": "linear_combination", "terms": [{"coeff": "2", "vec": "AB"}, {"coeff": "-3", "vec": "AC"}]}
   - `"midpoint"`: e.g. "រកចំណុចកណ្តាល I នៃ AB" ->
     {"kind": "midpoint", "from_pt": "A", "to_pt": "B", "label": "I"}
   - `"parallelogram_vertex"`: e.g. "រកចំណុច D ដើម្បីឱ្យ ABCD ជាប្រលេឡូក្រាម" ->
     {"kind": "parallelogram_vertex", "points": ["A", "B", "C"], "label": "D"}
   - `"plane_equation"`: (3D ONLY) e.g. "សរសេរសមីការប្លង់មួយដែលកាត់តាម A, B, C" / "រកសមីការប្លង់ (ABC)" / plane through M with normal vector ->
     * 3 points: {"kind": "plane_equation", "points": ["A", "B", "C"], "label": "P"}
     * Point + explicit normal `(a,b,c)`: {"kind": "plane_equation", "point": "M", "normal": ["a", "b", "c"], "label": "P"}
     * Point + perpendicular vector `AB` (plane through M perpendicular to line AB): {"kind": "plane_equation", "point": "M", "vec": "AB", "label": "P"}
   - `"line_equation"`: e.g. "សរសេរសមីការបន្ទាត់ (AB)" / "សមីការប៉ារ៉ាម៉ែត្រ" / "សមីការឆ្លុះ" ->
     * 2 points: {"kind": "line_equation", "from_pt": "A", "to_pt": "B", "label": "d"}
     * Point + explicit direction `(a,b,c)`: {"kind": "line_equation", "point": "M", "direction": ["a", "b", "c"], "label": "d"}
     * Point + parallel vector `AB`: {"kind": "line_equation", "point": "M", "vec": "AB", "label": "d"}
   - `"point_to_plane_distance"`: (3D ONLY) e.g. "គណនាចម្ងាយពីចំណុច M ទៅប្លង់ (P): ax+by+cz+d=0" or "ចម្ងាយពី D ទៅប្លង់ (ABC)" ->
     * Explicit plane `ax + by + cz + d = 0` (move all terms to LHS so RHS=0): {"kind": "point_to_plane_distance", "point": "M", "plane_coeffs": ["a", "b", "c", "d"], "label": "P"}
     * Plane defined by 3 points A, B, C: {"kind": "point_to_plane_distance", "point": "M", "points": ["A", "B", "C"], "label": "ABC"}
   - `"sphere_equation"`: (3D ONLY) e.g. "សរសេរសមីការស្វ៊ែរ" ->
     * Center `I` + radius `R`: {"kind": "sphere_equation", "center": "I", "radius": "3", "label": "S"}
     * Center `I` + point `A` on sphere: {"kind": "sphere_equation", "center": "I", "surface_point": "A", "label": "S"}
     * Diameter `AB` (`អង្កត់ផ្ចិត AB`): {"kind": "sphere_equation", "diameter": ["A", "B"], "label": "S"}
   - `"triangle_type"`: proving or classifying a triangle (equilateral, isosceles, right-isosceles, or auto):
     * `សម័ង្ស` / blurry `សម្ភ័ធ` / `សមង្ស` / "បង្ហាញថាត្រីកោណ BDF សម័ង្ស" -> {"kind": "triangle_type", "points": ["B", "D", "F"], "expected": "equilateral"}
     * `សមបាត` / "ត្រីកោណសមបាត" -> {"kind": "triangle_type", "points": ["A", "B", "C"], "expected": "isosceles"}
     * `កែងសមបាត` / "ត្រីកោណកែងសមបាត" -> {"kind": "triangle_type", "points": ["A", "B", "C"], "expected": "right_isosceles"}
     * General "បញ្ជាក់ប្រភេទត្រីកោណ ABC" -> {"kind": "triangle_type", "points": ["A", "B", "C"], "expected": "auto"}
   - `"coplanar"`: (3D ONLY) e.g. "បង្ហាញថាបួនចំណុច A, B, C, D នៅក្នុងប្លង់តែមួយ" / "មិននៅក្នុងប្លង់តែមួយ" / "រួមប្លង់" ->
     {"kind": "coplanar", "points": ["A", "B", "C", "D"]}
   - `"tetrahedron_volume"`: (3D ONLY) e.g. "គណនាមាឌតេត្រាអែត ABCD" / "មាឌចតុមុខ" / "មាឌពីរ៉ាមីត" ->
     {"kind": "tetrahedron_volume", "points": ["A", "B", "C", "D"]}
   - `"quadrilateral_type"`: proving/classifying a 4-vertex quadrilateral when all 4 points are given (NOT finding an unknown 4th vertex):
     * `ចតុកោណកែង` -> {"kind": "quadrilateral_type", "points": ["A", "B", "C", "D"], "expected": "rectangle"}
     * `ចតុកោណស្មើ` -> {"kind": "quadrilateral_type", "points": ["A", "B", "C", "D"], "expected": "rhombus"}
     * `ការេ` -> {"kind": "quadrilateral_type", "points": ["A", "B", "C", "D"], "expected": "square"}
     * `ជាប្រលេឡូក្រាម` (all 4 points given) -> {"kind": "quadrilateral_type", "points": ["A", "B", "C", "D"], "expected": "parallelogram"}
   - `"unit_vector"`: e.g. "រកវ៉ិចទ័រឯកតា" -> {"kind": "unit_vector", "from_pt": "A", "to_pt": "B"} or {"kind": "unit_vector", "vec": "AB"}
   - `"scalar_triple_product"`: (3D ONLY) e.g. "ផលគុណចម្រុះ" -> {"kind": "scalar_triple_product", "points": ["A", "B", "C", "D"]}
   - `"parallelepiped_volume"`: (3D ONLY) e.g. "មាឌប្រលេឡេពីប៉ែត" -> {"kind": "parallelepiped_volume", "points": ["A", "B", "C", "D"]}
   - `"plane_relation"`: (3D ONLY) e.g. "ពិនិត្យភាពស្រប ឬកែងរវាងប្លង់ (P) និង (Q)" -> {"kind": "plane_relation", "plane_coeffs": ["a1","b1","c1","d1"], "plane2_coeffs": ["a2","b2","c2","d2"], "label": "P", "plane2_label": "Q"}
   - `"point_to_line_distance"`: (3D ONLY) e.g. "ចម្ងាយពីចំណុច M ទៅបន្ទាត់ (AB)" -> {"kind": "point_to_line_distance", "point": "M", "from_pt": "A", "to_pt": "B", "label": "d"} or {"kind": "point_to_line_distance", "point": "M", "line_point": "A", "direction": ["a","b","c"], "label": "d"}
   - `"parallel_planes_distance"`: (3D ONLY) e.g. "ចម្ងាយរវាងប្លង់ស្របគ្នា (P) និង (Q)" -> {"kind": "parallel_planes_distance", "plane_coeffs": ["a1","b1","c1","d1"], "plane2_coeffs": ["a2","b2","c2","d2"], "label": "P", "plane2_label": "Q"}
   - `"line_plane_intersection"`: (3D ONLY) e.g. "រកចំណុចប្រសព្វរវាងបន្ទាត់ (d) និងប្លង់ (P)" -> {"kind": "line_plane_intersection", "line_point": "A", "direction": ["a","b","c"], "plane_coeffs": ["A","B","C","D"], "label": "d", "plane2_label": "P"} (or `"from_pt": "A", "to_pt": "B"` with `"plane_coeffs"` or 3-point `"points"`)
6. Unsupported Extra Sub-Questions (`unsupported_questions`):
   - Use ONLY for genuinely unsupported space-geometry sub-questions NOT in the 21 types above (such as intersection line/point of two planes `ប្រសព្វរវាងប្លង់ពីរ`, angle between line and plane `មុំរវាងបន្ទាត់ និងប្លង់`, or parametric locus `សំណុំចំណុច`).
   - NEVER put collinearity / non-collinearity (`រត់មិនត្រង់ជួរទេ`), triangle type (`សម័ង្ស` / `សម្ភ័ធ` / `សមបាត` / `កែងសមបាត`), coplanar (`នៅក្នុងប្លង់តែមួយ`), tetrahedron volume (`មាឌតេត្រាអែត`), quadrilateral proofs (`ចតុកោណកែង` / `ចតុកោណស្មើ` / `ការេ`), plane equations, line equations, point-to-plane distance, or sphere equations into `unsupported_questions` — map them to `tasks`!
7. Notes & Warnings (`notes`, `warnings_km`, `warnings_en`):
   - Keep `notes: null` and `warnings_km: []`, `warnings_en: []` if the photo is clear and has no excluded sections.
   - If a coordinate sign/digit was slightly blurry OR a separate non-vector section (like Part B parabola/conics) was excluded, write a concise natural Cambodian MoEYS Khmer note in `warnings_km` (NEVER English in `warnings_km`) and a matching concise English note in `warnings_en`.
8. Non-vector / unreadable images:
   - If the photo has no vector points or vector exercise, return `{"status": "no_vector_problem", "dimension": 3, "points": [], "tasks": [], "unsupported_questions": [], "notes": null, "warnings_km": [], "warnings_en": []}`.
   - If the photo is too blurry/dark to read, return `{"status": "unreadable", "dimension": 3, "points": [], "tasks": [], "unsupported_questions": [], "notes": null, "warnings_km": [], "warnings_en": []}`.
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

    # Normalize Khmer numerals (០-៩ -> 0-9), strip accidental wrapping $, normalize Unicode minus & radicals
    s = s.translate(_KHMER_DIGIT_TRANS)
    s = s.strip("$").replace("−", "-").replace("–", "-").replace(" ", "")
    if not s or len(s) > 64:
        return None

    # Normalize Unicode `√` and LaTeX `\sqrt{...}` into clean editable `sqrt(...)`
    s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"√\s*\(([^()]+)\)", r"sqrt(\1)", s)
    s = re.sub(r"√\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    s = re.sub(r"(\d)sqrt\(", r"\1*sqrt(", s)

    # Convert simple LaTeX \frac{a}{b} -> a/b (supporting integers & sqrt(...) numerators)
    m_frac = re.fullmatch(
        r"([+-]?)\\d?frac\{([+-]?(?:[0-9]+|(?:\d+\*)?sqrt\([0-9]+\)))\}\{([0-9]+)\}",
        s,
    )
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


def _clean_geom_label(raw: Any, default: str) -> str:
    if not isinstance(raw, str):
        return default
    lbl = raw.strip().strip("()")
    if not lbl or not _GEOM_LABEL_RE.fullmatch(lbl):
        return default
    return lbl


def _clean_scalar_tuple(raw: Any, expected_len: int) -> Optional[list[str]]:
    if not isinstance(raw, (list, tuple)) or len(raw) != expected_len:
        return None
    cleaned: list[str] = []
    for item in raw:
        val = _clean_coord_str(item)
        if val is None:
            return None
        cleaned.append(val)
    return cleaned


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

        raw_kind = str(item.get("kind", "")).strip()
        kind = _TASK_KIND_ALIASES.get(raw_kind, raw_kind)
        if kind not in _SUPPORTED_TASK_KINDS:
            desc = str(item.get("label") or item.get("description") or raw_kind or "").strip()
            if desc:
                unsupported.append(desc[:140])
            continue

        if dimension == 2 and kind in _3D_ONLY_TASK_KINDS:
            labels_3d = {
                "cross": "ផលគុណវ៉ិចទ័រ (គាំទ្រតែ 3D)",
                "plane_equation": "សមីការប្លង់ (គាំទ្រតែ 3D)",
                "point_to_plane_distance": "ចម្ងាយពីចំណុចទៅប្លង់ (គាំទ្រតែ 3D)",
                "sphere_equation": "សមីការស្វ៊ែរ (គាំទ្រតែ 3D)",
                "coplanar": "ពិនិត្យភាពរួមប្លង់ (គាំទ្រតែ 3D)",
                "tetrahedron_volume": "មាឌតេត្រាអែត (គាំទ្រតែ 3D)",
                "scalar_triple_product": "ផលគុណចម្រុះ (គាំទ្រតែ 3D)",
                "parallelepiped_volume": "មាឌប្រលេឡេពីប៉ែត (គាំទ្រតែ 3D)",
                "plane_relation": "ភាពស្រប/កែងរវាងប្លង់ (គាំទ្រតែ 3D)",
                "point_to_line_distance": "ចម្ងាយពីចំណុចទៅបន្ទាត់ (គាំទ្រតែ 3D)",
                "parallel_planes_distance": "ចម្ងាយរវាងប្លង់ស្របគ្នា (គាំទ្រតែ 3D)",
                "line_plane_intersection": "ចំណុចប្រសព្វរវាងបន្ទាត់ និងប្លង់ (គាំទ្រតែ 3D)",
            }
            unsupported.append(labels_3d[kind])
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
                raw_pairs = item.get("pairs")
                if isinstance(raw_pairs, list) and raw_pairs:
                    for pair in raw_pairs:
                        if len(validated) >= MAX_VECTOR_OPS:
                            break
                        if isinstance(pair, (list, tuple)) and len(pair) == 2:
                            p1 = _clean_point_label(pair[0])
                            p2 = _clean_point_label(pair[1])
                            if p1 in valid_labels and p2 in valid_labels:
                                validated.append(
                                    VectorOperationInput(
                                        kind="magnitude",
                                        from_pt=p1,
                                        to_pt=p2,
                                    )
                                )
                else:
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
                        raw_at = item.get("at_vertex")
                        at_v: Optional[str] = None
                        if isinstance(raw_at, str) and raw_at.strip().lower() not in ("", "auto"):
                            cleaned_at = _clean_point_label(raw_at)
                            if cleaned_at in clean_pts:
                                at_v = cleaned_at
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

            elif kind == "plane_equation":
                pl_lbl = _clean_geom_label(item.get("label"), "P")
                raw_pts = item.get("points")
                raw_normal = _clean_scalar_tuple(item.get("normal"), 3)
                vec_ref = _clean_pair_ref(item.get("vec") or item.get("u"), valid_labels)
                pt_m = _clean_point_label(item.get("point"))
                f_pt = _clean_point_label(item.get("from_pt"))
                t_pt = _clean_point_label(item.get("to_pt"))

                if (
                    isinstance(raw_pts, list)
                    and len(raw_pts) == 3
                    and raw_normal is None
                    and vec_ref is None
                ):
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        if len(set(clean_pts)) == 3:
                            validated.append(
                                VectorOperationInput(
                                    kind="plane_equation",
                                    points=clean_pts,
                                    label=pl_lbl,
                                )
                            )
                else:
                    if pt_m is None and isinstance(raw_pts, list) and len(raw_pts) == 1:
                        pt_m = _clean_point_label(raw_pts[0])
                    if pt_m and pt_m in valid_labels:
                        if raw_normal is not None:
                            validated.append(
                                VectorOperationInput(
                                    kind="plane_equation",
                                    point=pt_m,
                                    normal=raw_normal,
                                    label=pl_lbl,
                                )
                            )
                        elif vec_ref is not None:
                            validated.append(
                                VectorOperationInput(
                                    kind="plane_equation",
                                    point=pt_m,
                                    vec=vec_ref,
                                    label=pl_lbl,
                                )
                            )
                        elif f_pt in valid_labels and t_pt in valid_labels:
                            validated.append(
                                VectorOperationInput(
                                    kind="plane_equation",
                                    point=pt_m,
                                    from_pt=f_pt,
                                    to_pt=t_pt,
                                    label=pl_lbl,
                                )
                            )

            elif kind == "line_equation":
                ln_lbl = _clean_geom_label(item.get("label"), "d")
                raw_pts = item.get("points")
                raw_dir = _clean_scalar_tuple(item.get("direction"), dimension)
                vec_ref = _clean_pair_ref(item.get("vec") or item.get("u"), valid_labels)
                f_pt = _clean_point_label(item.get("from_pt"))
                t_pt = _clean_point_label(item.get("to_pt"))
                pt_m = _clean_point_label(item.get("point"))

                if f_pt in valid_labels and t_pt in valid_labels and f_pt != t_pt:
                    validated.append(
                        VectorOperationInput(
                            kind="line_equation",
                            from_pt=f_pt,
                            to_pt=t_pt,
                            label=ln_lbl,
                        )
                    )
                elif (
                    isinstance(raw_pts, list)
                    and len(raw_pts) == 2
                    and raw_dir is None
                    and vec_ref is None
                ):
                    p1 = _clean_point_label(raw_pts[0])
                    p2 = _clean_point_label(raw_pts[1])
                    if p1 in valid_labels and p2 in valid_labels and p1 != p2:
                        validated.append(
                            VectorOperationInput(
                                kind="line_equation",
                                from_pt=p1,
                                to_pt=p2,
                                label=ln_lbl,
                            )
                        )
                else:
                    if pt_m is None and isinstance(raw_pts, list) and len(raw_pts) == 1:
                        pt_m = _clean_point_label(raw_pts[0])
                    if pt_m and pt_m in valid_labels:
                        if raw_dir is not None:
                            validated.append(
                                VectorOperationInput(
                                    kind="line_equation",
                                    point=pt_m,
                                    direction=raw_dir,
                                    label=ln_lbl,
                                )
                            )
                        elif vec_ref is not None:
                            validated.append(
                                VectorOperationInput(
                                    kind="line_equation",
                                    point=pt_m,
                                    vec=vec_ref,
                                    label=ln_lbl,
                                )
                            )

            elif kind == "point_to_plane_distance":
                pt_m = _clean_point_label(item.get("point") or item.get("from_pt"))
                if pt_m and pt_m in valid_labels:
                    coeffs = _clean_scalar_tuple(item.get("plane_coeffs"), 4)
                    raw_pts = item.get("points")
                    if coeffs is not None:
                        pl_lbl = _clean_geom_label(item.get("label"), "P")
                        validated.append(
                            VectorOperationInput(
                                kind="point_to_plane_distance",
                                point=pt_m,
                                plane_coeffs=coeffs,
                                label=pl_lbl,
                            )
                        )
                    elif isinstance(raw_pts, list) and len(raw_pts) == 3:
                        pts = [_clean_point_label(p) for p in raw_pts]
                        if all(p is not None and p in valid_labels for p in pts):
                            clean_pts = [p for p in pts if p is not None]
                            if len(set(clean_pts)) == 3:
                                pl_lbl = _clean_geom_label(
                                    item.get("label"), "".join(clean_pts)
                                )
                                validated.append(
                                    VectorOperationInput(
                                        kind="point_to_plane_distance",
                                        point=pt_m,
                                        points=clean_pts,
                                        label=pl_lbl,
                                    )
                                )

            elif kind == "sphere_equation":
                sp_lbl = _clean_geom_label(item.get("label"), "S")
                c_pt = _clean_point_label(item.get("center") or item.get("point"))
                rad_str = _clean_coord_str(item.get("radius"))
                surf_pt = _clean_point_label(item.get("surface_point"))
                raw_diam = item.get("diameter")
                raw_pts = item.get("points")
                f_pt = _clean_point_label(item.get("from_pt"))
                t_pt = _clean_point_label(item.get("to_pt"))

                if rad_str is not None:
                    if c_pt is None and isinstance(raw_pts, list) and len(raw_pts) == 1:
                        c_pt = _clean_point_label(raw_pts[0])
                    if c_pt and c_pt in valid_labels:
                        rad_expr = parse_exact_scalar_input(rad_str)
                        if rad_expr.is_real and rad_expr > 0:
                            validated.append(
                                VectorOperationInput(
                                    kind="sphere_equation",
                                    center=c_pt,
                                    radius=rad_str,
                                    label=sp_lbl,
                                )
                            )
                elif surf_pt and surf_pt in valid_labels and c_pt and c_pt in valid_labels and c_pt != surf_pt:
                    validated.append(
                        VectorOperationInput(
                            kind="sphere_equation",
                            center=c_pt,
                            surface_point=surf_pt,
                            label=sp_lbl,
                        )
                    )
                elif isinstance(raw_diam, (list, tuple)) and len(raw_diam) == 2:
                    p1 = _clean_point_label(raw_diam[0])
                    p2 = _clean_point_label(raw_diam[1])
                    if p1 in valid_labels and p2 in valid_labels and p1 != p2:
                        validated.append(
                            VectorOperationInput(
                                kind="sphere_equation",
                                diameter=(p1, p2),
                                label=sp_lbl,
                            )
                        )
                elif isinstance(raw_pts, list) and len(raw_pts) == 2:
                    p1 = _clean_point_label(raw_pts[0])
                    p2 = _clean_point_label(raw_pts[1])
                    if p1 in valid_labels and p2 in valid_labels and p1 != p2:
                        validated.append(
                            VectorOperationInput(
                                kind="sphere_equation",
                                diameter=(p1, p2),
                                label=sp_lbl,
                            )
                        )
                elif f_pt in valid_labels and t_pt in valid_labels and f_pt != t_pt:
                    validated.append(
                        VectorOperationInput(
                            kind="sphere_equation",
                            diameter=(f_pt, t_pt),
                            label=sp_lbl,
                        )
                    )

            elif kind == "triangle_type":
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 3:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        if len(set(clean_pts)) == 3:
                            raw_exp = str(item.get("expected") or "auto").strip().lower()
                            exp_val = raw_exp if raw_exp in _TRIANGLE_EXPECTED_VALUES else "auto"
                            validated.append(
                                VectorOperationInput(
                                    kind="triangle_type",
                                    points=clean_pts,
                                    expected=exp_val,  # type: ignore[arg-type]
                                )
                            )

            elif kind in ("coplanar", "tetrahedron_volume"):
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 4:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        if len(set(clean_pts)) == 4:
                            validated.append(
                                VectorOperationInput(
                                    kind=kind,  # type: ignore[arg-type]
                                    points=clean_pts,
                                )
                            )

            elif kind == "quadrilateral_type":
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 4:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        if len(set(clean_pts)) == 4:
                            raw_exp = str(item.get("expected") or "auto").strip().lower()
                            exp_val = raw_exp if raw_exp in _QUAD_EXPECTED_VALUES else "auto"
                            validated.append(
                                VectorOperationInput(
                                    kind="quadrilateral_type",
                                    points=clean_pts,
                                    expected=exp_val,  # type: ignore[arg-type]
                                )
                            )

            elif kind == "unit_vector":
                pair_ref = _clean_pair_ref(item.get("vec") or item.get("u"), valid_labels)
                if pair_ref:
                    m = _PAIR_REF_RE.fullmatch(pair_ref)
                    if m:
                        validated.append(
                            VectorOperationInput(
                                kind="unit_vector",
                                from_pt=m.group(1),
                                to_pt=m.group(2),
                            )
                        )
                else:
                    p1 = _clean_point_label(item.get("from_pt"))
                    p2 = _clean_point_label(item.get("to_pt"))
                    if p1 in valid_labels and p2 in valid_labels and p1 != p2:
                        validated.append(
                            VectorOperationInput(kind="unit_vector", from_pt=p1, to_pt=p2)
                        )

            elif kind in ("scalar_triple_product", "parallelepiped_volume"):
                raw_pts = item.get("points")
                if isinstance(raw_pts, list) and len(raw_pts) == 4:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        clean_pts = [p for p in pts if p is not None]
                        if len(set(clean_pts)) == 4:
                            validated.append(
                                VectorOperationInput(
                                    kind=kind,  # type: ignore[arg-type]
                                    points=clean_pts,
                                )
                            )
                else:
                    u_ref = _clean_pair_ref(item.get("u"), valid_labels)
                    v_ref = _clean_pair_ref(item.get("v"), valid_labels)
                    w_ref = _clean_pair_ref(item.get("w"), valid_labels)
                    if u_ref and v_ref and w_ref:
                        validated.append(
                            VectorOperationInput(
                                kind=kind,  # type: ignore[arg-type]
                                u=u_ref,
                                v=v_ref,
                                w=w_ref,
                            )
                        )

            elif kind in ("plane_relation", "parallel_planes_distance"):
                c1 = _clean_scalar_tuple(item.get("plane_coeffs"), 4)
                c2 = _clean_scalar_tuple(item.get("plane2_coeffs"), 4)
                if c1 is not None and c2 is not None:
                    p1_lbl = _clean_geom_label(item.get("label"), "P")
                    p2_lbl = _clean_geom_label(item.get("plane2_label"), "Q")
                    validated.append(
                        VectorOperationInput(
                            kind=kind,  # type: ignore[arg-type]
                            plane_coeffs=c1,
                            plane2_coeffs=c2,
                            label=p1_lbl,
                            plane2_label=p2_lbl,
                        )
                    )

            elif kind == "point_to_line_distance":
                pt_m = _clean_point_label(item.get("point"))
                if pt_m and pt_m in valid_labels:
                    ln_lbl = _clean_geom_label(item.get("label"), "d")
                    f_pt = _clean_point_label(item.get("from_pt"))
                    t_pt = _clean_point_label(item.get("to_pt"))
                    l_pt = _clean_point_label(item.get("line_point"))
                    l_coords = _clean_scalar_tuple(item.get("line_point_coords"), 3)
                    raw_dir = _clean_scalar_tuple(item.get("direction"), 3)
                    vec_ref = _clean_pair_ref(item.get("vec") or item.get("u"), valid_labels)
                    if f_pt in valid_labels and t_pt in valid_labels and f_pt != t_pt:
                        validated.append(
                            VectorOperationInput(
                                kind="point_to_line_distance",
                                point=pt_m,
                                from_pt=f_pt,
                                to_pt=t_pt,
                                label=ln_lbl,
                            )
                        )
                    elif (l_pt in valid_labels or l_coords is not None) and (
                        raw_dir is not None or vec_ref is not None
                    ):
                        validated.append(
                            VectorOperationInput(
                                kind="point_to_line_distance",
                                point=pt_m,
                                line_point=l_pt if l_pt in valid_labels else None,
                                line_point_coords=l_coords,
                                direction=raw_dir,
                                vec=vec_ref,
                                label=ln_lbl,
                            )
                        )

            elif kind == "line_plane_intersection":
                ln_lbl = _clean_geom_label(item.get("label"), "d")
                pl_lbl = _clean_geom_label(item.get("plane2_label"), "P")
                f_pt = _clean_point_label(item.get("from_pt"))
                t_pt = _clean_point_label(item.get("to_pt"))
                l_pt = _clean_point_label(item.get("line_point") or item.get("point"))
                l_coords = _clean_scalar_tuple(item.get("line_point_coords"), 3)
                raw_dir = _clean_scalar_tuple(item.get("direction"), 3)
                vec_ref = _clean_pair_ref(item.get("vec") or item.get("u"), valid_labels)
                coeffs = _clean_scalar_tuple(item.get("plane_coeffs"), 4)
                raw_pts = item.get("points")
                clean_plane_pts: Optional[list[str]] = None
                if isinstance(raw_pts, list) and len(raw_pts) == 3:
                    pts = [_clean_point_label(p) for p in raw_pts]
                    if all(p is not None and p in valid_labels for p in pts):
                        cand = [p for p in pts if p is not None]
                        if len(set(cand)) == 3:
                            clean_plane_pts = cand
                if coeffs is not None or clean_plane_pts is not None:
                    if f_pt in valid_labels and t_pt in valid_labels and f_pt != t_pt:
                        validated.append(
                            VectorOperationInput(
                                kind="line_plane_intersection",
                                from_pt=f_pt,
                                to_pt=t_pt,
                                plane_coeffs=coeffs,
                                points=clean_plane_pts,
                                label=ln_lbl,
                                plane2_label=pl_lbl,
                            )
                        )
                    elif (l_pt in valid_labels or l_coords is not None) and (
                        raw_dir is not None or vec_ref is not None
                    ):
                        validated.append(
                            VectorOperationInput(
                                kind="line_plane_intersection",
                                line_point=l_pt if l_pt in valid_labels else None,
                                line_point_coords=l_coords,
                                direction=raw_dir,
                                vec=vec_ref,
                                plane_coeffs=coeffs,
                                points=clean_plane_pts,
                                label=ln_lbl,
                                plane2_label=pl_lbl,
                            )
                        )
        except ValidationError:
            continue

    return validated


_GENUINELY_UNSUPPORTED_KW = (
    "ប្រសព្វ",
    "មុំរវាងបន្ទាត់",
    "មុំរវាងប្លង់",
    "សំណុំចំណុច",
    "intersection",
    "locus",
)

_COLLINEAR_RESCUE_KW = (
    "រត់ត្រង់ជួរ",
    "រត់មិនត្រង់ជួរ",
    "មិនរត់ត្រង់ជួរ",
    "រត់ត្រង់គ្នា",
    "រត់មិនត្រង់គ្នា",
    "មិននៅលើបន្ទាត់តែមួយ",
    "នៅលើបន្ទាត់តែមួយ",
    "លើបន្ទាត់តែមួយ",
    "បង្កើតបានជាត្រីកោណ",
    "កំណត់បានប្លង់តែមួយ",
    "collinear",
)

_EQUILATERAL_RESCUE_KW = (
    "សម័ង្ស",
    "សម្ភ័ធ",
    "សមង្ស",
    "សម័្ងស",
    "សម័ង",
    "equilateral",
)

_COPLANAR_RESCUE_KW = (
    "នៅក្នុងប្លង់តែមួយ",
    "មិននៅក្នុងប្លង់តែមួយ",
    "រួមប្លង់",
    "coplanar",
)

_TET_VOLUME_RESCUE_KW = (
    "មាឌតេត្រាអែត",
    "មាឌចតុមុខ",
    "មាឌពីរ៉ាមីត",
    "tetrahedron volume",
)


def _extract_ordered_valid_points(
    text: str,
    valid_labels: set[str],
    point_order: list[str],
) -> list[str]:
    """Extract distinct valid point labels referenced in Khmer/English sub-question text."""
    found: list[str] = []
    # Match standalone point tokens (e.g. A, B, C, A_1) or compact uppercase groups like (ABC) / AB
    for tok in re.findall(r"(?<![A-Za-z])([A-Z]_[0-9]+|[A-Z]{2,4}|[A-Z])(?![A-Za-z])", text):
        if tok in valid_labels:
            if tok not in found:
                found.append(tok)
        elif tok.isalpha() and 2 <= len(tok) <= 4 and all(ch in valid_labels for ch in tok):
            for ch in tok:
                if ch not in found:
                    found.append(ch)
    if not found:
        return []
    return found


def _rescue_misclassified_unsupported(
    unsupported: list[str],
    tasks: list[VectorOperationInput],
    valid_labels: set[str],
    point_order: list[str],
    dimension: Literal[2, 3],
) -> list[str]:
    """
    Deterministic post-processing safeguard: if Vision accidentally places a
    now-supported question (e.g. negated collinearity 'រត់មិនត្រង់ជួរទេ' or
    3-point 'សមីការប្លង់') into `unsupported_questions`, rescue it into `tasks`.
    """
    remaining: list[str] = []

    def _has_task(kind: str, pts_key: tuple[str, ...]) -> bool:
        for t in tasks:
            if t.kind != kind:
                continue
            if kind in ("collinear", "plane_equation", "triangle_type", "coplanar", "tetrahedron_volume", "quadrilateral_type", "right_triangle", "triangle_area", "parallelogram_area") and t.points:
                if tuple(t.points) == pts_key:
                    return True
            if kind in ("line_equation", "magnitude") and t.from_pt and t.to_pt:
                if (t.from_pt, t.to_pt) == pts_key:
                    return True
            if kind == "point_to_plane_distance" and t.point and t.points:
                if (t.point, *t.points) == pts_key:
                    return True
            if kind == "sphere_equation" and t.diameter:
                if tuple(t.diameter) == pts_key:
                    return True
        return False

    for text in unsupported:
        lowered = text.lower()
        if any(kw in lowered for kw in _GENUINELY_UNSUPPORTED_KW):
            remaining.append(text)
            continue

        pts = _extract_ordered_valid_points(text, valid_labels, point_order)
        rescued = False

        # 1. Collinearity (affirmative OR negated phrasing)
        if any(kw in lowered for kw in _COLLINEAR_RESCUE_KW):
            pts3 = pts[:3] if len(pts) >= 3 else (point_order[:3] if len(point_order) == 3 else [])
            if len(pts3) == 3 and len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("collinear", tuple(pts3)):
                    tasks.append(VectorOperationInput(kind="collinear", points=pts3))
                rescued = True

        # 2. Point-to-plane distance with 3-point plane (3D only)
        elif (
            dimension == 3
            and ("ចម្ងាយ" in lowered or "distance" in lowered)
            and ("ប្លង់" in lowered or "plane" in lowered)
            and len(pts) >= 4
        ):
            target_pt, plane_pts = pts[0], pts[1:4]
            if len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("point_to_plane_distance", (target_pt, *plane_pts)):
                    tasks.append(
                        VectorOperationInput(
                            kind="point_to_plane_distance",
                            point=target_pt,
                            points=plane_pts,
                            label="".join(plane_pts),
                        )
                    )
                rescued = True

        # 3. 3-point Plane equation (3D only)
        elif (
            dimension == 3
            and ("សមីការប្លង់" in lowered or "plane equation" in lowered)
            and "ចម្ងាយ" not in lowered
            and "distance" not in lowered
        ):
            pts3 = pts[:3] if len(pts) >= 3 else (point_order[:3] if len(point_order) == 3 else [])
            if len(pts3) == 3 and len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("plane_equation", tuple(pts3)):
                    tasks.append(
                        VectorOperationInput(
                            kind="plane_equation",
                            points=pts3,
                            label="P",
                        )
                    )
                rescued = True

        # 4. 2-point Line equation
        elif any(
            kw in lowered
            for kw in ("សមីការបន្ទាត់", "សមីការប៉ារ៉ាម៉ែត្រ", "សមីការឆ្លុះ", "line equation")
        ):
            pts2 = pts[:2] if len(pts) >= 2 else (point_order[:2] if len(point_order) == 2 else [])
            if len(pts2) == 2 and len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("line_equation", (pts2[0], pts2[1])):
                    tasks.append(
                        VectorOperationInput(
                            kind="line_equation",
                            from_pt=pts2[0],
                            to_pt=pts2[1],
                            label="d",
                        )
                    )
                rescued = True

        # 5. Diameter Sphere equation (3D only)
        elif (
            dimension == 3
            and ("សមីការស្វ៊ែរ" in lowered or "sphere equation" in lowered)
            and ("អង្កត់ផ្ចិត" in lowered or "diameter" in lowered)
            and len(pts) >= 2
        ):
            pts2 = pts[:2]
            if len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("sphere_equation", (pts2[0], pts2[1])):
                    tasks.append(
                        VectorOperationInput(
                            kind="sphere_equation",
                            diameter=(pts2[0], pts2[1]),
                            label="S",
                        )
                    )
                rescued = True

        # 6. Triangle type (equilateral / blur variants like សម្ភ័ធ, isosceles, right-isosceles)
        elif (
            "កែងសមបាត" in lowered
            or "right isosceles" in lowered
            or "right-isosceles" in lowered
            or any(kw in lowered for kw in _EQUILATERAL_RESCUE_KW)
            or "សមបាត" in lowered
            or "isosceles" in lowered
        ):
            pts3 = pts[:3] if len(pts) >= 3 else (point_order[:3] if len(point_order) == 3 else [])
            if len(pts3) == 3 and len(tasks) < MAX_VECTOR_OPS:
                if "កែងសមបាត" in lowered or "right isosceles" in lowered or "right-isosceles" in lowered:
                    tri_exp = "right_isosceles"
                elif any(kw in lowered for kw in _EQUILATERAL_RESCUE_KW):
                    tri_exp = "equilateral"
                else:
                    tri_exp = "isosceles"
                if not _has_task("triangle_type", tuple(pts3)):
                    tasks.append(
                        VectorOperationInput(
                            kind="triangle_type",
                            points=pts3,
                            expected=tri_exp,  # type: ignore[arg-type]
                        )
                    )
                rescued = True

        # 7. Coplanar 4 points (3D only)
        elif dimension == 3 and any(kw in lowered for kw in _COPLANAR_RESCUE_KW):
            pts4 = pts[:4] if len(pts) >= 4 else (point_order[:4] if len(point_order) == 4 else [])
            if len(pts4) == 4 and len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("coplanar", tuple(pts4)):
                    tasks.append(VectorOperationInput(kind="coplanar", points=pts4))
                rescued = True

        # 8. Tetrahedron volume (3D only)
        elif dimension == 3 and any(kw in lowered for kw in _TET_VOLUME_RESCUE_KW):
            pts4 = pts[:4] if len(pts) >= 4 else (point_order[:4] if len(point_order) == 4 else [])
            if len(pts4) == 4 and len(tasks) < MAX_VECTOR_OPS:
                if not _has_task("tetrahedron_volume", tuple(pts4)):
                    tasks.append(
                        VectorOperationInput(kind="tetrahedron_volume", points=pts4)
                    )
                rescued = True

        # 9. Quadrilateral type (rectangle, rhombus, square, parallelogram when 4 points given)
        elif any(
            kw in lowered
            for kw in (
                "ចតុកោណកែង",
                "ចតុកោណស្មើ",
                "ការេ",
                "ជាប្រលេឡូក្រាម",
                "rectangle",
                "rhombus",
                "square",
            )
        ):
            pts4 = pts[:4] if len(pts) >= 4 else (point_order[:4] if len(point_order) == 4 else [])
            if len(pts4) == 4 and len(tasks) < MAX_VECTOR_OPS:
                if "ការេ" in lowered or "square" in lowered:
                    q_exp = "square"
                elif "ចតុកោណកែង" in lowered or "rectangle" in lowered:
                    q_exp = "rectangle"
                elif "ចតុកោណស្មើ" in lowered or "rhombus" in lowered:
                    q_exp = "rhombus"
                else:
                    q_exp = "parallelogram"
                if not _has_task("quadrilateral_type", tuple(pts4)):
                    tasks.append(
                        VectorOperationInput(
                            kind="quadrilateral_type",
                            points=pts4,
                            expected=q_exp,  # type: ignore[arg-type]
                        )
                    )
                rescued = True

        # 10. Unnamed or named Right Triangle (`បង្ហាញថា BCD ជាត្រីកោណកែង` / `កែងត្រង់ A`)
        elif (
            "ត្រីកោណកែង" in lowered
            or "កែងត្រង់" in lowered
            or "right triangle" in lowered
        ):
            pts3 = pts[:3] if len(pts) >= 3 else (point_order[:3] if len(point_order) == 3 else [])
            if len(pts3) == 3 and len(tasks) < MAX_VECTOR_OPS:
                m_at = re.search(r"កែងត្រង់\s*([A-Z](?:_[0-9]+)?)", text)
                at_v = m_at.group(1) if (m_at and m_at.group(1) in pts3) else None
                if not _has_task("right_triangle", tuple(pts3)):
                    tasks.append(
                        VectorOperationInput(
                            kind="right_triangle",
                            points=pts3,
                            at_vertex=at_v,
                        )
                    )
                if (
                    any(kw in lowered for kw in ("ក្រឡាផ្ទៃ", "ផ្ទៃក្រឡា", "area"))
                    and len(tasks) < MAX_VECTOR_OPS
                    and not _has_task("triangle_area", tuple(pts3))
                ):
                    tasks.append(
                        VectorOperationInput(kind="triangle_area", points=pts3)
                    )
                rescued = True

        # 11. Area with swapped Khmer word order (`ក្រឡាផ្ទៃ` / `ផ្ទៃក្រឡា` + pronoun resolution)
        elif any(kw in lowered for kw in ("ក្រឡាផ្ទៃ", "ផ្ទៃក្រឡា", "area")):
            is_para_area = "ប្រលេឡូក្រាម" in lowered or "parallelogram" in lowered
            if is_para_area:
                pts_para = pts[:4] if len(pts) >= 3 else []
                if not pts_para:
                    for prev_t in reversed(tasks):
                        if prev_t.kind in ("parallelogram_vertex", "quadrilateral_type", "parallelogram_area") and prev_t.points and len(prev_t.points) >= 3:
                            pts_para = list(prev_t.points)
                            break
                if len(pts_para) >= 3 and len(tasks) < MAX_VECTOR_OPS:
                    if not _has_task("parallelogram_area", tuple(pts_para)):
                        tasks.append(
                            VectorOperationInput(
                                kind="parallelogram_area",
                                points=pts_para,
                            )
                        )
                    rescued = True
            else:
                pts3 = pts[:3] if len(pts) >= 3 else []
                if not pts3:
                    # Pronoun resolution (`ក្រឡាផ្ទៃរបស់វា` / `ផ្ទៃក្រឡារបស់ត្រីកោណនេះ`)
                    for prev_t in reversed(tasks):
                        if prev_t.kind in ("right_triangle", "triangle_type", "collinear", "plane_equation", "triangle_area") and prev_t.points and len(prev_t.points) == 3:
                            pts3 = list(prev_t.points)
                            break
                if not pts3 and len(point_order) == 3:
                    pts3 = point_order[:3]
                if len(pts3) == 3 and len(tasks) < MAX_VECTOR_OPS:
                    if not _has_task("triangle_area", tuple(pts3)):
                        tasks.append(
                            VectorOperationInput(
                                kind="triangle_area",
                                points=pts3,
                            )
                        )
                    rescued = True

        # 12. Bulk Magnitude Expansion (`រកប្រវែងវ៉ិចទ័រ MN, NP, NQ, PQ` / `ប្រវែងវ៉ិចទ័រទាំងបួននេះ`)
        elif any(kw in lowered for kw in ("ប្រវែង", "ណម", "length", "magnitude")):
            explicit_pairs: list[tuple[str, str]] = []
            for pair_tok in re.findall(r"(?<![A-Za-z])([A-Z]{2})(?![A-Za-z])", text):
                p1, p2 = pair_tok[0], pair_tok[1]
                if p1 in valid_labels and p2 in valid_labels and p1 != p2:
                    tup = (p1, p2)
                    if tup not in explicit_pairs:
                        explicit_pairs.append(tup)

            target_pairs: list[tuple[str, str]] = explicit_pairs
            if not target_pairs:
                # Resolve pronoun reference (`ប្រវែងវ៉ិចទ័រទាំងបួននេះ` -> pairs from last point_vector task)
                for prev_t in reversed(tasks):
                    if prev_t.kind == "point_vector" and prev_t.pairs:
                        target_pairs = [(a, b) for a, b in prev_t.pairs]
                        break
                    if prev_t.kind == "point_vector" and prev_t.from_pt and prev_t.to_pt:
                        target_pairs = [(prev_t.from_pt, prev_t.to_pt)]
                        break

            if target_pairs:
                if (
                    explicit_pairs
                    and ("វ៉ិចទ័រ" in lowered or "vector" in lowered)
                    and not any(t.kind == "point_vector" for t in tasks)
                    and len(tasks) < MAX_VECTOR_OPS
                ):
                    tasks.append(
                        VectorOperationInput(kind="point_vector", pairs=explicit_pairs[:16])
                    )
                for p1, p2 in target_pairs:
                    if len(tasks) >= MAX_VECTOR_OPS:
                        break
                    if not _has_task("magnitude", (p1, p2)):
                        tasks.append(
                            VectorOperationInput(
                                kind="magnitude",
                                from_pt=p1,
                                to_pt=p2,
                            )
                        )
                rescued = True

        if not rescued:
            remaining.append(text)

    return remaining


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

    raw_tasks = data.get("tasks")
    unsupported: list[str] = []
    raw_unsup = data.get("unsupported_questions")
    if isinstance(raw_unsup, list):
        for entry in raw_unsup[:10]:
            if isinstance(entry, str) and entry.strip():
                text = entry.strip()[:160]
                if text not in unsupported:
                    unsupported.append(text)

    tasks = _sanitize_vector_tasks(
        raw_tasks,
        valid_labels=seen_labels,
        dimension=dimension,
        unsupported=unsupported,
    )

    has_standalone_3d_geom_task = any(
        t.kind
        in (
            "plane_relation",
            "parallel_planes_distance",
            "line_plane_intersection",
            "point_to_plane_distance",
            "point_to_line_distance",
        )
        and (t.plane_coeffs is not None or t.line_point_coords is not None)
        for t in tasks
    )

    if len(clean_points) < 2 and not has_standalone_3d_geom_task:
        raise OcrServiceError(
            status_code=400,
            message_km=MSG_NO_VECTOR_PROBLEM_KM,
            message_en=MSG_NO_VECTOR_PROBLEM_EN,
        )

    unsupported = _rescue_misclassified_unsupported(
        unsupported=unsupported,
        tasks=tasks,
        valid_labels=seen_labels,
        point_order=[p.label for p in clean_points],
        dimension=dimension,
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

    warnings_km: list[str] = []
    warnings_en: list[str] = []

    def _append_unique(target: list[str], msg: str) -> None:
        cleaned = msg.strip()[:240]
        if cleaned and cleaned not in target and len(target) < 6:
            target.append(cleaned)

    raw_w_km = data.get("warnings_km")
    if isinstance(raw_w_km, list):
        for item in raw_w_km[:6]:
            if isinstance(item, str) and item.strip():
                km_msg, en_msg = _localize_vector_ocr_note(item)
                _append_unique(warnings_km, km_msg)
                if not _KHMER_CHARS_RE.search(item):
                    _append_unique(warnings_en, en_msg)

    raw_w_en = data.get("warnings_en")
    if isinstance(raw_w_en, list):
        for item in raw_w_en[:6]:
            if isinstance(item, str) and item.strip():
                _append_unique(warnings_en, item)

    raw_w = data.get("warnings")
    if isinstance(raw_w, list):
        for item in raw_w[:6]:
            if isinstance(item, str) and item.strip():
                km_msg, en_msg = _localize_vector_ocr_note(item)
                _append_unique(warnings_km, km_msg)
                _append_unique(warnings_en, en_msg)

    # Ensure bilingual symmetry if only one side was provided by Vision
    if warnings_en and not warnings_km:
        for item in warnings_en:
            km_msg, _ = _localize_vector_ocr_note(item)
            _append_unique(warnings_km, km_msg)
    elif warnings_km and not warnings_en:
        for item in warnings_km:
            _append_unique(warnings_en, item)

    raw_notes_km = data.get("notes_km")
    raw_notes_en = data.get("notes_en")
    notes_km: Optional[str] = (
        raw_notes_km.strip()[:240]
        if isinstance(raw_notes_km, str) and raw_notes_km.strip()
        else None
    )
    notes_en: Optional[str] = (
        raw_notes_en.strip()[:240]
        if isinstance(raw_notes_en, str) and raw_notes_en.strip()
        else None
    )

    if notes_km and not _KHMER_CHARS_RE.search(notes_km):
        notes_km, derived_en = _localize_vector_ocr_note(notes_km)
        if not notes_en:
            notes_en = derived_en

    if notes:
        derived_km, derived_en = _localize_vector_ocr_note(notes)
        if not notes_km:
            notes_km = derived_km
        if not notes_en:
            notes_en = derived_en
        _append_unique(warnings_km, notes_km)
        _append_unique(warnings_en, notes_en)
    elif notes_km or notes_en:
        if notes_km and not notes_en:
            notes_en = notes_km
        elif notes_en and not notes_km:
            notes_km, _ = _localize_vector_ocr_note(notes_en)
        if notes_km:
            _append_unique(warnings_km, notes_km)
        if notes_en:
            _append_unique(warnings_en, notes_en)

    try:
        return VectorOCRResponse(
            status="ok",
            dimension=dimension,
            points=clean_points,
            tasks=tasks,
            unsupported_questions=unsupported[:10],
            notes=notes,
            notes_km=notes_km,
            notes_en=notes_en,
            warnings=warnings_km[:6],
            warnings_km=warnings_km[:6],
            warnings_en=warnings_en[:6],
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
