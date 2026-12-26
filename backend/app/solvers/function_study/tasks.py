"""
Canonical Function Study Task Handlers (`សិក្សាអនុគមន៍`) — KhmerMath (Batch 6A)

Implements all 10 MoEYS Grade 12 / BacII sub-question handlers using exact SymPy
verification and formal `អត្រាកំណែ` Khmer phrasing with LaTeX kept strictly separate
from Khmer prose.
"""

from __future__ import annotations

import math
import re
from typing import Any, Literal, Optional

import sympy as sp

from app.solvers.function_study.context import (
    SafeParseError,
    SignInterval,
    StudyContext,
    X_SYM,
    _bound_float,
    _pick_midpoint,
    _safe_float,
    analyze_sign_on_domain,
    expressions_equivalent,
    find_real_roots,
    format_interval_latex,
    prove_global_sign,
    safe_parse_aux_expr_with_fn,
    safe_parse_expr,
    safe_parse_line,
    safe_parse_number,
)
from app.solvers.function_study.schemas import (
    ExtremumPoint,
    PlotLine,
    PlotMarker,
    StudyStep,
    StudyTaskInput,
    StudyTaskResult,
    VariationInterval,
    VariationNode,
    VariationTableData,
)


def _tex(expr: sp.Expr) -> str:
    """Render SymPy expressions with MoEYS natural-log `\\ln` notation."""
    return sp.latex(expr, ln_notation=True)


def _fmt_limit_val(val: sp.Expr) -> str:
    if val is sp.oo:
        return r"+\infty"
    if val == -sp.oo:
        return r"-\infty"
    return _tex(sp.simplify(val))


def _is_finite_real_expr(val: Optional[sp.Expr]) -> bool:
    """Return True iff `val` simplifies to a finite real SymPy value (no oo, zoo, nan, or I)."""
    if val is None:
        return False
    if val in (sp.oo, -sp.oo, sp.zoo, sp.nan) or isinstance(val, sp.AccumBounds):
        return False
    if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
        return False
    return _safe_float(val) is not None


def _is_x_in_domain(x_val: sp.Expr, dom: Any) -> bool:
    """Return True iff finite real `x_val` lies strictly within `dom` (bounds and excluded poles)."""
    xf = _safe_float(x_val)
    if xf is None:
        return False
    lb = dom.lower_bound
    if lb != -sp.oo:
        lbf = _safe_float(lb)
        if lbf is not None:
            if dom.lower_open and xf <= lbf + 1e-9:
                return False
            if not dom.lower_open and xf < lbf - 1e-9:
                return False
    ub = dom.upper_bound
    if ub is not sp.oo:
        ubf = _safe_float(ub)
        if ubf is not None:
            if dom.upper_open and xf >= ubf - 1e-9:
                return False
            if not dom.upper_open and xf > ubf + 1e-9:
                return False
    for ex in dom.excluded_points:
        exf = _safe_float(ex)
        if exf is not None and abs(xf - exf) < 1e-8:
            return False
    return True


def _needs_parens_for_sub(expr: sp.Expr) -> bool:
    """Return True when `expr` needs parentheses after `-` or as a factor."""
    s = _tex(expr).strip()
    return s.startswith("-") or isinstance(expr, sp.Add)


def _format_point_slope_latex(
    slope_val: sp.Expr,
    x_a: sp.Expr,
    y_a: sp.Expr,
    rhs_tan: sp.Expr,
) -> str:
    """Format clean MoEYS BacII point-slope expansion: `y = m(x - x_0) + y_0 = mx + b`."""
    x_a_simp = sp.simplify(x_a)
    y_a_simp = sp.simplify(y_a)
    slope_simp = sp.simplify(slope_val)

    # `(x - x_0)` factor
    if x_a_simp == 0:
        x_factor = "x"
    elif x_a_simp.is_number and x_a_simp.is_real and _safe_float(x_a_simp) is not None and float(_safe_float(x_a_simp) or 0.0) < 0:
        x_factor = rf"\left(x + {_tex(sp.simplify(-x_a_simp))}\right)"
    elif isinstance(x_a_simp, sp.Add):
        x_factor = rf"\left(x - \left({_tex(x_a_simp)}\right)\right)"
    else:
        x_factor = rf"\left(x - {_tex(x_a_simp)}\right)"

    # Slope prefix
    if slope_simp == 0:
        slope_part = rf"0 \cdot {x_factor}" if x_factor != "x" else r"0 \cdot x"
    elif slope_simp == 1 and x_factor != "x":
        slope_part = rf"1 \cdot {x_factor}"
    elif slope_simp == -1 and x_factor != "x":
        slope_part = rf"-1 \cdot {x_factor}"
    elif _needs_parens_for_sub(slope_simp) and isinstance(slope_simp, sp.Add):
        slope_part = rf"\left({_tex(slope_simp)}\right){x_factor}"
    else:
        slope_part = rf"{_tex(slope_simp)}{x_factor}"

    # `+ y_0` term
    if y_a_simp == 0:
        y_part = " + 0"
    elif y_a_simp.is_number and y_a_simp.is_real and _safe_float(y_a_simp) is not None and float(_safe_float(y_a_simp) or 0.0) < 0:
        y_part = rf" - {_tex(sp.simplify(-y_a_simp))}"
    else:
        y_part = rf" + {_tex(y_a_simp)}"

    return rf"y = {slope_part}{y_part} = {_tex(rhs_tan)}"


def _fmt_x_node(x_val: sp.Expr) -> str:
    if x_val is sp.oo:
        return r"+\infty"
    if x_val == -sp.oo:
        return r"-\infty"
    return _tex(sp.simplify(x_val))


def _simplify_nice(expr: sp.Expr) -> sp.Expr:
    """Simplify symbolic expressions cleanly, e.g. `1 + ln(1 - 1/e) -> ln(e - 1)`."""
    simp = sp.simplify(expr)
    if simp.has(sp.log) and simp.has(sp.E):
        try:
            # Only collapse `c + ln(A)` -> `ln(e^c * A)` when `A` has a negative power of `e`
            # (like `1 - 1/e` -> `e - 1`), so clean `ln(e + 1) - 1` is preserved intact.
            if isinstance(simp, sp.Add):
                terms = list(simp.args)
                log_terms = [t for t in terms if isinstance(t, sp.log)]
                num_terms = [t for t in terms if t.is_Rational]
                if len(log_terms) == 1 and len(num_terms) == len(terms) - 1:
                    inner_arg = log_terms[0].args[0]
                    has_neg_e = any(
                        isinstance(p, sp.Pow) and p.args[0] == sp.E and p.args[1].is_negative
                        for p in inner_arg.atoms(sp.Pow)
                    )
                    if has_neg_e:
                        c_sum = sp.Add(*num_terms)
                        arg = sp.simplify(sp.together(inner_arg * sp.exp(c_sum)))
                        cand = sp.log(arg)
                        if len(_tex(cand)) <= len(_tex(simp)):
                            return cand
        except Exception:
            pass
    return simp


def _parse_limit_target(raw: str) -> tuple[sp.Expr, str, str]:
    """
    Parse a limit target like `"-oo"`, `"+oo"`, `"0+"`, `"0-"`, `"2+"`, `"1"`.
    Returns `(sympy_point, dir_str, latex_target)`.
    """
    s = raw.strip().replace(" ", "")
    if s in ("-oo", r"-\infty", "-inf", "-∞"):
        return -sp.oo, "+", r"-\infty"
    if s in ("+oo", "oo", r"+\infty", r"\infty", "+inf", "inf", "+∞", "∞"):
        return sp.oo, "-", r"+\infty"
    m_side = re.match(r"^(.+?)([+-])$", s)
    if m_side and m_side.group(1):
        pt = safe_parse_number(m_side.group(1))
        d = m_side.group(2)
        return pt, d, rf"{_tex(pt)}^{{{d}}}"
    pt = safe_parse_number(s)
    return pt, "+-", _tex(pt)


def _compute_limit_safe(
    expr: sp.Expr,
    point: sp.Expr,
    direction: str,
) -> Optional[sp.Expr]:
    """Safely evaluate a real limit via SymPy, returning `None` if invalid/oscillating."""
    try:
        if point is sp.oo:
            val = sp.limit(expr, X_SYM, sp.oo)
        elif point == -sp.oo:
            val = sp.limit(expr, X_SYM, -sp.oo)
        elif direction in ("+", "-"):
            val = sp.limit(expr, X_SYM, point, dir=direction)
        else:
            val = sp.limit(expr, X_SYM, point)
        val = sp.simplify(val)
    except Exception:
        return None

    if val.has(sp.zoo, sp.nan, sp.I) or isinstance(val, (sp.Limit, sp.AccumBounds)):
        return None
    if val in (sp.oo, -sp.oo):
        return val
    if val.has(sp.oo, -sp.oo):
        return None
    return val


def _unsupported_task(
    task: StudyTaskInput, reason_km: str, reason_en: str, status: Literal["unsupported", "needs_manual"] = "unsupported"
) -> StudyTaskResult:
    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status=status,
        verified=False,
        reason_km=reason_km,
        reason_en=reason_en,
    )


# ---------------------------------------------------------------------------
# 1. Domain (`domain`)
# ---------------------------------------------------------------------------

def handle_domain(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍ដែលបានស្នើសុំទេ។",
            "Requested target function was not provided.",
        )

    fn = rec.name
    dom = rec.domain
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}",
        )
    ]

    if dom.conditions_latex:
        cond_tex = r", \quad ".join(dom.conditions_latex)
        steps.append(
            StudyStep(
                connector_km="លក្ខខណ្ឌ",
                connector_en="Domain condition",
                text_km="អនុគមន៍មានន័យលុះត្រាតែ",
                text_en="The function is defined when",
                latex=cond_tex,
            )
        )
        has_finite_bound = dom.lower_bound != -sp.oo or dom.upper_bound is not sp.oo
        lo_f = -math.inf if dom.lower_bound == -sp.oo else _bound_float(dom.lower_bound, -math.inf)
        hi_f = math.inf if dom.upper_bound is sp.oo else _bound_float(dom.upper_bound, math.inf)
        interior_excl = [
            p for p in dom.excluded_points
            if (pf := _safe_float(p)) is not None and lo_f < pf < hi_f
        ]

        if has_finite_bound:
            ineq_parts: list[str] = []
            if dom.lower_bound != -sp.oo and dom.upper_bound is not sp.oo:
                l_op = "<" if dom.lower_open else r"\le"
                r_op = "<" if dom.upper_open else r"\le"
                ineq_parts.append(rf"{_tex(dom.lower_bound)} {l_op} x {r_op} {_tex(dom.upper_bound)}")
            elif dom.lower_bound != -sp.oo:
                l_op = ">" if dom.lower_open else r"\ge"
                ineq_parts.append(rf"x {l_op} {_tex(dom.lower_bound)}")
            else:
                r_op = "<" if dom.upper_open else r"\le"
                ineq_parts.append(rf"x {r_op} {_tex(dom.upper_bound)}")
            for p in interior_excl:
                ineq_parts.append(rf"x \neq {_tex(p)}")
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=r", \; ".join(ineq_parts),
                )
            )
        elif dom.excluded_points:
            excl_tex = ", \\; ".join(rf"x \neq {_tex(p)}" for p in dom.excluded_points)
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=excl_tex,
                )
            )
        elif dom.lower_bound == -sp.oo and dom.upper_bound is sp.oo:
            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    text_km="លក្ខខណ្ឌពិតចំពោះគ្រប់",
                    text_en="The condition holds for all",
                    latex=r"x \in \mathbb{R}",
                )
            )
    else:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km="អនុគមន៍កំណត់ចំពោះគ្រប់",
                text_en="The function is defined for all",
                latex=r"x \in \mathbb{R}",
            )
        )

    final_tex = rf"D_{{{fn}}} = {dom.domain_latex}"
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"រកដែនកំណត់នៃអនុគមន៍ {fn}",
        summary_en=f"Find the domain of {fn}",
        final_latex=final_tex,
        steps=steps,
        data={
            "domain_latex": dom.domain_latex,
            "excluded_points": [_tex(p) for p in dom.excluded_points],
            "conditions_latex": dom.conditions_latex,
        },
    )


# ---------------------------------------------------------------------------
# 2. Rewrite Verification (`rewrite_verify`)
# ---------------------------------------------------------------------------

def handle_rewrite_verify(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    target_latex = task.params.get("target_latex")
    if rec is None or not isinstance(target_latex, str) or not target_latex.strip():
        return _unsupported_task(
            task,
            "ខ្វះកន្សោមគោលដៅសម្រាប់ផ្ទៀងផ្ទាត់ការសរសេរឡើងវិញ។",
            "Missing target expression for rewrite verification.",
        )

    try:
        target_expr = safe_parse_expr(target_latex, allow_x=True, strip_fn_lhs=True)
    except SafeParseError as exc:
        return _unsupported_task(
            task,
            "មិនអាចបកប្រែកន្សោមគោលដៅបានទេ។",
            str(exc),
        )

    fn = rec.name
    equiv = expressions_equivalent(
        rec.expr,
        target_expr,
        excluded_points=rec.domain.excluded_points,
    )
    if not equiv:
        return _unsupported_task(
            task,
            "កន្សោមទាំងពីរមិនសមមូលគ្នាទេ មិនអាចផ្ទៀងផ្ទាត់បានឡើយ។",
            "The target expression is not algebraically equivalent to the function.",
        )

    steps = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}",
        ),
        StudyStep(
            connector_km="គេបាន",
            connector_en="We get",
            latex=rf"{fn}(x) = {_tex(rec.expr)} = {_tex(target_expr)}",
        ),
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=rf"{fn}(x) = {_tex(target_expr)}",
        ),
    ]

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"បង្ហាញទម្រង់សមមូលនៃអនុគមន៍ {fn}",
        summary_en=f"Verify equivalent form of {fn}",
        final_latex=rf"{fn}(x) = {_tex(target_expr)}",
        steps=steps,
        data={"equivalent": True, "target_latex": _tex(target_expr)},
    )


# ---------------------------------------------------------------------------
# 3. Limits (`limits`)
# ---------------------------------------------------------------------------

def handle_limits(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់គណនាលីមីតទេ។",
            "Target function not found.",
        )

    fn = rec.name
    raw_targets = task.params.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        raw_targets = []
        if rec.domain.lower_bound == -sp.oo:
            raw_targets.append("-oo")
        else:
            raw_targets.append(f"{_tex(rec.domain.lower_bound)}+")
        for ex in rec.domain.excluded_points:
            ex_s = str(ex)
            raw_targets.append(f"{ex_s}-")
            raw_targets.append(f"{ex_s}+")
        if rec.domain.upper_bound is sp.oo:
            raw_targets.append("+oo")
        else:
            raw_targets.append(f"{_tex(rec.domain.upper_bound)}-")

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}",
        )
    ]
    limit_records: list[dict[str, str]] = []
    final_parts: list[str] = []

    for raw_t in raw_targets:
        if not isinstance(raw_t, str):
            continue
        try:
            pt, direction, target_tex = _parse_limit_target(raw_t)
        except SafeParseError:
            return _unsupported_task(
                task,
                "ចំណុចគោលដៅលីមីតមិនត្រឹមត្រូវទេ។",
                f"Invalid limit target '{raw_t}'.",
            )

        val = _compute_limit_safe(rec.expr, pt, direction)
        if val is None:
            return _unsupported_task(
                task,
                "មិនអាចផ្ទៀងផ្ទាត់លីមីតនេះបានដោយស្វ័យប្រវត្តិទេ។",
                f"Could not verify limit at {raw_t}.",
            )

        val_tex = _fmt_limit_val(val)
        lim_eq = rf"\lim_{{x \to {target_tex}}} {fn}(x) = {val_tex}"

        # Check if a matching limit_given hint applies
        used_hint_note = ""
        for lh in ctx.limit_hints:
            if lh.target.replace(" ", "") in (raw_t.replace(" ", ""), target_tex.replace(" ", "")):
                used_hint_note = rf"\lim_{{x \to {target_tex}}} {_tex(lh.expr)} = {_tex(lh.value)}"
                break

        steps.append(
            StudyStep(
                connector_km="គេបាន" if not limit_records else "",
                connector_en="We get" if not limit_records else "",
                text_km="តាមលីមីតដែលបានឱ្យ" if used_hint_note else "",
                text_en="Using the given limit hint" if used_hint_note else "",
                latex=lim_eq,
                is_continuation=bool(limit_records),
            )
        )
        limit_records.append(
            {
                "target": raw_t,
                "target_latex": target_tex,
                "value_latex": val_tex,
            }
        )
        final_parts.append(lim_eq)

        # Register vertical asymptote automatically if finite pole yields ±∞
        if pt not in (sp.oo, -sp.oo) and val in (sp.oo, -sp.oo):
            pf = _safe_float(pt)
            if pf is not None:
                ctx.add_asymptote(
                    PlotLine(
                        kind="vertical_asymptote",
                        label=f"x = {_tex(pt)}",
                        latex=rf"x = {_tex(pt)}",
                        x_const=pf,
                    )
                )

    final_tex = r", \quad ".join(final_parts)
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"គណនាលីមីតនៃអនុគមន៍ {fn} ត្រង់ចុងដែនកំណត់",
        summary_en=f"Compute limits of {fn} at domain boundaries",
        final_latex=final_tex,
        steps=steps,
        data={"limits": limit_records},
    )


# ---------------------------------------------------------------------------
# 4. Asymptotes (`asymptotes`)
# ---------------------------------------------------------------------------

def _detect_inf_asymptote(
    expr: sp.Expr,
    pt: sp.Expr,
) -> Optional[tuple[Literal["horizontal", "oblique"], sp.Expr, sp.Expr]]:
    """
    Independently test whether `expr` has a horizontal or oblique asymptote at `pt` (`+oo` or `-oo`).
    Returns `("horizontal", 0, L)` or `("oblique", m, p)` with finite exact SymPy values, or `None`.
    """
    direction = "+" if pt == -sp.oo else "-"
    lim_inf = _compute_limit_safe(expr, pt, direction)
    if lim_inf is not None and lim_inf not in (sp.oo, -sp.oo):
        return "horizontal", sp.Integer(0), sp.simplify(lim_inf)

    # Test oblique asymptote: m = lim f(x)/x, p = lim (f(x) - m*x)
    m_val = _compute_limit_safe(expr / X_SYM, pt, direction)
    if m_val is not None and m_val not in (sp.oo, -sp.oo):
        m_simp = sp.simplify(m_val)
        if m_simp != 0:
            p_val = _compute_limit_safe(expr - m_simp * X_SYM, pt, direction)
            if p_val is not None and p_val not in (sp.oo, -sp.oo):
                return "oblique", m_simp, sp.simplify(p_val)
    return None


