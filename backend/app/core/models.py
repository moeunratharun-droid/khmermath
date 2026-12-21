"""
Pydantic request/response models for the KhmerMath `/api/solve` API.

Strictly separates the Formal Exam Solution (`formal_khmer_prefix` + `formal_latex`)
from tap-to-reveal explanations (`explanation_km`, `explanation_en`).
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.templates.khmer_phrases import resolve_moeys_connector_en


class SolveAction(BaseModel):
    """One smart follow-up or alternative action available for an expression."""

    id: str = Field(..., min_length=1, max_length=64)
    label_km: str = Field(..., min_length=1, max_length=120)
    label_en: str = Field(..., min_length=1, max_length=120)
    is_active: bool = False


class SolveRequest(BaseModel):
    """Incoming math problem in LaTeX format (typically from MathLive)."""

    latex: str = Field(..., min_length=1, description="Math expression in LaTeX")
    action: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Optional smart action id (e.g. 'trig_form', 'conjugate', 'roots', 'decimal')",
    )


class SolutionStep(BaseModel):
    """One formal exam line paired with its hidden bilingual 'why' explanation."""

    step_number: int = Field(..., ge=1)
    formal_latex: str = Field(..., description="KaTeX-ready LaTeX for the exam line")
    formal_khmer_prefix: str = Field(
        default="",
        description="Optional Khmer exam connector before the LaTeX (always Khmer)",
    )
    connector_km: Optional[str] = Field(
        default=None,
        description="Standard MoEYS Khmer margin connector (e.g. គេមាន, គេបាន, នោះ, ដូចនេះ)",
    )
    connector_en: Optional[str] = Field(
        default=None,
        description="Concise English equivalent of connector_km for EN UI mode",
    )
    inline_note_km: Optional[str] = Field(
        default=None,
        description="Optional short inline Khmer justification (e.g. ព្រោះ e^x > 0)",
    )
    inline_note_en: Optional[str] = Field(
        default=None,
        description="Optional short inline English justification for EN UI mode",
    )
    is_continuation: bool = Field(
        default=False,
        description="True when this line continues an aligned '=' or '=>' chain without a new margin connector",
    )
    explanation_km: str = Field(
        ..., description="Short Khmer explanation revealed only on tap"
    )
    explanation_en: str = Field(
        ..., description="Short English explanation revealed only on tap"
    )

    @model_validator(mode="after")
    def _sync_moeys_connectors(self) -> "SolutionStep":
        """Keep legacy `formal_khmer_prefix`, `connector_km`/`connector_en`, and `is_continuation` in sync."""
        if self.connector_km and not self.formal_khmer_prefix:
            self.formal_khmer_prefix = self.connector_km
        elif self.formal_khmer_prefix and not self.connector_km:
            self.connector_km = self.formal_khmer_prefix

        if self.connector_km and not self.connector_en:
            self.connector_en = resolve_moeys_connector_en(self.connector_km)

        if not self.connector_km and not self.formal_khmer_prefix:
            stripped_tex = self.formal_latex.lstrip()
            if stripped_tex.startswith(("=", r"\Rightarrow", r"\Leftrightarrow", r"\iff", r"\implies")):
                self.is_continuation = True
        return self


class SolveResponse(BaseModel):
    """Unified API response for both solved and unsupported problems."""

    status: Literal["solved", "unsupported"]
    domain: str = Field(
        ..., description="Detected math domain (e.g. 'limits', 'unknown')"
    )
    problem_latex: str
    steps: list[SolutionStep] = Field(default_factory=list)
    final_answer_latex: Optional[str] = None
    available_actions: list[SolveAction] = Field(default_factory=list)
    unsupported_reason_km: Optional[str] = None
    unsupported_reason_en: Optional[str] = None
