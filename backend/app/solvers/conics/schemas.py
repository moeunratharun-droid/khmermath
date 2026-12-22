"""
Pydantic v2 Request & Response Schemas for Grade 12 Conics (`កោនិក`):
  - `POST /api/conics/solve`
  - `POST /api/conics/scan`

Supports Equation Mode (`Ax^2 + Cy^2 + Dx + Ey + F = 0` or standard form),
Conditions Mode (BacII exam givens + unknown point queries), filtered question
blocks, and a structured `graph` payload for frontend SVG plotting.
"""

from __future__ import annotations

from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator

from app.core.models import SolutionStep


ScalarInput = Union[int, float, str]

ConicType = Literal["parabola", "ellipse", "hyperbola"]
ConicInputMode = Literal["equation", "conditions", "construct"]
ConicOrientation = Literal["horizontal", "vertical"]
ConicTangentMode = Literal["at_point", "from_point", "parallel", "perpendicular"]

ConicQuestionId = Literal[
    "standard_equation",
    "elements",
    "directrix_or_asymptotes",
    "axis_intersections",
    "eccentricity",
    "tangent",
    "unknown_points",
    "graph",
]

ALL_CONIC_QUESTION_IDS: tuple[ConicQuestionId, ...] = (
    "standard_equation",
    "elements",
    "directrix_or_asymptotes",
    "axis_intersections",
    "eccentricity",
    "tangent",
    "unknown_points",
    "graph",
)

_QUESTION_ID_ALIASES: dict[str, ConicQuestionId] = {
    "equation": "standard_equation",
    "standard_form": "standard_equation",
    "canonical_equation": "standard_equation",
    "features": "elements",
    "properties": "elements",
    "vertices_foci": "elements",
    "directrix": "directrix_or_asymptotes",
    "asymptotes": "directrix_or_asymptotes",
    "intersections": "axis_intersections",
    "intercepts": "axis_intersections",
    "axis_intercepts": "axis_intersections",
    "ox_oy": "axis_intersections",
    "tangents": "tangent",
    "tangent_line": "tangent",
    "tangent_lines": "tangent",
    "points": "unknown_points",
    "unknown_point": "unknown_points",
    "find_point": "unknown_points",
    "plot": "graph",
}


def normalize_question_id(raw: Any) -> Optional[ConicQuestionId]:
    if not isinstance(raw, str):
        return None
    key = raw.strip().lower()
    if key in _QUESTION_ID_ALIASES:
        return _QUESTION_ID_ALIASES[key]
    if key in ALL_CONIC_QUESTION_IDS:
        return key  # type: ignore[return-value]
    return None


class ConicPointInput(BaseModel):
    """A labeled or unlabeled 2D coordinate point `(x, y)`."""

    label: Optional[str] = Field(default=None, max_length=12)
    x: ScalarInput
    y: ScalarInput


class UnknownPointQuery(BaseModel):
    """A point on the conic containing one unknown coordinate (e.g. `B(x_1, -8)`)."""

    label: str = Field(default="B", min_length=1, max_length=12)
    x: ScalarInput
    y: ScalarInput
    unknown_var: Optional[str] = Field(default=None, max_length=16)


class DirectrixInput(BaseModel):
    """Axis-aligned directrix line `x = value` or `y = value`."""

    axis: Literal["x", "y"]
    value: ScalarInput


class ConicTangentSpec(BaseModel):
    """Specification for finding tangent line(s) to a conic section."""

    mode: ConicTangentMode
    point: Optional[ConicPointInput] = None
    line_a: Optional[ScalarInput] = None
    line_b: Optional[ScalarInput] = None
    line_c: Optional[ScalarInput] = None
    line_equation: Optional[str] = Field(default=None, max_length=160)


class ConicConditionsInput(BaseModel):
    """Structured BacII exam givens for Conditions / Construct Mode."""

    orientation: Optional[ConicOrientation] = None
    vertex: Optional[ConicPointInput] = None
    center: Optional[ConicPointInput] = None
    focus: Optional[ConicPointInput] = None
    vertices: Optional[list[ConicPointInput]] = Field(default=None, max_length=2)
    foci: Optional[list[ConicPointInput]] = Field(default=None, max_length=2)
    co_vertex: Optional[ConicPointInput] = None
    co_vertices: Optional[list[ConicPointInput]] = Field(default=None, max_length=2)
    directrix: Optional[DirectrixInput] = None
    passing_point: Optional[ConicPointInput] = None
    passing_points: Optional[list[ConicPointInput]] = Field(default=None, max_length=4)
    a: Optional[ScalarInput] = None
    b: Optional[ScalarInput] = None
    c: Optional[ScalarInput] = None
    p: Optional[ScalarInput] = None
    eccentricity: Optional[ScalarInput] = None
    major_axis_length: Optional[ScalarInput] = None
    minor_axis_length: Optional[ScalarInput] = None
    distance_sum: Optional[ScalarInput] = None
    distance_diff: Optional[ScalarInput] = None
    x_intercepts: Optional[list[ScalarInput]] = Field(default=None, max_length=2)
    y_intercepts: Optional[list[ScalarInput]] = Field(default=None, max_length=2)
    asymptote_slope: Optional[ScalarInput] = None
    asymptote_equation: Optional[str] = Field(default=None, max_length=160)
    asymptote_equations: Optional[list[str]] = Field(default=None, max_length=2)
    unknown_point_queries: list[UnknownPointQuery] = Field(
        default_factory=list, max_length=8
    )