def handle_asymptotes(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់រកអាស៊ីមតូតទេ។",
            "Target function not found.",
        )

    fn = rec.name
    line_latex = task.params.get("line_latex")
    side = str(task.params.get("side", "both")).strip()

    # Mode A: Verify a specific candidate horizontal/oblique asymptote line
    if isinstance(line_latex, str) and line_latex.strip():
        try:
            a, b, clean_line_tex = safe_parse_line(line_latex)
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "សមីការបន្ទាត់អាស៊ីមតូតមិនត្រឹមត្រូវទេ។",
                str(exc),
            )

        rhs_line = sp.simplify(a * X_SYM + b)
        diff_expr = sp.simplify(rec.expr - rhs_line)
        check_sides: list[tuple[sp.Expr, str]] = []
        if side in ("+oo", "oo", r"+\infty"):
            check_sides = [(sp.oo, r"+\infty")]
        elif side in ("-oo", r"-\infty"):
            check_sides = [(-sp.oo, r"-\infty")]
        else:
            check_sides = [(-sp.oo, r"-\infty"), (sp.oo, r"+\infty")]

        verified_sides: list[str] = []
        steps: list[StudyStep] = [
            StudyStep(
                connector_km="គេមាន",
                connector_en="Given",
                latex=rf"{fn}(x) - ({_tex(rhs_line)}) = {_tex(diff_expr)}",
            )
        ]

        for pt, pt_tex in check_sides:
            lim_val = _compute_limit_safe(diff_expr, pt, "+" if pt == -sp.oo else "-")
            if lim_val is not None and sp.simplify(lim_val) == 0:
                verified_sides.append(pt_tex)
                steps.append(
                    StudyStep(
                        connector_km="គេបាន",
                        connector_en="We get",
                        latex=rf"\lim_{{x \to {pt_tex}}} \left[{fn}(x) - ({_tex(rhs_line)})\right] = 0",
                    )
                )

        if not verified_sides:
            return _unsupported_task(
                task,
                "បន្ទាត់ដែលបានឱ្យមិនមែនជាអាស៊ីមតូតនៃក្រាបទេ ព្រោះលីមីតផលដកមិនស្មើសូន្យ។",
                "The given line is not an asymptote because the difference limit is not 0.",
            )

        is_horiz = sp.simplify(a) == 0
        kind_km = "អាស៊ីមតូតដេក" if is_horiz else "អាស៊ីមតូតទ្រេត"
        kind_en = "horizontal asymptote" if is_horiz else "oblique asymptote"
        side_str = r" \text{ និង } ".join(verified_sides)
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"បន្ទាត់នេះជា{kind_km}នៃក្រាបត្រង់",
                text_en=f"This line is a {kind_en} at",
                latex=rf"{clean_line_tex} \quad (x \to {side_str})",
            )
        )

        rec.detected_asymptotes.append((rhs_line, clean_line_tex, side))

        af = _safe_float(a)
        bf = _safe_float(b)
        if af is not None and bf is not None:
            ctx.add_asymptote(
                PlotLine(
                    kind="horizontal_asymptote" if is_horiz else "oblique_asymptote",
                    label=clean_line_tex,
                    latex=clean_line_tex,
                    slope=af,
                    intercept=bf,
                )
            )

        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=task.target_fn,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=f"បង្ហាញ{kind_km}នៃក្រាប ({fn})",
            summary_en=f"Verify {kind_en} of ({fn})",
            final_latex=clean_line_tex,
            steps=steps,
            data={
                "kind": "horizontal" if is_horiz else "oblique",
                "line_latex": clean_line_tex,
                "verified_sides": verified_sides,
            },
        )

    # Mode B: Auto-detect vertical, horizontal, and independent two-sided oblique asymptotes
    found: list[dict[str, str]] = []
    final_items: list[str] = []
    steps = []

    # 1. Vertical asymptotes at interior excluded poles AND finite open domain endpoints
    va_candidates: list[tuple[sp.Expr, bool, bool]] = []
    seen_va_floats: list[float] = []

    def _add_va_candidate(pt_expr: sp.Expr, check_left: bool, check_right: bool) -> None:
        pf = _safe_float(pt_expr)
        if pf is None:
            return
        if any(abs(pf - s) < 1e-8 for s in seen_va_floats):
            return
        seen_va_floats.append(pf)
        va_candidates.append((pt_expr, check_left, check_right))

    for ex in rec.domain.excluded_points:
        _add_va_candidate(ex, True, True)
    if rec.domain.lower_bound != -sp.oo and rec.domain.lower_open:
        _add_va_candidate(rec.domain.lower_bound, False, True)
    if rec.domain.upper_bound is not sp.oo and rec.domain.upper_open:
        _add_va_candidate(rec.domain.upper_bound, True, False)

    va_candidates.sort(key=lambda item: float(_safe_float(item[0]) or 0.0))

    for ex, check_left, check_right in va_candidates:
        lim_l = _compute_limit_safe(rec.expr, ex, "-") if check_left else None
        lim_r = _compute_limit_safe(rec.expr, ex, "+") if check_right else None
        l_inf = lim_l in (sp.oo, -sp.oo)
        r_inf = lim_r in (sp.oo, -sp.oo)
        if l_inf or r_inf:
            ex_tex = _tex(ex)
            va_tex = rf"x = {ex_tex}"
            found.append(
                {
                    "kind": "vertical",
                    "latex": va_tex,
                    "side": ex_tex,
                    "side_key": ex_tex,
                }
            )
            final_items.append(va_tex)

            lim_parts: list[str] = []
            if l_inf and lim_l is not None:
                lim_parts.append(rf"\lim_{{x \to {ex_tex}^-}} {fn}(x) = {_fmt_limit_val(lim_l)}")
            if r_inf and lim_r is not None:
                lim_parts.append(rf"\lim_{{x \to {ex_tex}^+}} {fn}(x) = {_fmt_limit_val(lim_r)}")

            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    latex=r", \quad ".join(lim_parts),
                )
            )
            steps.append(
                StudyStep(
                    connector_km="នោះ",
                    connector_en="Hence",
                    text_km="មានអាស៊ីមតូតឈរ",
                    text_en="Vertical asymptote",
                    latex=va_tex,
                )
            )
            ef = _safe_float(ex)
            if ef is not None:
                ctx.add_asymptote(
                    PlotLine(
                        kind="vertical_asymptote",
                        label=va_tex,
                        latex=va_tex,
                        x_const=ef,
                    )
                )

    # 2. Independent two-sided horizontal / oblique asymptotes at +oo and -oo
    res_plus = (
        _detect_inf_asymptote(rec.expr, sp.oo)
        if rec.domain.upper_bound is sp.oo
        else None
    )
    res_minus = (
        _detect_inf_asymptote(rec.expr, -sp.oo)
        if rec.domain.lower_bound == -sp.oo
        else None
    )

    same_both_sides = (
        res_plus is not None
        and res_minus is not None
        and res_plus[0] == res_minus[0]
        and sp.simplify(res_plus[1] - res_minus[1]) == 0
        and sp.simplify(res_plus[2] - res_minus[2]) == 0
    )

    if same_both_sides and res_plus is not None:
        kind_inf, m_val, p_val = res_plus
        rhs_line = sp.simplify(m_val * X_SYM + p_val)
        eq_tex = rf"y = {_tex(rhs_line)}"
        found.append(
            {
                "kind": kind_inf,
                "latex": eq_tex,
                "side": r"\pm\infty",
                "side_key": "both",
                "side_km": "ទាំងពីរខាង ±∞",
                "side_en": "at ±∞",
                "slope_latex": _tex(m_val),
                "intercept_latex": _tex(p_val),
            }
        )
        final_items.append(eq_tex)
        rec.detected_asymptotes.append((rhs_line, eq_tex, "both"))

        if kind_inf == "horizontal":
            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    latex=rf"\lim_{{x \to \pm\infty}} {fn}(x) = {_tex(p_val)}",
                )
            )
            steps.append(
                StudyStep(
                    connector_km="នោះ",
                    connector_en="Hence",
                    text_km="មានអាស៊ីមតូតដេក",
                    text_en="Horizontal asymptote",
                    latex=eq_tex,
                )
            )
        else:
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=rf"a = \lim_{{x \to \pm\infty}} \frac{{{fn}(x)}}{{x}} = {_tex(m_val)}, \quad b = \lim_{{x \to \pm\infty}} \left[{fn}(x) - \left({_tex(m_val * X_SYM)}\right)\right] = {_tex(p_val)}",
                )
            )
            steps.append(
                StudyStep(
                    connector_km="នោះ",
                    connector_en="Hence",
                    text_km="មានអាស៊ីមតូតទ្រេត",
                    text_en="Oblique asymptote",
                    latex=eq_tex,
                )
            )

        mf = _safe_float(m_val)
        pf = _safe_float(p_val)
        if mf is not None and pf is not None:
            ctx.add_asymptote(
                PlotLine(
                    kind="horizontal_asymptote" if kind_inf == "horizontal" else "oblique_asymptote",
                    label=eq_tex,
                    latex=eq_tex,
                    slope=mf,
                    intercept=pf,
                )
            )
    else:
        two_distinct_inf = res_plus is not None and res_minus is not None
        side_entries: list[tuple[str, str, str, Optional[tuple[Literal["horizontal", "oblique"], sp.Expr, sp.Expr]]]] = [
            ("+oo", r"+\infty", "+", res_plus),
            ("-oo", r"-\infty", "-", res_minus),
        ]
        for side_key, pt_tex, sub_sym, inf_res in side_entries:
            if inf_res is None:
                continue
            kind_inf, m_val, p_val = inf_res
            rhs_line = sp.simplify(m_val * X_SYM + p_val)
            eq_tex = rf"y = {_tex(rhs_line)}"
            side_unicode = side_key.replace("oo", "∞")
            side_km = f"ខាង {side_unicode}"
            side_en = f"at {side_unicode}"

            found.append(
                {
                    "kind": kind_inf,
                    "latex": eq_tex,
                    "side": pt_tex,
                    "side_key": side_key,
                    "side_km": side_km,
                    "side_en": side_en,
                    "slope_latex": _tex(m_val),
                    "intercept_latex": _tex(p_val),
                }
            )
            rec.detected_asymptotes.append((rhs_line, eq_tex, side_key))

            if two_distinct_inf:
                final_items.append(rf"{eq_tex} \;\text{{(ខាង }} {pt_tex}\text{{)}}")
            else:
                final_items.append(eq_tex)

            if kind_inf == "horizontal":
                steps.append(
                    StudyStep(
                        connector_km="ដោយ",
                        connector_en="Since",
                        latex=rf"\lim_{{x \to {pt_tex}}} {fn}(x) = {_tex(p_val)}",
                    )
                )
                steps.append(
                    StudyStep(
                        connector_km="នោះ",
                        connector_en="Hence",
                        text_km=f"មានអាស៊ីមតូតដេក ({side_km})",
                        text_en=f"Horizontal asymptote ({side_en})",
                        latex=eq_tex,
                    )
                )
            else:
                steps.append(
                    StudyStep(
                        connector_km="គេបាន",
                        connector_en="We get",
                        text_km=f"ចំពោះ x → {side_unicode}",
                        text_en=f"As x → {side_unicode}",
                        latex=rf"a_{{{sub_sym}}} = \lim_{{x \to {pt_tex}}} \frac{{{fn}(x)}}{{x}} = {_tex(m_val)}, \quad b_{{{sub_sym}}} = \lim_{{x \to {pt_tex}}} \left[{fn}(x) - \left({_tex(m_val * X_SYM)}\right)\right] = {_tex(p_val)}",
                    )
                )
                steps.append(
                    StudyStep(
                        connector_km="នោះ",
                        connector_en="Hence",
                        text_km=f"មានអាស៊ីមតូតទ្រេត ({side_km})",
                        text_en=f"Oblique asymptote ({side_en})",
                        latex=rf"{eq_tex} \quad (x \to {pt_tex})",
                    )
                )

            mf = _safe_float(m_val)
            pf = _safe_float(p_val)
            if mf is not None and pf is not None:
                ctx.add_asymptote(
                    PlotLine(
                        kind="horizontal_asymptote" if kind_inf == "horizontal" else "oblique_asymptote",
                        label=f"{eq_tex} ({side_unicode})" if two_distinct_inf else eq_tex,
                        latex=eq_tex,
                        slope=mf,
                        intercept=pf,
                    )
                )

    if not found:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"គ្មានចំណុចមិនកំណត់ដែលផ្តល់លីមីត ±∞ និងគ្មានលីមីតកំណត់ត្រង់ ±∞",
                text_en="There are no infinite poles and no finite horizontal or oblique limits at ±∞",
                latex="",
            )
        )
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"ក្រាប ({fn}) គ្មានអាស៊ីមតូតទេ។",
                text_en=f"The curve ({fn}) has no asymptotes.",
                latex="",
            )
        )
        final_tex = r"\emptyset"
    else:
        final_tex = r", \quad ".join(dict.fromkeys(final_items))
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                latex=final_tex,
            )
        )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"រកអាស៊ីមតូតនៃក្រាប ({fn})",
        summary_en=f"Find asymptotes of ({fn})",
        final_latex=final_tex,
        steps=steps,
        data={
            "asymptotes": found,
            "two_sided_distinct": (
                res_plus is not None
                and res_minus is not None
                and not same_both_sides
            ),
        },
    )


# ---------------------------------------------------------------------------
# 5. Relative Position (`relative_position`)
# ---------------------------------------------------------------------------

def handle_relative_position(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់សិក្សាទីតាំងធៀបទេ។",
            "Target function not found.",
        )

    fn = rec.name
    reference_expr_raw = task.params.get("reference_expr")
    line_latex = task.params.get("line_latex")
    compare_fn = task.params.get("compare_fn")
    raw_ref = (
        reference_expr_raw
        if isinstance(reference_expr_raw, str) and reference_expr_raw.strip()
        else (line_latex if isinstance(line_latex, str) and line_latex.strip() else None)
    )

    rhs_expr: Optional[sp.Expr] = None
    rhs_label = ""
    rhs_curve_name = ""

    if isinstance(compare_fn, str) and compare_fn.strip():
        other = ctx.get_fn(compare_fn.strip().lower())
        if other is None:
            return _unsupported_task(
                task,
                "រកមិនឃើញអនុគមន៍ទីពីរសម្រាប់ប្រៀបធៀបទេ។",
                f"Comparison function '{compare_fn}' is not defined.",
            )
        rhs_expr = other.expr
        rhs_label = f"{other.name}(x)"
        rhs_curve_name = f"({other.name})"
    elif raw_ref is not None:
        cleaned_ref = re.sub(r"^\([^)]{1,12}\)\s*:\s*", "", raw_ref.strip())
        try:
            # Prefer line parser when linear, fall back to general curve expression (e.g. parabola y = x^2/2)
            a_line, b_line, clean_line = safe_parse_line(cleaned_ref)
            rhs_expr = sp.simplify(a_line * X_SYM + b_line)
            rhs_label = _tex(rhs_expr)
            rhs_curve_name = f"({clean_line})"
        except SafeParseError:
            try:
                rhs_expr = safe_parse_expr(cleaned_ref, allow_x=True, strip_fn_lhs=True)
                rhs_label = _tex(rhs_expr)
                rhs_curve_name = f"(y = {rhs_label})"
            except SafeParseError as exc:
                return _unsupported_task(
                    task,
                    "សមីការបន្ទាត់ ឬក្រាបយោងសម្រាប់សិក្សាទីតាំងធៀបមិនត្រឹមត្រូវទេ។",
                    str(exc),
                )
    else:
        # Auto-detect oblique / horizontal asymptote when reference_expr is omitted
        if rec.detected_asymptotes:
            rhs_expr, asym_tex, _ = rec.detected_asymptotes[0]
            rhs_label = _tex(rhs_expr)
            rhs_curve_name = f"({asym_tex})"
        else:
            auto_res = (
                (_detect_inf_asymptote(rec.expr, sp.oo) if rec.domain.upper_bound is sp.oo else None)
                or (_detect_inf_asymptote(rec.expr, -sp.oo) if rec.domain.lower_bound == -sp.oo else None)
            )
            if auto_res is not None:
                _, m_a, p_a = auto_res
                rhs_expr = sp.simplify(m_a * X_SYM + p_a)
                rhs_label = _tex(rhs_expr)
                rhs_curve_name = f"(y = {rhs_label})"
                rec.detected_asymptotes.append((rhs_expr, f"y = {rhs_label}", "auto"))
            else:
                return _unsupported_task(
                    task,
                    "រកមិនឃើញអាស៊ីមតូតស្វ័យប្រវត្តិទេ សូមបញ្ចូលបន្ទាត់ ឬក្រាបយោងសម្រាប់សិក្សាទីតាំងធៀប។",
                    "No asymptote detected automatically; please provide a reference line or curve.",
                )

    raw_diff = rec.expr - rhs_expr
    diff_expr = (
        _format_separated_log_rational(raw_diff)
        if raw_diff.has(sp.log)
        else sp.simplify(sp.together(raw_diff))
    )
    roots, sign_intervals, complete = analyze_sign_on_domain(
        diff_expr,
        rec.domain,
        positive_exprs=ctx.positive_exprs,
    )
    if not complete or not sign_intervals:
        return _unsupported_task(
            task,
            "មិនអាចកំណត់សញ្ញានៃផលដកឱ្យបានពេញលេញទេ។",
            "Could not completely determine sign intervals of the difference.",
            status="needs_manual",
        )

    above_intervals: list[str] = []
    below_intervals: list[str] = []
    intersections: list[dict[str, Any]] = []

    for iv in sign_intervals:
        if iv.sign == 1:
            above_intervals.append(iv.interval_latex)
        elif iv.sign == -1:
            below_intervals.append(iv.interval_latex)

    for r in roots:
        yr = _simplify_nice(rec.expr.subs(X_SYM, r))
        rx_f = _safe_float(r)
        ry_f = _safe_float(yr)
        intersections.append(
            {
                "x_latex": _tex(r),
                "y_latex": _tex(yr),
            }
        )
        if rx_f is not None and ry_f is not None:
            ctx.add_marker(
                PlotMarker(
                    kind="intersection",
                    label=f"({_tex(r)}, {_tex(yr)})",
                    x=rx_f,
                    y=ry_f,
                    x_latex=_tex(r),
                    y_latex=_tex(yr),
                )
            )

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"d(x) = {fn}(x) - \left({rhs_label}\right) = {_tex(diff_expr)}",
        )
    ]

    if roots:
        roots_tex = r" \text{ ឬ } ".join(rf"x = {_tex(r)}" for r in roots)
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"d(x) = 0 \iff {roots_tex}",
            )
        )
    else:
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                text_km="ផលដកមិនស្មើសូន្យលើដែនកំណត់",
                text_en="The difference never vanishes on the domain",
                latex=r"d(x) \neq 0",
            )
        )

    conclusion_parts: list[str] = []
    if above_intervals:
        above_tex = r" \cup ".join(above_intervals)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបានក្រាប ({fn}) នៅខាងលើ {rhs_curve_name} ។",
                text_en=f"Curve ({fn}) lies above {rhs_curve_name}.",
                latex=rf"x \in {above_tex}",
            )
        )
        conclusion_parts.append(rf"\text{{នៅខាងលើ: }} {above_tex}")

    if below_intervals:
        below_tex = r" \cup ".join(below_intervals)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបានក្រាប ({fn}) នៅខាងក្រោម {rhs_curve_name} ។",
                text_en=f"Curve ({fn}) lies below {rhs_curve_name}.",
                latex=rf"x \in {below_tex}",
            )
        )
        conclusion_parts.append(rf"\text{{នៅខាងក្រោម: }} {below_tex}")

    if intersections:
        inter_tex = ", \\; ".join(
            rf"\left({_pt['x_latex']}, {_pt['y_latex']}\right)" for _pt in intersections
        )
        steps.append(
            StudyStep(
                connector_km="នោះ",
                connector_en="Thus",
                text_km=f"ក្រាប ({fn}) កាត់ {rhs_curve_name} ត្រង់ចំណុច",
                text_en=f"Curve ({fn}) intersects {rhs_curve_name} at",
                latex=inter_tex,
            )
        )
        conclusion_parts.append(rf"\text{{កាត់: }} {inter_tex}")

    final_tex = r", \quad ".join(conclusion_parts)
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"សិក្សាទីតាំងធៀបនៃក្រាប ({fn})",
        summary_en=f"Relative position of ({fn}) vs {rhs_curve_name}",
        final_latex=final_tex,
        steps=steps,
        data={
            "reference_latex": rhs_label,
            "diff_latex": _tex(diff_expr),
            "above_intervals": above_intervals,
            "below_intervals": below_intervals,
            "intersections": intersections,
        },
    )


