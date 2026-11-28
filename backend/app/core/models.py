"""
Pydantic request/response models for the KhmerMath `/api/solve` API.

Strictly separates the Formal Exam Solution (`formal_khmer_prefix` + `formal_latex`)
from tap-to-reveal explanations (`explanation_km`, `explanation_en`).
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class SolveRequest(BaseModel):
    """Incoming math problem in LaTeX format (typically from MathLive)."""

    latex: str = Field(..., min_length=1, description="Math expression in LaTeX")


class SolutionStep(BaseModel):
    """One formal exam line paired with its hidden bilingual 'why' explanation."""

    step_number: int = Field(..., ge=1)
    formal_latex: str = Field(..., description="KaTeX-ready LaTeX for the exam line")
    formal_khmer_prefix: str = Field(
        default="",
        description="Optional Khmer exam connector before the LaTeX (always Khmer)",
    )
    explanation_km: str = Field(
        ..., description="Short Khmer explanation revealed only on tap"
    )
    explanation_en: str = Field(
        ..., description="Short English explanation revealed only on tap"
    )


class SolveResponse(BaseModel):
    """Unified API response for both solved and unsupported problems."""

    status: Literal["solved", "unsupported"]
    domain: str = Field(
        ..., description="Detected math domain (e.g. 'limits', 'unknown')"
    )
    problem_latex: str
    steps: list[SolutionStep] = Field(default_factory=list)
    final_answer_latex: Optional[str] = None
    unsupported_reason_km: Optional[str] = None
    unsupported_reason_en: Optional[str] = None
