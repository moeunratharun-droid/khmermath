"""
Pydantic v2 Request & Response Schemas for `POST /api/function-study`.

Completely isolated from `POST /api/solve` schemas (`app/core/models.py`) so all
19 existing single-problem solver contracts remain 100% untouched.
"""

from __future__ import annotations

from typing import Any, Literal, Optional
import re
from pydantic import BaseModel, Field, field_validator


MAX_LATEX_LENGTH = 220
MAX_TASKS_PER_REQUEST = 16
MAX_HINTS_PER_REQUEST = 12

_VALID_FN_NAME_RE = re.compile(r"^[f-z]$")


def validate_fn_name(value: Any, default: str = "f") -> str:
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError("Function name must be a single lowercase letter f..z.")
    cleaned = value.strip().lower()
    if not cleaned:
        return default
    if not _VALID_FN_NAME_RE.fullmatch(cleaned):
        raise ValueError("Function name must be a single lowercase letter from f to z.")
    return cleaned


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class FunctionDef(BaseModel):
    """Definition of a single real function in variable `x`."""

    name: str = "f"
    latex: str = Field(..., min_length=1, max_length=MAX_LATEX_LENGTH)
    domain_override: Optional[str] = Field(default=None, max_length=120)

    @field_validator("name", mode="before")
    @classmethod
    def _validate_name(cls, v: Any) -> str:
        return validate_fn_name(v, "f")

    @field_validator("latex")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Function LaTeX cannot be empty.")
        return s


class StudyHint(BaseModel):
    """Exam-provided hint (positivity, given limit, numerical approx, or raw note)."""

    kind: Literal["positive_expr", "limit_given", "approx_value", "raw_note"]
    expr_latex: Optional[str] = Field(default=None, max_length=MAX_LATEX_LENGTH)
    target_latex: Optional[str] = Field(default=None, max_length=MAX_LATEX_LENGTH)
    value: Optional[float] = None
    text_km: Optional[str] = Field(default=None, max_length=240)


CanonicalTaskType = Literal[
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
]


class StudyTaskInput(BaseModel):
    """One ordered sub-question inside a BacII Function Study problem."""

    id: str = Field(..., min_length=1, max_length=64)
    label: str = Field(default="", max_length=64)
    target_fn: str = "f"
    type: str = Field(..., min_length=1, max_length=48)
    params: dict[str, Any] = Field(default_factory=dict)

    @field_validator("target_fn", mode="before")
    @classmethod
    def _validate_target_fn(cls, v: Any) -> str:
        return validate_fn_name(v, "f")


class FunctionStudyRequest(BaseModel):
    """Top-level payload for `POST /api/function-study`."""

    function_name: Optional[str] = Field(default=None, max_length=4)
    primary_function: FunctionDef
    auxiliary_function: Optional[FunctionDef] = None
    hints: list[StudyHint] = Field(default_factory=list, max_length=MAX_HINTS_PER_REQUEST)
    tasks: list[StudyTaskInput] = Field(..., min_length=1, max_length=MAX_TASKS_PER_REQUEST)

    @field_validator("function_name", mode="before")
    @classmethod
    def _validate_function_name(cls, v: Any) -> Optional[str]:
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        return validate_fn_name(v, "f")


# ---------------------------------------------------------------------------
# Response Models
# ---------------------------------------------------------------------------

class StudyStep(BaseModel):
    """One concise MoEYS `អត្រាកំណែ` step with Khmer prose separated from LaTeX."""

    connector_km: str = ""
    connector_en: str = ""
    text_km: str = ""
    text_en: str = ""
    latex: str = ""
    is_continuation: bool = False


class VariationNode(BaseModel):
    """A node along the x-axis of a MoEYS variation table."""

    x_latex: str
    is_asymptote: bool = False
    is_endpoint: bool = False
    deriv_mark: str = ""  # "0", "||", ""
    f_value_latex: Optional[str] = None
    f_left_latex: Optional[str] = None
    f_right_latex: Optional[str] = None


class VariationInterval(BaseModel):
    """One open sub-interval in a variation table."""

    interval_latex: str
    deriv_sign: Literal["+", "-", "0"]
    direction: Literal["up", "down", "const"]
    monotone_km: str  # "កើន", "ចុះ", "ថេរ"
    monotone_en: str  # "increasing", "decreasing", "constant"


class ExtremumPoint(BaseModel):
    """Exact local extremum detected from sign change of f'(x)."""

    kind: Literal["min", "max"]
    x_latex: str
    y_latex: str
    y_approx: Optional[float] = None
    label_km: str
    label_en: str


class VariationTableData(BaseModel):
    """Structured variation table (`តារាងអថេរភាព`) ready for UI rendering."""

    fn_name: str
    domain_latex: str
    x_nodes: list[VariationNode] = Field(default_factory=list)
    intervals: list[VariationInterval] = Field(default_factory=list)
    deriv_signs: list[str] = Field(default_factory=list)
    f_values: list[str] = Field(default_factory=list)
    directions: list[str] = Field(default_factory=list)
    extrema: list[ExtremumPoint] = Field(default_factory=list)
    skip_endpoint_limits: bool = False


class StudyTaskResult(BaseModel):
    """Result for a single ordered sub-question task."""

    id: str
    label: str
    target_fn: str
    type: str
    status: Literal["solved", "unsupported", "needs_manual"]
    verified: bool = False
    summary_km: str = ""
    summary_en: str = ""
    final_latex: str = ""
    steps: list[StudyStep] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    variation_table: Optional[VariationTableData] = None
    reason_km: Optional[str] = None
    reason_en: Optional[str] = None


class PlotPoint(BaseModel):
    """A finite 2D coordinate point `(x, y)` (never NaN/Inf)."""

    x: float
    y: float


class PlotCurve(BaseModel):
    """Sampled function curve split into continuous segments across discontinuities."""

    name: str
    latex: str
    segments: list[list[PlotPoint]] = Field(default_factory=list)


class PlotLine(BaseModel):
    """Sampled asymptote or tangent line."""

    kind: Literal["vertical_asymptote", "horizontal_asymptote", "oblique_asymptote", "tangent"]
    label: str
    latex: str
    x_const: Optional[float] = None
    slope: Optional[float] = None
    intercept: Optional[float] = None
    points: list[PlotPoint] = Field(default_factory=list)


class PlotMarker(BaseModel):
    """Annotated key point on the graph (extremum, intersection, tangency, root, evaluated point)."""

    kind: Literal["extremum", "intersection", "tangent_point", "root", "point"]
    label: str
    x: float
    y: float
    x_latex: str
    y_latex: str


class PlotData(BaseModel):
    """Safe, finite JSON plot bundle for frontend SVG/Canvas curve rendering."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    curves: list[PlotCurve] = Field(default_factory=list)
    asymptotes: list[PlotLine] = Field(default_factory=list)
    tangents: list[PlotLine] = Field(default_factory=list)
    markers: list[PlotMarker] = Field(default_factory=list)


class FunctionStudyResponse(BaseModel):
    """Top-level response for `POST /api/function-study`."""

    status: Literal["solved", "partial", "unsupported"]
    function_name: str = "f"
    primary_function: FunctionDef
    auxiliary_function: Optional[FunctionDef] = None
    results: list[StudyTaskResult] = Field(default_factory=list)
    plot_data: PlotData