# ---------------------------------------------------------------------------
# 6. Derivative & Verification (`derivative_verify`)
# ---------------------------------------------------------------------------

def handle_derivative_verify(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់គណនាដេរីវេទេ។",
            "Target function not found.",
        )

    fn = rec.name
    deriv = ctx.get_derivative(task.target_fn)
    target_fn_ref = task.params.get("target_fn_ref")
    target_latex = task.params.get("target_latex")

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}",
        )
    ]

    # Case 1: Prove f'(x) = g(x) (2-function chain)
    if isinstance(target_fn_ref, str) and target_fn_ref in ("f", "g"):
        ref_rec = ctx.get_fn(target_fn_ref)  # type: ignore[arg-type]
        if ref_rec is None:
            return _unsupported_task(
                task,
                "រកមិនឃើញអនុគមន៍ជំនួយសម្រាប់ផ្ទៀងផ្ទាត់ដេរីវេទេ។",
                f"Reference function '{target_fn_ref}' not found.",
            )
        if not expressions_equivalent(deriv, ref_rec.expr, excluded_points=rec.domain.excluded_points):
            return _unsupported_task(
                task,
                "ដេរីវេមិនស្មើនឹងអនុគមន៍ជំនួយទេ។",
                f"Computed {fn}'(x) does not equal {ref_rec.name}(x).",
            )
        ctx.link_derivative_to_fn(task.target_fn, ref_rec.name)
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}'(x) = {_tex(deriv)} = {ref_rec.name}(x)",
            )
        )
        if ref_rec.proven_sign in (1, -1):
            sign_op = ">" if ref_rec.proven_sign == 1 else "<"
            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    latex=rf"{ref_rec.name}(x) {sign_op} 0 \Rightarrow {fn}'(x) {sign_op} 0",
                )
            )
        final_tex = rf"{fn}'(x) = {ref_rec.name}(x)"
        steps.append(StudyStep(connector_km="ដូចនេះ", connector_en="Therefore", latex=final_tex))
        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=task.target_fn,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=f"បង្ហាញថា {fn}'(x) = {ref_rec.name}(x)",
            summary_en=f"Verify {fn}'(x) = {ref_rec.name}(x)",
            final_latex=final_tex,
            steps=steps,
            data={
                "derivative_latex": _tex(deriv),
                "linked_fn": ref_rec.name,
                "linked_sign": ref_rec.proven_sign,
            },
        )

    # Case 2: Verify f'(x) == target_latex
    if isinstance(target_latex, str) and target_latex.strip():
        try:
            target_expr = safe_parse_expr(target_latex, allow_x=True, strip_fn_lhs=True)
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "មិនអាចបកប្រែកន្សោមដេរីវេគោលដៅបានទេ។",
                str(exc),
            )
        if not expressions_equivalent(deriv, target_expr, excluded_points=rec.domain.excluded_points):
            return _unsupported_task(
                task,
                "ដេរីវេដែលបានគណនាមិនស្មើនឹងកន្សោមគោលដៅទេ។",
                "Computed derivative does not match the target expression.",
            )
        final_tex = rf"{fn}'(x) = {_tex(target_expr)}"
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}'(x) = {_tex(deriv)} = {_tex(target_expr)}",
            )
        )
        steps.append(StudyStep(connector_km="ដូចនេះ", connector_en="Therefore", latex=final_tex))
        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=task.target_fn,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=f"គណនា និងបង្ហាញដេរីវេ {fn}'(x)",
            summary_en=f"Compute and verify {fn}'(x)",
            final_latex=final_tex,
            steps=steps,
            data={"derivative_latex": _tex(target_expr)},
        )

    # Case 3: Compute derivative directly
    final_tex = rf"{fn}'(x) = {_tex(deriv)}"
    steps.append(StudyStep(connector_km="គេបាន", connector_en="We get", latex=final_tex))
    steps.append(StudyStep(connector_km="ដូចនេះ", connector_en="Therefore", latex=final_tex))
    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"គណនាដេរីវេនៃអនុគមន៍ {fn}",
        summary_en=f"Compute derivative of {fn}",
        final_latex=final_tex,
        steps=steps,
        data={"derivative_latex": _tex(deriv)},
    )


# ---------------------------------------------------------------------------
# 7. Variation Table (`variation_table`)
# ---------------------------------------------------------------------------

def handle_variation_table(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់សង់តារាងអថេរភាពទេ។",
            "Target function not found.",
        )

    fn = rec.name
    skip_endpoints = bool(task.params.get("skip_endpoint_limits", False))
    deriv = ctx.get_derivative(task.target_fn)

    # Reuse proven sign from linked auxiliary function (e.g., f'(x) = g(x) > 0) or global sign proof
    known_sign: Optional[Literal[1, -1]] = None
    linked_source_name: Optional[str] = None
    if rec.deriv_linked_fn is not None:
        linked_rec = ctx.get_fn(rec.deriv_linked_fn)
        if linked_rec is not None and linked_rec.proven_sign in (1, -1):
            known_sign = linked_rec.proven_sign
            linked_source_name = linked_rec.name

    if known_sign is None:
        known_sign = prove_global_sign(deriv, positive_exprs=ctx.positive_exprs)

    roots, sign_intervals, complete = analyze_sign_on_domain(
        deriv,
        rec.domain,
        positive_exprs=ctx.positive_exprs,
        known_global_sign=known_sign,
    )
    if not complete or not sign_intervals:
        return _unsupported_task(
            task,
            "មិនអាចសិក្សាសញ្ញាដេរីវេឱ្យបានពេញលេញសម្រាប់តារាងអថេរភាពទេ។",
            "Could not completely determine derivative signs for variation table.",
            status="needs_manual",
        )

    # Build ordered x_nodes: endpoints + roots + excluded points
    excl_floats = {_safe_float(p) for p in rec.domain.excluded_points if _safe_float(p) is not None}
    root_floats = {_safe_float(p) for p in roots if _safe_float(p) is not None}

    raw_nodes: list[sp.Expr] = [rec.domain.lower_bound]
    interior_pts: list[tuple[float, sp.Expr]] = []
    for r in roots:
        rf = _safe_float(r)
        if rf is not None:
            interior_pts.append((rf, r))
    for ex in rec.domain.excluded_points:
        ef = _safe_float(ex)
        if ef is not None:
            interior_pts.append((ef, ex))
    interior_pts.sort(key=lambda item: item[0])
    raw_nodes.extend(pt for _, pt in interior_pts)
    raw_nodes.append(rec.domain.upper_bound)

    x_nodes: list[VariationNode] = []
    f_values_flat: list[str] = []

    for idx, node_x in enumerate(raw_nodes):
        is_endpoint = idx == 0 or idx == len(raw_nodes) - 1
        nf = _safe_float(node_x)
        is_excl = nf is not None and any(abs(nf - ex) < 1e-8 for ex in excl_floats)
        is_root = nf is not None and any(abs(nf - rt) < 1e-8 for rt in root_floats)

        if is_endpoint:
            if skip_endpoints:
                f_val_tex = ""
            else:
                d_str = "+" if idx == 0 else "-"
                lim_v = _compute_limit_safe(rec.expr, node_x, d_str)
                f_val_tex = _fmt_limit_val(lim_v) if lim_v is not None else ""
            x_nodes.append(
                VariationNode(
                    x_latex=_fmt_x_node(node_x),
                    is_asymptote=False,
                    is_endpoint=True,
                    deriv_mark="",
                    f_value_latex=f_val_tex or None,
                )
            )
            if f_val_tex:
                f_values_flat.append(f_val_tex)
        elif is_excl:
            lim_l = _compute_limit_safe(rec.expr, node_x, "-")
            lim_r = _compute_limit_safe(rec.expr, node_x, "+")
            fl_tex = _fmt_limit_val(lim_l) if lim_l is not None else ""
            fr_tex = _fmt_limit_val(lim_r) if lim_r is not None else ""
            x_nodes.append(
                VariationNode(
                    x_latex=_fmt_x_node(node_x),
                    is_asymptote=True,
                    is_endpoint=False,
                    deriv_mark="||",
                    f_left_latex=fl_tex or None,
                    f_right_latex=fr_tex or None,
                )
            )
            f_values_flat.append(f"{fl_tex} || {fr_tex}".strip())
        else:
            y_exact = _simplify_nice(rec.expr.subs(X_SYM, node_x))
            y_tex = _tex(y_exact)
            x_nodes.append(
                VariationNode(
                    x_latex=_fmt_x_node(node_x),
                    is_asymptote=False,
                    is_endpoint=False,
                    deriv_mark="0" if is_root else "",
                    f_value_latex=y_tex,
                )
            )
            f_values_flat.append(y_tex)

    # Intervals, signs, directions, and extrema
    v_intervals: list[VariationInterval] = []
    deriv_signs: list[str] = []
    directions: list[str] = []
    extrema: list[ExtremumPoint] = []

    for iv in sign_intervals:
        if iv.sign == 1:
            sign_ch: Literal["+", "-", "0"] = "+"
            dir_ch: Literal["up", "down", "const"] = "up"
            mono_km, mono_en = "កើន", "increasing"
        elif iv.sign == -1:
            sign_ch = "-"
            dir_ch = "down"
            mono_km, mono_en = "ចុះ", "decreasing"
        else:
            sign_ch = "0"
            dir_ch = "const"
            mono_km, mono_en = "ថេរ", "constant"

        deriv_signs.append(sign_ch)
        directions.append(dir_ch)
        v_intervals.append(
            VariationInterval(
                interval_latex=iv.interval_latex,
                deriv_sign=sign_ch,
                direction=dir_ch,
                monotone_km=mono_km,
                monotone_en=mono_en,
            )
        )

    # Detect local extrema at sign changes around non-excluded interior roots
    for i in range(len(sign_intervals) - 1):
        left_iv = sign_intervals[i]
        right_iv = sign_intervals[i + 1]
        cut_x = left_iv.right
        cf = _safe_float(cut_x)
        if cf is None or any(abs(cf - ex) < 1e-8 for ex in excl_floats):
            continue
        if left_iv.sign == -1 and right_iv.sign == 1:
            kind_ex: Literal["min", "max"] = "min"
            lbl_km, lbl_en = "អប្បបរមា", "Local minimum"
        elif left_iv.sign == 1 and right_iv.sign == -1:
            kind_ex = "max"
            lbl_km, lbl_en = "អតិបរមា", "Local maximum"
        else:
            continue

        y_exact = _simplify_nice(rec.expr.subs(X_SYM, cut_x))
        y_approx, _ = ctx.evaluate_approx(y_exact)
        extrema.append(
            ExtremumPoint(
                kind=kind_ex,
                x_latex=_tex(cut_x),
                y_latex=_tex(y_exact),
                y_approx=y_approx,
                label_km=lbl_km,
                label_en=lbl_en,
            )
        )
        yf = _safe_float(y_exact)
        if yf is not None:
            ctx.add_marker(
                PlotMarker(
                    kind="extremum",
                    label=f"({_tex(cut_x)}, {_tex(y_exact)})",
                    x=cf,
                    y=yf,
                    x_latex=_tex(cut_x),
                    y_latex=_tex(y_exact),
                )
            )

    # Deduce & carry forward global sign of `fn` when single global extremum proves > 0 or < 0
    deduced_sign: Optional[Literal[1, -1]] = None
    if (
        rec.domain.lower_bound == -sp.oo
        and rec.domain.upper_bound is sp.oo
        and not rec.domain.excluded_points
        and len(extrema) == 1
        and len(sign_intervals) == 2
    ):
        ex0 = extrema[0]
        if ex0.kind == "min" and ex0.y_approx is not None and ex0.y_approx > 0:
            deduced_sign = 1
            ctx.record_proven_sign(task.target_fn, 1)
        elif ex0.kind == "max" and ex0.y_approx is not None and ex0.y_approx < 0:
            deduced_sign = -1
            ctx.record_proven_sign(task.target_fn, -1)

    # Build concise MoEYS steps
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}'(x) = {_tex(deriv)}",
        )
    ]

    if linked_source_name and known_sign in (1, -1):
        op = ">" if known_sign == 1 else "<"
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                latex=rf"{fn}'(x) = {linked_source_name}(x) {op} 0, \quad \forall x \in D_{{{fn}}}",
            )
        )
    elif known_sign in (1, -1):
        op = ">" if known_sign == 1 else "<"
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                latex=rf"{fn}'(x) {op} 0, \quad \forall x \in D_{{{fn}}}",
            )
        )
    elif roots:
        roots_tex = r" \text{ ឬ } ".join(rf"x = {_tex(r)}" for r in roots)
        steps.append(
            StudyStep(
                connector_km="បើ",
                connector_en="If",
                text_km="នោះ",
                text_en="then",
                latex=rf"{fn}'(x) = 0 \iff {roots_tex}",
            )
        )

    inc_ivs = [iv.interval_latex for iv in v_intervals if iv.direction == "up"]
    dec_ivs = [iv.interval_latex for iv in v_intervals if iv.direction == "down"]
    summary_parts: list[str] = []

    if inc_ivs:
        inc_tex = r", \; ".join(inc_ivs)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបានអនុគមន៍ {fn} កើន ។",
                text_en=f"Function {fn} is increasing.",
                latex=rf"x \in {inc_tex}",
            )
        )
        summary_parts.append(rf"\text{{កើន: }} {inc_tex}")

    if dec_ivs:
        dec_tex = r", \; ".join(dec_ivs)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបានអនុគមន៍ {fn} ចុះ ។",
                text_en=f"Function {fn} is decreasing.",
                latex=rf"x \in {dec_tex}",
            )
        )
        summary_parts.append(rf"\text{{ចុះ: }} {dec_tex}")

    if deduced_sign in (1, -1):
        op = ">" if deduced_sign == 1 else "<"
        steps.append(
            StudyStep(
                connector_km="នោះ",
                connector_en="Therefore",
                latex=rf"{fn}(x) {op} 0, \quad \forall x \in \mathbb{{R}}",
            )
        )

    vt = VariationTableData(
        fn_name=fn,
        domain_latex=rec.domain.domain_latex,
        x_nodes=x_nodes,
        intervals=v_intervals,
        deriv_signs=deriv_signs,
        f_values=f_values_flat,
        directions=directions,
        extrema=extrema,
        skip_endpoint_limits=skip_endpoints,
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"សិក្សាអថេរភាពនៃ {fn} លើដែនកំណត់",
        summary_en=f"Study variation of {fn} on its domain",
        final_latex=r", \quad ".join(summary_parts),
        steps=steps,
        variation_table=vt,
        data={
            "roots_latex": [_tex(r) for r in roots],
            "deduced_global_sign": deduced_sign,
        },
    )


# ---------------------------------------------------------------------------
# 8. Tangent Line (`tangent_line`)
# ---------------------------------------------------------------------------

