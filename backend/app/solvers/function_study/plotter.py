"""
Safe Segmented Curve & Asymptote Plotter — KhmerMath (Batch 6A)

Samples `f(x)`, optional `g(x)`, verified asymptotes, verified tangents, and
key markers cleanly into JSON-safe `PlotData` with:
  - <= 250 points per curve
  - automatic segment splitting across vertical discontinuities / out-of-bounds y
  - strictly finite coordinates (zero `NaN` or `Infinity`)
"""

from __future__ import annotations

import math
from typing import Optional

import sympy as sp

from app.solvers.function_study.context import (
    FunctionRecord,
    StudyContext,
    X_SYM,
    _safe_float,
    fs_latex,
)
from app.solvers.function_study.schemas import PlotCurve, PlotData, PlotLine, PlotMarker, PlotPoint


MAX_POINTS_PER_CURVE = 200
DEFAULT_X_HALF = 6.0
DEFAULT_Y_HALF = 8.0
MAX_VIEWPORT_ABS = 20.0


def _is_finite_num(v: float) -> bool:
    return isinstance(v, (int, float)) and math.isfinite(v)


def _eval_real_float(expr: sp.Expr, x_val: float) -> Optional[float]:
    try:
        res = complex(expr.subs(X_SYM, x_val).evalf(15))
        if abs(res.imag) > 1e-7:
            return None
        if not math.isfinite(res.real):
            return None
        return float(res.real)
    except Exception:
        return None


def _compute_viewport(ctx: StudyContext) -> tuple[float, float, float, float]:
    """Compute a clean finite viewport `[x_min, x_max] × [y_min, y_max]` covering markers."""
    xs = [-DEFAULT_X_HALF, DEFAULT_X_HALF]
    ys = [-DEFAULT_Y_HALF, DEFAULT_Y_HALF]

    for m in ctx.plot_markers:
        if _is_finite_num(m.x) and abs(m.x) <= MAX_VIEWPORT_ABS:
            xs.append(m.x - 2.0)
            xs.append(m.x + 2.0)
        if _is_finite_num(m.y) and abs(m.y) <= MAX_VIEWPORT_ABS:
            ys.append(m.y - 2.5)
            ys.append(m.y + 2.5)

    for rec in ctx.functions.values():
        for ex in rec.domain.excluded_points:
            ef = _safe_float(ex)
            if ef is not None and abs(ef) <= MAX_VIEWPORT_ABS:
                xs.append(ef - 3.0)
                xs.append(ef + 3.0)

    x_min = max(-MAX_VIEWPORT_ABS, round(min(xs), 2))
    x_max = min(MAX_VIEWPORT_ABS, round(max(xs), 2))
    y_min = max(-MAX_VIEWPORT_ABS, round(min(ys), 2))
    y_max = min(MAX_VIEWPORT_ABS, round(max(ys), 2))

    if x_max - x_min < 2.0:
        x_min, x_max = -DEFAULT_X_HALF, DEFAULT_X_HALF
    if y_max - y_min < 2.0:
        y_min, y_max = -DEFAULT_Y_HALF, DEFAULT_Y_HALF
    return x_min, x_max, y_min, y_max


def _sample_curve(
    rec: FunctionRecord,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
) -> PlotCurve:
    """Sample a function curve safely, splitting across excluded points and extreme y values."""
    excl_floats = [
        ef for ex in rec.domain.excluded_points if (ef := _safe_float(ex)) is not None
    ]
    lo_val = _safe_float(rec.domain.lower_bound)
    hi_val = _safe_float(rec.domain.upper_bound)
    dom_lo = -math.inf if rec.domain.lower_bound == -sp.oo or lo_val is None else lo_val
    dom_hi = math.inf if rec.domain.upper_bound is sp.oo or hi_val is None else hi_val

    y_clip_lo = y_min - 1.5
    y_clip_hi = y_max + 1.5
    jump_threshold = (y_max - y_min) * 0.9

    # Build fast callable via lambdify with fallback to SymPy evalf
    try:
        fast_fn = sp.lambdify(X_SYM, rec.expr, modules=["math"])
    except Exception:
        fast_fn = None

    def eval_y(xv: float) -> Optional[float]:
        if xv <= dom_lo or xv >= dom_hi:
            return None
        if any(abs(xv - pole) < 0.035 for pole in excl_floats):
            return None
        if fast_fn is not None:
            try:
                val = fast_fn(xv)
                if isinstance(val, complex):
                    if abs(val.imag) > 1e-7:
                        return None
                    val = val.real
                if isinstance(val, (int, float)) and math.isfinite(val):
                    return float(val)
            except Exception:
                pass
        return _eval_real_float(rec.expr, xv)

    segments: list[list[PlotPoint]] = []
    current_seg: list[PlotPoint] = []
    prev_x: Optional[float] = None
    prev_y: Optional[float] = None

    step = (x_max - x_min) / float(MAX_POINTS_PER_CURVE - 1)
    for i in range(MAX_POINTS_PER_CURVE):
        xv = x_min + i * step

        # Split if crossing a vertical asymptote pole between prev_x and xv
        if prev_x is not None and any(prev_x < pole < xv for pole in excl_floats):
            if len(current_seg) >= 2:
                segments.append(current_seg)
            current_seg = []
            prev_y = None

        yv = eval_y(xv)
        if yv is None or yv < y_clip_lo or yv > y_clip_hi:
            if len(current_seg) >= 2:
                segments.append(current_seg)
            current_seg = []
            prev_x = xv
            prev_y = None
            continue

        if prev_y is not None and abs(yv - prev_y) > jump_threshold:
            if len(current_seg) >= 2:
                segments.append(current_seg)
            current_seg = []

        current_seg.append(PlotPoint(x=round(xv, 4), y=round(yv, 4)))
        prev_x = xv
        prev_y = yv

    if len(current_seg) >= 2:
        segments.append(current_seg)

    return PlotCurve(
        name=rec.name,
        latex=fs_latex(rec.expr),
        segments=segments,
    )


