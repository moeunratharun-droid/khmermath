"""
Modular Function Study Engine (`សិក្សាអនុគមន៍`) — KhmerMath (Batch 6A)

Provides SymPy-verified Cambodian MoEYS Grade 12 / BacII multi-part function study
analysis across single functions `f(x)` and two-function chains `g(x) -> f(x)`.
"""

from app.solvers.function_study.engine import run_function_study
from app.solvers.function_study.schemas import (
    FunctionDef,
    FunctionStudyRequest,
    FunctionStudyResponse,
    PlotData,
    StudyHint,
    StudyTaskInput,
    StudyTaskResult,
    VariationTableData,
)

__all__ = [
    "FunctionDef",
    "FunctionStudyRequest",
    "FunctionStudyResponse",
    "PlotData",
    "StudyHint",
    "StudyTaskInput",
    "StudyTaskResult",
    "VariationTableData",
    "run_function_study",
]