def handle_tangent_line(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់រកបន្ទាត់ប៉ះទេ។",
            "Target function not found.",
        )

    fn = rec.name
    deriv = ctx.get_derivative(task.target_fn)
    mode = str(task.params.get("mode", "")).strip()
    if not mode:
        mode = "at_x" if "x0" in task.params else "parallel_to"

    excl_floats = [_safe_float(p) for p in rec.domain.excluded_points if _safe_float(p) is not None]
    tangency_xs: list[sp.Expr] = []
    target_slope: Optional[sp.Expr] = None
    steps: list[StudyStep] = []

    if mode == "at_x":
        if "x0" not in task.params:
            return _unsupported_task(
                task,
                "ខ្វះអាប់ស៊ីសចំណុចប៉ះ។",
                "Missing x0 for tangent line at a point.",
            )
        try:
            x0 = safe_parse_number(task.params["x0"])
        except SafeParseError as exc:
            return _unsupported_task(task, "តម្លៃអាប់ស៊ីសមិនត្រឹមត្រូវទេ។", str(exc))
        if not _is_x_in_domain(x0, rec.domain):
            return _unsupported_task(
                task,
                f"ចំណុច x₀ = {_tex(x0)} មិនស្ថិតក្នុងដែនកំណត់នៃអនុគមន៍ ({fn}) ទេ។",
                f"Point x0 = {_tex(x0)} is outside the domain of ({fn}).",
            )
        tangency_xs = [x0]
        steps.append(
            StudyStep(
                connector_km="តាមរូបមន្ត",
                connector_en="By formula",
                latex=rf"(T): y = {fn}'(x_0)(x - x_0) + {fn}(x_0)",
            )
        )
    elif mode == "horizontal":
        target_slope = sp.Integer(0)
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km="បន្ទាត់ប៉ះដេកត្រង់ចំណុចដែលដេរីវេស្មើសូន្យ",
                text_en="Horizontal tangent occurs where the derivative vanishes",
                latex=rf"{fn}'(x_0) = 0",
            )
        )
        roots, _, complete = analyze_sign_on_domain(
            deriv,
            rec.domain,
            positive_exprs=ctx.positive_exprs,
        )
        valid_roots = [r for r in roots if _is_x_in_domain(r, rec.domain)]
        if not valid_roots:
            if complete:
                steps.append(
                    StudyStep(
                        connector_km="ដូចនេះ",
                        connector_en="Therefore",
                        text_km=f"ក្រាប ({fn}) គ្មានបន្ទាត់ប៉ះដេកទេ។",
                        text_en=f"The curve ({fn}) has no horizontal tangent.",
                        latex="",
                    )
                )
                return StudyTaskResult(
                    id=task.id,
                    label=task.label,
                    target_fn=task.target_fn,
                    type=task.type,
                    status="solved",
                    verified=True,
                    summary_km=f"រកបន្ទាត់ប៉ះដេកនៃក្រាប ({fn})",
                    summary_en=f"Find horizontal tangent(s) of ({fn})",
                    final_latex=r"\emptyset",
                    steps=steps,
                    data={"tangents": []},
                )
            return _unsupported_task(
                task,
                "មិនអាចដោះស្រាយរកចំណុចប៉ះដេកបានដោយស្វ័យប្រវត្តិទេ។",
                "Could not solve for horizontal tangency point(s) automatically.",
            )
        tangency_xs = valid_roots
        roots_tex = r" \text{ ឬ } ".join(rf"x_0 = {_tex(r)}" for r in tangency_xs)
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{_tex(deriv)} = 0 \iff {roots_tex}",
            )
        )
    elif mode == "parallel_to":
        if "slope" in task.params and task.params["slope"] is not None:
            try:
                target_slope = safe_parse_number(task.params["slope"])
            except SafeParseError as exc:
                return _unsupported_task(task, "មេគុណប្រាប់ទិសមិនត្រឹមត្រូវទេ។", str(exc))
        elif "line_latex" in task.params and isinstance(task.params["line_latex"], str):
            try:
                target_slope, _, _ = safe_parse_line(task.params["line_latex"])
            except SafeParseError as exc:
                return _unsupported_task(task, "សមីការបន្ទាត់ស្របមិនត្រឹមត្រូវទេ។", str(exc))
        else:
            return _unsupported_task(
                task,
                "ខ្វះមេគុណប្រាប់ទិស ឬសមីការបន្ទាត់ស្រប។",
                "Missing slope or line_latex for parallel tangent mode.",
            )

        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km="បន្ទាត់ប៉ះស្របនឹងបន្ទាត់ដែលមានមេគុណប្រាប់ទិស",
                text_en="Tangent is parallel to line with slope",
                latex=rf"{fn}'(x_A) = {_tex(target_slope)}",
            )
        )
        roots, complete = find_real_roots(deriv - target_slope, positive_exprs=ctx.positive_exprs)
        valid_roots = [r for r in roots if _is_x_in_domain(r, rec.domain)]
        if not valid_roots:
            return _unsupported_task(
                task,
                "គ្មានចំណុចប៉ះដែលមានមេគុណប្រាប់ទិសនេះទេ។" if complete else "មិនអាចដោះស្រាយរកចំណុចប៉ះបានដោយស្វ័យប្រវត្តិទេ។",
                "No tangency point found with the requested slope.",
            )
        tangency_xs = valid_roots
        roots_tex = r" \text{ ឬ } ".join(rf"x_A = {_tex(r)}" for r in tangency_xs)
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{_tex(deriv)} = {_tex(target_slope)} \iff {roots_tex}",
            )
        )
    else:
        return _unsupported_task(
            task,
            "របៀបរកបន្ទាត់ប៉ះមិនត្រឹមត្រូវទេ។",
            f"Unsupported tangent_line mode '{mode}'.",
        )

    tangent_records: list[dict[str, Any]] = []
    final_eqs: list[str] = []
    multi = len(tangency_xs) > 1

    for idx, x_a in enumerate(tangency_xs):
        y_a = _simplify_nice(rec.expr.subs(X_SYM, x_a))
        slope_val = sp.simplify(deriv.subs(X_SYM, x_a)) if target_slope is None else target_slope

        if not _is_finite_real_expr(y_a):
            return _unsupported_task(
                task,
                f"អនុគមន៍មិនកំណត់ត្រង់ x₀ = {_tex(x_a)} ទេ។",
                f"Function is undefined at x0 = {_tex(x_a)}.",
            )
        if not _is_finite_real_expr(slope_val):
            return _unsupported_task(
                task,
                f"ដេរីវេមិនកំណត់ត្រង់ x₀ = {_tex(x_a)} ទេ ដូច្នេះគ្មានបន្ទាត់ប៉ះរាង y = f'(x₀)(x - x₀) + f(x₀) ឡើយ។",
                f"Derivative is undefined at x0 = {_tex(x_a)}, so no finite-slope tangent line exists.",
            )

        is_horizontal = sp.simplify(slope_val) == 0
        intercept_val = _simplify_nice(y_a - slope_val * x_a)
        rhs_tan = sp.simplify(slope_val * X_SYM + intercept_val)
        t_lbl = f"T_{{{idx + 1}}}" if multi else "T"
        pt_lbl = f"A_{{{idx + 1}}}" if multi else "A"
        tan_tex = rf"({t_lbl}): y = {_tex(rhs_tan)}"
        ps_tex = _format_point_slope_latex(slope_val, x_a, y_a, rhs_tan)

        y_approx, _ = ctx.evaluate_approx(y_a)
        b_approx, _ = ctx.evaluate_approx(intercept_val)

        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{pt_lbl}\left({_tex(x_a)}, {_tex(y_a)}\right), \quad {fn}'({_tex(x_a)}) = {_tex(slope_val)}",
            )
        )
        steps.append(
            StudyStep(
                connector_km="នោះ",
                connector_en="Hence",
                text_km="បន្ទាត់ប៉ះដេក" if is_horizontal else "",
                text_en="Horizontal tangent" if is_horizontal else "",
                latex=rf"({t_lbl}): {ps_tex}",
            )
        )
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                latex=tan_tex,
            )
        )

        final_eqs.append(tan_tex)
        tangent_records.append(
            {
                "x_latex": _tex(x_a),
                "y_latex": _tex(y_a),
                "y_approx": y_approx,
                "slope_latex": _tex(slope_val),
                "intercept_latex": _tex(intercept_val),
                "intercept_approx": b_approx,
                "equation_latex": tan_tex,
                "is_horizontal": is_horizontal,
            }
        )

        # Add to plot artifacts
        mf = _safe_float(slope_val)
        bf = _safe_float(intercept_val)
        xaf = _safe_float(x_a)
        yaf = _safe_float(y_a)
        if mf is not None and bf is not None:
            ctx.add_tangent(
                PlotLine(
                    kind="tangent",
                    label=tan_tex,
                    latex=tan_tex,
                    slope=mf,
                    intercept=bf,
                )
            )
        if xaf is not None and yaf is not None:
            ctx.add_marker(
                PlotMarker(
                    kind="tangent_point",
                    label=f"{pt_lbl}({_tex(x_a)}, {_tex(y_a)})",
                    x=xaf,
                    y=yaf,
                    x_latex=_tex(x_a),
                    y_latex=_tex(y_a),
                )
            )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"រកសមីការបន្ទាត់ប៉ះនៃក្រាប ({fn})",
        summary_en=f"Find tangent line of ({fn})",
        final_latex=r", \quad ".join(final_eqs),
        steps=steps,
        data={"tangents": tangent_records},
    )


# ---------------------------------------------------------------------------
# 9. Intermediate Value Theorem Root Check (`ivt_root`)
# ---------------------------------------------------------------------------

def handle_ivt_root(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់ផ្ទៀងផ្ទាត់ឫសទេ។",
            "Target function not found.",
        )

    if "a" not in task.params or "b" not in task.params:
        return _unsupported_task(
            task,
            "ខ្វះចន្លោះបិទសម្រាប់ផ្ទៀងផ្ទាត់ទ្រឹស្តីបទតម្លៃកណ្តាល។",
            "Missing interval endpoints a and b for IVT check.",
        )

    try:
        a = safe_parse_number(task.params["a"])
        b = safe_parse_number(task.params["b"])
    except SafeParseError as exc:
        return _unsupported_task(task, "ចុងចន្លោះមិនត្រឹមត្រូវទេ។", str(exc))

    af = _safe_float(a)
    bf = _safe_float(b)
    if af is None or bf is None or af >= bf:
        return _unsupported_task(
            task,
            "ចន្លោះមិនត្រឹមត្រូវទេ ត្រូវតែមានចុងឆ្វេងតូចជាងចុងស្តាំ។",
            "Invalid interval: endpoint a must be strictly less than b.",
        )

    fn = rec.name
    require_unique = bool(task.params.get("require_unique", True))

    # 1. Check continuity on [a, b]: no excluded points inside [a, b] and within domain bounds
    lo_val = _safe_float(rec.domain.lower_bound)
    hi_val = _safe_float(rec.domain.upper_bound)
    lo_f = -math.inf if rec.domain.lower_bound == -sp.oo or lo_val is None else lo_val
    hi_f = math.inf if rec.domain.upper_bound is sp.oo or hi_val is None else hi_val
    if af < lo_f - 1e-9 or bf > hi_f + 1e-9:
        return _unsupported_task(
            task,
            "អនុគមន៍មិនជាប់លើចន្លោះបិទនេះទេ ព្រោះនៅក្រៅដែនកំណត់។",
            "Function is not defined across the entire interval [a, b].",
        )
    for ex in rec.domain.excluded_points:
        ef = _safe_float(ex)
        if ef is not None and af - 1e-9 <= ef <= bf + 1e-9:
            return _unsupported_task(
                task,
                "អនុគមន៍មិនជាប់លើចន្លោះបិទនេះទេ ព្រោះមានចំណុចមិនកំណត់នៅខាងក្នុង។",
                "Function has a discontinuity inside [a, b].",
            )

    # 2. Evaluate f(a) and f(b)
    fa = _simplify_nice(rec.expr.subs(X_SYM, a))
    fb = _simplify_nice(rec.expr.subs(X_SYM, b))
    fa_num = _safe_float(fa)
    fb_num = _safe_float(fb)
    if fa_num is None or fb_num is None:
        return _unsupported_task(
            task,
            "មិនអាចគណនាតម្លៃអនុគមន៍ត្រង់ចុងចន្លោះបានទេ។",
            "Could not evaluate function at interval endpoints.",
        )

    fa_approx, _ = ctx.evaluate_approx(fa)
    fb_approx, _ = ctx.evaluate_approx(fb)

    if fa_num * fb_num >= 0:
        return _unsupported_task(
            task,
            "លក្ខខណ្ឌទ្រឹស្តីបទតម្លៃកណ្តាលមិនពិតទេ ព្រោះផលគុណតម្លៃចុងទាំងពីរមិនអវិជ្ជមាន។",
            "IVT sign-change condition fails because f(a) * f(b) >= 0.",
        )

    # 3. Check strict monotonicity on [a, b] when uniqueness is requested
    monotone_km = ""
    monotone_en = ""
    is_strictly_monotone = False
    deriv = ctx.get_derivative(task.target_fn)

    known_sign: Optional[Literal[1, -1]] = None
    if rec.deriv_linked_fn is not None:
        linked = ctx.get_fn(rec.deriv_linked_fn)
        if linked is not None and linked.proven_sign in (1, -1):
            known_sign = linked.proven_sign
    if known_sign is None:
        known_sign = prove_global_sign(deriv, positive_exprs=ctx.positive_exprs)

    if known_sign == 1:
        is_strictly_monotone = True
        monotone_km, monotone_en = "កើនដាច់ខាត", "strictly increasing"
    elif known_sign == -1:
        is_strictly_monotone = True
        monotone_km, monotone_en = "ចុះដាច់ខាត", "strictly decreasing"
    else:
        d_roots, d_complete = find_real_roots(deriv, positive_exprs=ctx.positive_exprs)
        if d_complete and not any(
            (rf := _safe_float(r)) is not None and af < rf < bf for r in d_roots
        ):
            mid_val = _safe_float(deriv.subs(X_SYM, 0.5 * (af + bf)))
            if mid_val is not None and abs(mid_val) > 1e-12:
                is_strictly_monotone = True
                if mid_val > 0:
                    monotone_km, monotone_en = "កើនដាច់ខាត", "strictly increasing"
                else:
                    monotone_km, monotone_en = "ចុះដាច់ខាត", "strictly decreasing"

    if require_unique and not is_strictly_monotone:
        return _unsupported_task(
            task,
            "មិនអាចបញ្ជាក់ភាពតែមួយគត់នៃឫសបានទេ ព្រោះអនុគមន៍មិនឯកសណ្ឋានដាច់ខាតលើចន្លោះនេះ។",
            "Could not verify strict monotonicity on [a, b] for root uniqueness.",
        )

    # Approximate root via safe bisection (purely for plot marker & approx metadata)
    lo_b, hi_b = af, bf
    f_lo = fa_num
    for _ in range(40):
        mid = 0.5 * (lo_b + hi_b)
        fm = _safe_float(rec.expr.subs(X_SYM, mid))
        if fm is None:
            break
        if abs(fm) < 1e-12:
            lo_b = hi_b = mid
            break
        if f_lo * fm < 0:
            hi_b = mid
        else:
            lo_b = mid
            f_lo = fm
    root_approx = round(0.5 * (lo_b + hi_b), 4)
    ctx.add_marker(
        PlotMarker(
            kind="root",
            label=rf"\alpha \approx {root_approx}",
            x=root_approx,
            y=0.0,
            x_latex=rf"\approx {root_approx}",
            y_latex="0",
        )
    )

    closed_int = format_interval_latex(a, b, False, False)
    open_int = format_interval_latex(a, b, True, True)
    fa_disp = rf"{fn}({_tex(a)}) = {_tex(fa)}" + (rf" \approx {fa_approx}" if fa_approx is not None and not fa.is_Rational else "")
    fb_disp = rf"{fn}({_tex(b)}) = {_tex(fb)}" + (rf" \approx {fb_approx}" if fb_approx is not None and not fb.is_Rational else "")

    steps = [
        StudyStep(
            connector_km="ដោយ",
            connector_en="Since",
            text_km=(
                f"អនុគមន៍ {fn} ជាប់ និង{monotone_km}លើ"
                if is_strictly_monotone
                else f"អនុគមន៍ {fn} ជាប់លើ"
            ),
            text_en=(
                f"Function {fn} is continuous and {monotone_en} on"
                if is_strictly_monotone
                else f"Function {fn} is continuous on"
            ),
            latex=closed_int,
        ),
        StudyStep(
            connector_km="គេបាន",
            connector_en="We get",
            latex=rf"{fa_disp}, \quad {fb_disp}",
        ),
        StudyStep(
            connector_km="នោះ",
            connector_en="Hence",
            latex=rf"{fn}({_tex(a)}) \cdot {fn}({_tex(b)}) < 0",
        ),
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            text_km=(
                "សមីការមានឫសតែមួយគត់ក្នុង"
                if require_unique
                else "សមីការមានឫសយ៉ាងតិចមួយក្នុង"
            ),
            text_en=(
                "The equation has a unique root in"
                if require_unique
                else "The equation has at least one root in"
            ),
            latex=rf"\exists!\, \alpha \in {open_int} : {fn}(\alpha) = 0"
            if require_unique
            else rf"\exists\, \alpha \in {open_int} : {fn}(\alpha) = 0",
        ),
    ]

    final_tex = (
        rf"\exists!\, \alpha \in {open_int}, \; {fn}(\alpha) = 0"
        if require_unique
        else rf"\exists\, \alpha \in {open_int}, \; {fn}(\alpha) = 0"
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"បង្ហាញអត្ថិភាពឫសនៃ {fn}(x) = 0",
        summary_en=f"Verify root of {fn}(x) = 0 (IVT)",
        final_latex=final_tex,
        steps=steps,
        data={
            "fa_latex": _tex(fa),
            "fb_latex": _tex(fb),
            "fa_approx": fa_approx,
            "fb_approx": fb_approx,
            "unique": is_strictly_monotone,
            "root_approx": root_approx,
        },
    )


# ---------------------------------------------------------------------------
# 10. Evaluate Points (`evaluate_points`)
# ---------------------------------------------------------------------------

