"""
Function Study Orchestrator Engine (`សិក្សាអនុគមន៍`) — KhmerMath (Batch 6A)

Executes requested sub-questions sequentially in order, carrying proven facts
across two-function chains (`g` -> `f`), isolating per-task failures cleanly so
one unsupported sub-question never crashes the rest, and attaching safe `PlotData`.
"""

from __future__ import annotations

from app.solvers.function_study.context import SafeParseError, StudyContext
from app.solvers.function_study.plotter import build_plot_data
from app.solvers.function_study.schemas import (
    FunctionStudyRequest,
    FunctionStudyResponse,
    StudyTaskResult,
)
from app.solvers.function_study.tasks import TASK_HANDLERS


class FunctionStudyInputError(ValueError):
    """Raised when top-level function definitions fail strict safe parsing."""

    def __init__(self, message_km: str, message_en: str) -> None:
        super().__init__(message_en)
        self.message_km = message_km
        self.message_en = message_en


def run_function_study(request: FunctionStudyRequest) -> FunctionStudyResponse:
    """
    Execute a full or partial MoEYS Grade 12 Function Study request.

    Raises `FunctionStudyInputError` only if the primary or auxiliary function
    definition itself is malformed or unsafe. Per-task errors return graceful
    `status="unsupported"` or `"needs_manual"` results without aborting remaining tasks.
    """
    try:
        ctx = StudyContext(
            primary=request.primary_function,
            auxiliary=request.auxiliary_function,
            hints=request.hints,
            function_name=request.function_name,
        )
    except SafeParseError as exc:
        raise FunctionStudyInputError(
            message_km="អនុគមន៍ដែលបានបញ្ចូលមិនត្រឹមត្រូវ ឬមាននិមិត្តសញ្ញាដែលមិនគាំទ្រទេ។",
            message_en=f"Invalid function definition: {exc}",
        ) from exc

    results: list[StudyTaskResult] = []
    solved_count = 0

    for task in request.tasks:
        handler = TASK_HANDLERS.get(task.type)
        if handler is None:
            results.append(
                StudyTaskResult(
                    id=task.id,
                    label=task.label,
                    target_fn=task.target_fn,
                    type=task.type,
                    status="unsupported",
                    verified=False,
                    reason_km="ប្រភេទសំណួររងនេះមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។",
                    reason_en=f"Task type '{task.type}' is not supported yet.",
                )
            )
            continue

        try:
            task_res = handler(ctx, task)
        except Exception:
            task_res = StudyTaskResult(
                id=task.id,
                label=task.label,
                target_fn=task.target_fn,
                type=task.type,
                status="needs_manual",
                verified=False,
                reason_km="សំណួររងនេះមិនអាចផ្ទៀងផ្ទាត់ដោយស្វ័យប្រវត្តិបានទេ សូមពិនិត្យដោយផ្ទាល់។",
                reason_en="This sub-question could not be verified automatically.",
            )

        if task_res.status == "solved":
            solved_count += 1
        results.append(task_res)

    if solved_count == len(results):
        overall_status = "solved"
    elif solved_count > 0:
        overall_status = "partial"
    else:
        overall_status = "unsupported"

    plot_data = build_plot_data(ctx)
    primary_out = request.primary_function.model_copy(
        update={"name": ctx.primary_name}
    )

    return FunctionStudyResponse(
        status=overall_status,
        function_name=ctx.primary_name,
        primary_function=primary_out,
        auxiliary_function=request.auxiliary_function,
        results=results,
        plot_data=plot_data,
    )
