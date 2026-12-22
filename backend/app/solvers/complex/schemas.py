"""
Pydantic v2 Request & Response Schemas for Grade 12 Complex Numbers (`ចំនួនកុំផ្លិច`):
  - `POST /api/complex/solve`
  - `POST /api/complex/scan`

Supports:
  - Single-expression mode (`a + bi`, arithmetic, high powers of `i`, powers, roots)
  - Equation mode (quadratic with Delta < 0, linear equations with `z` and `bar(z)`, `z^n = w`)
  - Multi-variable chained mode (`z_1`, `z_2`, `Z` evaluated sequentially)
  - Selectable/removable `requested_questions` blocks + `ArgandGraphPayload` for SVG plotting
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.models import SolutionStep


ComplexInputMode = Literal["expression", "equation", "chained"]

ComplexQuestionId = Literal[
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
    "argand_graph",
]

ALL_COMPLEX_QUESTION_IDS: tuple[ComplexQuestionId, ...] = (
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
    "argand_graph",
)

_QUESTION_ID_ALIASES: dict[str, ComplexQuestionId] = {
    "algebraic": "algebraic_form",
    "simplify": "algebraic_form",
    "expand": "algebraic_form",
    "standard_form": "algebraic_form",
    "conj": "conjugate",
    "bar": "conjugate",
    "inverse": "reciprocal",
    "re_im": "real_imag",
    "parts": "real_imag",
    "modulus": "modulus_arg",
    "argument": "modulus_arg",
    "mod_arg": "modulus_arg",
    "trigonometric": "trig_form",
    "trigonometric_form": "trig_form",
    "polar": "trig_form",
    "polar_form": "trig_form",
    "exponential": "exp_form",
    "exponential_form": "exp_form",
    "de_moivre": "power",
    "powers": "power",
    "roots": "nth_roots",
    "nth_root": "nth_roots",
    "equation": "solve_equation",
    "solve": "solve_equation",
    "chained": "chained_eval",
    "variables": "chained_eval",
    "argand": "argand_graph",
    "graph": "argand_graph",
    "plot": "argand_graph",
}


def normalize_complex_question_id(raw: Any) -> Optional[ComplexQuestionId]:
    if not isinstance(raw, str):
        return None
    key = raw.strip().lower()
    if key in _QUESTION_ID_ALIASES:
        return _QUESTION_ID_ALIASES[key]
    if key in ALL_COMPLEX_QUESTION_IDS:
        return key  # type: ignore[return-value]
    return None


class ComplexVariableDef(BaseModel):
    """A named complex expression definition in chained mode (e.g. `z_1 = ...`)."""

    name: str = Field(..., min_length=1, max_length=16)
    expression: str = Field(..., min_length=1, max_length=240)


class ComplexPowerQuery(BaseModel):
    """A power calculation request `target^exponent` (e.g. `z_2^4`, `z_2^6`)."""

    target: str = Field(default="z", min_length=1, max_length=240)
    exponent: int = Field(..., ge=-100000, le=100000)


class ComplexRootQuery(BaseModel):
    """An n-th root query `z^degree = target`."""

    degree: int = Field(..., ge=2, le=12)
    target: Optional[str] = Field(default=None, max_length=240)


class ComplexSolveRequest(BaseModel):
    """Request payload for `POST /api/complex/solve`."""

    input_mode: ComplexInputMode = "expression"
    expression: Optional[str] = Field(default=None, max_length=400)
    equation: Optional[str] = Field(default=None, max_length=400)
    definitions: list[ComplexVariableDef] = Field(default_factory=list, max_length=12)
    power_exponent: Optional[int] = Field(default=None, ge=-100000, le=100000)
    power_queries: list[ComplexPowerQuery] = Field(default_factory=list, max_length=8)
    root_degree: Optional[int] = Field(default=None, ge=2, le=12)
    root_query: Optional[ComplexRootQuery] = None
    target_variable: Optional[str] = Field(default=None, max_length=16)
    requested_questions: Optional[list[ComplexQuestionId]] = None

    @field_validator("requested_questions", mode="before")
    @classmethod
    def _normalize_requested_questions(cls, value: Any) -> Any:
        if value is None:
            return None
        if not isinstance(value, list):
            return value
        normalized: list[str] = []
        for item in value:
            qid = normalize_complex_question_id(item)
            if qid and qid not in normalized:
                normalized.append(qid)
        return normalized


class ComplexQuestionBlock(BaseModel):
    """One self-contained MoEYS solution block keyed by `question_id`."""

    question_id: ComplexQuestionId
    title_km: str
    title_en: str
    steps: list[SolutionStep] = Field(default_factory=list)
    final_answer_latex: str


class ArgandPoint(BaseModel):
    """A single complex number plotted on the Argand plane."""

    label: str
    re: float
    im: float
    re_latex: str
    im_latex: str
    alg_latex: str
    modulus: float
    modulus_latex: str
    arg_rad: float
    arg_latex: str
    role: Literal["primary", "conjugate", "variable", "result", "root", "power"]


class ArgandViewport(BaseModel):
    x_min: float
    x_max: float
    y_min: float
    y_max: float


class ArgandGraphPayload(BaseModel):
    """Structured geometric payload for frontend SVG Argand plane rendering."""

    points: list[ArgandPoint] = Field(default_factory=list)
    show_modulus_segments: bool = True
    show_argument_arcs: bool = True
    unit_circle_radius: Optional[float] = None
    viewport: ArgandViewport


class ComplexVariableSummary(BaseModel):
    """Compact exact symbolic summary of an evaluated complex variable."""

    name: str
    algebraic_latex: str
    re_latex: str
    im_latex: str
    modulus_latex: str
    arg_latex: str
    trig_latex: Optional[str] = None
    exp_latex: Optional[str] = None


class ComplexSolveResponse(BaseModel):
    """SymPy-verified structured response for `POST /api/complex/solve`."""

    status: Literal["solved", "error"]
    input_mode: ComplexInputMode
    verified: bool = False
    primary_latex: Optional[str] = None
    variables: dict[str, ComplexVariableSummary] = Field(default_factory=dict)
    blocks: list[ComplexQuestionBlock] = Field(default_factory=list)
    argand_graph: Optional[ArgandGraphPayload] = None
    message_km: Optional[str] = None
    message_en: Optional[str] = None


# ---------------------------------------------------------------------------
# Complex Numbers OCR Scan Schemas (`POST /api/complex/scan`) — Read-Only
# ---------------------------------------------------------------------------


class ComplexScanRequest(BaseModel):
    """JSON body sent to `POST /api/complex/scan`."""

    image_base64: str = Field(..., min_length=1, description="Base64-encoded image bytes.")
    mime_type: str = Field(
        default="image/jpeg",
        description="Image MIME type (image/jpeg, image/png, image/webp).",
    )


class ComplexScanResponse(BaseModel):
    """Strict read-only OCR output for `POST /api/complex/scan`."""

    input_mode: ComplexInputMode
    expression: Optional[str] = None
    equation: Optional[str] = None
    definitions: list[ComplexVariableDef] = Field(default_factory=list)
    power_queries: list[ComplexPowerQuery] = Field(default_factory=list)
    root_query: Optional[ComplexRootQuery] = None
    target_variable: Optional[str] = None
    requested_questions: list[ComplexQuestionId] = Field(default_factory=list)
    notes: Optional[str] = None