def handle_evaluate_points(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់គណនាតម្លៃទេ។",
            "Target function not found.",
        )

    raw_points = task.params.get("points")
    if not isinstance(raw_points, list) or not raw_points or len(raw_points) > 12:
        return _unsupported_task(
            task,
            "សូមបញ្ចូលបញ្ជីចំណុចចាប់ពី ១ ដល់ ១២ ចំណុច។",
            "Provide between 1 and 12 points to evaluate.",
        )

    fn = rec.name
    excl_floats = [_safe_float(p) for p in rec.domain.excluded_points if _safe_float(p) is not None]
    evaluated: list[dict[str, Any]] = []
    steps: list[StudyStep] = []
    final_parts: list[str] = []

    for raw_p in raw_points:
        try:
            x_pt = safe_parse_number(raw_p)
        except SafeParseError as exc:
            return _unsupported_task(task, "តម្លៃចំណុចមិនត្រឹមត្រូវទេ។", str(exc))

        xf = _safe_float(x_pt)
        if xf is None or any(abs(xf - ex) < 1e-8 for ex in excl_floats):
            return _unsupported_task(
                task,
                "ចំណុចដែលបានស្នើសុំមិនស្ថិតក្នុងដែនកំណត់ទេ។",
                f"Point {raw_p} is excluded from the domain.",
            )

        y_exact = _simplify_nice(rec.expr.subs(X_SYM, x_pt))
        y_approx, used_hint = ctx.evaluate_approx(y_exact)
        yf = _safe_float(y_exact)
        if yf is None:
            return _unsupported_task(
                task,
                "អនុគមន៍មិនកំណត់ត្រង់ចំណុចនេះទេ។",
                f"Function is undefined at {raw_p}.",
            )

        eq_tex = rf"{fn}({_tex(x_pt)}) = {_tex(y_exact)}"
        if y_approx is not None and not y_exact.is_Rational:
            eq_tex += rf" \approx {y_approx}"

        steps.append(
            StudyStep(
                connector_km="គេបាន" if not evaluated else "",
                connector_en="We get" if not evaluated else "",
                text_km="តាមតម្លៃប្រហែលដែលបានឱ្យ" if used_hint else "",
                text_en="Using given approximation hint" if used_hint else "",
                latex=eq_tex,
                is_continuation=bool(evaluated),
            )
        )
        final_parts.append(eq_tex)
        evaluated.append(
            {
                "x_latex": _tex(x_pt),
                "y_latex": _tex(y_exact),
                "y_approx": y_approx,
                "used_hint": used_hint,
            }
        )
        ctx.add_marker(
            PlotMarker(
                kind="point",
                label=f"({_tex(x_pt)}, {y_approx if y_approx is not None else _tex(y_exact)})",
                x=xf,
                y=yf,
                x_latex=_tex(x_pt),
                y_latex=_tex(y_exact),
            )
        )

    final_tex = r", \quad ".join(final_parts)
    steps.append(StudyStep(connector_km="ដូចនេះ", connector_en="Therefore", latex=final_tex))

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=task.target_fn,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"គណនាតម្លៃនៃ {fn} ត្រង់ចំណុច",
        summary_en=f"Evaluate {fn} at given points",
        final_latex=final_tex,
        steps=steps,
        data={"points": evaluated},
    )


# ---------------------------------------------------------------------------
# 11. Parity (`parity` — សិក្សាភាពគូ ឬសេស)
# ---------------------------------------------------------------------------


def _sample_interior_points_in_domain(dom: Any, count: int = 5) -> list[float]:
    """Pick clean finite interior test points inside the domain for numeric spot-checks."""
    pts: list[float] = []
    for a, b, _, _ in dom.intervals:
        mid = _pick_midpoint(a, b)
        pts.append(mid)
        af = -math.inf if a == -sp.oo else _bound_float(a, -math.inf)
        bf = math.inf if b is sp.oo else _bound_float(b, math.inf)
        if math.isfinite(af) and math.isfinite(bf):
            span = bf - af
            for frac in (0.2, 0.35, 0.65, 0.8):
                pts.append(af + frac * span)
        elif math.isfinite(af):
            for offset in (0.5, 1.5, 2.5):
                pts.append(af + offset)
        elif math.isfinite(bf):
            for offset in (0.5, 1.5, 2.5):
                pts.append(bf - offset)
        else:
            pts.extend([-1.7, -0.6, 0.4, 1.3, 2.1])
    # Deduplicate and keep finite
    uniq: list[float] = []
    for v in pts:
        if math.isfinite(v) and all(abs(v - u) > 1e-4 for u in uniq):
            uniq.append(v)
        if len(uniq) >= count:
            break
    return uniq


def _is_domain_symmetric_about_zero(dom: Any) -> bool:
    """Return True iff `∀ x ∈ D, -x ∈ D`."""
    if dom.lower_open != dom.upper_open:
        return False
    if dom.lower_bound == -sp.oo and dom.upper_bound is sp.oo:
        pass
    elif dom.lower_bound == -sp.oo or dom.upper_bound is sp.oo:
        return False
    else:
        if sp.simplify(dom.lower_bound + dom.upper_bound) != 0:
            return False

    lo_f = -math.inf if dom.lower_bound == -sp.oo else _bound_float(dom.lower_bound, -math.inf)
    hi_f = math.inf if dom.upper_bound is sp.oo else _bound_float(dom.upper_bound, math.inf)
    interior_excl = [
        p for p in dom.excluded_points
        if (pf := _safe_float(p)) is not None and lo_f < pf < hi_f
    ]
    for p in interior_excl:
        if not any(sp.simplify(p + q) == 0 for q in interior_excl):
            return False
    return True


def handle_parity(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់សិក្សាភាពគូ ឬសេសទេ។",
            "Target function not found for parity study.",
        )

    fn = rec.name
    dom = rec.domain
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}, \quad D_{{{fn}}} = {dom.domain_latex}",
        )
    ]

    is_sym = _is_domain_symmetric_about_zero(dom)
    if not is_sym:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"ដែនកំណត់ D_{fn} មិនឆ្លុះគ្នាធៀបនឹង 0",
                text_en=f"Domain D_{fn} is not symmetric about 0",
                latex=rf"\exists x \in D_{{{fn}}} : -x \notin D_{{{fn}}}",
            )
        )
        final_tex = rf"{fn} \text{{ មិនគូ មិនសេស}}"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"អនុគមន៍ {fn} មិនមែនជាអនុគមន៍គូ និងមិនមែនជាអនុគមន៍សេសទេ",
                text_en=f"Function {fn} is neither even nor odd",
                latex=final_tex,
            )
        )
        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=rec.name,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=f"សិក្សាភាពគូ ឬសេសនៃអនុគមន៍ {fn}",
            summary_en=f"Study parity of {fn}",
            final_latex=final_tex,
            steps=steps,
            data={"parity": "neither", "symmetric_domain": False},
        )

    steps.append(
        StudyStep(
            connector_km="ដោយ",
            connector_en="Since",
            text_km=f"ដែនកំណត់ D_{fn} ឆ្លុះគ្នាធៀបនឹង 0",
            text_en=f"Domain D_{fn} is symmetric about 0",
            latex=rf"\forall x \in D_{{{fn}}} \Rightarrow -x \in D_{{{fn}}}",
        )
    )

    neg_expr = rec.expr.subs(X_SYM, -X_SYM)
    sample_pts = _sample_interior_points_in_domain(dom, count=6)

    is_even = expressions_equivalent(
        neg_expr,
        rec.expr,
        excluded_points=dom.excluded_points,
        sample_points=sample_pts,
    )
    is_odd = expressions_equivalent(
        neg_expr,
        -rec.expr,
        excluded_points=dom.excluded_points,
        sample_points=sample_pts,
    )

    # Check if neg_expr is log(1/u) -> show explicit reciprocal log step
    neg_tex = _tex(neg_expr)
    if is_odd and not is_even:
        if isinstance(rec.expr, sp.log):
            orig_arg = rec.expr.args[0]
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=rf"{fn}(-x) = {neg_tex} = \ln\left(\left({_tex(orig_arg)}\right)^{{-1}}\right) = -\ln\left({_tex(orig_arg)}\right) = -{fn}(x)",
                )
            )
        else:
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=rf"{fn}(-x) = {neg_tex} = -{fn}(x)",
                )
            )
        final_tex = rf"{fn}(-x) = -{fn}(x)"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"{fn} ជាអនុគមន៍សេស",
                text_en=f"{fn} is an odd function",
                latex=final_tex,
            )
        )
        parity_kind = "odd"
    elif is_even:
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}(-x) = {neg_tex} = {fn}(x)",
            )
        )
        final_tex = rf"{fn}(-x) = {fn}(x)"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"{fn} ជាអនុគមន៍គូ",
                text_en=f"{fn} is an even function",
                latex=final_tex,
            )
        )
        parity_kind = "even"
    else:
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}(-x) = {neg_tex}",
            )
        )
        steps.append(
            StudyStep(
                connector_km="នោះ",
                connector_en="Hence",
                latex=rf"{fn}(-x) \neq {fn}(x) \quad \text{{និង}} \quad {fn}(-x) \neq -{fn}(x)",
            )
        )
        final_tex = rf"{fn}(-x) \neq \pm {fn}(x)"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"{fn} មិនមែនជាអនុគមន៍គូ និងមិនមែនជាអនុគមន៍សេសទេ",
                text_en=f"{fn} is neither even nor odd",
                latex=final_tex,
            )
        )
        parity_kind = "neither"

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"សិក្សាភាពគូ ឬសេសនៃអនុគមន៍ {fn}",
        summary_en=f"Study parity of {fn}",
        final_latex=final_tex,
        steps=steps,
        data={
            "parity": parity_kind,
            "symmetric_domain": True,
        },
    )


# ---------------------------------------------------------------------------
# 12. Sign of Function (`sign_study` — សិក្សាសញ្ញា)
# ---------------------------------------------------------------------------


def handle_sign_study(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់សិក្សាសញ្ញាទេ។",
            "Target function not found for sign study.",
        )

    fn = rec.name
    dom = rec.domain
    roots, sign_intervals, complete = analyze_sign_on_domain(
        rec.expr,
        dom,
        positive_exprs=ctx.positive_exprs,
        known_global_sign=rec.proven_sign,
    )
    if not complete or not sign_intervals:
        return _unsupported_task(
            task,
            f"មិនអាចកំណត់ឫសទាំងអស់នៃ {fn}(x) = 0 ដោយស្វ័យប្រវត្តិបានទេ។",
            f"Could not determine all real roots of {fn}(x) = 0 automatically.",
            status="needs_manual",
        )

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}, \quad D_{{{fn}}} = {dom.domain_latex}",
        )
    ]

    if roots:
        roots_tex = r", \; ".join(rf"x = {_tex(r)}" for r in roots)
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}(x) = 0 \Leftrightarrow {roots_tex}",
            )
        )
        for r in roots:
            rf = _safe_float(r)
            if rf is not None:
                ctx.add_marker(
                    PlotMarker(
                        kind="root",
                        label=f"({_tex(r)}, 0)",
                        x=rf,
                        y=0.0,
                        x_latex=_tex(r),
                        y_latex="0",
                    )
                )
    else:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"សមីការ {fn}(x) = 0 គ្មានឫសក្នុង D_{fn}",
                text_en=f"Equation {fn}(x) = 0 has no real roots in D_{fn}",
                latex=rf"{fn}(x) \neq 0, \quad \forall x \in D_{{{fn}}}",
            )
        )

    pos_ints = [si.interval_latex for si in sign_intervals if si.sign == 1]
    neg_ints = [si.interval_latex for si in sign_intervals if si.sign == -1]
    conclusion_parts: list[str] = []

    if neg_ints:
        neg_union = r" \cup ".join(neg_ints)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបាន {fn}(x) < 0 ។",
                text_en=f"we have {fn}(x) < 0.",
                latex=rf"x \in {neg_union}",
            )
        )
        conclusion_parts.append(rf"{fn}(x) < 0 \; (x \in {neg_union})")

    if roots:
        r_vals = ", ".join(_tex(r) for r in roots)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបាន {fn}(x) = 0 ។",
                text_en=f"we have {fn}(x) = 0.",
                latex=rf"x \in \{{{r_vals}\}}" if len(roots) > 1 else rf"x = {r_vals}",
            )
        )
        conclusion_parts.append(
            rf"{fn}(x) = 0 \; (x = {r_vals})" if len(roots) == 1 else rf"{fn}(x) = 0 \; (x \in \{{{r_vals}\}})"
        )

    if pos_ints:
        pos_union = r" \cup ".join(pos_ints)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបាន {fn}(x) > 0 ។",
                text_en=f"we have {fn}(x) > 0.",
                latex=rf"x \in {pos_union}",
            )
        )
        conclusion_parts.append(rf"{fn}(x) > 0 \; (x \in {pos_union})")

    final_tex = r", \quad ".join(conclusion_parts)
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"សិក្សាសញ្ញានៃអនុគមន៍ {fn}",
        summary_en=f"Study the sign of {fn}",
        final_latex=final_tex,
        steps=steps,
        data={
            "roots_latex": [_tex(r) for r in roots],
            "positive_intervals": pos_ints,
            "negative_intervals": neg_ints,
        },
    )


# ---------------------------------------------------------------------------
# 13. Auxiliary Function Derivative (`auxiliary_derivative` — ដេរីវេនៃអនុគមន៍ជំនួយ)
# ---------------------------------------------------------------------------


def _format_separated_log_rational(expr: sp.Expr) -> sp.Expr:
    """
    Keep logarithmic terms separate from rational terms so expressions like
    `ln((-x-3)/(x-3)) - 6x/(x^2 - 9)` stay crisp instead of collapsing into
    one giant common denominator `(x^2 - 9) ln(...) - 6x` over `x^2 - 9`.
    """
    expanded = sp.expand_mul(expr)
    log_terms: list[sp.Expr] = []
    other_terms: list[sp.Expr] = []
    for term in sp.Add.make_args(expanded):
        if term.has(sp.log):
            log_terms.append(sp.simplify(term))
        else:
            other_terms.append(term)
    if not log_terms or not other_terms:
        return sp.simplify(sp.together(expr))
    other_comb = sp.cancel(sp.together(sp.Add(*other_terms)))
    return sp.Add(*log_terms, other_comb)


def handle_auxiliary_derivative(
    ctx: StudyContext,
    task: StudyTaskInput,
) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍គោលសម្រាប់គណនាដេរីវេនៃអនុគមន៍ជំនួយទេ។",
            "Target function not found for auxiliary derivative.",
        )

    raw_expr = task.params.get("expr_latex")
    if not isinstance(raw_expr, str) or not raw_expr.strip():
        return _unsupported_task(
            task,
            "សូមបញ្ចូលកន្សោមអនុគមន៍ជំនួយ (ឧ. h(x) = x g(x))។",
            "Missing auxiliary function expression (e.g. h(x) = x g(x)).",
        )

    fn_map: dict[str, sp.Expr] = {rec.name: rec.expr, "f": ctx.functions["f"].expr}
    if ctx.auxiliary_name and ctx.auxiliary_name in ctx.functions:
        fn_map[ctx.auxiliary_name] = ctx.functions[ctx.auxiliary_name].expr

    try:
        template_expr, parsed_aux_name, ph_map = safe_parse_aux_expr_with_fn(
            raw_expr, fn_map
        )
    except SafeParseError as exc:
        return _unsupported_task(
            task,
            "កន្សោមអនុគមន៍ជំនួយមិនត្រឹមត្រូវ ឬមាននិមិត្តសញ្ញាមិនគាំទ្រទេ។",
            f"Invalid auxiliary expression: {exc}",
        )

    param_aux_name = task.params.get("aux_name")
    aux_name = (
        param_aux_name.strip().lower()
        if isinstance(param_aux_name, str) and re.fullmatch(r"[f-z]", param_aux_name.strip().lower())
        else parsed_aux_name
    )

    # Substitute function references to build exact symbolic h(x)
    sub_dict = {sym: fexpr for sym, (_, fexpr) in ph_map.items()}
    h_expr = template_expr.subs(sub_dict)
    raw_deriv = sp.diff(h_expr, X_SYM)
    pretty_deriv = _format_separated_log_rational(raw_deriv)

    # Build symbolic display of `h(x)` keeping `g(x)` notation in Step 1
    display_sym_sub = {
        sym: sp.Function(fname)(X_SYM) for sym, (fname, _) in ph_map.items()
    }
    h_symbolic = template_expr.subs(display_sym_sub)
    h_symbolic_tex = _tex(h_symbolic)

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{aux_name}(x) = {h_symbolic_tex}",
        )
    ]

    # Show product/chain rule step using symbolic g(x) and g'(x) when a single referenced function appears
    if len(ph_map) == 1:
        ph_sym, (ref_name, ref_expr) = next(iter(ph_map.items()))
        ref_deriv = sp.cancel(sp.together(sp.diff(ref_expr, X_SYM)))
        # Symbolic chain/product differentiation with abstract Function(ref_name)(x)
        abstract_fn = sp.Function(ref_name)(X_SYM)
        abstract_h = template_expr.subs(ph_sym, abstract_fn)
        abstract_dh = sp.diff(abstract_h, X_SYM)
        # Render SymPy's Derivative(g(x), x) cleanly as g'(x)
        abstract_dh_tex = _tex(abstract_dh).replace(
            rf"\frac{{d}}{{d x}} {ref_name}\left(x\right)",
            rf"{ref_name}'(x)",
        )
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{aux_name}'(x) = {abstract_dh_tex}",
            )
        )
        # Show explicit substitution of ref_expr and ref_deriv
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                latex=rf"{ref_name}'(x) = {_tex(ref_deriv)}",
            )
        )

    # Check optional target verification
    target_latex = task.params.get("target_latex")
    final_deriv_expr = pretty_deriv
    if isinstance(target_latex, str) and target_latex.strip():
        try:
            target_expr = safe_parse_expr(
                target_latex, allow_x=True, strip_fn_lhs=True
            )
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "កន្សោមគោលដៅសម្រាប់ផ្ទៀងផ្ទាត់ដេរីវេមិនត្រឹមត្រូវទេ។",
                f"Invalid derivative verification target: {exc}",
            )
        sample_pts = _sample_interior_points_in_domain(rec.domain, count=5)
        if not expressions_equivalent(
            raw_deriv,
            target_expr,
            excluded_points=rec.domain.excluded_points,
            sample_points=sample_pts,
        ):
            return _unsupported_task(
                task,
                f"ដេរីវេ {aux_name}'(x) ដែលគណនាបានមិនស្មើនឹងកន្សោមគោលដៅទេ។",
                f"Computed {aux_name}'(x) does not match target expression.",
            )
        final_deriv_expr = target_expr

    # Independent SymPy verification
    sample_pts = _sample_interior_points_in_domain(rec.domain, count=5)
    if not expressions_equivalent(
        raw_deriv,
        final_deriv_expr,
        excluded_points=rec.domain.excluded_points,
        sample_points=sample_pts,
    ):
        final_deriv_expr = sp.simplify(raw_deriv)

    deriv_tex = _tex(final_deriv_expr)
    steps.append(
        StudyStep(
            connector_km="គេបាន" if len(ph_map) != 1 else "នោះ",
            connector_en="We get" if len(ph_map) != 1 else "Hence",
            latex=rf"{aux_name}'(x) = {deriv_tex}",
        )
    )
    final_tex = rf"{aux_name}'(x) = {deriv_tex}"
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"គណនាដេរីវេនៃអនុគមន៍ជំនួយ {aux_name}",
        summary_en=f"Compute derivative of auxiliary function {aux_name}",
        final_latex=final_tex,
        steps=steps,
        data={
            "aux_name": aux_name,
            "derivative_latex": deriv_tex,
        },
    )


# ---------------------------------------------------------------------------
# 14. Area Under Curve (`area` — ផ្ទៃក្រឡា)
# ---------------------------------------------------------------------------


