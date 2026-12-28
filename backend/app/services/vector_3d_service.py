r"""
Dedicated Grade 12 3D Vectors & Space Geometry Service (`វ៉ិចទ័រក្នុងលំហ`)

Extends the vector solver engine with BacII Grade 12 3D operations:
  1. Unit vector (`\hat{u} = \frac{\vec{u}}{\|\vec{u}\|}`) with zero-vector guard
  2. Scalar triple product (`[\vec{u}, \vec{v}, \vec{w}] = (\vec{u} \times \vec{v}) \cdot \vec{w}`)
  3. Coplanarity check for 3 vectors or 4 points
  4. Volume of parallelepiped (`V = |[\vec{u}, \vec{v}, \vec{w}]|`)
  5. Plane-to-plane relative position (parallel, coincident, perpendicular, intersecting)
  6. Point-to-line distance (`d(M, d) = \frac{\|\overrightarrow{AM} \times \vec{u}\|}{\|\vec{u}\|}`)
  7. Distance between parallel planes (`d((P), (Q)) = \frac{|d_1 - d_2|}{\sqrt{a^2 + b^2 + c^2}}`)
  8. Line-plane intersection point (with parallel and contained guards)
  9. Safe 3D line Cartesian/symmetric form handling zero direction components without division by zero

Every step and final answer is independently verified symbolically via SymPy
(`sympy.Matrix` / exact rationals & simplified radicals — never raw `eval()` or
unsafe `sympify()`), formatted in formal Cambodian MoEYS Grade 12 `អត្រាកំណែ` style.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

import sympy as sp

from app.solvers.vectors_3d.schemas import ScalarInput, VectorOperationInput
from app.solvers.vectors_3d.vec3d_solver import _plane_eq_tex
from app.templates import khmer_phrases as kp


VecN = tuple[sp.Expr, ...]


# ---------------------------------------------------------------------------
# Pure Exact Formatting & SymPy Matrix Helpers
# ---------------------------------------------------------------------------

def _tex(expr: sp.Expr) -> str:
    return sp.latex(sp.simplify(expr))


def _paren_if_neg(expr: sp.Expr) -> str:
    val = sp.simplify(expr)
    s = _tex(val)
    if val.is_real and val < 0:
        return f"({s})"
    if r"\sqrt" in s or r"\frac" in s:
        return f"({s})"
    if "+" in s or (len(s) > 1 and "-" in s[1:]):
        return f"({s})"
    return s


def _wrap_factor(expr: sp.Expr) -> str:
    return f"({_tex(expr)})"


def _plain_tuple_tex(v: VecN) -> str:
    inner = ", ".join(_tex(c) for c in v)
    if any(r"\frac" in _tex(c) or r"\sqrt" in _tex(c) for c in v):
        return rf"\left({r',\; '.join(_tex(c) for c in v)}\right)"
    return f"({inner})"


def _vec_sym(name: str) -> str:
    return rf"\overrightarrow{{{name}}}" if len(name) > 1 else rf"\vec{{{name}}}"


def _det2_tex(a: sp.Expr, b: sp.Expr, c: sp.Expr, d: sp.Expr) -> str:
    return rf"\begin{{vmatrix}} {_tex(a)} & {_tex(b)} \\ {_tex(c)} & {_tex(d)} \end{{vmatrix}}"


def _cross_dets_tex(u: VecN, v: VecN) -> str:
    d1 = _det2_tex(u[1], u[2], v[1], v[2])
    d2 = _det2_tex(u[2], u[0], v[2], v[0])
    d3 = _det2_tex(u[0], u[1], v[0], v[1])
    return rf"\left({d1},\; {d2},\; {d3}\right)"


def _sub_expr_tex(b_val: sp.Expr, a_val: sp.Expr) -> str:
    b_s = sp.simplify(b_val)
    a_s = sp.simplify(a_val)
    if a_s.is_real and a_s < 0:
        return f"{_tex(b_s)} + {_tex(-a_s)}"
    if "+" in _tex(a_s) or (len(_tex(a_s)) > 1 and "-" in _tex(a_s)[1:]):
        return f"{_tex(b_s)} - ({_tex(a_s)})"
    return f"{_tex(b_s)} - {_tex(a_s)}"


def _format_parametric_coord(var_name: str, p0: sp.Expr, d: sp.Expr) -> str:
    p0_s = sp.simplify(p0)
    d_s = sp.simplify(d)
    if d_s == 0:
        return f"{var_name} = {_tex(p0_s)}"
    if d_s == 1:
        t_pos = "t"
    elif d_s == -1:
        t_pos = "-t"
    else:
        t_pos = f"{_tex(d_s)}t"
    if p0_s == 0:
        return f"{var_name} = {t_pos}"
    if d_s.is_real and d_s < 0:
        abs_d = sp.simplify(-d_s)
        t_part = "t" if abs_d == 1 else f"{_tex(abs_d)}t"
        return f"{var_name} = {_tex(p0_s)} - {t_part}"
    return f"{var_name} = {_tex(p0_s)} + {t_pos}"


def _format_symmetric_ratio(var_name: str, p0: sp.Expr, d: sp.Expr) -> str:
    p0_s = sp.simplify(p0)
    d_s = sp.simplify(d)
    if p0_s == 0:
        num = var_name
    elif p0_s.is_real and p0_s < 0:
        num = f"{var_name} + {_tex(-p0_s)}"
    else:
        num = f"{var_name} - {_tex(p0_s)}"
    return rf"\frac{{{num}}}{{{_tex(d_s)}}}"


def _mat(v: VecN) -> sp.Matrix:
    return sp.Matrix(list(v))


def _vec_sub(b: VecN, a: VecN) -> VecN:
    return tuple(sp.simplify(bi - ai) for bi, ai in zip(b, a))


def _vec_dot(u: VecN, v: VecN) -> sp.Expr:
    return sp.simplify(sum(a * b for a, b in zip(u, v)))


def _vec_norm(u: VecN) -> sp.Expr:
    return sp.simplify(sp.sqrt(sum(a**2 for a in u)))


def _vec_cross3(u: VecN, v: VecN) -> VecN:
    return (
        sp.simplify(u[1] * v[2] - u[2] * v[1]),
        sp.simplify(u[2] * v[0] - u[0] * v[2]),
        sp.simplify(u[0] * v[1] - u[1] * v[0]),
    )


def _is_zero_vec(u: VecN) -> bool:
    return all(sp.simplify(c) == 0 for c in u)


def _vectors_equal_sympy(a: VecN, b: VecN) -> bool:
    if len(a) != len(b):
        return False
    return all(sp.simplify(x - y) == 0 for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Safe 3D Line Cartesian Form (handles zero direction components cleanly)
# ---------------------------------------------------------------------------

def build_safe_cartesian_line_latex(
    anchor_pt: VecN,
    dir_vec: VecN,
    dimension: int,
) -> str:
    """
    Build a division-by-zero-safe Cartesian/symmetric equation for a 2D/3D line:
      - All nonzero components:  (x - x0)/a = (y - y0)/b = (z - z0)/c
      - One zero component (e.g. a = 0): \\begin{cases} x = x_0 \\\\ (y - y_0)/b = (z - z_0)/c \\end{cases}
      - Two zero components (e.g. a = 0, b = 0): \\begin{cases} x = x_0 \\\\ y = y_0 \\end{cases}
    """
    axis_names = ("x", "y", "z")[:dimension]
    zero_eqs: list[str] = []
    ratios: list[str] = []
    for var_n, p0, dv in zip(axis_names, anchor_pt, dir_vec):
        if sp.simplify(dv) == 0:
            zero_eqs.append(f"{var_n} = {_tex(p0)}")
        else:
            ratios.append(_format_symmetric_ratio(var_n, p0, dv))

    if not zero_eqs:
        return " = ".join(ratios)

    lines = list(zero_eqs)
    if len(ratios) >= 2:
        lines.append(" = ".join(ratios))
    if len(lines) == 1:
        return lines[0]
    return r"\begin{cases} " + r" \\ ".join(lines) + r" \end{cases}"


# ---------------------------------------------------------------------------
# Internal Helpers for Resolving 3-Vector Triples, Lines & Planes
# ---------------------------------------------------------------------------

def _resolve_three_vectors_or_four_points(
    ctx: Any,
    op: VectorOperationInput,
    error_cls: type[Exception],
    op_name_km: str,
) -> tuple[tuple[str, str, str], tuple[VecN, VecN, VecN], Optional[list[str]]]:
    """
    Resolve either 3 vectors (`u`, `v`, `w`) OR 4 points (`points=[A, B, C, D]` -> AB, AC, AD).
    Returns `((name1, name2, name3), (vec1, vec2, vec3), points_list_or_none)`.
    """
    if op.u and op.v and op.w:
        n1, v1 = ctx.resolve_vector(op.u, emit_if_point_pair=True)
        n2, v2 = ctx.resolve_vector(op.v, emit_if_point_pair=True)
        n3, v3 = ctx.resolve_vector(op.w, emit_if_point_pair=True)
        return (n1, n2, n3), (v1, v2, v3), None

    if op.points and len(op.points) == 4:
        a_n, b_n, c_n, d_n = (p.strip() for p in op.points)
        ab_key, ac_key, ad_key = f"{a_n}{b_n}", f"{a_n}{c_n}", f"{a_n}{d_n}"
        _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
        _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
        _, ad_vec = ctx.resolve_vector(ad_key, emit_if_point_pair=True)
        return (ab_key, ac_key, ad_key), (ab_vec, ac_vec, ad_vec), [a_n, b_n, c_n, d_n]

    raise error_cls(
        f"ត្រូវការវ៉ិចទ័រ ៣ (u, v, w) ឬចំណុច ៤ (A, B, C, D) សម្រាប់{op_name_km}។",
        "Requires 3 vectors (u, v, w) or 4 points (A, B, C, D).",
    )


def _resolve_line_anchor_and_direction(
    ctx: Any,
    op: VectorOperationInput,
    parse_scalar: Callable[[ScalarInput], sp.Expr],
    error_cls: type[Exception],
    *,
    allow_point_field_as_anchor: bool = True,
) -> tuple[str, VecN, str, VecN]:
    """
    Resolve a 3D line's anchor point A(x0, y0, z0) and direction vector u(a, b, c).
    Supports:
      - `from_pt` + `to_pt` (2-point line AB)
      - `line_point` (or `point` when allowed) + `direction` / `vec` / `u`
      - `line_point_coords` + `direction` / `vec` / `u`
    """
    # Mode 1: 2 distinct points (from_pt + to_pt)
    if op.from_pt and op.to_pt and op.direction is None and not op.vec and not op.u:
        a_n = op.from_pt.strip()
        b_n = op.to_pt.strip()
        anchor_pt = ctx.get_point(a_n)
        vname, dir_vec = ctx.resolve_vector(f"{a_n}{b_n}", emit_if_point_pair=True)
        return a_n, anchor_pt, _vec_sym(vname), dir_vec

    # Mode 2: Anchor point + explicit direction or vector reference
    anchor_name = ""
    anchor_pt: Optional[VecN] = None

    if op.line_point:
        anchor_name = op.line_point.strip()
        anchor_pt = ctx.get_point(anchor_name)
    elif op.from_pt:
        anchor_name = op.from_pt.strip()
        anchor_pt = ctx.get_point(anchor_name)
    elif op.line_point_coords is not None:
        if len(op.line_point_coords) != ctx.dimension:
            raise error_cls(
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
            )
        anchor_name = "A"
        anchor_pt = tuple(parse_scalar(c) for c in op.line_point_coords)
    elif allow_point_field_as_anchor and op.point:
        anchor_name = op.point.strip()
        anchor_pt = ctx.get_point(anchor_name)

    if anchor_pt is None:
        raise error_cls(
            "ខ្វះចំណុចដែលបន្ទាត់កាត់តាម។",
            "Missing anchor point on the line.",
        )

    if op.direction is not None:
        if len(op.direction) != ctx.dimension:
            raise error_cls(
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
            )
        dir_vec: VecN = tuple(parse_scalar(v) for v in op.direction)
        dir_sym = r"\vec{u}"
    elif op.vec or op.u:
        vname, dir_vec = ctx.resolve_vector(op.vec or op.u or "", emit_if_point_pair=True)
        dir_sym = _vec_sym(vname)
    else:
        raise error_cls(
            "ខ្វះវ៉ិចទ័រប្រាប់ទិសនៃបន្ទាត់។",
            "Missing direction vector for the line.",
        )

    if _is_zero_vec(dir_vec):
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    return anchor_name, anchor_pt, dir_sym, dir_vec


# ---------------------------------------------------------------------------
# 1. Unit Vector (2D & 3D, guarded against zero vector)
# ---------------------------------------------------------------------------

def exec_unit_vector(
    ctx: Any,
    op: VectorOperationInput,
    error_cls: type[Exception],
) -> None:
    if op.from_pt and op.to_pt:
        ref = f"{op.from_pt.strip()}{op.to_pt.strip()}"
    elif op.vec or op.u:
        ref = (op.vec or op.u or "").strip()
    else:
        raise error_cls(
            "ខ្វះវ៉ិចទ័រសម្រាប់រកវ៉ិចទ័រឯកតា។",
            "Missing vector reference for unit_vector.",
        )

    name, vec = ctx.resolve_vector(ref, emit_if_point_pair=True)
    if _is_zero_vec(vec):
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    sq_sum = sp.simplify(sum(c**2 for c in vec))
    norm_val = sp.simplify(sp.sqrt(sq_sum))
    unit_vec: VecN = tuple(sp.radsimp(sp.simplify(c / norm_val)) for c in vec)

    # Independent SymPy Matrix verification: ||u_hat|| == 1 and u_hat || u (same direction)
    truth_norm = _mat(unit_vec).norm()
    if sp.simplify(truth_norm - 1) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if sp.simplify(_vec_dot(unit_vec, vec) - norm_val) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    vsym = _vec_sym(name)
    hat_sym = rf"\hat{{{name}}}" if len(name) == 1 else rf"\vec{{e}}_{{{name}}}"
    raw_sq = " + ".join(f"{_paren_if_neg(c)}^2" for c in vec)
    uv_km, uv_en = kp.vec3d_unit_vector_explanation()

    ctx.add_step(
        rf"{hat_sym} = \frac{{{vsym}}}{{\|{vsym}\|}}",
        connector_km="តាមរូបមន្ត",
        explanation_km=uv_km,
        explanation_en=uv_en,
    )
    ctx.add_step(
        rf"\|{vsym}\| = \sqrt{{{raw_sq}}} = \sqrt{{{_tex(sq_sum)}}} = {_tex(norm_val)}",
        connector_km="គេបាន",
        explanation_km=uv_km,
        explanation_en=uv_en,
    )
    ctx.add_step(
        rf"{hat_sym} = \frac{{1}}{{{_tex(norm_val)}}}{_plain_tuple_tex(vec)} = {_plain_tuple_tex(unit_vec)}",
        connector_km="នោះ",
        explanation_km=uv_km,
        explanation_en=uv_en,
    )

    final_tex = rf"{hat_sym} = {_plain_tuple_tex(unit_vec)}"
    ctx.results.setdefault("unit_vectors", {})[name] = {
        "norm_latex": _tex(norm_val),
        "unit_vector": [_tex(c) for c in unit_vec],
        "unit_vector_latex": _plain_tuple_tex(unit_vec),
    }
    ctx.results["unit_vector"] = ctx.results["unit_vectors"][name]
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 2. Scalar Triple Product [u, v, w] = (u × v) · w (3D only)
# ---------------------------------------------------------------------------

def exec_scalar_triple_product(
    ctx: Any,
    op: VectorOperationInput,
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    (n1, n2, n3), (v1, v2, v3), _ = _resolve_three_vectors_or_four_points(
        ctx, op, error_cls, "គណនាផលគុណចម្រុះ"
    )
    s1, s2, s3 = _vec_sym(n1), _vec_sym(n2), _vec_sym(n3)

    cr = _vec_cross3(v1, v2)
    tp = _vec_dot(cr, v3)
    truth_det = sp.simplify(sp.Matrix([list(v1), list(v2), list(v3)]).det())
    if sp.simplify(tp - truth_det) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    tp_km, tp_en = kp.vec3d_scalar_triple_product_explanation()
    dot_terms = " + ".join(f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(cr, v3))

    ctx.add_step(
        rf"\left[{s1},\; {s2},\; {s3}\right] = \left({s1} \times {s2}\right) \cdot {s3}",
        connector_km="តាមរូបមន្ត",
        explanation_km=tp_km,
        explanation_en=tp_en,
    )
    ctx.add_step(
        rf"{s1} \times {s2} = {_cross_dets_tex(v1, v2)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    ctx.add_step(
        rf"\left({s1} \times {s2}\right) \cdot {s3} = {dot_terms} = {_tex(tp)}",
        connector_km="គេបាន",
        explanation_km=tp_km,
        explanation_en=tp_en,
    )

    final_tex = rf"\left[{s1},\; {s2},\; {s3}\right] = {_tex(tp)}"
    ctx.results["scalar_triple_product"] = {
        "vectors": [n1, n2, n3],
        "cross": [_tex(c) for c in cr],
        "value_latex": _tex(tp),
        "is_coplanar": bool(tp == 0),
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 3. Coplanarity Check for 3 Vectors (extends existing 4-point coplanar)
# ---------------------------------------------------------------------------

def exec_coplanar_three_vectors(
    ctx: Any,
    op: VectorOperationInput,
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )
    if not (op.u and op.v and op.w):
        raise error_cls(
            "ត្រូវការវ៉ិចទ័រ ៣ (u, v, w) ឬចំណុច ៤ សម្រាប់ពិនិត្យភាពរួមប្លង់។",
            "coplanar requires 3 vectors (u, v, w) or 4 point names.",
        )

    n1, v1 = ctx.resolve_vector(op.u, emit_if_point_pair=True)
    n2, v2 = ctx.resolve_vector(op.v, emit_if_point_pair=True)
    n3, v3 = ctx.resolve_vector(op.w, emit_if_point_pair=True)
    s1, s2, s3 = _vec_sym(n1), _vec_sym(n2), _vec_sym(n3)

    cr = _vec_cross3(v1, v2)
    tp = _vec_dot(cr, v3)
    truth_det = sp.simplify(sp.Matrix([list(v1), list(v2), list(v3)]).det())
    if sp.simplify(tp - truth_det) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    cop_km, cop_en = kp.vec3d_coplanar_explanation()
    dot_terms = " + ".join(f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(cr, v3))

    ctx.add_step(
        rf"{s1} \times {s2} = {_cross_dets_tex(v1, v2)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    ctx.add_step(
        rf"\left({s1} \times {s2}\right) \cdot {s3} = {dot_terms} = {_tex(tp)}",
        connector_km="គេបាន",
        explanation_km=cop_km,
        explanation_en=cop_en,
    )

    is_cop = bool(tp == 0)
    if is_cop:
        ctx.add_step(
            rf"\Rightarrow \left({s1} \times {s2}\right) \cdot {s3} = 0",
            is_continuation=True,
            explanation_km=cop_km,
            explanation_en=cop_en,
        )
        final_tex = rf"\text{{បីវ៉ិចទ័រ }} {s1},\; {s2},\; {s3} \text{{ រួមប្លង់}}"
    else:
        ctx.add_step(
            rf"\Rightarrow \left({s1} \times {s2}\right) \cdot {s3} \neq 0",
            is_continuation=True,
            explanation_km=cop_km,
            explanation_en=cop_en,
        )
        final_tex = rf"\text{{បីវ៉ិចទ័រ }} {s1},\; {s2},\; {s3} \text{{ មិនរួមប្លង់ទេ}}"

    ctx.results["coplanar"] = {
        "vectors": [n1, n2, n3],
        "triple_product_latex": _tex(tp),
        "is_coplanar": is_cop,
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 4. Volume of Parallelepiped V = |[u, v, w]| (3D only)
# ---------------------------------------------------------------------------

def exec_parallelepiped_volume(
    ctx: Any,
    op: VectorOperationInput,
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    (n1, n2, n3), (v1, v2, v3), pts_list = _resolve_three_vectors_or_four_points(
        ctx, op, error_cls, "គណនាមាឌប្រលេឡេពីប៉ែត"
    )
    s1, s2, s3 = _vec_sym(n1), _vec_sym(n2), _vec_sym(n3)

    cr = _vec_cross3(v1, v2)
    tp = _vec_dot(cr, v3)
    vol = sp.simplify(sp.Abs(tp))
    truth_vol = sp.simplify(sp.Abs(sp.Matrix([list(v1), list(v2), list(v3)]).det()))
    if sp.simplify(vol - truth_vol) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    pv_km, pv_en = kp.vec3d_parallelepiped_volume_explanation()
    dot_terms = " + ".join(f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(cr, v3))

    ctx.add_step(
        rf"{s1} \times {s2} = {_cross_dets_tex(v1, v2)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    ctx.add_step(
        rf"\left({s1} \times {s2}\right) \cdot {s3} = {dot_terms} = {_tex(tp)}",
        connector_km="គេបាន",
        explanation_km=pv_km,
        explanation_en=pv_en,
    )
    ctx.add_step(
        rf"V = \left|\left({s1} \times {s2}\right) \cdot {s3}\right| = |{_tex(tp)}| = {_tex(vol)}",
        connector_km="តាមរូបមន្ត",
        explanation_km=pv_km,
        explanation_en=pv_en,
    )

    if vol == 0:
        final_tex = r"V = 0 \text{ ឯកតាមាឌ (វ៉ិចទ័រទាំងបីរួមប្លង់)}"
    else:
        final_tex = rf"V = {_tex(vol)} \text{{ ឯកតាមាឌ}}"

    ctx.results["parallelepiped_volume"] = {
        "vectors": [n1, n2, n3],
        "points": pts_list,
        "triple_product_latex": _tex(tp),
        "volume_latex": _tex(vol),
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 5. Parallel / Perpendicular Plane Relation (3D only)
# ---------------------------------------------------------------------------

def exec_plane_relation(
    ctx: Any,
    op: VectorOperationInput,
    parse_scalar: Callable[[ScalarInput], sp.Expr],
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )
    if (
        op.plane_coeffs is None
        or len(op.plane_coeffs) != 4
        or op.plane2_coeffs is None
        or len(op.plane2_coeffs) != 4
    ):
        raise error_cls(
            "ត្រូវការមេគុណប្លង់ទាំងពីរ plane_coeffs និង plane2_coeffs [a, b, c, d]។",
            "plane_relation requires plane_coeffs and plane2_coeffs each with 4 scalars [a, b, c, d].",
        )

    a1, b1, c1, d1 = (parse_scalar(v) for v in op.plane_coeffs)
    a2, b2, c2, d2 = (parse_scalar(v) for v in op.plane2_coeffs)
    n1: VecN = (a1, b1, c1)
    n2: VecN = (a2, b2, c2)

    if _is_zero_vec(n1) or _is_zero_vec(n2):
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    p1_lbl = f"({(op.label or 'P').strip().strip('()') or 'P'})"
    p2_lbl = f"({(op.plane2_label or 'Q').strip().strip('()') or 'Q'})"
    eq1_tex = _plane_eq_tex(a1, b1, c1, d1)
    eq2_tex = _plane_eq_tex(a2, b2, c2, d2)

    cr = _vec_cross3(n1, n2)
    dot_val = _vec_dot(n1, n2)
    if not _vectors_equal_sympy(cr, tuple(_mat(n1).cross(_mat(n2)))):
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if sp.simplify(dot_val - _mat(n1).dot(_mat(n2))) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    pr_km, pr_en = kp.vec3d_plane_relation_explanation()
    ctx.add_step(
        rf"{p1_lbl}:\; {eq1_tex},\quad {p2_lbl}:\; {eq2_tex}",
        connector_km="គេមាន",
        explanation_km=pr_km,
        explanation_en=pr_en,
    )
    ctx.add_step(
        rf"\vec{{n}}_1 = {_plain_tuple_tex(n1)},\quad \vec{{n}}_2 = {_plain_tuple_tex(n2)}",
        connector_km="គេបាន",
        inline_note_km="វ៉ិចទ័រណរម៉ាល់នៃប្លង់ទាំងពីរ",
        inline_note_en="normal vectors of both planes",
        explanation_km=pr_km,
        explanation_en=pr_en,
    )

    is_parallel = False
    is_coincident = False
    is_perpendicular = False

    if _is_zero_vec(cr):
        # Find proportionality factor k such that n2 = k * n1
        k_val = sp.Integer(1)
        for c_1, c_2 in zip(n1, n2):
            if sp.simplify(c_1) != 0:
                k_val = sp.simplify(c_2 / c_1)
                break
        is_coincident = sp.simplify(d2 - k_val * d1) == 0
        is_parallel = not is_coincident
        ctx.add_step(
            rf"\vec{{n}}_1 \times \vec{{n}}_2 = {_cross_dets_tex(n1, n2)} = (0, 0, 0)",
            connector_km="គេបាន",
            explanation_km=pr_km,
            explanation_en=pr_en,
        )
        if is_coincident:
            relation = "coincident"
            ctx.add_step(
                rf"\vec{{n}}_2 = {_tex(k_val)}\vec{{n}}_1 \text{{ និង }} d_2 = {_tex(k_val)}d_1",
                connector_km="ដោយ",
                explanation_km=pr_km,
                explanation_en=pr_en,
            )
            final_tex = rf"{p1_lbl} \equiv {p2_lbl} \text{{ (ប្លង់ទាំងពីរត្រួតស៊ីគ្នា)}}"
        else:
            relation = "parallel"
            ctx.add_step(
                rf"\vec{{n}}_2 = {_tex(k_val)}\vec{{n}}_1 \text{{ តែ }} d_2 \neq {_tex(k_val)}d_1",
                connector_km="ដោយ",
                explanation_km=pr_km,
                explanation_en=pr_en,
            )
            final_tex = rf"{p1_lbl} \parallel {p2_lbl} \text{{ (ប្លង់ទាំងពីរស្របគ្នា)}}"
    else:
        dot_terms = " + ".join(
            f"{_wrap_factor(x)}{_wrap_factor(y)}" for x, y in zip(n1, n2)
        )
        ctx.add_step(
            rf"\vec{{n}}_1 \cdot \vec{{n}}_2 = {dot_terms} = {_tex(dot_val)}",
            connector_km="គេបាន",
            explanation_km=pr_km,
            explanation_en=pr_en,
        )
        if dot_val == 0:
            is_perpendicular = True
            relation = "perpendicular"
            final_tex = rf"{p1_lbl} \perp {p2_lbl} \text{{ (ប្លង់ទាំងពីរកែងគ្នា)}}"
        else:
            relation = "intersecting"
            final_tex = rf"{p1_lbl} \text{{ និង }} {p2_lbl} \text{{ កាត់គ្នា (មិនស្រប និងមិនកែងគ្នា)}}"

    ctx.results["plane_relation"] = {
        "relation": relation,
        "is_parallel": is_parallel,
        "is_coincident": is_coincident,
        "is_perpendicular": is_perpendicular,
        "dot_latex": _tex(dot_val),
        "cross": [_tex(c) for c in cr],
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 6. Point-to-Line Distance d(M, d) = ||AM × u|| / ||u|| (3D)
# ---------------------------------------------------------------------------

def exec_point_to_line_distance(
    ctx: Any,
    op: VectorOperationInput,
    parse_scalar: Callable[[ScalarInput], sp.Expr],
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    m_name = (op.point or "").strip()
    if not m_name:
        raise error_cls(
            "ខ្វះចំណុច M សម្រាប់គណនាចម្ងាយពីចំណុចទៅបន្ទាត់។",
            "Missing target point name for point_to_line_distance.",
        )
    m_pt = ctx.get_point(m_name)
    line_label = (op.label or "d").strip().strip("()") or "d"
    ln_lbl = f"({line_label})"

    # Allow 2-point line via `points=[A, B]` if `from_pt`/`to_pt` not set
    if (
        not op.from_pt
        and not op.to_pt
        and not op.line_point
        and op.line_point_coords is None
        and op.points
        and len(op.points) == 2
    ):
        a_n, b_n = op.points[0].strip(), op.points[1].strip()
        anchor_name = a_n
        anchor_pt = ctx.get_point(a_n)
        vname, dir_vec = ctx.resolve_vector(f"{a_n}{b_n}", emit_if_point_pair=True)
        dir_sym = _vec_sym(vname)
        if _is_zero_vec(dir_vec):
            raise error_cls(
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )
    else:
        anchor_name, anchor_pt, dir_sym, dir_vec = _resolve_line_anchor_and_direction(
            ctx, op, parse_scalar, error_cls, allow_point_field_as_anchor=False
        )

    am_vec = _vec_sub(m_pt, anchor_pt)
    am_sym = rf"\overrightarrow{{{anchor_name}{m_name}}}"
    cr = _vec_cross3(am_vec, dir_vec)
    cr_sq = sp.simplify(sum(c**2 for c in cr))
    u_sq = sp.simplify(sum(c**2 for c in dir_vec))
    cr_norm = sp.simplify(sp.sqrt(cr_sq))
    u_norm = sp.simplify(sp.sqrt(u_sq))
    dist = sp.radsimp(sp.simplify(cr_norm / u_norm))

    # Independent SymPy Matrix verification
    truth = sp.simplify(
        (_mat(m_pt) - _mat(anchor_pt)).cross(_mat(dir_vec)).norm() / _mat(dir_vec).norm()
    )
    if sp.simplify(dist - truth) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    pld_km, pld_en = kp.vec3d_point_to_line_distance_explanation()
    sub_am = r",\; ".join(_sub_expr_tex(mi, ai) for mi, ai in zip(m_pt, anchor_pt))

    ctx.add_step(
        rf"d\left({m_name},\; {ln_lbl}\right) = \frac{{\|{am_sym} \times {dir_sym}\|}}{{\|{dir_sym}\|}}",
        connector_km="តាមរូបមន្ត",
        explanation_km=pld_km,
        explanation_en=pld_en,
    )
    ctx.add_step(
        rf"{am_sym} = ({sub_am}) = {_plain_tuple_tex(am_vec)},\quad {dir_sym} = {_plain_tuple_tex(dir_vec)}",
        connector_km="គេបាន",
        explanation_km=pld_km,
        explanation_en=pld_en,
    )
    ctx.add_step(
        rf"{am_sym} \times {dir_sym} = {_cross_dets_tex(am_vec, dir_vec)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=pld_km,
        explanation_en=pld_en,
    )
    ctx.add_step(
        rf"d\left({m_name},\; {ln_lbl}\right) = \frac{{\sqrt{{{_tex(cr_sq)}}}}}{{\sqrt{{{_tex(u_sq)}}}}} = {_tex(dist)}",
        connector_km="នោះ",
        explanation_km=pld_km,
        explanation_en=pld_en,
    )

    final_tex = rf"d\left({m_name},\; {ln_lbl}\right) = {_tex(dist)}"
    ctx.results["point_to_line_distance"] = {
        "point": m_name,
        "line_label": line_label,
        "direction": [_tex(c) for c in dir_vec],
        "cross": [_tex(c) for c in cr],
        "distance_latex": _tex(dist),
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 7. Distance Between Parallel Planes (3D only)
# ---------------------------------------------------------------------------

def exec_parallel_planes_distance(
    ctx: Any,
    op: VectorOperationInput,
    parse_scalar: Callable[[ScalarInput], sp.Expr],
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )
    if (
        op.plane_coeffs is None
        or len(op.plane_coeffs) != 4
        or op.plane2_coeffs is None
        or len(op.plane2_coeffs) != 4
    ):
        raise error_cls(
            "ត្រូវការមេគុណប្លង់ទាំងពីរ plane_coeffs និង plane2_coeffs [a, b, c, d]។",
            "parallel_planes_distance requires plane_coeffs and plane2_coeffs [a, b, c, d].",
        )

    a1, b1, c1, d1 = (parse_scalar(v) for v in op.plane_coeffs)
    a2, b2, c2, d2 = (parse_scalar(v) for v in op.plane2_coeffs)
    n1: VecN = (a1, b1, c1)
    n2: VecN = (a2, b2, c2)

    if _is_zero_vec(n1) or _is_zero_vec(n2):
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    p1_lbl = f"({(op.label or 'P').strip().strip('()') or 'P'})"
    p2_lbl = f"({(op.plane2_label or 'Q').strip().strip('()') or 'Q'})"
    eq1_tex = _plane_eq_tex(a1, b1, c1, d1)
    eq2_tex = _plane_eq_tex(a2, b2, c2, d2)

    ppd_km, ppd_en = kp.vec3d_parallel_planes_distance_explanation()
    ctx.add_step(
        rf"{p1_lbl}:\; {eq1_tex},\quad {p2_lbl}:\; {eq2_tex}",
        connector_km="គេមាន",
        explanation_km=ppd_km,
        explanation_en=ppd_en,
    )

    cr = _vec_cross3(n1, n2)
    if not _is_zero_vec(cr):
        ctx.add_step(
            rf"\vec{{n}}_1 \times \vec{{n}}_2 = {_plain_tuple_tex(cr)} \neq (0, 0, 0)",
            connector_km="ដោយ",
            inline_note_km="ប្លង់ទាំងពីរមិនស្របគ្នាទេ (កាត់គ្នា)",
            inline_note_en="the two planes are not parallel (they intersect)",
            explanation_km=ppd_km,
            explanation_en=ppd_en,
        )
        final_tex = rf"d\left({p1_lbl},\; {p2_lbl}\right) = 0 \text{{ (ប្លង់ទាំងពីរកាត់គ្នា)}}"
        ctx.results["parallel_planes_distance"] = {
            "is_parallel": False,
            "distance_latex": "0",
        }
        ctx.conclusions.append(final_tex)
        return

    # Scale plane 2 so its normal equals n1: (a1, b1, c1, d2_scaled)
    k_val = sp.Integer(1)
    for c_1, c_2 in zip(n1, n2):
        if sp.simplify(c_1) != 0:
            k_val = sp.simplify(c_2 / c_1)
            break
    d2_scaled = sp.simplify(d2 / k_val)
    diff_d = sp.simplify(d1 - d2_scaled)
    den_sq = sp.simplify(a1**2 + b1**2 + c1**2)
    dist = sp.radsimp(sp.simplify(sp.Abs(diff_d) / sp.sqrt(den_sq)))

    # Independent verification: pick a point M0 on (P1) and compute d(M0, (P2))
    if sp.simplify(a1) != 0:
        m0 = (sp.simplify(-d1 / a1), sp.Integer(0), sp.Integer(0))
    elif sp.simplify(b1) != 0:
        m0 = (sp.Integer(0), sp.simplify(-d1 / b1), sp.Integer(0))
    else:
        m0 = (sp.Integer(0), sp.Integer(0), sp.simplify(-d1 / c1))
    truth = sp.simplify(
        sp.Abs(a2 * m0[0] + b2 * m0[1] + c2 * m0[2] + d2) / _mat(n2).norm()
    )
    if sp.simplify(dist - truth) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    if sp.simplify(k_val - 1) != 0:
        eq2_norm = _plane_eq_tex(a1, b1, c1, d2_scaled)
        ctx.add_step(
            rf"{p2_lbl}:\; {eq2_norm}",
            connector_km="គេបាន",
            inline_note_km=f"ចែកសមីការ {p2_lbl} នឹង {_tex(k_val)} ដើម្បីឱ្យមានវ៉ិចទ័រណរម៉ាល់ដូចគ្នា",
            inline_note_en=f"divide {p2_lbl} by {_tex(k_val)} to match normal vector",
            explanation_km=ppd_km,
            explanation_en=ppd_en,
        )

    ctx.add_step(
        rf"d\left({p1_lbl},\; {p2_lbl}\right) = \frac{{|d_1 - d_2|}}{{\sqrt{{a^2 + b^2 + c^2}}}}",
        connector_km="តាមរូបមន្ត",
        explanation_km=ppd_km,
        explanation_en=ppd_en,
    )
    sub_den = rf"\sqrt{{{_paren_if_neg(a1)}^2 + {_paren_if_neg(b1)}^2 + {_paren_if_neg(c1)}^2}}"
    ctx.add_step(
        rf"d\left({p1_lbl},\; {p2_lbl}\right) = \frac{{|{_sub_expr_tex(d1, d2_scaled)}|}}{{{sub_den}}} = \frac{{|{_tex(diff_d)}|}}{{\sqrt{{{_tex(den_sq)}}}}} = {_tex(dist)}",
        connector_km="គេបាន",
        explanation_km=ppd_km,
        explanation_en=ppd_en,
    )

    final_tex = rf"d\left({p1_lbl},\; {p2_lbl}\right) = {_tex(dist)}"
    ctx.results["parallel_planes_distance"] = {
        "is_parallel": True,
        "is_coincident": bool(dist == 0),
        "distance_latex": _tex(dist),
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# 8. Line-Plane Intersection (3D, with parallel & contained guards)
# ---------------------------------------------------------------------------

def exec_line_plane_intersection(
    ctx: Any,
    op: VectorOperationInput,
    parse_scalar: Callable[[ScalarInput], sp.Expr],
    compute_plane_3pts: Callable[[Any, str, str, str, str], tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr, str]],
    error_cls: type[Exception],
) -> None:
    if ctx.dimension != 3:
        raise error_cls(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    line_label = (op.label or "d").strip().strip("()") or "d"
    plane_label = (op.plane2_label or "P").strip().strip("()") or "P"
    ln_lbl = f"({line_label})"
    pl_lbl = f"({plane_label})"

    anchor_name, anchor_pt, dir_sym, dir_vec = _resolve_line_anchor_and_direction(
        ctx, op, parse_scalar, error_cls, allow_point_field_as_anchor=True
    )

    if op.plane_coeffs is not None:
        if len(op.plane_coeffs) != 4:
            raise error_cls(
                "សមីការប្លង់ត្រូវមានមេគុណ ៤ គឺ (a, b, c, d) សម្រាប់ ax + by + cz + d = 0។",
                "plane_coeffs must contain 4 scalars [a, b, c, d] for ax + by + cz + d = 0.",
            )
        a, b, c, d = (parse_scalar(v) for v in op.plane_coeffs)
        if _is_zero_vec((a, b, c)):
            raise error_cls(
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )
        eq_tex = _plane_eq_tex(a, b, c, d)
    elif op.points and len(op.points) == 3:
        a_n, b_n, c_n = (p.strip() for p in op.points)
        if not op.plane2_label:
            plane_label = f"{a_n}{b_n}{c_n}"
            pl_lbl = f"({plane_label})"
        a, b, c, d, eq_tex = compute_plane_3pts(ctx, a_n, b_n, c_n, plane_label)
    else:
        raise error_cls(
            "ខ្វះមេគុណប្លង់ [a, b, c, d] ឬចំណុច ៣ កំណត់ប្លង់សម្រាប់រកចំណុចប្រសព្វ។",
            "Missing plane_coeffs [a, b, c, d] or 3 points defining the plane.",
        )

    lpi_km, lpi_en = kp.vec3d_line_plane_intersection_explanation()
    param_rows = [
        _format_parametric_coord(var_n, p0, dv)
        for var_n, p0, dv in zip(("x", "y", "z"), anchor_pt, dir_vec)
    ]
    param_cases = (
        rf"{ln_lbl}:\; \begin{{cases}} "
        + r" \\ ".join(param_rows)
        + r" \end{cases} \;\; (t \in \mathbb{R})"
    )

    ctx.add_step(
        rf"{param_cases},\quad {pl_lbl}:\; {eq_tex}",
        connector_km="គេមាន",
        explanation_km=lpi_km,
        explanation_en=lpi_en,
    )

    n_vec: VecN = (a, b, c)
    denom = _vec_dot(n_vec, dir_vec)
    val0 = sp.simplify(a * anchor_pt[0] + b * anchor_pt[1] + c * anchor_pt[2] + d)

    # Independent SymPy verification of n · u
    if sp.simplify(denom - _mat(n_vec).dot(_mat(dir_vec))) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    if denom == 0:
        dot_terms = " + ".join(
            f"{_wrap_factor(x)}{_wrap_factor(y)}" for x, y in zip(n_vec, dir_vec)
        )
        ctx.add_step(
            rf"\vec{{n}} \cdot {dir_sym} = {dot_terms} = 0",
            connector_km="គេបាន",
            explanation_km=lpi_km,
            explanation_en=lpi_en,
        )
        if val0 == 0:
            ctx.add_step(
                rf"{anchor_name}{_plain_tuple_tex(anchor_pt)} \in {pl_lbl}",
                connector_km="ហើយ",
                inline_note_km="ចំណុចលើបន្ទាត់ស្ថិតក្នុងប្លង់ដែរ",
                inline_note_en="the anchor point also satisfies the plane equation",
                explanation_km=lpi_km,
                explanation_en=lpi_en,
            )
            final_tex = rf"{ln_lbl} \subset {pl_lbl} \text{{ (បន្ទាត់ស្ថិតក្នុងប្លង់ មានចំណុចរួមអនន្ត)}}"
            ctx.results["line_plane_intersection"] = {
                "relation": "contained",
                "intersection_point": None,
                "parameter_t_latex": None,
            }
            ctx.conclusions.append(final_tex)
            return

        ctx.add_step(
            rf"{anchor_name}{_plain_tuple_tex(anchor_pt)} \notin {pl_lbl}",
            connector_km="ហើយ",
            inline_note_km="ចំណុចលើបន្ទាត់មិនស្ថិតក្នុងប្លង់ទេ",
            inline_note_en="the anchor point does not lie on the plane",
            explanation_km=lpi_km,
            explanation_en=lpi_en,
        )
        final_tex = rf"{ln_lbl} \parallel {pl_lbl} \text{{ (បន្ទាត់ស្របនឹងប្លង់ គ្មានចំណុចប្រសព្វ)}}"
        ctx.results["line_plane_intersection"] = {
            "relation": "parallel",
            "intersection_point": None,
            "parameter_t_latex": None,
        }
        ctx.conclusions.append(final_tex)
        return

    # Unique intersection point: solve (denom)*t + val0 = 0
    t_val = sp.simplify(-val0 / denom)
    ix = sp.simplify(anchor_pt[0] + dir_vec[0] * t_val)
    iy = sp.simplify(anchor_pt[1] + dir_vec[1] * t_val)
    iz = sp.simplify(anchor_pt[2] + dir_vec[2] * t_val)
    inter_pt: VecN = (ix, iy, iz)

    # Independent SymPy verification: point satisfies plane equation & parametric line
    t_sym = sp.Symbol("t", real=True)
    plane_expr = a * (anchor_pt[0] + dir_vec[0] * t_sym) + b * (anchor_pt[1] + dir_vec[1] * t_sym) + c * (anchor_pt[2] + dir_vec[2] * t_sym) + d
    sols = sp.solve(plane_expr, t_sym)
    if len(sols) != 1 or sp.simplify(sols[0] - t_val) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if sp.simplify(a * ix + b * iy + c * iz + d) != 0:
        raise error_cls(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    # Format linear equation in t cleanly: `denom*t + val0 = 0 => t = ...`
    lin_t_lhs = sp.latex(sp.simplify(denom * t_sym + val0))
    ctx.add_step(
        rf"{lin_t_lhs} = 0 \Rightarrow t = {_tex(t_val)}",
        connector_km="គេបាន",
        inline_note_km=f"ជំនួសសមីការ {ln_lbl} ទៅក្នុង {pl_lbl}",
        inline_note_en=f"substitute {ln_lbl} into {pl_lbl}",
        explanation_km=lpi_km,
        explanation_en=lpi_en,
    )
    ctx.add_step(
        rf"I{_plain_tuple_tex(inter_pt)}",
        connector_km="នោះ",
        inline_note_km=f"ជំនួស t = {_tex(t_val)} ទៅក្នុងសមីការ {ln_lbl}",
        inline_note_en=f"substitute t = {_tex(t_val)} into {ln_lbl}",
        explanation_km=lpi_km,
        explanation_en=lpi_en,
    )

    final_tex = rf"{ln_lbl} \cap {pl_lbl} = \left\{{I{_plain_tuple_tex(inter_pt)}\right\}}"
    ctx.results["line_plane_intersection"] = {
        "relation": "intersecting",
        "parameter_t_latex": _tex(t_val),
        "intersection_point": [_tex(ix), _tex(iy), _tex(iz)],
        "intersection_point_latex": rf"I{_plain_tuple_tex(inter_pt)}",
    }
    ctx.conclusions.append(final_tex)