def _sample_line(
    line: PlotLine,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
) -> PlotLine:
    """Populate clean clipped 2-point segment for vertical, horizontal, oblique, or tangent line."""
    pts: list[PlotPoint] = []
    if line.kind == "vertical_asymptote" and line.x_const is not None and _is_finite_num(line.x_const):
        if x_min <= line.x_const <= x_max:
            pts = [
                PlotPoint(x=round(line.x_const, 4), y=round(y_min, 4)),
                PlotPoint(x=round(line.x_const, 4), y=round(y_max, 4)),
            ]
    elif line.slope is not None and line.intercept is not None and _is_finite_num(line.slope) and _is_finite_num(line.intercept):
        m = line.slope
        b = line.intercept
        # Clip line `y = m*x + b` to box `[x_min, x_max] × [y_min, y_max]`
        candidates: list[tuple[float, float]] = []
        for xv in (x_min, x_max):
            yv = m * xv + b
            if y_min - 1e-6 <= yv <= y_max + 1e-6:
                candidates.append((xv, yv))
        if abs(m) > 1e-9:
            for yv in (y_min, y_max):
                xv = (yv - b) / m
                if x_min - 1e-6 <= xv <= x_max + 1e-6:
                    candidates.append((xv, yv))
        # Deduplicate endpoints
        uniq: list[tuple[float, float]] = []
        for cx, cy in candidates:
            if not any(abs(cx - ux) < 1e-5 and abs(cy - uy) < 1e-5 for ux, uy in uniq):
                uniq.append((cx, cy))
        uniq.sort(key=lambda pair: pair[0])
        if len(uniq) >= 2:
            pts = [
                PlotPoint(x=round(uniq[0][0], 4), y=round(uniq[0][1], 4)),
                PlotPoint(x=round(uniq[-1][0], 4), y=round(uniq[-1][1], 4)),
            ]

    return PlotLine(
        kind=line.kind,
        label=line.label,
        latex=line.latex,
        x_const=round(line.x_const, 4) if line.x_const is not None and _is_finite_num(line.x_const) else None,
        slope=round(line.slope, 4) if line.slope is not None and _is_finite_num(line.slope) else None,
        intercept=round(line.intercept, 4) if line.intercept is not None and _is_finite_num(line.intercept) else None,
        points=pts,
    )


def build_plot_data(ctx: StudyContext) -> PlotData:
    """Build complete, strictly finite `PlotData` from the study context."""
    x_min, x_max, y_min, y_max = _compute_viewport(ctx)

    curves: list[PlotCurve] = []
    seen_ids: set[int] = set()
    ordered_names = [ctx.primary_name]
    if ctx.auxiliary_name and ctx.auxiliary_name not in ordered_names:
        ordered_names.append(ctx.auxiliary_name)
    for name in ordered_names:
        rec = ctx.get_fn(name)
        if rec is not None and id(rec) not in seen_ids:
            seen_ids.add(id(rec))
            curves.append(_sample_curve(rec, x_min, x_max, y_min, y_max))

    asymptotes = [_sample_line(line, x_min, x_max, y_min, y_max) for line in ctx.plot_asymptotes]
    tangents = [_sample_line(line, x_min, x_max, y_min, y_max) for line in ctx.plot_tangents]

    safe_markers: list[PlotMarker] = []
    for m in ctx.plot_markers:
        if _is_finite_num(m.x) and _is_finite_num(m.y):
            safe_markers.append(
                PlotMarker(
                    kind=m.kind,
                    label=m.label,
                    x=round(m.x, 4),
                    y=round(m.y, 4),
                    x_latex=m.x_latex,
                    y_latex=m.y_latex,
                )
            )

    return PlotData(
        x_min=x_min,
        x_max=x_max,
        y_min=y_min,
        y_max=y_max,
        curves=curves,
        asymptotes=asymptotes,
        tangents=tangents,
        markers=safe_markers,
    )