def _normalize_log_rational_sign(expr: sp.Expr, mid_x: float) -> sp.Expr:
    """
    For integrands like `ln((-x - 3)/(x - 3))` on `(0, 1)` where BOTH numerator
    and denominator are negative, rewrite `(-num)/(-den)` -> `num/den` so SymPy's
    indefinite antiderivative stays strictly real-valued (no spurious `I*pi`).
    """
    def _fix_log(log_node: sp.log) -> sp.Expr:
        arg = log_node.args[0]
        num, den = sp.fraction(sp.together(arg))
        if den == 1:
            return log_node
        nv = _safe_float(num.subs(X_SYM, mid_x))
        dv = _safe_float(den.subs(X_SYM, mid_x))
        if nv is not None and dv is not None and nv < 0 and dv < 0:
            return sp.log(sp.simplify(-num) / sp.simplify(-den))
        return log_node

    return expr.replace(lambda e: isinstance(e, sp.log), _fix_log)


def _format_exact_area_expr(val: sp.Expr) -> sp.Expr:
    """Simplify exact symbolic area cleanly (e.g. `log(1024/729)` -> `10*ln(2) - 6*ln(3)`)."""
    simp = sp.simplify(val)
    try:
        expanded = sp.expand_log(simp, force=True)
        # Prefer expanded prime-factor log form when it reduces huge integer arguments cleanly
        if expanded.has(sp.log) and not expanded.has(sp.I, sp.zoo, sp.nan):
            # Verify exact numeric agreement
            f1 = _safe_float(simp)
            f2 = _safe_float(expanded)
            if f1 is not None and f2 is not None and abs(f1 - f2) < 1e-10:
                return sp.simplify(expanded)
    except Exception:
        pass
    return simp


def handle_area(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់គណនាផ្ទៃក្រឡាទេ។",
            "Target function not found for area calculation.",
        )

    raw_a = task.params.get("a")
    raw_b = task.params.get("b")
    if raw_a is None or raw_b is None or str(raw_a).strip() == "" or str(raw_b).strip() == "":
        return _unsupported_task(
            task,
            "សូមបញ្ចូលព្រំដែនអាំងតេក្រាល [a, b] សម្រាប់គណនាផ្ទៃក្រឡា។",
            "Missing integration bounds [a, b] for area calculation.",
        )

    try:
        a_val = safe_parse_number(raw_a)
        b_val = safe_parse_number(raw_b)
    except SafeParseError as exc:
        return _unsupported_task(
            task,
            "ព្រំដែន [a, b] មិនត្រឹមត្រូវទេ។",
            f"Invalid area bounds: {exc}",
        )

    af = _safe_float(a_val)
    bf = _safe_float(b_val)
    if af is None or bf is None or abs(bf - af) < 1e-12:
        return _unsupported_task(
            task,
            "ព្រំដែន a និង b ត្រូវតែជាចំនួនពិតផ្សេងគ្នា។",
            "Bounds a and b must be distinct finite real numbers.",
        )
    if af > bf:
        a_val, b_val = b_val, a_val
        af, bf = bf, af

    # Validate [a, b] lies inside the real domain without interior discontinuities
    dom = rec.domain
    dom_lo = -math.inf if dom.lower_bound == -sp.oo else _bound_float(dom.lower_bound, -math.inf)
    dom_hi = math.inf if dom.upper_bound is sp.oo else _bound_float(dom.upper_bound, math.inf)
    if af < dom_lo - 1e-9 or bf > dom_hi + 1e-9:
        return _unsupported_task(
            task,
            "ចន្លោះ [a, b] ស្ថិតនៅក្រៅដែនកំណត់នៃអនុគមន៍។",
            "Integration interval [a, b] lies outside the function domain.",
        )
    for ex in dom.excluded_points:
        ef = _safe_float(ex)
        if ef is not None and af < ef < bf:
            return _unsupported_task(
                task,
                "ចន្លោះ [a, b] មានចំណុចមិនកំណត់នៅខាងក្នុង។",
                "Integration interval [a, b] contains an interior discontinuity.",
            )

    # Optional reference line (default x-axis y = 0)
    raw_line = task.params.get("line_latex")
    if isinstance(raw_line, str) and raw_line.strip():
        try:
            slope_m, intercept_p, line_tex = safe_parse_line(raw_line)
            line_expr = sp.simplify(slope_m * X_SYM + intercept_p)
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "សមីការបន្ទាត់យោងមិនត្រឹមត្រូវទេ។",
                f"Invalid reference line: {exc}",
            )
    else:
        line_expr = sp.Integer(0)
        line_tex = "y = 0"

    fn = rec.name
    diff_expr = rec.expr - line_expr
    has_line = line_expr != 0

    # Find interior roots of `f(x) - y = 0` inside (a, b) to split |f(x) - y| cleanly
    raw_roots, _ = find_real_roots(diff_expr, positive_exprs=ctx.positive_exprs)
    interior_roots = [
        r for r in raw_roots
        if (rf := _safe_float(r)) is not None and af + 1e-8 < rf < bf - 1e-8
    ]
    cut_pts: list[sp.Expr] = [a_val, *interior_roots, b_val]

    integrand_abs_tex = (
        rf"\left|{fn}(x) - \left({_tex(line_expr)}\right)\right|"
        if has_line
        else rf"\left|{fn}(x)\right|"
    )
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            text_km=(
                f"ផ្ទៃក្រឡាផ្នែកប្លង់ខណ្ឌដោយក្រាប (C), បន្ទាត់ {line_tex}, x = {_tex(a_val)} និង x = {_tex(b_val)}"
                if has_line
                else f"ផ្ទៃក្រឡាផ្នែកប្លង់ខណ្ឌដោយក្រាប (C), អ័ក្សអាប់ស៊ីស (Ox), x = {_tex(a_val)} និង x = {_tex(b_val)}"
            ),
            text_en=(
                f"Area bounded by curve (C), line {line_tex}, x = {_tex(a_val)}, and x = {_tex(b_val)}"
                if has_line
                else f"Area bounded by curve (C), x-axis, x = {_tex(a_val)}, and x = {_tex(b_val)}"
            ),
            latex=rf"S = \int_{{{_tex(a_val)}}}^{{{_tex(b_val)}}} {integrand_abs_tex}\,dx",
        )
    ]

    total_area = sp.Integer(0)
    signed_integral_terms: list[str] = []
    antideriv_bracket_terms: list[str] = []

    for idx in range(len(cut_pts) - 1):
        c_lo, c_hi = cut_pts[idx], cut_pts[idx + 1]
        mid_x = 0.5 * (_bound_float(c_lo, af) + _bound_float(c_hi, bf))
        mid_val = _safe_float(diff_expr.subs(X_SYM, mid_x))
        if mid_val is None:
            return _unsupported_task(
                task,
                "មិនអាចកំណត់សញ្ញាអនុគមន៍លើចន្លោះអាំងតេក្រាលបានទេ។",
                "Could not determine integrand sign on the integration interval.",
                status="needs_manual",
            )

        sgn = 1 if mid_val >= 0 else -1
        signed_expr = diff_expr if sgn == 1 else -diff_expr
        clean_integrand = _normalize_log_rational_sign(signed_expr, mid_x)

        int_tex = format_interval_latex(c_lo, c_hi, False, False)
        ineq_sym = r"\ge" if sgn == 1 else r"\le"
        diff_label = rf"{fn}(x) - ({_tex(line_expr)})" if has_line else rf"{fn}(x)"
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"ចំពោះ x ∈ {int_tex}",
                text_en=f"For x ∈ {int_tex}",
                latex=rf"{diff_label} {ineq_sym} 0",
            )
        )

        # Evaluate exact definite integral via SymPy
        try:
            sub_area = sp.integrate(clean_integrand, (X_SYM, c_lo, c_hi))
            sub_area = sp.simplify(sub_area)
        except Exception:
            sub_area = sp.nan

        if sub_area.has(sp.Integral, sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I):
            return _unsupported_task(
                task,
                "មិនអាចគណនាអាំងតេក្រាលផ្ទៃក្រឡានេះជាទម្រង់និមិត្តសញ្ញាពិតប្រាកដបានទេ។",
                "Could not compute an exact symbolic definite integral for this area.",
                status="needs_manual",
            )

        sub_f = _safe_float(sub_area)
        if sub_f is None or sub_f < -1e-9:
            return _unsupported_task(
                task,
                "ការផ្ទៀងផ្ទាត់តម្លៃផ្ទៃក្រឡាបរាជ័យ។",
                "Area positivity verification failed.",
                status="needs_manual",
            )

        total_area = total_area + sub_area
        signed_str = _tex(clean_integrand)
        signed_integral_terms.append(
            rf"\int_{{{_tex(c_lo)}}}^{{{_tex(c_hi)}}} \left({signed_str}\right)\,dx"
        )

        # Compute clean antiderivative F(x) for MoEYS Newton-Leibniz bracket step
        try:
            antideriv = sp.integrate(clean_integrand, X_SYM)
            if not antideriv.has(sp.Integral, sp.I, sp.zoo, sp.nan):
                antideriv_bracket_terms.append(
                    rf"\left[{_tex(sp.simplify(antideriv))}\right]_{{{_tex(c_lo)}}}^{{{_tex(c_hi)}}}"
                )
        except Exception:
            pass

    exact_area = _format_exact_area_expr(total_area)
    area_tex = _tex(exact_area)
    area_approx, _ = ctx.evaluate_approx(exact_area)

    steps.append(
        StudyStep(
            connector_km="គេបាន",
            connector_en="We get",
            latex=rf"S = {' + '.join(signed_integral_terms)}",
        )
    )
    if len(antideriv_bracket_terms) == len(signed_integral_terms) and antideriv_bracket_terms:
        steps.append(
            StudyStep(
                latex=rf"= {' + '.join(antideriv_bracket_terms)}",
                is_continuation=True,
            )
        )
    steps.append(
        StudyStep(
            latex=rf"= {area_tex}",
            is_continuation=True,
        )
    )

    final_tex = rf"S = {area_tex}\;\text{{(ឯកតាផ្ទៃ)}}"
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"គណនាផ្ទៃក្រឡាខណ្ឌដោយក្រាប (C) លើ [{_tex(a_val)}, {_tex(b_val)}]",
        summary_en=f"Compute area bounded by (C) on [{_tex(a_val)}, {_tex(b_val)}]",
        final_latex=final_tex,
        steps=steps,
        data={
            "a_latex": _tex(a_val),
            "b_latex": _tex(b_val),
            "line_latex": line_tex,
            "area_latex": area_tex,
            "area_approx": area_approx,
        },
    )


# ---------------------------------------------------------------------------
# 15. Symmetry Center / Axis (`symmetry` — ផ្ចិតឆ្លុះ ឬ អ័ក្សឆ្លុះ)
# ---------------------------------------------------------------------------


def _is_domain_symmetric_about_point(dom: Any, a: sp.Expr) -> bool:
    """Return True iff `∀ x ∈ D, 2a - x ∈ D`."""
    if dom.lower_open != dom.upper_open:
        return False
    if dom.lower_bound == -sp.oo and dom.upper_bound is sp.oo:
        pass
    elif dom.lower_bound == -sp.oo or dom.upper_bound is sp.oo:
        return False
    else:
        if sp.simplify(dom.lower_bound + dom.upper_bound - 2 * a) != 0:
            return False

    lo_f = -math.inf if dom.lower_bound == -sp.oo else _bound_float(dom.lower_bound, -math.inf)
    hi_f = math.inf if dom.upper_bound is sp.oo else _bound_float(dom.upper_bound, math.inf)
    interior_excl = [
        p
        for p in dom.excluded_points
        if (pf := _safe_float(p)) is not None and lo_f < pf < hi_f
    ]
    for p in interior_excl:
        if not any(sp.simplify(p + q - 2 * a) == 0 for q in interior_excl):
            return False
    return True


def handle_symmetry(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់ផ្ទៀងផ្ទាត់ភាពឆ្លុះទេ។",
            "Target function not found for symmetry verification.",
        )

    raw_mode = str(task.params.get("mode", "")).strip().lower()
    raw_a = task.params.get("a", task.params.get("x0", task.params.get("axis_x")))
    raw_b = task.params.get("b", task.params.get("y0"))

    if raw_mode in ("center", "point"):
        sym_mode: Literal["center", "axis"] = "center"
    elif raw_mode in ("axis", "line"):
        sym_mode = "axis"
    elif raw_b is not None and str(raw_b).strip() != "":
        sym_mode = "center"
    elif "axis_x" in task.params:
        sym_mode = "axis"
    else:
        sym_mode = "center"

    try:
        a_val = (
            safe_parse_number(raw_a)
            if raw_a is not None and str(raw_a).strip() != ""
            else sp.Integer(0)
        )
        b_val = (
            safe_parse_number(raw_b)
            if sym_mode == "center" and raw_b is not None and str(raw_b).strip() != ""
            else sp.Integer(0)
        )
    except SafeParseError as exc:
        return _unsupported_task(
            task,
            "កូអរដោនេផ្ចិតឆ្លុះ ឬសមីការអ័ក្សឆ្លុះមិនត្រឹមត្រូវទេ។",
            f"Invalid symmetry parameter: {exc}",
        )

    fn = rec.name
    dom = rec.domain
    a_tex = _tex(a_val)
    b_tex = _tex(b_val)
    two_a_minus_x = sp.simplify(2 * a_val - X_SYM)
    two_a_minus_x_tex = _tex(two_a_minus_x)
    is_origin = sym_mode == "center" and sp.simplify(a_val) == 0 and sp.simplify(b_val) == 0
    pt_name = "O" if is_origin else "I"

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}(x) = {_tex(rec.expr)}, \quad D_{{{fn}}} = {dom.domain_latex}",
        )
    ]

    dom_sym = _is_domain_symmetric_about_point(dom, a_val)
    if not dom_sym:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"ដែនកំណត់ D_{fn} មិនឆ្លុះគ្នាធៀបនឹង x = {a_tex}",
                text_en=f"Domain D_{fn} is not symmetric about x = {a_tex}",
                latex=rf"\exists x \in D_{{{fn}}} : {two_a_minus_x_tex} \notin D_{{{fn}}}",
            )
        )
        if sym_mode == "center":
            final_tex = rf"{pt_name}({a_tex}, {b_tex}) \text{{ មិនមែនជាផ្ចិតឆ្លុះទេ}}"
            steps.append(
                StudyStep(
                    connector_km="ដូចនេះ",
                    connector_en="Therefore",
                    text_km=f"ចំណុច {pt_name}({a_tex}, {b_tex}) មិនមែនជាផ្ចិតឆ្លុះនៃក្រាប ({fn}) ទេ",
                    text_en=f"Point {pt_name}({a_tex}, {b_tex}) is not a center of symmetry of ({fn})",
                    latex=final_tex,
                )
            )
        else:
            final_tex = rf"x = {a_tex} \text{{ មិនមែនជាអ័ក្សឆ្លុះទេ}}"
            steps.append(
                StudyStep(
                    connector_km="ដូចនេះ",
                    connector_en="Therefore",
                    text_km=f"បន្ទាត់ x = {a_tex} មិនមែនជាអ័ក្សឆ្លុះនៃក្រាប ({fn}) ទេ",
                    text_en=f"Line x = {a_tex} is not an axis of symmetry of ({fn})",
                    latex=final_tex,
                )
            )
        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=rec.name,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=(
                f"ផ្ទៀងផ្ទាត់ផ្ចិតឆ្លុះ {pt_name}({a_tex}, {b_tex}) នៃក្រាប ({fn})"
                if sym_mode == "center"
                else f"ផ្ទៀងផ្ទាត់អ័ក្សឆ្លុះ x = {a_tex} នៃក្រាប ({fn})"
            ),
            summary_en=(
                f"Verify center of symmetry {pt_name}({a_tex}, {b_tex}) of ({fn})"
                if sym_mode == "center"
                else f"Verify axis of symmetry x = {a_tex} of ({fn})"
            ),
            final_latex=final_tex,
            steps=steps,
            data={
                "mode": sym_mode,
                "a_latex": a_tex,
                "b_latex": b_tex if sym_mode == "center" else None,
                "symmetric_domain": False,
                "is_symmetric": False,
            },
        )

    steps.append(
        StudyStep(
            connector_km="ដោយ",
            connector_en="Since",
            text_km=f"ដែនកំណត់ D_{fn} ឆ្លុះគ្នាធៀបនឹង x = {a_tex}",
            text_en=f"Domain D_{fn} is symmetric about x = {a_tex}",
            latex=rf"\forall x \in D_{{{fn}}} \Rightarrow {two_a_minus_x_tex} \in D_{{{fn}}}",
        )
    )

    f_sym = rec.expr.subs(X_SYM, two_a_minus_x)
    sample_pts = _sample_interior_points_in_domain(dom, count=6)

    if sym_mode == "center":
        two_b = sp.simplify(2 * b_val)
        two_b_tex = _tex(two_b)
        sum_expr = f_sym + rec.expr
        is_sym = expressions_equivalent(
            sum_expr,
            two_b,
            excluded_points=dom.excluded_points,
            sample_points=sample_pts,
        )

        if is_sym:
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=rf"{fn}\left({two_a_minus_x_tex}\right) + {fn}(x) = {_tex(f_sym)} + \left({_tex(rec.expr)}\right) = {two_b_tex}",
                )
            )
            final_tex = rf"{pt_name}\left({a_tex}, {b_tex}\right) \text{{ ជាផ្ចិតឆ្លុះនៃក្រាប }} ({fn})"
            steps.append(
                StudyStep(
                    connector_km="ដូចនេះ",
                    connector_en="Therefore",
                    text_km=f"ចំណុច {pt_name}({a_tex}, {b_tex}) ជាផ្ចិតឆ្លុះនៃក្រាប ({fn})",
                    text_en=f"Point {pt_name}({a_tex}, {b_tex}) is a center of symmetry of ({fn})",
                    latex=final_tex,
                )
            )
            af = _safe_float(a_val)
            bf = _safe_float(b_val)
            if af is not None and bf is not None:
                ctx.add_marker(
                    PlotMarker(
                        kind="point",
                        label=f"{pt_name}({a_tex}, {b_tex})",
                        x=af,
                        y=bf,
                        x_latex=a_tex,
                        y_latex=b_tex,
                    )
                )
        else:
            steps.append(
                StudyStep(
                    connector_km="គេបាន",
                    connector_en="We get",
                    latex=rf"{fn}\left({two_a_minus_x_tex}\right) + {fn}(x) = {_tex(sp.simplify(sum_expr))} \neq {two_b_tex}",
                )
            )
            final_tex = rf"{pt_name}\left({a_tex}, {b_tex}\right) \text{{ មិនមែនជាផ្ចិតឆ្លុះទេ}}"
            steps.append(
                StudyStep(
                    connector_km="ដូចនេះ",
                    connector_en="Therefore",
                    text_km=f"ចំណុច {pt_name}({a_tex}, {b_tex}) មិនមែនជាផ្ចិតឆ្លុះនៃក្រាប ({fn}) ទេ",
                    text_en=f"Point {pt_name}({a_tex}, {b_tex}) is not a center of symmetry of ({fn})",
                    latex=final_tex,
                )
            )

        return StudyTaskResult(
            id=task.id,
            label=task.label,
            target_fn=rec.name,
            type=task.type,
            status="solved",
            verified=True,
            summary_km=f"ផ្ទៀងផ្ទាត់ផ្ចិតឆ្លុះ {pt_name}({a_tex}, {b_tex}) នៃក្រាប ({fn})",
            summary_en=f"Verify center of symmetry {pt_name}({a_tex}, {b_tex}) of ({fn})",
            final_latex=final_tex,
            steps=steps,
            data={
                "mode": "center",
                "a_latex": a_tex,
                "b_latex": b_tex,
                "symmetric_domain": True,
                "is_symmetric": is_sym,
            },
        )

    # Axis of symmetry: f(2a - x) = f(x)
    is_sym = expressions_equivalent(
        f_sym,
        rec.expr,
        excluded_points=dom.excluded_points,
        sample_points=sample_pts,
    )
    if is_sym:
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}\left({two_a_minus_x_tex}\right) = {_tex(f_sym)} = {_tex(rec.expr)} = {fn}(x)",
            )
        )
        final_tex = rf"x = {a_tex} \text{{ ជាអ័ក្សឆ្លុះនៃក្រាប }} ({fn})"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"បន្ទាត់ x = {a_tex} ជាអ័ក្សឆ្លុះនៃក្រាប ({fn})",
                text_en=f"Line x = {a_tex} is an axis of symmetry of ({fn})",
                latex=final_tex,
            )
        )
    else:
        steps.append(
            StudyStep(
                connector_km="គេបាន",
                connector_en="We get",
                latex=rf"{fn}\left({two_a_minus_x_tex}\right) = {_tex(sp.simplify(f_sym))} \neq {fn}(x)",
            )
        )
        final_tex = rf"x = {a_tex} \text{{ មិនមែនជាអ័ក្សឆ្លុះទេ}}"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"បន្ទាត់ x = {a_tex} មិនមែនជាអ័ក្សឆ្លុះនៃក្រាប ({fn}) ទេ",
                text_en=f"Line x = {a_tex} is not an axis of symmetry of ({fn})",
                latex=final_tex,
            )
        )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"ផ្ទៀងផ្ទាត់អ័ក្សឆ្លុះ x = {a_tex} នៃក្រាប ({fn})",
        summary_en=f"Verify axis of symmetry x = {a_tex} of ({fn})",
        final_latex=final_tex,
        steps=steps,
        data={
            "mode": "axis",
            "a_latex": a_tex,
            "b_latex": None,
            "symmetric_domain": True,
            "is_symmetric": is_sym,
        },
    )