class ConicSolveRequest(BaseModel):
    """Request payload for `POST /api/conics/solve`."""

    conic_type: Optional[ConicType] = None
    input_mode: ConicInputMode = "equation"
    equation: Optional[str] = Field(default=None, max_length=320)
    conditions: Optional[ConicConditionsInput] = None
    tangent_spec: Optional[ConicTangentSpec] = None
    unknown_point_queries: list[UnknownPointQuery] = Field(
        default_factory=list, max_length=8
    )
    requested_questions: Optional[list[ConicQuestionId]] = None

    @field_validator("requested_questions", mode="before")
    @classmethod
    def _normalize_requested_questions(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, list):
            return value
        normalized: list[str] = []
        for item in value:
            qid = normalize_question_id(item)
            if qid and qid not in normalized:
                normalized.append(qid)
        return normalized


class ConicConstructRequest(BaseModel):
    """Additive request payload for `POST /api/conics/construct` (inverse conic builder)."""

    conic_type: ConicType
    conditions: ConicConditionsInput
    tangent_spec: Optional[ConicTangentSpec] = None
    unknown_point_queries: list[UnknownPointQuery] = Field(
        default_factory=list, max_length=8
    )
    requested_questions: Optional[list[ConicQuestionId]] = None

    @field_validator("requested_questions", mode="before")
    @classmethod
    def _normalize_requested_questions(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, list):
            return value
        normalized: list[str] = []
        for item in value:
            qid = normalize_question_id(item)
            if qid and qid not in normalized:
                normalized.append(qid)
        return normalized


class ConicQuestionBlock(BaseModel):
    """One self-contained MoEYS solution block keyed by `question_id`."""

    question_id: ConicQuestionId
    title_km: str
    title_en: str
    steps: list[SolutionStep] = Field(default_factory=list)
    final_answer_latex: str


class ConicGraphPoint(BaseModel):
    label: str
    x: float
    y: float
    latex: str
    role: Literal[
        "vertex",
        "center",
        "focus",
        "co_vertex",
        "given",
        "solved",
        "intercept",
        "tangent_contact",
    ]


class ConicGraphLine(BaseModel):
    axis: Literal["x", "y"]
    value: float
    latex: str


class ConicGraphAsymptote(BaseModel):
    slope: float
    intercept: float
    latex: str


class ConicGraphTangent(BaseModel):
    kind: Literal["sloped", "vertical"] = "sloped"
    slope: Optional[float] = None
    intercept: Optional[float] = None
    x_val: Optional[float] = None
    latex: str


class ConicGraphViewport(BaseModel):
    x_min: float
    x_max: float
    y_min: float
    y_max: float


class ConicGraphPayload(BaseModel):
    """Structured geometric payload for frontend SVG conic plotting."""

    conic_type: ConicType
    orientation: ConicOrientation
    center: tuple[float, float]
    p: Optional[float] = None
    a: Optional[float] = None
    b: Optional[float] = None
    c: Optional[float] = None
    eccentricity: Optional[float] = None
    vertices: list[ConicGraphPoint] = Field(default_factory=list)
    co_vertices: list[ConicGraphPoint] = Field(default_factory=list)
    foci: list[ConicGraphPoint] = Field(default_factory=list)
    directrix: Optional[ConicGraphLine] = None
    axis_of_symmetry: ConicGraphLine
    asymptotes: list[ConicGraphAsymptote] = Field(default_factory=list)
    axis_intersections: list[ConicGraphPoint] = Field(default_factory=list)
    tangents: list[ConicGraphTangent] = Field(default_factory=list)
    tangent_contacts: list[ConicGraphPoint] = Field(default_factory=list)
    notable_points: list[ConicGraphPoint] = Field(default_factory=list)
    viewport: ConicGraphViewport


class ConicSolveResponse(BaseModel):
    """SymPy-verified structured response for `POST /api/conics/solve`."""

    status: Literal["solved", "error"]
    conic_type: Optional[ConicType] = None
    orientation: Optional[ConicOrientation] = None
    verified: bool = False
    standard_equation_latex: Optional[str] = None
    general_equation_latex: Optional[str] = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    blocks: list[ConicQuestionBlock] = Field(default_factory=list)
    graph: Optional[ConicGraphPayload] = None
    message_km: Optional[str] = None
    message_en: Optional[str] = None


# ---------------------------------------------------------------------------
# Conics OCR Scan Schemas (`POST /api/conics/scan`) — Strictly Read-Only
# ---------------------------------------------------------------------------

class ConicScanRequest(BaseModel):
    """JSON body sent to `POST /api/conics/scan`."""

    image_base64: str = Field(..., min_length=1, description="Base64-encoded image bytes.")
    mime_type: str = Field(
        default="image/jpeg",
        description="Image MIME type (image/jpeg, image/png, image/webp).",
    )


class ConicScanResponse(BaseModel):
    """Strict read-only OCR output for `POST /api/conics/scan`."""

    conic_type: Optional[ConicType] = None
    input_mode: ConicInputMode
    equation: Optional[str] = None
    conditions: Optional[ConicConditionsInput] = None
    tangent_spec: Optional[ConicTangentSpec] = None
    requested_questions: list[ConicQuestionId] = Field(default_factory=list)
    notes: Optional[str] = None
    notes_km: Optional[str] = None
    notes_en: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)
    warnings_km: list[str] = Field(default_factory=list)
    warnings_en: list[str] = Field(default_factory=list)
