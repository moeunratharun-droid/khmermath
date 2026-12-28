"""
Pydantic v2 Request & Response Schemas for `POST /api/vectors/solve`.

Supports structured 2D and 3D Grade 12 Vector (`វ៉ិចទ័រក្នុងលំហ`) requests
without altering existing `/api/solve` response contracts.
"""

from __future__ import annotations

from typing import Any, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator

from app.core.models import SolutionStep


ScalarInput = Union[int, float, str]
MAX_VECTOR_OPS = 16
MAX_DEFINED_ITEMS = 24


class LinearCombinationTerm(BaseModel):
    """One scalar-weighted vector term `coeff * vec` in a linear combination."""

    coeff: ScalarInput = Field(default=1, description="Exact scalar coefficient (e.g. 2, -3, '1/2')")
    vec: str = Field(..., min_length=1, max_length=16, description="Vector name (e.g. 'u') or point pair (e.g. 'AB')")


VectorOperationKind = Literal[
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
]

VectorExpectedShape = Literal[
    "equilateral",
    "isosceles",
    "right_isosceles",
    "right",
    "parallelogram",
    "rectangle",
    "rhombus",
    "square",
    "auto",
]


class VectorOperationInput(BaseModel):
    """One requested vector or space-geometry operation inside `/api/vectors/solve`."""

    kind: VectorOperationKind
    # Point-pair fields (point_vector, magnitude, midpoint, line_equation, sphere_equation)
    from_pt: Optional[str] = Field(default=None, max_length=12)
    to_pt: Optional[str] = Field(default=None, max_length=12)
    pairs: Optional[list[tuple[str, str]]] = Field(default=None, max_length=16)
    # Vector operands (magnitude, dot, orthogonal, angle, cross, parallelogram_area, plane_equation, line_equation)
    vec: Optional[str] = Field(default=None, max_length=16)
    u: Optional[str] = Field(default=None, max_length=16)
    v: Optional[str] = Field(default=None, max_length=16)
    w: Optional[str] = Field(default=None, max_length=16)
    # Linear combination
    terms: Optional[list[LinearCombinationTerm]] = Field(default=None, max_length=8)
    # Multi-point geometry (collinear, triangle_area, parallelogram_area, right_triangle, parallelogram_vertex, plane_equation, point_to_plane_distance)
    points: Optional[list[str]] = Field(default=None, max_length=4)
    at_vertex: Optional[str] = Field(default=None, max_length=12)
    label: Optional[str] = Field(default=None, max_length=12)
    # Additive Grade 12 Space Geometry fields (plane, line, point-to-plane distance, sphere)
    point: Optional[str] = Field(default=None, max_length=12)
    normal: Optional[list[ScalarInput]] = Field(default=None, max_length=3)
    direction: Optional[list[ScalarInput]] = Field(default=None, max_length=3)
    plane_coeffs: Optional[list[ScalarInput]] = Field(default=None, max_length=4)
    plane2_coeffs: Optional[list[ScalarInput]] = Field(default=None, max_length=4)
    plane2_label: Optional[str] = Field(default=None, max_length=12)
    line_point: Optional[str] = Field(default=None, max_length=12)
    line_point_coords: Optional[list[ScalarInput]] = Field(default=None, max_length=3)
    radius: Optional[ScalarInput] = None
    center: Optional[str] = Field(default=None, max_length=12)
    surface_point: Optional[str] = Field(default=None, max_length=12)
    diameter: Optional[tuple[str, str]] = None
    # Additive BacII proof expectation (triangle_type, quadrilateral_type)
    expected: Optional[VectorExpectedShape] = None

    @field_validator("kind", mode="before")
    @classmethod
    def _normalize_kind_aliases(cls, value: Any) -> Any:
        if isinstance(value, str) and value.strip().lower() == "collinearity":
            return "collinear"
        return value


class VectorSolveRequest(BaseModel):
    """Structured payload for `POST /api/vectors/solve` (supports both 2D & 3D)."""

    dimension: Optional[Literal["2d", "3d", 2, 3]] = Field(
        default=None,
        description="Optional explicit dimension ('2d'/'3d' or 2/3); auto-detected when omitted.",
    )
    points: dict[str, list[ScalarInput]] = Field(default_factory=dict)
    vectors: dict[str, list[ScalarInput]] = Field(default_factory=dict)
    operations: list[VectorOperationInput] = Field(..., min_length=1, max_length=MAX_VECTOR_OPS)

    @field_validator("dimension", mode="before")
    @classmethod
    def _normalize_dimension(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            low = value.strip().lower()
            if low in ("2d", "2"):
                return 2
            if low in ("3d", "3"):
                return 3
        return value

    @field_validator("points", "vectors")
    @classmethod
    def _bound_collection_size(
        cls, value: dict[str, list[ScalarInput]]
    ) -> dict[str, list[ScalarInput]]:
        if len(value) > MAX_DEFINED_ITEMS:
            raise ValueError(f"At most {MAX_DEFINED_ITEMS} definitions are allowed per request.")
        return value


class VectorSolveResponse(BaseModel):
    """SymPy-verified structured response for `POST /api/vectors/solve`."""

    status: Literal["solved", "error"]
    dimension: Optional[Literal[2, 3]] = None
    verified: bool = False
    steps: list[SolutionStep] = Field(default_factory=list)
    final_answer_latex: Optional[str] = None
    results: dict[str, Any] = Field(default_factory=dict)
    message_km: Optional[str] = None
    message_en: Optional[str] = None


# ---------------------------------------------------------------------------
# Vector Exercise OCR Schemas (`POST /api/vectors/ocr`)
# ---------------------------------------------------------------------------

class VectorOCRRequest(BaseModel):
    """JSON body sent to `POST /api/vectors/ocr`."""

    image_base64: str = Field(..., min_length=1, description="Base64-encoded image bytes.")
    mime_type: str = Field(
        default="image/jpeg",
        description="Image MIME type (image/jpeg, image/png, image/webp).",
    )


class VectorOCRPoint(BaseModel):
    """Validated point extracted from a photographed vector exercise."""

    label: str = Field(..., min_length=1, max_length=12)
    x: str = Field(..., min_length=1, max_length=64)
    y: str = Field(..., min_length=1, max_length=64)
    z: Optional[str] = Field(default=None, max_length=64)


class VectorOCRResponse(BaseModel):
    """Strict structured output from `POST /api/vectors/ocr` ready for Scan-to-Fill."""

    status: Literal["ok"] = "ok"
    dimension: Literal[2, 3]
    points: list[VectorOCRPoint] = Field(default_factory=list, max_length=MAX_DEFINED_ITEMS)
    tasks: list[VectorOperationInput] = Field(default_factory=list, max_length=MAX_VECTOR_OPS)
    unsupported_questions: list[str] = Field(default_factory=list)
    notes: Optional[str] = None
    notes_km: Optional[str] = None
    notes_en: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)
    warnings_km: list[str] = Field(default_factory=list)
    warnings_en: list[str] = Field(default_factory=list)