# ---------------------------------------------------------------------------
# 16. Inflection Point & Concavity (`inflection_point` — ចំណុចរបត់)
# ---------------------------------------------------------------------------


def handle_inflection_point(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់រកចំណុចរបត់ទេ។",
            "Target function not found for inflection point analysis.",
        )

    fn = rec.name
    dom = rec.domain
    deriv1 = ctx.get_derivative(task.target_fn)
    deriv2 = sp.simplify(sp.together(sp.diff(deriv1, X_SYM)))

    roots, sign_intervals, complete = analyze_sign_on_domain(
        deriv2,
        dom,
        positive_exprs=ctx.positive_exprs,
    )
    if not complete or not sign_intervals:
        return _unsupported_task(
            task,
            f"មិនអាចកំណត់សញ្ញានៃ {fn}''(x) ឱ្យបានពេញលេញដោយស្វ័យប្រវត្តិទេ។",
            f"Could not completely determine sign intervals of {fn}''(x).",
            status="needs_manual",
        )

    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}'(x) = {_tex(deriv1)}",
        ),
        StudyStep(
            connector_km="គេបាន",
            connector_en="We get",
            latex=rf"{fn}''(x) = {_tex(deriv2)}",
        ),
    ]

    if roots:
        roots_tex = r" \text{ ឬ } ".join(rf"x = {_tex(r)}" for r in roots)
        steps.append(
            StudyStep(
                connector_km="បើ",
                connector_en="If",
                text_km="នោះ",
                text_en="then",
                latex=rf"{fn}''(x) = 0 \Leftrightarrow {roots_tex}",
            )
        )
    else:
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km=f"ដេរីវេទីពីរមិនស្មើសូន្យលើ D_{fn}",
                text_en=f"The second derivative never vanishes on D_{fn}",
                latex=rf"{fn}''(x) \neq 0, \quad \forall x \in D_{{{fn}}}",
            )
        )

    concave_up = [iv.interval_latex for iv in sign_intervals if iv.sign == 1]
    concave_down = [iv.interval_latex for iv in sign_intervals if iv.sign == -1]

    if concave_up:
        up_tex = r" \cup ".join(concave_up)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបាន {fn}''(x) > 0 នោះក្រាប ({fn}) ផតឡើងលើ ។",
                text_en=f"we have {fn}''(x) > 0, so ({fn}) is concave upward.",
                latex=rf"x \in {up_tex}",
            )
        )
    if concave_down:
        down_tex = r" \cup ".join(concave_down)
        steps.append(
            StudyStep(
                connector_km="ចំពោះ",
                connector_en="For",
                text_km=f"គេបាន {fn}''(x) < 0 នោះក្រាប ({fn}) ផតចុះក្រោម ។",
                text_en=f"we have {fn}''(x) < 0, so ({fn}) is concave downward.",
                latex=rf"x \in {down_tex}",
            )
        )

    excl_floats = [_safe_float(p) for p in dom.excluded_points if _safe_float(p) is not None]
    inflection_pts: list[dict[str, Any]] = []

    for i in range(len(sign_intervals) - 1):
        left_iv = sign_intervals[i]
        right_iv = sign_intervals[i + 1]
        cut_x = left_iv.right
        cf = _safe_float(cut_x)
        if cf is None or any(abs(cf - ex) < 1e-8 for ex in excl_floats):
            continue
        if left_iv.sign * right_iv.sign >= 0:
            continue

        y_exact = _simplify_nice(rec.expr.subs(X_SYM, cut_x))
        slope_at_inf = sp.simplify(deriv1.subs(X_SYM, cut_x))
        has_horiz_tan = _is_finite_real_expr(slope_at_inf) and sp.simplify(slope_at_inf) == 0
        y_approx, _ = ctx.evaluate_approx(y_exact)
        x_tex = _tex(cut_x)
        y_tex = _tex(y_exact)
        pt_entry: dict[str, Any] = {
            "x_latex": x_tex,
            "y_latex": y_tex,
            "y_approx": y_approx,
        }
        if has_horiz_tan:
            pt_entry["has_horizontal_tangent"] = True
            pt_entry["tangent_equation_latex"] = rf"y = {y_tex}"
        inflection_pts.append(pt_entry)
        yf = _safe_float(y_exact)
        if yf is not None:
            ctx.add_marker(
                PlotMarker(
                    kind="point",
                    label=f"I({x_tex}, {y_tex})",
                    x=cf,
                    y=yf,
                    x_latex=x_tex,
                    y_latex=y_tex,
                )
            )

    if inflection_pts:
        if len(inflection_pts) == 1:
            pt0 = inflection_pts[0]
            steps.append(
                StudyStep(
                    connector_km="នោះ",
                    connector_en="Hence",
                    text_km=f"{fn}''(x) ប្ដូរសញ្ញាឆ្លងកាត់ x = {pt0['x_latex']} ហើយ {fn}({pt0['x_latex']}) = {pt0['y_latex']}",
                    text_en=f"{fn}''(x) changes sign across x = {pt0['x_latex']} and {fn}({pt0['x_latex']}) = {pt0['y_latex']}",
                    latex=rf"I\left({pt0['x_latex']}, {pt0['y_latex']}\right)",
                )
            )
            final_tex = rf"I\left({pt0['x_latex']}, {pt0['y_latex']}\right)"
        else:
            pts_tex = r", \quad ".join(
                rf"I_{{{idx + 1}}}\left({pt['x_latex']}, {pt['y_latex']}\right)"
                for idx, pt in enumerate(inflection_pts)
            )
            steps.append(
                StudyStep(
                    connector_km="នោះ",
                    connector_en="Hence",
                    text_km=f"{fn}''(x) ប្ដូរសញ្ញាឆ្លងកាត់ចំណុចរបត់",
                    text_en=f"{fn}''(x) changes sign at inflection points",
                    latex=pts_tex,
                )
            )
            final_tex = pts_tex

        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"ក្រាប ({fn}) មានចំណុចរបត់",
                text_en=f"Curve ({fn}) has inflection point(s)",
                latex=final_tex,
            )
        )
    else:
        final_tex = rf"\text{{ក្រាប }} ({fn}) \text{{ គ្មានចំណុចរបត់ទេ}}"
        steps.append(
            StudyStep(
                connector_km="ដូចនេះ",
                connector_en="Therefore",
                text_km=f"ដោយ {fn}''(x) មិនប្ដូរសញ្ញា នោះក្រាប ({fn}) គ្មានចំណុចរបត់ទេ",
                text_en=f"Since {fn}''(x) never changes sign, ({fn}) has no inflection point",
                latex=final_tex,
            )
        )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"រកចំណុចរបត់ និងភាពផតនៃក្រាប ({fn})",
        summary_en=f"Find inflection points and concavity of ({fn})",
        final_latex=final_tex,
        steps=steps,
        data={
            "second_derivative_latex": _tex(deriv2),
            "roots_latex": [_tex(r) for r in roots],
            "concave_up_intervals": concave_up,
            "concave_down_intervals": concave_down,
            "inflection_points": inflection_pts,
        },
    )


# ---------------------------------------------------------------------------
# 17. Tangent from Slope / Parallel / Perpendicular (`tangent_condition`)
# ---------------------------------------------------------------------------


def handle_tangent_condition(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់រកបន្ទាត់ប៉ះទេ។",
            "Target function not found for conditional tangent line.",
        )

    fn = rec.name
    deriv = ctx.get_derivative(task.target_fn)
    raw_slope = task.params.get("slope")
    raw_line = task.params.get("line_expr") or task.params.get("line_latex")
    raw_rel = str(task.params.get("relation", "")).strip().lower()

    if raw_rel in ("parallel", "perpendicular", "slope"):
        relation = raw_rel
    elif isinstance(raw_line, str) and raw_line.strip():
        relation = "parallel"
    else:
        relation = "slope"

    ref_line_tex: Optional[str] = None
    target_slope: Optional[sp.Expr] = None
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            latex=rf"{fn}'(x) = {_tex(deriv)}",
        )
    ]

    if relation == "slope":
        if raw_slope is None or str(raw_slope).strip() == "":
            return _unsupported_task(
                task,
                "សូមបញ្ចូលមេគុណប្រាប់ទិស m នៃបន្ទាត់ប៉ះ។",
                "Missing target slope m for tangent_condition.",
            )
        try:
            target_slope = safe_parse_number(raw_slope)
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "តម្លៃមេគុណប្រាប់ទិស m មិនត្រឹមត្រូវទេ។",
                str(exc),
            )
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="Since",
                text_km="បន្ទាត់ប៉ះមានមេគុណប្រាប់ទិស",
                text_en="Tangent line has slope",
                latex=rf"{fn}'(x_0) = {_tex(target_slope)}",
            )
        )
    else:
        if not isinstance(raw_line, str) or not raw_line.strip():
            return _unsupported_task(
                task,
                "សូមបញ្ចូលសមីការបន្ទាត់យោង (ឧ. y = x)។",
                "Missing reference line_expr for parallel/perpendicular tangent.",
            )
        try:
            line_a, _, ref_line_tex = safe_parse_line(raw_line)
        except SafeParseError as exc:
            return _unsupported_task(
                task,
                "សមីការបន្ទាត់យោងមិនត្រឹមត្រូវទេ។",
                str(exc),
            )

        if relation == "parallel":
            target_slope = sp.simplify(line_a)
            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    text_km=f"បន្ទាត់ប៉ះស្របនឹងបន្ទាត់ {ref_line_tex}",
                    text_en=f"Tangent line is parallel to {ref_line_tex}",
                    latex=rf"{fn}'(x_0) = {_tex(target_slope)}",
                )
            )
        else:
            if sp.simplify(line_a) == 0:
                return _unsupported_task(
                    task,
                    "បន្ទាត់ដេក (a = 0) មានបន្ទាត់កែងជាបន្ទាត់ឈរ ដែលគ្មានមេគុណប្រាប់ទិសកំណត់ទេ។",
                    "Perpendicular to a horizontal line (slope 0) is vertical and has undefined slope.",
                )
            target_slope = sp.simplify(-sp.Integer(1) / line_a)
            steps.append(
                StudyStep(
                    connector_km="ដោយ",
                    connector_en="Since",
                    text_km=f"បន្ទាត់ប៉ះកែងនឹងបន្ទាត់ {ref_line_tex}",
                    text_en=f"Tangent line is perpendicular to {ref_line_tex}",
                    latex=rf"{fn}'(x_0) \cdot \left({_tex(line_a)}\right) = -1 \Rightarrow {fn}'(x_0) = {_tex(target_slope)}",
                )
            )

    assert target_slope is not None
    eq_diff = sp.simplify(sp.together(deriv - target_slope))
    valid_roots, _, complete = analyze_sign_on_domain(
        eq_diff,
        rec.domain,
        positive_exprs=ctx.positive_exprs,
    )

    if not valid_roots:
        if complete:
            final_tex = r"\emptyset"
            steps.append(
                StudyStep(
                    connector_km="ដូចនេះ",
                    connector_en="Therefore",
                    text_km="គ្មានចំណុចប៉ះដែលផ្ទៀងផ្ទាត់លក្ខខណ្ឌនេះទេ",
                    text_en="No tangent point satisfies this slope condition",
                    latex=final_tex,
                )
            )
            return StudyTaskResult(
                id=task.id,
                label=task.label,
                target_fn=rec.name,
                type=task.type,
                status="solved",
                verified=True,
                summary_km=f"រកបន្ទាត់ប៉ះតាមលក្ខខណ្ឌនៃក្រាប ({fn})",
                summary_en=f"Find conditional tangent line of ({fn})",
                final_latex=final_tex,
                steps=steps,
                data={
                    "relation": relation,
                    "target_slope_latex": _tex(target_slope),
                    "reference_line_latex": ref_line_tex,
                    "tangents": [],
                },
            )
        return _unsupported_task(
            task,
            "មិនអាចដោះស្រាយសមីការរកចំណុចប៉ះដោយស្វ័យប្រវត្តិបានទេ។",
            "Could not solve for tangency point(s) automatically.",
            status="needs_manual",
        )

    roots_tex = r" \text{ ឬ } ".join(rf"x_0 = {_tex(r)}" for r in valid_roots)
    steps.append(
        StudyStep(
            connector_km="គេបាន",
            connector_en="We get",
            latex=rf"{_tex(deriv)} = {_tex(target_slope)} \Leftrightarrow {roots_tex}",
        )
    )

    tangent_records: list[dict[str, Any]] = []
    final_eqs: list[str] = []

    is_horizontal_cond = sp.simplify(target_slope) == 0
    for idx, x0 in enumerate(valid_roots):
        y0 = _simplify_nice(rec.expr.subs(X_SYM, x0))
        if not _is_finite_real_expr(y0):
            continue
        b0 = _simplify_nice(y0 - target_slope * x0)
        rhs_tan = sp.simplify(target_slope * X_SYM + b0)
        t_lbl = "T" if len(valid_roots) == 1 else f"T_{{{idx + 1}}}"
        pt_lbl = "A" if len(valid_roots) == 1 else f"A_{{{idx + 1}}}"
        tan_tex = rf"({t_lbl}): y = {_tex(rhs_tan)}"
        ps_tex = _format_point_slope_latex(target_slope, x0, y0, rhs_tan)

        y_approx, _ = ctx.evaluate_approx(y0)
        b_approx, _ = ctx.evaluate_approx(b0)

        steps.append(
            StudyStep(
                connector_km="នោះ",
                connector_en="Hence",
                text_km="បន្ទាត់ប៉ះដេក" if is_horizontal_cond else "",
                text_en="Horizontal tangent" if is_horizontal_cond else "",
                latex=rf"{pt_lbl}\left({_tex(x0)}, {_tex(y0)}\right), \quad ({t_lbl}): {ps_tex}",
            )
        )

        final_eqs.append(tan_tex)
        tangent_records.append(
            {
                "x_latex": _tex(x0),
                "y_latex": _tex(y0),
                "y_approx": y_approx,
                "slope_latex": _tex(target_slope),
                "intercept_latex": _tex(b0),
                "intercept_approx": b_approx,
                "equation_latex": tan_tex,
                "is_horizontal": is_horizontal_cond,
            }
        )

        mf = _safe_float(target_slope)
        bf = _safe_float(b0)
        x0f = _safe_float(x0)
        y0f = _safe_float(y0)
        if mf is not None and bf is not None:
            ctx.add_tangent(
                PlotLine(
                    kind="tangent",
                    label=tan_tex,
                    latex=tan_tex,
                    slope=mf,
                    intercept=bf,
                )
            )
        if x0f is not None and y0f is not None:
            ctx.add_marker(
                PlotMarker(
                    kind="tangent_point",
                    label=f"{pt_lbl}({_tex(x0)}, {_tex(y0)})",
                    x=x0f,
                    y=y0f,
                    x_latex=_tex(x0),
                    y_latex=_tex(y0),
                )
            )

    final_tex = r", \quad ".join(final_eqs)
    steps.append(
        StudyStep(
            connector_km="ដូចនេះ",
            connector_en="Therefore",
            latex=final_tex,
        )
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"រកសមីការបន្ទាត់ប៉ះតាមលក្ខខណ្ឌនៃក្រាប ({fn})",
        summary_en=f"Find conditional tangent line of ({fn})",
        final_latex=final_tex,
        steps=steps,
        data={
            "relation": relation,
            "target_slope_latex": _tex(target_slope),
            "reference_line_latex": ref_line_tex,
            "tangents": tangent_records,
        },
    )


def _is_valid_real_y(val: Optional[sp.Expr]) -> bool:
    """Return True iff `val` is a valid extended real SymPy value (`-oo`, `+oo`, or finite real)."""
    if val is None:
        return False
    if val is sp.oo or val == -sp.oo:
        return True
    if isinstance(val, sp.AccumBounds):
        return False
    if val.has(sp.I, sp.nan, sp.zoo, sp.oo, -sp.oo):
        return False
    return _safe_float(val) is not None


def _y_compare(a: sp.Expr, b: sp.Expr) -> int:
    """Compare two extended real SymPy values (`-1`, `0`, `1`)."""
    if a == -sp.oo:
        return 0 if b == -sp.oo else -1
    if a is sp.oo:
        return 0 if b is sp.oo else 1
    if b == -sp.oo:
        return 1
    if b is sp.oo:
        return -1

    try:
        if sp.simplify(a - b) == 0:
            return 0
    except Exception:
        pass

    af = _safe_float(a)
    bf = _safe_float(b)
    if af is not None and bf is not None:
        if abs(af - bf) < 1e-9:
            return 0
        return -1 if af < bf else 1

    try:
        if bool(a < b):
            return -1
        if bool(a > b):
            return 1
    except Exception:
        pass
    return 0


def _dedup_sort_y_values(values: list[sp.Expr]) -> list[sp.Expr]:
    """Return strictly increasing unique finite SymPy y-values."""
    finite_items: list[tuple[float, sp.Expr]] = []
    for v in values:
        if v is sp.oo or v == -sp.oo:
            continue
        vf = _safe_float(v)
        if vf is None:
            continue
        finite_items.append((vf, _simplify_nice(v)))

    finite_items.sort(key=lambda item: item[0])
    out: list[sp.Expr] = []
    for _, expr in finite_items:
        if not out or _y_compare(out[-1], expr) != 0:
            out.append(expr)
    return out


def _is_x_included_in_domain(x_val: sp.Expr, rec_domain: Any) -> bool:
    """Return True iff finite `x_val` belongs to the real domain `rec_domain`."""
    if x_val is sp.oo or x_val == -sp.oo:
        return False
    xf = _safe_float(x_val)
    if xf is None:
        return False

    for ex in rec_domain.excluded_points:
        ef = _safe_float(ex)
        if ef is not None and abs(xf - ef) < 1e-8:
            return False

    if rec_domain.lower_bound != -sp.oo:
        lo_f = _safe_float(rec_domain.lower_bound)
        if lo_f is not None:
            if xf < lo_f - 1e-8:
                return False
            if abs(xf - lo_f) < 1e-8 and rec_domain.lower_open:
                return False

    if rec_domain.upper_bound is not sp.oo:
        hi_f = _safe_float(rec_domain.upper_bound)
        if hi_f is not None:
            if xf > hi_f + 1e-8:
                return False
            if abs(xf - hi_f) < 1e-8 and rec_domain.upper_open:
                return False

    return True


def _format_k_interval_latex(
    param: str,
    lo: sp.Expr,
    hi: sp.Expr,
    lo_open: bool,
    hi_open: bool,
) -> str:
    """Format a single merged interval of parameter `k` into clean MoEYS LaTeX."""
    if lo == -sp.oo and hi is sp.oo:
        return rf"\forall {param} \in \mathbb{{R}}"
    if _y_compare(lo, hi) == 0:
        return rf"{param} = {_tex(lo)}"
    if lo == -sp.oo:
        op = "<" if hi_open else r"\le"
        return rf"{param} {op} {_tex(hi)}"
    if hi is sp.oo:
        op = ">" if lo_open else r"\ge"
        return rf"{param} {op} {_tex(lo)}"
    op_l = "<" if lo_open else r"\le"
    op_r = "<" if hi_open else r"\le"
    return rf"{_tex(lo)} {op_l} {param} {op_r} {_tex(hi)}"


def _format_k_group_latex(
    param: str,
    intervals: list[tuple[sp.Expr, sp.Expr, bool, bool]],
    *,
    or_word: str,
    and_word: str,
) -> str:
    """Format a union of disjoint k-intervals sharing the same root count."""
    # Clean shorthand when the union is ℝ minus a small set of isolated points
    if (
        len(intervals) >= 2
        and intervals[0][0] == -sp.oo
        and intervals[-1][1] is sp.oo
        and all(
            lo_op and hi_op for _, _, lo_op, hi_op in intervals
        )
        and all(
            _y_compare(intervals[i][1], intervals[i + 1][0]) == 0
            for i in range(len(intervals) - 1)
        )
    ):
        excluded_pts = [intervals[i][1] for i in range(len(intervals) - 1)]
        if len(excluded_pts) == 1:
            return rf"{param} \neq {_tex(excluded_pts[0])}"
        return f" \\text{{ {and_word} }} ".join(
            rf"{param} \neq {_tex(pt)}" for pt in excluded_pts
        )

    parts = [
        _format_k_interval_latex(param, lo, hi, lo_op, hi_op)
        for lo, hi, lo_op, hi_op in intervals
    ]
    return f" \\text{{ {or_word} }} ".join(parts)


def _describe_root_count(count: int | Literal["inf"]) -> tuple[str, str]:
    """Return authentic MoEYS Khmer and English root-count descriptions."""
    if count == "inf":
        return (
            "សមីការមានឫសរាប់មិនអស់",
            "the equation has infinitely many real roots",
        )
    if count == 0:
        return (
            "សមីការគ្មានឫស",
            "the equation has no real roots",
        )
    if count == 1:
        return (
            "សមីការមានឫសតែមួយ",
            "the equation has 1 real root",
        )
    return (
        f"សមីការមានឫស {count} ផ្សេងគ្នា",
        f"the equation has {count} distinct real roots",
    )


def handle_root_discussion(ctx: StudyContext, task: StudyTaskInput) -> StudyTaskResult:
    """
    MoEYS BacII `f(x) = k` Root Discussion (`ពិភាក្សាចំនួនឫសនៃសមីការ f(x) = k តាមតម្លៃនៃ k`).

    Decomposes `D_f` into disjoint open monotone sub-intervals plus included finite
    boundary/critical points, then runs an exact SymPy sweep-line over critical y-values
    (local extrema, horizontal asymptotes, jump limits, and removable holes).
    """
    rec = ctx.get_fn(task.target_fn)
    if rec is None:
        return _unsupported_task(
            task,
            "រកមិនឃើញអនុគមន៍សម្រាប់ពិភាក្សាចំនួនឫសទេ។",
            "Target function not found.",
        )

    fn = rec.name
    raw_param = task.params.get("param_name", task.params.get("param", "k"))
    param = str(raw_param).strip().lower() if raw_param is not None else "k"
    if not re.fullmatch(r"[a-z]", param) or param in ("x", "e", "i", fn):
        param = "k"

    deriv = ctx.get_derivative(task.target_fn)

    # Reuse proven sign from linked auxiliary function or global sign proof
    known_sign: Optional[Literal[1, -1]] = None
    if rec.deriv_linked_fn is not None:
        linked_rec = ctx.get_fn(rec.deriv_linked_fn)
        if linked_rec is not None and linked_rec.proven_sign in (1, -1):
            known_sign = linked_rec.proven_sign

    if known_sign is None:
        known_sign = prove_global_sign(deriv, positive_exprs=ctx.positive_exprs)

    if sp.simplify(deriv) == 0:
        sign_intervals = [
            SignInterval(
                left=a,
                right=b,
                sign=0,
                interval_latex=format_interval_latex(a, b, True, True),
            )
            for a, b, _, _ in rec.domain.intervals
        ]
        complete = bool(sign_intervals)
    else:
        _, sign_intervals, complete = analyze_sign_on_domain(
            deriv,
            rec.domain,
            positive_exprs=ctx.positive_exprs,
            known_global_sign=known_sign,
        )
    if not complete or not sign_intervals:
        return _unsupported_task(
            task,
            f"មិនអាចសិក្សាអថេរភាពឱ្យបានពេញលេញដើម្បីពិភាក្សាចំនួនឫសនៃសមីការ {fn}(x) = {param} ទេ។",
            f"Could not completely determine monotonicity to discuss roots of {fn}(x) = {param}.",
            status="needs_manual",
        )

    # 1. Collect image ranges of every open monotone interval + constant intervals
    open_ranges: list[tuple[sp.Expr, sp.Expr]] = []
    inf_points: list[sp.Expr] = []
    boundary_candidates: list[sp.Expr] = []

    for iv in sign_intervals:
        a, b = iv.left, iv.right
        boundary_candidates.append(a)
        boundary_candidates.append(b)

        y_left = _compute_limit_safe(rec.expr, a, "+")
        y_right = _compute_limit_safe(rec.expr, b, "-")
        if not _is_valid_real_y(y_left) or not _is_valid_real_y(y_right):
            return _unsupported_task(
                task,
                f"មិនអាចគណនាលីមីតចុងចន្លោះទាំងអស់ដើម្បីពិភាក្សាសមីការ {fn}(x) = {param} បានទេ។",
                f"Could not verify all endpoint limits for {fn}(x) = {param} root discussion.",
                status="needs_manual",
            )
        assert y_left is not None and y_right is not None

        if iv.sign == 0:
            # Constant on (a, b): infinitely many roots at y = c
            c_val = y_left
            if c_val in (sp.oo, -sp.oo):
                mid_f = _pick_midpoint(a, b)
                c_val = _simplify_nice(rec.expr.subs(X_SYM, sp.Rational(str(round(mid_f, 4)))))
            if _is_valid_real_y(c_val) and c_val not in (sp.oo, -sp.oo):
                inf_points.append(_simplify_nice(c_val))
            continue

        y_lo, y_hi = (y_left, y_right) if iv.sign == 1 else (y_right, y_left)
        cmp = _y_compare(y_lo, y_hi)
        if cmp > 0:
            return _unsupported_task(
                task,
                f"តម្លៃអនុគមន៍មិនស្របតាមទិសដៅអថេរភាពសម្រាប់ {fn}(x) = {param} ទេ។",
                f"Endpoint limits were inconsistent with monotonicity for {fn}(x) = {param}.",
                status="needs_manual",
            )
        if cmp == 0:
            if y_lo not in (sp.oo, -sp.oo):
                inf_points.append(_simplify_nice(y_lo))
        else:
            open_ranges.append((y_lo, y_hi))

    # 2. Collect included finite boundary & interior critical points (deduplicated)
    included_x_floats: list[float] = []
    included_y_points: list[sp.Expr] = []
    for cand_x in boundary_candidates:
        if not _is_x_included_in_domain(cand_x, rec.domain):
            continue
        cf = _safe_float(cand_x)
        if cf is None or any(abs(cf - seen) < 1e-8 for seen in included_x_floats):
            continue
        included_x_floats.append(cf)
        try:
            y_val = _simplify_nice(rec.expr.subs(X_SYM, cand_x))
        except Exception:
            continue
        if _is_valid_real_y(y_val) and y_val not in (sp.oo, -sp.oo):
            included_y_points.append(y_val)

    # 3. Exact sorted unique critical y-values
    raw_crit_ys: list[sp.Expr] = []
    for r_lo, r_hi in open_ranges:
        raw_crit_ys.append(r_lo)
        raw_crit_ys.append(r_hi)
    raw_crit_ys.extend(included_y_points)
    raw_crit_ys.extend(inf_points)
    crit_ys = _dedup_sort_y_values(raw_crit_ys)

    # 4. Partition ℝ into elementary atomic cells & count roots exactly
    atomic_cells: list[tuple[sp.Expr, sp.Expr, bool, bool, int | Literal["inf"]]] = []

    def _count_open_cell(c_lo: sp.Expr, c_hi: sp.Expr) -> int:
        cnt = 0
        for r_lo, r_hi in open_ranges:
            if _y_compare(r_lo, c_lo) <= 0 and _y_compare(c_hi, r_hi) <= 0:
                cnt += 1
        return cnt

    def _count_point_cell(y_pt: sp.Expr) -> int | Literal["inf"]:
        for ip in inf_points:
            if _y_compare(y_pt, ip) == 0:
                return "inf"
        cnt = 0
        for r_lo, r_hi in open_ranges:
            if _y_compare(r_lo, y_pt) < 0 and _y_compare(y_pt, r_hi) < 0:
                cnt += 1
        for yp in included_y_points:
            if _y_compare(yp, y_pt) == 0:
                cnt += 1
        return cnt

    if not crit_ys:
        atomic_cells.append((-sp.oo, sp.oo, True, True, _count_open_cell(-sp.oo, sp.oo)))
    else:
        atomic_cells.append((-sp.oo, crit_ys[0], True, True, _count_open_cell(-sp.oo, crit_ys[0])))
        for i, y_pt in enumerate(crit_ys):
            atomic_cells.append((y_pt, y_pt, False, False, _count_point_cell(y_pt)))
            if i < len(crit_ys) - 1:
                nxt = crit_ys[i + 1]
                atomic_cells.append((y_pt, nxt, True, True, _count_open_cell(y_pt, nxt)))
        atomic_cells.append((crit_ys[-1], sp.oo, True, True, _count_open_cell(crit_ys[-1], sp.oo)))

    # 5. Merge adjacent atomic cells with the exact same root count
    merged: list[tuple[sp.Expr, sp.Expr, bool, bool, int | Literal["inf"]]] = []
    for cell in atomic_cells:
        lo, hi, lo_op, hi_op, cnt = cell
        if merged and merged[-1][4] == cnt and _y_compare(merged[-1][1], lo) == 0:
            prev_lo, _, prev_lo_op, _, _ = merged[-1]
            merged[-1] = (prev_lo, hi, prev_lo_op, hi_op, cnt)
        else:
            merged.append(cell)

    # 6. Group merged intervals by root count (ordered: 0, 1, 2, ..., inf)
    grouped: dict[int | Literal["inf"], list[tuple[sp.Expr, sp.Expr, bool, bool]]] = {}
    for lo, hi, lo_op, hi_op, cnt in merged:
        grouped.setdefault(cnt, []).append((lo, hi, lo_op, hi_op))

    def _sort_count_key(c: int | Literal["inf"]) -> tuple[int, int]:
        return (1, 0) if c == "inf" else (0, int(c))

    cases_data: list[dict[str, Any]] = []
    summary_lines: list[str] = []

    for cnt in sorted(grouped.keys(), key=_sort_count_key):
        ivs = grouped[cnt]
        cond_km = _format_k_group_latex(param, ivs, or_word="ឬ", and_word="និង")
        cond_en = _format_k_group_latex(param, ivs, or_word="or", and_word="and")
        desc_km, desc_en = _describe_root_count(cnt)

        cases_data.append(
            {
                "condition_latex": cond_km,
                "condition_latex_en": cond_en,
                "root_count": cnt,
                "description_km": desc_km,
                "description_en": desc_en,
                "intervals": [
                    {
                        "lower_latex": _fmt_x_node(lo),
                        "upper_latex": _fmt_x_node(hi),
                        "lower_open": lo_op,
                        "upper_open": hi_op,
                    }
                    for lo, hi, lo_op, hi_op in ivs
                ],
            }
        )
        summary_lines.append(rf"{cond_km} \Rightarrow \text{{{desc_km}}}")

    # 7. Build concise MoEYS BacII steps (setup + reference values; cases table renders under `ដូចនេះ:`)
    steps: list[StudyStep] = [
        StudyStep(
            connector_km="គេមាន",
            connector_en="Given",
            text_km=f"ចំនួនឫសនៃសមីការ {fn}(x) = {param} គឺជាចំនួនចំណុចប្រសព្វរវាងក្រាប (C) និងបន្ទាត់ដេក (d): y = {param} ។",
            text_en=f"The number of real roots of {fn}(x) = {param} equals the number of intersections between curve (C) and the horizontal line y = {param}.",
            latex=rf"{fn}(x) = {param}",
        ),
        StudyStep(
            connector_km="តាម",
            connector_en="From",
            text_km=f"តារាងអថេរភាពនៃអនុគមន៍ {fn} លើដែនកំណត់:",
            text_en=f"the variation table of {fn} on its domain:",
            latex=rf"D_{{{fn}}} = {rec.domain.domain_latex}",
        ),
    ]

    if crit_ys:
        crit_tex = r", \; ".join(rf"y = {_tex(y)}" for y in crit_ys)
        steps.append(
            StudyStep(
                connector_km="ដោយ",
                connector_en="With",
                text_km="តម្លៃសំខាន់ៗតាមអ័ក្សអរដោនេ (បរមា អាស៊ីមតូតដេក ឬចុងដែនកំណត់):",
                text_en="key y-axis thresholds (extrema, horizontal asymptotes, or domain boundaries):",
                latex=crit_tex,
            )
        )

    final_tex = (
        r"\begin{cases} " + r" \\ ".join(summary_lines) + r" \end{cases}"
        if len(summary_lines) > 1
        else (summary_lines[0] if summary_lines else "")
    )

    return StudyTaskResult(
        id=task.id,
        label=task.label,
        target_fn=rec.name,
        type=task.type,
        status="solved",
        verified=True,
        summary_km=f"ពិភាក្សាចំនួនឫសនៃសមីការ {fn}(x) = {param} តាមតម្លៃនៃ {param}",
        summary_en=f"Discuss the number of real roots of {fn}(x) = {param}",
        final_latex=final_tex,
        steps=steps,
        data={
            "param_name": param,
            "cases": cases_data,
            "critical_y_latex": [_tex(y) for y in crit_ys],
        },
    )


TASK_HANDLERS = {
    "domain": handle_domain,
    "rewrite_verify": handle_rewrite_verify,
    "limits": handle_limits,
    "asymptotes": handle_asymptotes,
    "relative_position": handle_relative_position,
    "derivative_verify": handle_derivative_verify,
    "variation_table": handle_variation_table,
    "tangent_line": handle_tangent_line,
    "ivt_root": handle_ivt_root,
    "evaluate_points": handle_evaluate_points,
    "parity": handle_parity,
    "sign_study": handle_sign_study,
    "auxiliary_derivative": handle_auxiliary_derivative,
    "area": handle_area,
    "symmetry": handle_symmetry,
    "inflection_point": handle_inflection_point,
    "tangent_condition": handle_tangent_condition,
    "root_discussion": handle_root_discussion,
}
