r"""
Grade 12 2D & 3D Vector Solver Engine (`វ៉ិចទ័រក្នុងលំហ`) — MOF 2026 Classroom Exam Style

Supports both 3D `(x, y, z)` and 2D `(x, y)` vectors/points with exact SymPy symbolic
arithmetic (integers, rationals, simplified radicals — never raw `eval()` or unsafe
`sympify()`), independent `sympy.Matrix` verification, and authentic Cambodian MoEYS /
MOF 2026 `អត្រាកំណែ` phrasing (`គេមាន`, `គេបាន`, `ដោយ`, `នោះ`, `⇒`, `ដូចនេះ`).

Capabilities:
  1. Point-to-vector components (`\overrightarrow{AB}`), including multi-vector batch queries
  2. Magnitude / distance (`\|\vec{u}\|`, `\|\overrightarrow{AB}\|`, `AB`)
  3. Linear combinations (`k\vec{u} + m\vec{v}`), midpoint, parallelogram 4th vertex
  4. Dot product (`\vec{u}\cdot\vec{v}`), orthogonality, right-triangle proof, exact angle
  5. Cross product (`\vec{u}\times\vec{v}`), collinearity (`រត់ត្រង់ជួរ`), triangle & parallelogram area
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Literal, Optional

import sympy as sp

from app.core.models import SolutionStep
from app.services import vector_3d_service as v3d
from app.solvers.vectors_3d.schemas import (
    LinearCombinationTerm,
    ScalarInput,
    VectorOperationInput,
    VectorSolveRequest,
    VectorSolveResponse,
)
from app.solvers.vectors_3d.vec3d_solver import (
    _SPECIAL_COS_ANGLES,
    _plane_eq_tex,
    _safe_parse_exact_scalar,
    _shifted_term_plane,
    _simplify_plane_coeffs,
    _split_top_level,
)
from app.templates import khmer_phrases as kp


VecN = tuple[sp.Expr, ...]

_MAX_LITERAL_ABS = 10**9

_NON_VECTOR_FORBIDDEN_RE = re.compile(
    r"\\(lim|int|sum|prod|sin|cos|tan|cot|sec|csc|ln|log|exp|begin|end|le|ge|leq|geq|prime|bar|overline|binom|det)(?![a-zA-Z])"
    r"|[<>']|\\frac\s*\{\s*d|!",
)

_KHMER_VECTOR_KEYWORDS = (
    "គណនាវ៉ិចទ័រ",
    "ផលគុណស្កាលែ",
    "ផលគុណវ៉ិចទ័រ",
    "កែងត្រង់",
    "កែងគ្នា",
    "រត់ត្រង់ជួរ",
    "រត់ត្រង់គ្នា",
    "ផ្ទៃក្រឡាត្រីកោណ",
    "ក្រឡាផ្ទៃត្រីកោណ",
    "ផ្ទៃក្រឡាប្រលេឡូក្រាម",
    "ក្រឡាផ្ទៃប្រលេឡូក្រាម",
    "ប្រលេឡូក្រាម",
    "ចំណុចកណ្តាល",
    "មុំរវាង",
    "ប្រវែង",
    "វ៉ិចទ័រ",
)


class VectorInputError(ValueError):
    """Clean, user-facing bilingual error (never leaks a 500 traceback)."""

    def __init__(self, message_km: str, message_en: str) -> None:
        super().__init__(message_en)
        self.message_km = message_km
        self.message_en = message_en


# ---------------------------------------------------------------------------
# Exact Formatting Helpers (MOF 2026 Textbook Style)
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
    """Wrap each dot-product factor cleanly in parentheses: `(-3)(1) + (1)(7) + (2)(-2)`."""
    return f"({_tex(expr)})"


def _sub_expr_tex(b_val: sp.Expr, a_val: sp.Expr) -> str:
    """Format `b - a` cleanly as `-1 + 2` when `a < 0` and `-2 - 1` when `a >= 0`."""
    b_s = sp.simplify(b_val)
    a_s = sp.simplify(a_val)
    if a_s.is_real and a_s < 0:
        return f"{_tex(b_s)} + {_tex(-a_s)}"
    if "+" in _tex(a_s) or (len(_tex(a_s)) > 1 and "-" in _tex(a_s)[1:]):
        return f"{_tex(b_s)} - ({_tex(a_s)})"
    return f"{_tex(b_s)} - {_tex(a_s)}"


def _add_expr_tex(a_val: sp.Expr, b_val: sp.Expr) -> str:
    a_s = sp.simplify(a_val)
    b_s = sp.simplify(b_val)
    if b_s.is_real and b_s < 0:
        return f"{_tex(a_s)} - {_tex(-b_s)}"
    return f"{_tex(a_s)} + {_tex(b_s)}"


def _tuple_tex(v: VecN) -> str:
    inner = r",\; ".join(_tex(c) for c in v)
    return rf"\left({inner}\right)"


def _plain_tuple_tex(v: VecN) -> str:
    """Compact MOF tuple format `(-3, 1, 2)` when entries are simple integers/short terms."""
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


def _format_signed_terms(vals: list[sp.Expr]) -> str:
    parts: list[str] = []
    for idx, val in enumerate(vals):
        v = sp.simplify(val)
        if idx == 0:
            parts.append(_tex(v))
        elif v.is_real and v < 0:
            parts.append(f"- {_tex(-v)}")
        else:
            parts.append(f"+ {_tex(v)}")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Safe Exact Scalar & Vector Coordinate Parsing
# ---------------------------------------------------------------------------

def _normalize_radical_scalar_text(raw: str) -> str:
    """Normalize Unicode `√` and minus signs into safe whitelisted scalar syntax."""
    s = raw.strip().replace("−", "-").replace("–", "-")
    # Convert Unicode `√(expr)`, `√{expr}`, and `√123` -> `sqrt(...)`
    s = re.sub(r"√\s*\(([^()]+)\)", r"sqrt(\1)", s)
    s = re.sub(r"√\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", s)
    return s


def parse_exact_scalar_input(raw: ScalarInput) -> sp.Expr:
    """Parse an int, finite float, or LaTeX/text scalar string into exact SymPy `Expr`."""
    if isinstance(raw, bool):
        raise VectorInputError(
            "តម្លៃកូអរដោនេមិនត្រឹមត្រូវទេ។",
            "Boolean is not a valid coordinate scalar.",
        )
    if isinstance(raw, int):
        if abs(raw) > _MAX_LITERAL_ABS:
            raise VectorInputError(
                "តម្លៃកូអរដោនេធំពេក។",
                "Coordinate literal exceeds safe bounds.",
            )
        return sp.Integer(raw)
    if isinstance(raw, float):
        if not math.isfinite(raw) or abs(raw) > _MAX_LITERAL_ABS:
            raise VectorInputError(
                "តម្លៃកូអរដោនេត្រូវតែជាចំនួនពិតកំណត់។",
                "Coordinate value must be a finite real number.",
            )
        return sp.Rational(str(raw))
    if isinstance(raw, str):
        normalized = _normalize_radical_scalar_text(raw)
        parsed = _safe_parse_exact_scalar(normalized)
        if parsed is None:
            raise VectorInputError(
                f"មិនអាចបកប្រែតម្លៃកូអរដោនេ '{raw}' បានទេ។",
                f"Could not safely parse coordinate scalar '{raw}'.",
            )
        for num in parsed.atoms(sp.Integer):
            if abs(int(num)) > _MAX_LITERAL_ABS:
                raise VectorInputError(
                    "តម្លៃកូអរដោនេធំពេក។",
                    "Coordinate literal exceeds safe bounds.",
                )
        return parsed
    raise VectorInputError(
        "តម្លៃកូអរដោនេមិនត្រឹមត្រូវទេ។",
        "Unsupported coordinate value type.",
    )


def _parse_tuple_nd_str(text: str) -> Optional[VecN]:
    """Safely parse `(a, b)` or `(a, b, c)` (comma or semicolon separated) into a 2D/3D SymPy tuple."""
    s = text.strip()
    if not (s.startswith("(") and s.endswith(")")):
        return None
    inner = s[1:-1].strip()
    comps = _split_top_level(inner, delimiters=(",", ";"))
    if len(comps) not in (2, 3):
        return None
    vals: list[sp.Expr] = []
    for comp in comps:
        val = _safe_parse_exact_scalar(_normalize_radical_scalar_text(comp))
        if val is None:
            return None
        vals.append(val)
    return tuple(vals)


# ---------------------------------------------------------------------------
# Independent Exact SymPy Matrix Operations & Verification
# ---------------------------------------------------------------------------

def _mat(v: VecN) -> sp.Matrix:
    return sp.Matrix(list(v))


def _vec_sub(b: VecN, a: VecN) -> VecN:
    return tuple(sp.simplify(bi - ai) for bi, ai in zip(b, a))


def _vec_dot(u: VecN, v: VecN) -> sp.Expr:
    return sp.simplify(sum(ui * vi for ui, vi in zip(u, v)))


def _vec_norm(u: VecN) -> sp.Expr:
    return sp.simplify(sp.sqrt(sum(ui**2 for ui in u)))


def _vec_cross3(u: VecN, v: VecN) -> VecN:
    return (
        sp.simplify(u[1] * v[2] - u[2] * v[1]),
        sp.simplify(u[2] * v[0] - u[0] * v[2]),
        sp.simplify(u[0] * v[1] - u[1] * v[0]),
    )


def _vec_det2(u: VecN, v: VecN) -> sp.Expr:
    return sp.simplify(u[0] * v[1] - u[1] * v[0])


def _is_zero_vec(u: VecN) -> bool:
    return all(sp.simplify(c) == 0 for c in u)


def _vectors_equal_sympy(a: VecN, b: VecN) -> bool:
    if len(a) != len(b):
        return False
    return all(sp.simplify(x - y) == 0 for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Stateful Vector Problem Context & Structured Solver Engine
# ---------------------------------------------------------------------------

class _VectorContext:
    def __init__(
        self,
        points: dict[str, VecN],
        vectors: dict[str, VecN],
        dimension: Literal[2, 3],
    ) -> None:
        self.points = points
        self.vectors = dict(vectors)
        self.dimension: Literal[2, 3] = dimension
        self.shown_point_vectors: dict[str, VecN] = {}
        self.steps: list[SolutionStep] = []
        self.results: dict[str, Any] = {}
        self.conclusions: list[str] = []

    def add_step(
        self,
        formal_latex: str,
        *,
        connector_km: str = "",
        is_continuation: bool = False,
        inline_note_km: Optional[str] = None,
        inline_note_en: Optional[str] = None,
        explanation_km: str,
        explanation_en: str,
    ) -> None:
        self.steps.append(
            SolutionStep(
                step_number=len(self.steps) + 1,
                connector_km=connector_km or None,
                formal_khmer_prefix=connector_km,
                formal_latex=formal_latex,
                is_continuation=is_continuation,
                inline_note_km=inline_note_km,
                inline_note_en=inline_note_en,
                explanation_km=explanation_km,
                explanation_en=explanation_en,
            )
        )

    def get_point(self, name: str) -> VecN:
        key = name.strip()
        if key not in self.points:
            km, en = kp.vec3d_missing_label_error(key)
            raise VectorInputError(km, en)
        return self.points[key]

    def resolve_vector(
        self,
        ref: str,
        *,
        emit_if_point_pair: bool = True,
    ) -> tuple[str, VecN]:
        """
        Resolve a vector reference like `'u'` (defined vector) or `'AC'` (point pair `A -> C`).
        If it's a point pair and `emit_if_point_pair` is True (and not already shown),
        emits the explicit coordinate-subtraction step before returning.
        """
        clean = ref.strip()
        if clean in self.vectors:
            return clean, self.vectors[clean]
        if clean in self.shown_point_vectors:
            return clean, self.shown_point_vectors[clean]

        # Match 2-point pair like `AC`, `BD`, `A_1B_1`
        m_pair = re.fullmatch(r"([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)", clean)
        if m_pair:
            p_from, p_to = m_pair.group(1), m_pair.group(2)
            a_pt = self.get_point(p_from)
            b_pt = self.get_point(p_to)
            vec = _vec_sub(b_pt, a_pt)
            # Independent SymPy Matrix verification
            truth = _mat(b_pt) - _mat(a_pt)
            if not _vectors_equal_sympy(vec, tuple(truth)):
                raise VectorInputError(
                    kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                    kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
                )
            if emit_if_point_pair:
                sub_inner = r",\; ".join(_sub_expr_tex(bi, ai) for bi, ai in zip(b_pt, a_pt))
                exp_km, exp_en = kp.vec3d_vectors_from_points_explanation()
                self.add_step(
                    rf"\overrightarrow{{{clean}}} = ({sub_inner}) = {_plain_tuple_tex(vec)}",
                    connector_km="គេបាន" if not self.shown_point_vectors else "",
                    is_continuation=bool(self.shown_point_vectors),
                    explanation_km=exp_km,
                    explanation_en=exp_en,
                )
                self.shown_point_vectors[clean] = vec
            return clean, vec

        km, en = kp.vec3d_missing_label_error(clean)
        raise VectorInputError(km, en)


def _validate_and_build_context(request: VectorSolveRequest) -> _VectorContext:
    parsed_points: dict[str, VecN] = {}
    parsed_vectors: dict[str, VecN] = {}
    detected_dim: Optional[Literal[2, 3]] = (
        request.dimension if request.dimension in (2, 3) else None
    )

    def _register_dim(coords: list[ScalarInput], label: str) -> VecN:
        nonlocal detected_dim
        if len(coords) not in (2, 3):
            raise VectorInputError(
                f"ចំណុច ឬវ៉ិចទ័រ '{label}' ត្រូវតែមាន ២ ឬ ៣ កូអរដោនេ (2D ឬ 3D)។",
                f"Point/vector '{label}' must have 2 or 3 coordinates (got {len(coords)}).",
            )
        dim: Literal[2, 3] = 2 if len(coords) == 2 else 3
        if detected_dim is None:
            detected_dim = dim
        elif detected_dim != dim:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
            )
        return tuple(parse_exact_scalar_input(c) for c in coords)

    for pname, coords in request.points.items():
        clean_name = pname.strip()
        if not clean_name:
            raise VectorInputError("ឈ្មោះចំណុចមិនត្រឹមត្រូវទេ។", "Point name cannot be empty.")
        parsed_points[clean_name] = _register_dim(coords, clean_name)

    for vname, coords in request.vectors.items():
        clean_name = vname.strip()
        if not clean_name:
            raise VectorInputError("ឈ្មោះវ៉ិចទ័រមិនត្រឹមត្រូវទេ។", "Vector name cannot be empty.")
        parsed_vectors[clean_name] = _register_dim(coords, clean_name)

    # Allow equation-only 3D operations (plane_relation, parallel_planes_distance,
    # line_plane_intersection with inline line_point_coords) without requiring points/vectors
    has_inline_3d_geom = any(
        op.plane_coeffs is not None
        or op.plane2_coeffs is not None
        or op.line_point_coords is not None
        for op in request.operations
    )
    if detected_dim is None and has_inline_3d_geom:
        detected_dim = 3

    if detected_dim is None:
        raise VectorInputError(
            "សូមផ្តល់និយមន័យចំណុច ឬវ៉ិចទ័រយ៉ាងតិចមួយ។",
            "At least one point or vector definition is required.",
        )

    ctx = _VectorContext(parsed_points, parsed_vectors, detected_dim)

    # Opening "គេមាន" step listing given points and/or vectors concisely
    given_parts: list[str] = []
    for pname, pt in parsed_points.items():
        given_parts.append(f"{pname}{_plain_tuple_tex(pt)}")
    for vname, vec in parsed_vectors.items():
        given_parts.append(f"{_vec_sym(vname)} = {_plain_tuple_tex(vec)}")
    if given_parts:
        exp_km, exp_en = kp.vec3d_vectors_from_points_explanation()
        ctx.add_step(
            r",\; ".join(given_parts),
            connector_km="គេមាន",
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
    return ctx


def _exec_point_vector(ctx: _VectorContext, op: VectorOperationInput) -> None:
    pairs: list[tuple[str, str]] = []
    if op.pairs:
        pairs.extend(op.pairs)
    elif op.from_pt and op.to_pt:
        pairs.append((op.from_pt, op.to_pt))
    else:
        raise VectorInputError(
            "ខ្វះចំណុចដើម និងចំណុចចុងសម្រាប់គណនាវ៉ិចទ័រ។",
            "Missing start/end points for point_vector operation.",
        )

    exp_km, exp_en = kp.vec3d_vectors_from_points_explanation()
    vec_outputs: dict[str, list[str]] = {}
    eq_lines: list[str] = []

    for idx, (p_from, p_to) in enumerate(pairs):
        a_pt = ctx.get_point(p_from)
        b_pt = ctx.get_point(p_to)
        vec = _vec_sub(b_pt, a_pt)
        # SymPy Matrix verification
        truth = _mat(b_pt) - _mat(a_pt)
        if not _vectors_equal_sympy(vec, tuple(truth)):
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        pair_key = f"{p_from.strip()}{p_to.strip()}"
        ctx.shown_point_vectors[pair_key] = vec
        sub_inner = r",\; ".join(_sub_expr_tex(bi, ai) for bi, ai in zip(b_pt, a_pt))
        eq_tex = rf"\overrightarrow{{{pair_key}}} = ({sub_inner}) = {_plain_tuple_tex(vec)}"
        ctx.add_step(
            eq_tex,
            connector_km="គេបាន" if idx == 0 else "",
            is_continuation=idx > 0,
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
        vec_outputs[pair_key] = [_tex(c) for c in vec]
        eq_lines.append(rf"\overrightarrow{{{pair_key}}} = {_plain_tuple_tex(vec)}")

    ctx.results.setdefault("vectors", {}).update(vec_outputs)
    ctx.conclusions.append(r",\; ".join(eq_lines))


def _exec_magnitude(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if op.vec:
        name, vec = ctx.resolve_vector(op.vec, emit_if_point_pair=True)
        norm_lbl = rf"\|{_vec_sym(name)}\|"
    elif op.from_pt and op.to_pt:
        pair_key = f"{op.from_pt.strip()}{op.to_pt.strip()}"
        name, vec = ctx.resolve_vector(pair_key, emit_if_point_pair=True)
        norm_lbl = rf"\|{_vec_sym(name)}\|"
    else:
        raise VectorInputError(
            "ខ្វះវ៉ិចទ័រ ឬចំណុចសម្រាប់គណនាប្រវែង។",
            "Missing vector or point pair for magnitude operation.",
        )

    sq_terms = [sp.simplify(c**2) for c in vec]
    sq_sum = sp.simplify(sum(sq_terms))
    mag = _vec_norm(vec)
    # Independent SymPy Matrix verification
    truth = sp.simplify(_mat(vec).norm())
    if sp.simplify(mag - truth) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    raw_sq = " + ".join(f"{_paren_if_neg(c)}^2" for c in vec)
    eval_sq = " + ".join(_tex(s) for s in sq_terms)
    rad_tex = rf"\sqrt{{{_tex(sq_sum)}}}"
    mag_tex = _tex(mag)
    chain = f"{norm_lbl} = \\sqrt{{{raw_sq}}} = \\sqrt{{{eval_sq}}} = {rad_tex}"
    if mag_tex != rad_tex:
        chain += f" = {mag_tex}"

    exp_km, exp_en = kp.vec3d_magnitude_formula_explanation()
    ctx.add_step(chain, connector_km="គេបាន", explanation_km=exp_km, explanation_en=exp_en)

    final_tex = f"{norm_lbl} = {mag_tex}"
    ctx.results.setdefault("magnitudes", {})[name] = mag_tex
    ctx.conclusions.append(final_tex)


def _exec_linear_combination(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.terms:
        raise VectorInputError(
            "ខ្វះតួវ៉ិចទ័រសម្រាប់បន្សំលីនេអ៊ែរ។",
            "Linear combination requires at least one term.",
        )

    resolved: list[tuple[sp.Expr, str, VecN]] = []
    for term in op.terms:
        coeff = parse_exact_scalar_input(term.coeff)
        vname, vec = ctx.resolve_vector(term.vec, emit_if_point_pair=True)
        resolved.append((coeff, vname, vec))

    # Build symbolic expression label e.g. `2\vec{u} - 3\vec{v}`
    lhs_parts: list[str] = []
    for idx, (coeff, vname, _) in enumerate(resolved):
        sym = _vec_sym(vname)
        is_neg = bool(coeff.is_real and coeff < 0)
        mag = sp.simplify(-coeff) if is_neg else coeff
        coeff_str = "" if mag == 1 else _tex(mag)
        if idx == 0:
            lhs_parts.append(f"-{coeff_str}{sym}" if is_neg else f"{coeff_str}{sym}")
        else:
            lhs_parts.append(f"- {coeff_str}{sym}" if is_neg else f"+ {coeff_str}{sym}")
    lhs_tex = " ".join(lhs_parts)

    # Compute exact result via SymPy Matrix verification
    acc = sp.zeros(ctx.dimension, 1)
    for coeff, _, vec in resolved:
        acc += coeff * _mat(vec)
    res_vec: VecN = tuple(sp.simplify(acc[i]) for i in range(ctx.dimension))

    # Component-wise arithmetic display
    comp_exprs: list[str] = []
    for axis in range(ctx.dimension):
        axis_terms = [sp.simplify(coeff * vec[axis]) for coeff, _, vec in resolved]
        comp_exprs.append(_format_signed_terms(axis_terms))
    inter_tex = rf"\left({r',\; '.join(comp_exprs)}\right)"

    exp_km, exp_en = kp.vec3d_linear_comb_explanation()
    ctx.add_step(
        f"{lhs_tex} = {inter_tex} = {_plain_tuple_tex(res_vec)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = f"{lhs_tex} = {_plain_tuple_tex(res_vec)}"
    ctx.results["linear_combination"] = {
        "expression_latex": lhs_tex,
        "vector": [_tex(c) for c in res_vec],
    }
    ctx.conclusions.append(final_tex)


def _exec_midpoint(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.from_pt or not op.to_pt:
        raise VectorInputError(
            "ខ្វះចំណុចចុងទាំងពីរសម្រាប់រកចំណុចកណ្តាល។",
            "Midpoint requires two endpoint names (from_pt, to_pt).",
        )
    a_name, b_name = op.from_pt.strip(), op.to_pt.strip()
    a_pt, b_pt = ctx.get_point(a_name), ctx.get_point(b_name)
    mid_label = (op.label or "I").strip()

    mid_mat = (_mat(a_pt) + _mat(b_pt)) * sp.Rational(1, 2)
    mid_vec: VecN = tuple(sp.simplify(mid_mat[i]) for i in range(ctx.dimension))

    sub_parts = [
        rf"\frac{{{_add_expr_tex(ai, bi)}}}{{2}}" for ai, bi in zip(a_pt, b_pt)
    ]
    exp_km, exp_en = kp.vec3d_midpoint_explanation()
    ctx.add_step(
        rf"{mid_label}\left({r',\; '.join(sub_parts)}\right) = {mid_label}{_plain_tuple_tex(mid_vec)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = f"{mid_label}{_plain_tuple_tex(mid_vec)}"
    ctx.results["midpoint"] = {
        "label": mid_label,
        "coords": [_tex(c) for c in mid_vec],
    }
    ctx.conclusions.append(final_tex)


def _exec_parallelogram_vertex(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 3:
        raise VectorInputError(
            "ត្រូវការចំណុច ៣ (A, B, C) ដើម្បីរកកំពូលទី ៤ នៃប្រលេឡូក្រាម។",
            "Parallelogram fourth vertex requires 3 point names [A, B, C].",
        )
    a_n, b_n, c_n = (p.strip() for p in op.points)
    d_n = (op.label or "D").strip()
    a_pt, b_pt, c_pt = ctx.get_point(a_n), ctx.get_point(b_n), ctx.get_point(c_n)

    ab_vec = _vec_sub(b_pt, a_pt)
    # ABCD is a parallelogram <=> AB = DC <=> C - D = B - A <=> D = A + C - B
    d_mat = _mat(a_pt) + _mat(c_pt) - _mat(b_pt)
    d_vec: VecN = tuple(sp.simplify(d_mat[i]) for i in range(ctx.dimension))

    # Independent SymPy verification: B - A == C - D
    if not _vectors_equal_sympy(_vec_sub(b_pt, a_pt), _vec_sub(c_pt, d_vec)):
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    exp_km, exp_en = kp.vec3d_parallelogram_vertex_explanation()
    ctx.add_step(
        rf"\overrightarrow{{{a_n}{b_n}}} = \overrightarrow{{{d_n}{c_n}}}",
        connector_km="ដោយ",
        inline_note_km=f"{a_n}{b_n}{c_n}{d_n} ជាប្រលេឡូក្រាម",
        inline_note_en=f"{a_n}{b_n}{c_n}{d_n} is a parallelogram",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    sub_ab = r",\; ".join(_sub_expr_tex(bi, ai) for bi, ai in zip(b_pt, a_pt))
    ctx.add_step(
        rf"\overrightarrow{{{a_n}{b_n}}} = ({sub_ab}) = {_plain_tuple_tex(ab_vec)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    coord_vars = ("x", "y", "z")[: ctx.dimension]
    eqs_solve = r",\; ".join(
        f"{v}_{d_n} = {_sub_expr_tex(ci, abi)} = {_tex(di)}"
        for v, ci, abi, di in zip(coord_vars, c_pt, ab_vec, d_vec)
    )
    ctx.add_step(
        eqs_solve,
        connector_km="នោះ",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = f"{d_n}{_plain_tuple_tex(d_vec)}"
    ctx.points[d_n] = d_vec
    ctx.results["parallelogram_vertex"] = {
        "label": d_n,
        "coords": [_tex(c) for c in d_vec],
    }
    ctx.conclusions.append(final_tex)


def _exec_dot_or_orthogonal(
    ctx: _VectorContext,
    op: VectorOperationInput,
    *,
    explicit_orthogonal_check: bool = False,
) -> None:
    if not op.u or not op.v:
        raise VectorInputError(
            "ខ្វះវ៉ិចទ័រទាំងពីរសម្រាប់គណនាផលគុណស្កាលែ។",
            "Dot product requires two vector operands (u, v).",
        )
    u_name, u_vec = ctx.resolve_vector(op.u, emit_if_point_pair=True)
    v_name, v_vec = ctx.resolve_vector(op.v, emit_if_point_pair=True)
    us, vs = _vec_sym(u_name), _vec_sym(v_name)

    dot_val = _vec_dot(u_vec, v_vec)
    # Independent SymPy verification
    truth = sp.simplify(_mat(u_vec).dot(_mat(v_vec)))
    if sp.simplify(dot_val - truth) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    prods = [sp.simplify(ui * vi) for ui, vi in zip(u_vec, v_vec)]
    mult_tex = " + ".join(f"{_wrap_factor(ui)}{_wrap_factor(vi)}" for ui, vi in zip(u_vec, v_vec))
    sum_tex = _format_signed_terms(prods)
    exp_km, exp_en = kp.vec3d_dot_formula_explanation()

    ctx.add_step(
        f"{us} \\cdot {vs} = {mult_tex} = {sum_tex} = {_tex(dot_val)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    is_orth = bool(dot_val == 0 and not _is_zero_vec(u_vec) and not _is_zero_vec(v_vec))
    if dot_val == 0:
        ctx.add_step(
            rf"\Rightarrow {us} \perp {vs}",
            is_continuation=True,
            inline_note_km="វ៉ិចទ័រទាំងពីរកែងគ្នា",
            inline_note_en="the two vectors are orthogonal",
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
        final_tex = (
            rf"{us} \perp {vs} \; (\text{{វ៉ិចទ័រទាំងពីរកែងគ្នា}})"
            if explicit_orthogonal_check
            else rf"{us} \cdot {vs} = 0 \Rightarrow {us} \perp {vs}"
        )
    else:
        if explicit_orthogonal_check:
            ctx.add_step(
                rf"\Rightarrow {us} \cdot {vs} = {_tex(dot_val)} \neq 0 \Rightarrow {us} \not\perp {vs}",
                is_continuation=True,
                inline_note_km="វ៉ិចទ័រទាំងពីរមិនកែងគ្នាទេ",
                inline_note_en="the two vectors are not orthogonal",
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
            final_tex = rf"{us} \not\perp {vs} \; (\text{{វ៉ិចទ័រទាំងពីរមិនកែងគ្នាទេ}})"
        else:
            final_tex = rf"{us} \cdot {vs} = {_tex(dot_val)}"

    ctx.results["dot"] = {
        "u": u_name,
        "v": v_name,
        "value_latex": _tex(dot_val),
        "is_orthogonal": is_orth,
    }
    ctx.conclusions.append(final_tex)


def _exec_right_triangle(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 3:
        raise VectorInputError(
            "ត្រូវការកំពូលត្រីកោណ ៣ ដើម្បីផ្ទៀងផ្ទាត់ត្រីកោណកែង។",
            "Right-triangle check requires 3 vertex point names.",
        )
    verts = [p.strip() for p in op.points]
    if len(set(verts)) < 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_KM,
            kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_EN,
        )
    tri_name = "".join(verts)
    raw_at = (op.at_vertex or "").strip()
    is_auto = (not raw_at) or (raw_at.lower() == "auto")
    exp_km, exp_en = kp.vec3d_right_triangle_explanation()

    if is_auto:
        # Auto-detect perpendicular vertex across all 3 vertices
        candidates: list[tuple[str, str, str, VecN, VecN, sp.Expr]] = []
        detected = None
        for v_at in verts:
            others = [v for v in verts if v != v_at]
            k1, k2 = f"{v_at}{others[0]}", f"{v_at}{others[1]}"
            p_at = ctx.get_point(v_at)
            p_o1 = ctx.get_point(others[0])
            p_o2 = ctx.get_point(others[1])
            v1 = _vec_sub(p_o1, p_at)
            v2 = _vec_sub(p_o2, p_at)
            if _is_zero_vec(v1) or _is_zero_vec(v2):
                raise VectorInputError(
                    kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                    kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
                )
            dval = _vec_dot(v1, v2)
            truth = sp.simplify(_mat(v1).dot(_mat(v2)))
            if sp.simplify(dval - truth) != 0:
                raise VectorInputError(
                    kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                    kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
                )
            entry = (v_at, k1, k2, v1, v2, dval)
            candidates.append(entry)
            if dval == 0 and detected is None:
                detected = entry

        if detected is not None:
            v_at, leg1_key, leg2_key, _, _, dot_val = detected
            _, v1 = ctx.resolve_vector(leg1_key, emit_if_point_pair=True)
            _, v2 = ctx.resolve_vector(leg2_key, emit_if_point_pair=True)
            s1, s2 = _vec_sym(leg1_key), _vec_sym(leg2_key)
            prods = [sp.simplify(a * b) for a, b in zip(v1, v2)]
            mult_tex = " + ".join(
                f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(v1, v2)
            )
            sum_tex = _format_signed_terms(prods)
            ctx.add_step(
                f"{s1} \\cdot {s2} = {mult_tex} = {sum_tex} = {_tex(dot_val)}",
                connector_km="គេបាន",
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
            ctx.add_step(
                rf"\Rightarrow {s1} \perp {s2}",
                is_continuation=True,
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
            final_tex = rf"\text{{ត្រីកោណ }} {tri_name} \text{{ កែងត្រង់ }} {v_at}"
            ctx.results["right_triangle"] = {
                "triangle": tri_name,
                "at_vertex": v_at,
                "auto_detected": True,
                "dot_latex": _tex(dot_val),
                "is_right_triangle": True,
            }
            ctx.conclusions.append(final_tex)
            return

        # None of the 3 vertices has dot == 0 -> honestly conclude NOT a right triangle
        for idx_c, (_, leg1_key, leg2_key, v1, v2, dot_val) in enumerate(candidates):
            s1, s2 = _vec_sym(leg1_key), _vec_sym(leg2_key)
            mult_tex = " + ".join(
                f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(v1, v2)
            )
            ctx.add_step(
                rf"{s1} \cdot {s2} = {mult_tex} = {_tex(dot_val)} \neq 0",
                connector_km="គេបាន" if idx_c == 0 else "",
                is_continuation=(idx_c > 0),
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
        final_tex = rf"\text{{ត្រីកោណ }} {tri_name} \text{{ មិនមែនជាត្រីកោណកែងទេ}}"
        ctx.results["right_triangle"] = {
            "triangle": tri_name,
            "at_vertex": None,
            "auto_detected": True,
            "dot_latex": None,
            "is_right_triangle": False,
        }
        ctx.conclusions.append(final_tex)
        return

    at_v = raw_at
    if at_v not in verts:
        raise VectorInputError(
            f"កំពូល '{at_v}' មិនស្ថិតក្នុងត្រីកោណ {tri_name} ទេ។",
            f"Vertex '{at_v}' is not one of the triangle vertices {verts}.",
        )
    others = [v for v in verts if v != at_v]
    leg1_key = f"{at_v}{others[0]}"
    leg2_key = f"{at_v}{others[1]}"

    _, v1 = ctx.resolve_vector(leg1_key, emit_if_point_pair=True)
    _, v2 = ctx.resolve_vector(leg2_key, emit_if_point_pair=True)
    s1, s2 = _vec_sym(leg1_key), _vec_sym(leg2_key)

    if _is_zero_vec(v1) or _is_zero_vec(v2):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    dot_val = _vec_dot(v1, v2)
    truth = sp.simplify(_mat(v1).dot(_mat(v2)))
    if sp.simplify(dot_val - truth) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    prods = [sp.simplify(a * b) for a, b in zip(v1, v2)]
    mult_tex = " + ".join(f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(v1, v2))
    sum_tex = _format_signed_terms(prods)

    ctx.add_step(
        f"{s1} \\cdot {s2} = {mult_tex} = {sum_tex} = {_tex(dot_val)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    is_right = bool(dot_val == 0)
    if is_right:
        ctx.add_step(
            rf"\Rightarrow {s1} \perp {s2}",
            is_continuation=True,
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
        final_tex = rf"\text{{ត្រីកោណ }} {tri_name} \text{{ កែងត្រង់ }} {at_v}"
    else:
        ctx.add_step(
            rf"\Rightarrow {s1} \cdot {s2} = {_tex(dot_val)} \neq 0 \Rightarrow {s1} \not\perp {s2}",
            is_continuation=True,
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
        final_tex = rf"\text{{ត្រីកោណ }} {tri_name} \text{{ មិនកែងត្រង់ }} {at_v} \text{{ ទេ}}"

    ctx.results["right_triangle"] = {
        "triangle": tri_name,
        "at_vertex": at_v,
        "auto_detected": False,
        "dot_latex": _tex(dot_val),
        "is_right_triangle": is_right,
    }
    ctx.conclusions.append(final_tex)


def _exec_angle(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.u or not op.v:
        raise VectorInputError(
            "ខ្វះវ៉ិចទ័រទាំងពីរសម្រាប់គណនាមុំ។",
            "Angle requires two vector operands (u, v).",
        )
    u_name, u_vec = ctx.resolve_vector(op.u, emit_if_point_pair=True)
    v_name, v_vec = ctx.resolve_vector(op.v, emit_if_point_pair=True)
    if _is_zero_vec(u_vec) or _is_zero_vec(v_vec):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    us, vs = _vec_sym(u_name), _vec_sym(v_name)
    dot_val = _vec_dot(u_vec, v_vec)
    nu, nv = _vec_norm(u_vec), _vec_norm(v_vec)
    cos_val = sp.radsimp(sp.simplify(dot_val / (nu * nv)))

    # Independent SymPy verification
    mu, mv = _mat(u_vec), _mat(v_vec)
    truth_cos = sp.simplify(mu.dot(mv) / (mu.norm() * mv.norm()))
    if sp.simplify(cos_val - truth_cos) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    angle_tex = rf"\arccos\left({_tex(cos_val)}\right)"
    angle_deg: Optional[int] = None
    _deg_map = {
        sp.Integer(0): 0,
        sp.pi / 6: 30,
        sp.pi / 4: 45,
        sp.pi / 3: 60,
        sp.pi / 2: 90,
        2 * sp.pi / 3: 120,
        3 * sp.pi / 4: 135,
        5 * sp.pi / 6: 150,
        sp.pi: 180,
    }
    for special_cos, rad_val, sp_tex in _SPECIAL_COS_ANGLES:
        if sp.simplify(cos_val - special_cos) == 0:
            angle_tex = sp_tex
            angle_deg = _deg_map.get(rad_val)
            break

    exp_km, exp_en = kp.vec3d_angle_formula_explanation()
    ctx.add_step(
        rf"\cos\theta = \frac{{{us} \cdot {vs}}}{{\|{us}\|\cdot\|{vs}\|}}",
        connector_km="តាមរូបមន្ត",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )
    ctx.add_step(
        rf"{us} \cdot {vs} = {_tex(dot_val)},\; \|{us}\| = {_tex(nu)},\; \|{vs}\| = {_tex(nv)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )
    ctx.add_step(
        rf"\cos\theta = \frac{{{_tex(dot_val)}}}{{{_tex(nu)} \cdot {_tex(nv)}}} = {_tex(cos_val)}",
        connector_km="នោះ",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = rf"\theta = {angle_tex}"
    ctx.results["angle"] = {
        "cos_latex": _tex(cos_val),
        "angle_latex": angle_tex,
        "angle_deg": angle_deg,
    }
    ctx.conclusions.append(final_tex)


def _exec_cross(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_CROSS_2D_KM,
            kp.UNSUPPORTED_VEC3D_CROSS_2D_EN,
        )
    if not op.u or not op.v:
        raise VectorInputError(
            "ខ្វះវ៉ិចទ័រទាំងពីរសម្រាប់គណនាផលគុណវ៉ិចទ័រ។",
            "Cross product requires two 3D vector operands (u, v).",
        )
    u_name, u_vec = ctx.resolve_vector(op.u, emit_if_point_pair=True)
    v_name, v_vec = ctx.resolve_vector(op.v, emit_if_point_pair=True)
    us, vs = _vec_sym(u_name), _vec_sym(v_name)

    c_vec = _vec_cross3(u_vec, v_vec)
    # Independent SymPy verification
    truth = _mat(u_vec).cross(_mat(v_vec))
    if not _vectors_equal_sympy(c_vec, tuple(truth)):
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if sp.simplify(_mat(c_vec).dot(_mat(u_vec))) != 0 or sp.simplify(_mat(c_vec).dot(_mat(v_vec))) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    raw_calc = (
        f"\\left({_wrap_factor(u_vec[1])}{_wrap_factor(v_vec[2])} - {_wrap_factor(u_vec[2])}{_wrap_factor(v_vec[1])},\\; "
        f"{_wrap_factor(u_vec[2])}{_wrap_factor(v_vec[0])} - {_wrap_factor(u_vec[0])}{_wrap_factor(v_vec[2])},\\; "
        f"{_wrap_factor(u_vec[0])}{_wrap_factor(v_vec[1])} - {_wrap_factor(u_vec[1])}{_wrap_factor(v_vec[0])}\\right)"
    )
    exp_km, exp_en = kp.vec3d_cross_formula_explanation()
    ctx.add_step(
        f"{us} \\times {vs} = {_cross_dets_tex(u_vec, v_vec)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )
    ctx.add_step(
        f"= {raw_calc} = {_plain_tuple_tex(c_vec)}",
        is_continuation=True,
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = f"{us} \\times {vs} = {_plain_tuple_tex(c_vec)}"
    ctx.results["cross"] = {
        "u": u_name,
        "v": v_name,
        "vector": [_tex(c) for c in c_vec],
    }
    ctx.conclusions.append(final_tex)


def _exec_collinear(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 3:
        raise VectorInputError(
            "ត្រូវការចំណុច ៣ ដើម្បីត្រួតពិនិត្យភាពរត់ត្រង់ជួរ។",
            "Collinearity check requires 3 point names.",
        )
    a_n, b_n, c_n = (p.strip() for p in op.points)
    ab_key, ac_key = f"{a_n}{b_n}", f"{a_n}{c_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    v_ab, v_ac = _vec_sym(ab_key), _vec_sym(ac_key)
    exp_km, exp_en = kp.vec3d_collinear_explanation()

    if ctx.dimension == 3:
        cr = _vec_cross3(ab_vec, ac_vec)
        truth = _mat(ab_vec).cross(_mat(ac_vec))
        if not _vectors_equal_sympy(cr, tuple(truth)):
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        is_col = _is_zero_vec(cr)
        ctx.add_step(
            f"{v_ab} \\times {v_ac} = {_cross_dets_tex(ab_vec, ac_vec)} = {_plain_tuple_tex(cr)}",
            connector_km="គេបាន",
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
        if is_col:
            ctx.add_step(
                rf"\Rightarrow {v_ab} \times {v_ac} = (0, 0, 0)",
                is_continuation=True,
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
        else:
            ctx.add_step(
                rf"\Rightarrow {v_ab} \times {v_ac} \neq (0, 0, 0)",
                is_continuation=True,
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
    else:
        det_val = _vec_det2(ab_vec, ac_vec)
        truth_det = sp.Matrix([[ab_vec[0], ab_vec[1]], [ac_vec[0], ac_vec[1]]]).det()
        if sp.simplify(det_val - truth_det) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        is_col = bool(det_val == 0)
        ctx.add_step(
            rf"\det({v_ab}, {v_ac}) = {_det2_tex(ab_vec[0], ab_vec[1], ac_vec[0], ac_vec[1])} = {_tex(det_val)}",
            connector_km="គេបាន",
            explanation_km=exp_km,
            explanation_en=exp_en,
        )

    pts_str = f"{a_n}, {b_n}, {c_n}"
    final_tex = (
        rf"\text{{បីចំណុច }} {pts_str} \text{{ រត់ត្រង់ជួរ}}"
        if is_col
        else rf"\text{{បីចំណុច }} {pts_str} \text{{ រត់មិនត្រង់ជួរទេ}}"
    )
    ctx.results["collinear"] = {
        "points": [a_n, b_n, c_n],
        "is_collinear": is_col,
    }
    ctx.conclusions.append(final_tex)


def _exec_triangle_area(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 3:
        raise VectorInputError(
            "ត្រូវការចំណុច ៣ ដើម្បីគណនាផ្ទៃក្រឡាត្រីកោណ។",
            "Triangle area requires 3 vertex point names.",
        )
    a_n, b_n, c_n = (p.strip() for p in op.points)
    ab_key, ac_key = f"{a_n}{b_n}", f"{a_n}{c_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    v_ab, v_ac = _vec_sym(ab_key), _vec_sym(ac_key)
    tri_lbl = f"{a_n}{b_n}{c_n}"
    ar_km, ar_en = kp.vec3d_triangle_area_explanation()

    if ctx.dimension == 3:
        cr = _vec_cross3(ab_vec, ac_vec)
        truth_cr = _mat(ab_vec).cross(_mat(ac_vec))
        if not _vectors_equal_sympy(cr, tuple(truth_cr)):
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        sq_sum = sp.simplify(sum(c**2 for c in cr))
        area = sp.simplify(sp.Rational(1, 2) * sp.sqrt(sq_sum))
        truth_area = sp.simplify(sp.Rational(1, 2) * truth_cr.norm())
        if sp.simplify(area - truth_area) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        cr_km, cr_en = kp.vec3d_cross_formula_explanation()
        ctx.add_step(
            f"{v_ab} \\times {v_ac} = {_cross_dets_tex(ab_vec, ac_vec)} = {_plain_tuple_tex(cr)}",
            connector_km="គេបាន",
            explanation_km=cr_km,
            explanation_en=cr_en,
        )
        ctx.add_step(
            rf"S_{{\triangle {tri_lbl}}} = \frac{{1}}{{2}}\|{v_ab} \times {v_ac}\| = \frac{{1}}{{2}}\sqrt{{{_tex(sq_sum)}}} = {_tex(area)}",
            connector_km="តាមរូបមន្ត",
            explanation_km=ar_km,
            explanation_en=ar_en,
        )
    else:
        det_val = _vec_det2(ab_vec, ac_vec)
        area = sp.simplify(sp.Rational(1, 2) * sp.Abs(det_val))
        ctx.add_step(
            rf"S_{{\triangle {tri_lbl}}} = \frac{{1}}{{2}}\left|{_det2_tex(ab_vec[0], ab_vec[1], ac_vec[0], ac_vec[1])}\right| = \frac{{1}}{{2}}|{_tex(det_val)}| = {_tex(area)}",
            connector_km="តាមរូបមន្ត",
            explanation_km=ar_km,
            explanation_en=ar_en,
        )

    final_tex = rf"S_{{\triangle {tri_lbl}}} = {_tex(area)} \text{{ ឯកតាផ្ទៃ}}"
    ctx.results["triangle_area"] = {
        "triangle": tri_lbl,
        "area_latex": _tex(area),
    }
    ctx.conclusions.append(final_tex)


def _exec_parallelogram_area(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if op.u and op.v:
        u_name, u_vec = ctx.resolve_vector(op.u, emit_if_point_pair=True)
        v_name, v_vec = ctx.resolve_vector(op.v, emit_if_point_pair=True)
        lbl = ""
    elif op.points and len(op.points) in (3, 4):
        pts = [p.strip() for p in op.points]
        # Parallelogram ABCD uses adjacent sides AB and AD (or if 3 points A, B, D -> AB, AD)
        a_n = pts[0]
        b_n = pts[1]
        d_n = pts[3] if len(pts) == 4 else pts[2]
        u_name, u_vec = ctx.resolve_vector(f"{a_n}{b_n}", emit_if_point_pair=True)
        v_name, v_vec = ctx.resolve_vector(f"{a_n}{d_n}", emit_if_point_pair=True)
        lbl = "".join(pts)
    else:
        raise VectorInputError(
            "ត្រូវការវ៉ិចទ័រជ្រុងជាប់គ្នា ២ ឬចំណុចប្រលេឡូក្រាម ដើម្បីគណនាផ្ទៃក្រឡា។",
            "Parallelogram area requires 2 side vectors (u, v) or 3-4 vertex points.",
        )

    us, vs = _vec_sym(u_name), _vec_sym(v_name)
    s_sym = f"S_{{{lbl}}}" if lbl else "S"
    ar_km, ar_en = kp.vec3d_parallelogram_area_explanation()

    if ctx.dimension == 3:
        cr = _vec_cross3(u_vec, v_vec)
        truth_cr = _mat(u_vec).cross(_mat(v_vec))
        if not _vectors_equal_sympy(cr, tuple(truth_cr)):
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        sq_sum = sp.simplify(sum(c**2 for c in cr))
        area = sp.simplify(sp.sqrt(sq_sum))
        if sp.simplify(area - truth_cr.norm()) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        cr_km, cr_en = kp.vec3d_cross_formula_explanation()
        ctx.add_step(
            f"{us} \\times {vs} = {_cross_dets_tex(u_vec, v_vec)} = {_plain_tuple_tex(cr)}",
            connector_km="គេបាន",
            explanation_km=cr_km,
            explanation_en=cr_en,
        )
        ctx.add_step(
            rf"{s_sym} = \|{us} \times {vs}\| = \sqrt{{{_tex(sq_sum)}}} = {_tex(area)}",
            connector_km="តាមរូបមន្ត",
            explanation_km=ar_km,
            explanation_en=ar_en,
        )
    else:
        det_val = _vec_det2(u_vec, v_vec)
        area = sp.simplify(sp.Abs(det_val))
        ctx.add_step(
            rf"{s_sym} = \left|{_det2_tex(u_vec[0], u_vec[1], v_vec[0], v_vec[1])}\right| = {_tex(area)}",
            connector_km="តាមរូបមន្ត",
            explanation_km=ar_km,
            explanation_en=ar_en,
        )

    final_tex = rf"{s_sym} = {_tex(area)} \text{{ ឯកតាផ្ទៃ}}"
    ctx.results["parallelogram_area"] = {
        "label": lbl,
        "area_latex": _tex(area),
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# Grade 12 Space Geometry Operations (Plane, Line, Distance, Sphere)
# ---------------------------------------------------------------------------

def _format_parametric_coord(var_name: str, p0: sp.Expr, d: sp.Expr) -> str:
    p0_s = sp.simplify(p0)
    d_s = sp.simplify(d)
    if d_s == 0:
        return f"{var_name} = {_tex(p0_s)}"
    if p0_s == 0:
        if d_s == 1:
            return f"{var_name} = t"
        if d_s == -1:
            return f"{var_name} = -t"
        return f"{var_name} = {_tex(d_s)}t"
    if d_s == 1:
        return f"{var_name} = {_tex(p0_s)} + t"
    if d_s == -1:
        return f"{var_name} = {_tex(p0_s)} - t"
    if d_s.is_real and d_s < 0:
        return f"{var_name} = {_tex(p0_s)} - {_tex(-d_s)}t"
    return f"{var_name} = {_tex(p0_s)} + {_tex(d_s)}t"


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


def _format_sphere_sq_term(var_name: str, center_coord: sp.Expr) -> str:
    c_s = sp.simplify(center_coord)
    if c_s == 0:
        return f"{var_name}^2"
    if c_s.is_real and c_s < 0:
        return f"({var_name} + {_tex(-c_s)})^2"
    return f"({var_name} - {_tex(c_s)})^2"


def _sphere_general_eq_tex(
    d_coeff: sp.Expr, e_coeff: sp.Expr, f_coeff: sp.Expr, g_coeff: sp.Expr
) -> str:
    parts: list[str] = ["x^2 + y^2 + z^2"]
    for coeff, vname in ((d_coeff, "x"), (e_coeff, "y"), (f_coeff, "z")):
        co = sp.simplify(coeff)
        if co == 0:
            continue
        is_neg = bool(co.is_real and co < 0)
        mag = sp.simplify(-co) if is_neg else co
        mag_str = "" if mag == 1 else _tex(mag)
        parts.append(f"- {mag_str}{vname}" if is_neg else f"+ {mag_str}{vname}")

    g_s = sp.simplify(g_coeff)
    if g_s != 0:
        is_neg = bool(g_s.is_real and g_s < 0)
        mag = sp.simplify(-g_s) if is_neg else g_s
        parts.append(f"- {_tex(mag)}" if is_neg else f"+ {_tex(mag)}")
    return " ".join(parts) + " = 0"


def _compute_plane_from_three_points(
    ctx: _VectorContext,
    a_n: str,
    b_n: str,
    c_n: str,
    plane_label: str,
) -> tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr, str]:
    """Shared SymPy-verified 3-point plane builder used by `plane_equation` and `point_to_plane_distance`."""
    a_pt = ctx.get_point(a_n)
    b_pt = ctx.get_point(b_n)
    c_pt = ctx.get_point(c_n)

    ab_key, ac_key = f"{a_n}{b_n}", f"{a_n}{c_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    v_ab, v_ac = _vec_sym(ab_key), _vec_sym(ac_key)

    raw_n = _vec_cross3(ab_vec, ac_vec)
    truth_n = _mat(ab_vec).cross(_mat(ac_vec))
    if not _vectors_equal_sympy(raw_n, tuple(truth_n)):
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if _is_zero_vec(raw_n):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_COLLINEAR_PLANE_KM,
            kp.UNSUPPORTED_VEC3D_COLLINEAR_PLANE_EN,
        )

    a_n_s, b_n_s, c_n_s, _ = _simplify_plane_coeffs(
        raw_n[0], raw_n[1], raw_n[2], sp.Integer(0)
    )
    n_canon: VecN = (a_n_s, b_n_s, c_n_s)
    d0 = sp.simplify(-(a_n_s * a_pt[0] + b_n_s * a_pt[1] + c_n_s * a_pt[2]))
    a, b, c, d = _simplify_plane_coeffs(a_n_s, b_n_s, c_n_s, d0)

    # Independent SymPy verification: all 3 points satisfy ax + by + cz + d == 0
    for pt in (a_pt, b_pt, c_pt):
        if sp.simplify(a * pt[0] + b * pt[1] + c * pt[2] + d) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    pn_km, pn_en = kp.vec3d_plane_point_normal_explanation()
    gcd_km, gcd_en = kp.vec3d_plane_gcd_simplify_explanation()
    pl_lbl = f"({plane_label})"

    ctx.add_step(
        rf"\vec{{n}} = {v_ab} \times {v_ac} = {_cross_dets_tex(ab_vec, ac_vec)} = {_plain_tuple_tex(raw_n)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    if not _vectors_equal_sympy(n_canon, raw_n):
        ctx.add_step(
            rf"\vec{{n}}_1 = {_plain_tuple_tex(n_canon)}",
            connector_km="នោះ",
            inline_note_km="សម្រួលវ៉ិចទ័រណរម៉ាល់",
            inline_note_en="normalize normal vector",
            explanation_km=gcd_km,
            explanation_en=gcd_en,
        )

    sub_parts: list[str] = []
    for coeff, vname, coord in ((a, "x", a_pt[0]), (b, "y", a_pt[1]), (c, "z", a_pt[2])):
        piece = _shifted_term_plane(coeff, vname, coord, is_first=(len(sub_parts) == 0))
        if piece:
            sub_parts.append(piece)
    sub_lhs = " ".join(sub_parts) + " = 0"
    eq_tex = _plane_eq_tex(a, b, c, d)

    ctx.add_step(
        rf"{pl_lbl}:\; {sub_lhs}",
        connector_km="គេបាន",
        inline_note_km=f"កាត់តាម {a_n}",
        inline_note_en=f"passing through {a_n}",
        explanation_km=pn_km,
        explanation_en=pn_en,
    )
    ctx.add_step(
        rf"\Rightarrow {pl_lbl}:\; {eq_tex}",
        is_continuation=True,
        explanation_km=pn_km,
        explanation_en=pn_en,
    )
    return a, b, c, d, eq_tex


def _exec_plane_equation(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    plane_label = (op.label or "P").strip().strip("()") or "P"
    pl_lbl = f"({plane_label})"

    # Mode 1: 3 non-collinear points (A, B, C)
    if op.points and len(op.points) == 3 and op.normal is None and not op.vec and not op.u:
        a_n, b_n, c_n = (p.strip() for p in op.points)
        a, b, c, d, eq_tex = _compute_plane_from_three_points(
            ctx, a_n, b_n, c_n, plane_label
        )
        final_tex = rf"{pl_lbl}:\; {eq_tex}"
        ctx.results["plane_equation"] = {
            "label": plane_label,
            "coeffs": [_tex(a), _tex(b), _tex(c), _tex(d)],
            "equation_latex": eq_tex,
        }
        ctx.conclusions.append(final_tex)
        return

    # Mode 2: Point M + Normal vector (explicit `(a, b, c)` or defined vector / point-pair `AB`)
    pt_name = (op.point or (op.points[0] if op.points else None) or "").strip()
    if not pt_name:
        raise VectorInputError(
            "ខ្វះចំណុចដែលប្លង់កាត់តាមសម្រាប់សរសេរសមីការប្លង់។",
            "Missing anchor point for plane_equation.",
        )
    m_pt = ctx.get_point(pt_name)

    if op.normal is not None:
        if len(op.normal) != 3:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
            )
        n_vec: VecN = tuple(parse_exact_scalar_input(v) for v in op.normal)
        n_sym = r"\vec{n}"
    elif op.vec or op.u:
        vname, n_vec = ctx.resolve_vector(op.vec or op.u or "", emit_if_point_pair=True)
        n_sym = _vec_sym(vname)
    elif op.from_pt and op.to_pt:
        vname, n_vec = ctx.resolve_vector(
            f"{op.from_pt.strip()}{op.to_pt.strip()}", emit_if_point_pair=True
        )
        n_sym = _vec_sym(vname)
    else:
        raise VectorInputError(
            "ខ្វះវ៉ិចទ័រណរម៉ាល់ ឬចំណុច ៣ សម្រាប់សរសេរសមីការប្លង់។",
            "Missing normal vector or 3 points for plane_equation.",
        )

    if _is_zero_vec(n_vec):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    a0, b0, c0 = n_vec
    d0 = sp.simplify(-(a0 * m_pt[0] + b0 * m_pt[1] + c0 * m_pt[2]))
    a, b, c, d = _simplify_plane_coeffs(a0, b0, c0, d0)

    # Independent SymPy verification
    if sp.simplify(a * m_pt[0] + b * m_pt[1] + c * m_pt[2] + d) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if any(sp.simplify(x) != 0 for x in sp.Matrix([a, b, c]).cross(_mat(n_vec))):
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    pn_km, pn_en = kp.vec3d_plane_point_normal_explanation()
    gcd_km, gcd_en = kp.vec3d_plane_gcd_simplify_explanation()

    ctx.add_step(
        rf"{pt_name}{_plain_tuple_tex(m_pt)},\; {n_sym} = {_plain_tuple_tex(n_vec)}",
        connector_km="ដោយ",
        inline_note_km=f"ប្លង់ {pl_lbl} កាត់តាម {pt_name} និងមានវ៉ិចទ័រណរម៉ាល់",
        inline_note_en=f"plane {pl_lbl} passes through {pt_name} with normal",
        explanation_km=pn_km,
        explanation_en=pn_en,
    )

    sub_parts = []
    for coeff, vname, coord in ((a0, "x", m_pt[0]), (b0, "y", m_pt[1]), (c0, "z", m_pt[2])):
        piece = _shifted_term_plane(coeff, vname, coord, is_first=(len(sub_parts) == 0))
        if piece:
            sub_parts.append(piece)
    sub_lhs = " ".join(sub_parts) + " = 0"
    raw_eq = _plane_eq_tex(a0, b0, c0, d0)
    simp_eq = _plane_eq_tex(a, b, c, d)

    ctx.add_step(
        rf"{pl_lbl}:\; {sub_lhs}",
        connector_km="គេបាន",
        explanation_km=pn_km,
        explanation_en=pn_en,
    )
    ctx.add_step(
        rf"\Rightarrow {raw_eq}",
        is_continuation=True,
        explanation_km=pn_km,
        explanation_en=pn_en,
    )
    if raw_eq != simp_eq:
        ctx.add_step(
            rf"\Rightarrow {simp_eq}",
            is_continuation=True,
            inline_note_km="សម្រួលសមីការប្លង់",
            inline_note_en="simplify plane equation",
            explanation_km=gcd_km,
            explanation_en=gcd_en,
        )

    final_tex = rf"{pl_lbl}:\; {simp_eq}"
    ctx.results["plane_equation"] = {
        "label": plane_label,
        "coeffs": [_tex(a), _tex(b), _tex(c), _tex(d)],
        "equation_latex": simp_eq,
    }
    ctx.conclusions.append(final_tex)


def _exec_line_equation(ctx: _VectorContext, op: VectorOperationInput) -> None:
    line_label = (op.label or "d").strip().strip("()") or "d"
    ln_lbl = f"({line_label})"
    second_pt: Optional[VecN] = None

    # Mode 1: 2 distinct points (from_pt + to_pt, or points: [A, B])
    if (op.from_pt and op.to_pt) or (op.points and len(op.points) == 2 and op.direction is None and not op.vec and not op.u):
        a_n = (op.from_pt or (op.points[0] if op.points else "")).strip()
        b_n = (op.to_pt or (op.points[1] if op.points else "")).strip()
        anchor_pt = ctx.get_point(a_n)
        second_pt = ctx.get_point(b_n)
        anchor_name = a_n
        vname, dir_vec = ctx.resolve_vector(f"{a_n}{b_n}", emit_if_point_pair=True)
        dir_sym = _vec_sym(vname)
    else:
        # Mode 2: Point M + Direction vector
        anchor_name = (op.point or (op.points[0] if op.points else "")).strip()
        if not anchor_name:
            raise VectorInputError(
                "ខ្វះចំណុចដែលបន្ទាត់កាត់តាមសម្រាប់សរសេរសមីការបន្ទាត់។",
                "Missing anchor point for line_equation.",
            )
        anchor_pt = ctx.get_point(anchor_name)
        if op.direction is not None:
            if len(op.direction) != ctx.dimension:
                raise VectorInputError(
                    kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                    kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
                )
            dir_vec = tuple(parse_exact_scalar_input(v) for v in op.direction)
            dir_sym = r"\vec{u}"
        elif op.vec or op.u:
            vname, dir_vec = ctx.resolve_vector(op.vec or op.u or "", emit_if_point_pair=True)
            dir_sym = _vec_sym(vname)
        else:
            raise VectorInputError(
                "ខ្វះវ៉ិចទ័រប្រាប់ទិស ឬចំណុចទី ២ សម្រាប់សរសេរសមីការបន្ទាត់។",
                "Missing direction vector or second point for line_equation.",
            )

    if _is_zero_vec(dir_vec):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    # Independent SymPy verification
    t_sym = sp.Symbol("t", real=True)
    param_exprs = [sp.simplify(p0 + d * t_sym) for p0, d in zip(anchor_pt, dir_vec)]
    if not _vectors_equal_sympy(tuple(e.subs(t_sym, 0) for e in param_exprs), anchor_pt):
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    if second_pt is not None:
        if not _vectors_equal_sympy(tuple(e.subs(t_sym, 1) for e in param_exprs), second_pt):
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

    axis_names = ("x", "y", "z")[: ctx.dimension]
    param_rows = [
        _format_parametric_coord(var_n, p0, dv)
        for var_n, p0, dv in zip(axis_names, anchor_pt, dir_vec)
    ]
    param_cases = (
        rf"{ln_lbl}:\; \begin{{cases}} "
        + r" \\ ".join(param_rows)
        + r" \end{cases} \;\; (t \in \mathbb{R})"
    )

    ln_km, ln_en = kp.vec3d_line_equation_explanation()
    ctx.add_step(
        rf"{anchor_name}{_plain_tuple_tex(anchor_pt)},\; {dir_sym} = {_plain_tuple_tex(dir_vec)}",
        connector_km="ដោយ",
        inline_note_km=f"បន្ទាត់ {ln_lbl} កាត់តាម {anchor_name} និងមានវ៉ិចទ័រប្រាប់ទិស",
        inline_note_en=f"line {ln_lbl} passes through {anchor_name} with direction vector",
        explanation_km=ln_km,
        explanation_en=ln_en,
    )
    ctx.add_step(
        param_cases,
        connector_km="គេបាន",
        inline_note_km="សមីការប៉ារ៉ាម៉ែត្រ",
        inline_note_en="parametric equation",
        explanation_km=ln_km,
        explanation_en=ln_en,
    )

    all_nonzero = all(sp.simplify(dv) != 0 for dv in dir_vec)
    sym_tex: Optional[str] = None
    if all_nonzero:
        ratios = [
            _format_symmetric_ratio(var_n, p0, dv)
            for var_n, p0, dv in zip(axis_names, anchor_pt, dir_vec)
        ]
        # Verify symmetric ratios equal `t` identically
        for expr_t, p0, dv in zip(param_exprs, anchor_pt, dir_vec):
            if sp.simplify((expr_t - p0) / dv - t_sym) != 0:
                raise VectorInputError(
                    kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                    kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
                )
        sym_tex = " = ".join(ratios)
        ctx.add_step(
            rf"{ln_lbl}:\; {sym_tex}",
            connector_km="នោះ",
            inline_note_km="សមីការឆ្លុះ",
            inline_note_en="symmetric equation",
            explanation_km=ln_km,
            explanation_en=ln_en,
        )
        final_tex = rf"{param_cases},\;\; {sym_tex}"
    else:
        final_tex = param_cases

    cartesian_tex = v3d.build_safe_cartesian_line_latex(
        anchor_pt, dir_vec, ctx.dimension
    )
    ctx.results["line_equation"] = {
        "label": line_label,
        "direction": [_tex(c) for c in dir_vec],
        "parametric_latex": param_cases,
        "symmetric_latex": sym_tex,
        "cartesian_latex": cartesian_tex,
    }
    ctx.conclusions.append(final_tex)


def _exec_point_to_plane_distance(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    pt_name = (op.point or op.from_pt or "").strip()
    if not pt_name:
        raise VectorInputError(
            "ខ្វះចំណុចសម្រាប់គណនាចម្ងាយទៅប្លង់។",
            "Missing point name for point_to_plane_distance.",
        )
    m_pt = ctx.get_point(pt_name)
    plane_label = (op.label or "P").strip().strip("()") or "P"

    if op.plane_coeffs is not None:
        if len(op.plane_coeffs) != 4:
            raise VectorInputError(
                "សមីការប្លង់ត្រូវមានមេគុណ ៤ គឺ (a, b, c, d) សម្រាប់ ax + by + cz + d = 0។",
                "plane_coeffs must contain 4 scalars [a, b, c, d] for ax + by + cz + d = 0.",
            )
        a, b, c, d = (parse_exact_scalar_input(v) for v in op.plane_coeffs)
        if _is_zero_vec((a, b, c)):
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )
        eq_tex = _plane_eq_tex(a, b, c, d)
    elif op.points and len(op.points) == 3:
        a_n, b_n, c_n = (p.strip() for p in op.points)
        if not op.label:
            plane_label = f"{a_n}{b_n}{c_n}"
        a, b, c, d, eq_tex = _compute_plane_from_three_points(
            ctx, a_n, b_n, c_n, plane_label
        )
    else:
        raise VectorInputError(
            "ខ្វះមេគុណប្លង់ (a, b, c, d) ឬចំណុច ៣ កំណត់ប្លង់សម្រាប់គណនាចម្ងាយ។",
            "Missing plane_coeffs [a, b, c, d] or 3 points defining the plane.",
        )

    num_val = sp.simplify(a * m_pt[0] + b * m_pt[1] + c * m_pt[2] + d)
    abs_num = sp.simplify(sp.Abs(num_val))
    den_sq = sp.simplify(a**2 + b**2 + c**2)
    dist = sp.radsimp(sp.simplify(abs_num / sp.sqrt(den_sq)))

    # Independent SymPy Matrix verification
    truth = sp.simplify(
        sp.Abs(a * m_pt[0] + b * m_pt[1] + c * m_pt[2] + d) / sp.Matrix([a, b, c]).norm()
    )
    if sp.simplify(dist - truth) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    pl_lbl = f"({plane_label})"
    exp_km, exp_en = kp.vec3d_distance_formula_explanation()
    sub_num = (
        f"{_wrap_factor(a)}{_wrap_factor(m_pt[0])} + "
        f"{_wrap_factor(b)}{_wrap_factor(m_pt[1])} + "
        f"{_wrap_factor(c)}{_wrap_factor(m_pt[2])} + {_wrap_factor(d)}"
    )
    sub_den = rf"\sqrt{{{_paren_if_neg(a)}^2 + {_paren_if_neg(b)}^2 + {_paren_if_neg(c)}^2}}"

    if op.plane_coeffs is not None:
        ctx.add_step(
            rf"{pl_lbl}:\; {eq_tex}",
            connector_km="គេមាន",
            explanation_km=exp_km,
            explanation_en=exp_en,
        )
    ctx.add_step(
        rf"d\left({pt_name},\; {pl_lbl}\right) = \frac{{|ax_0 + by_0 + cz_0 + d|}}{{\sqrt{{a^2 + b^2 + c^2}}}}",
        connector_km="តាមរូបមន្ត",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )
    ctx.add_step(
        rf"d\left({pt_name},\; {pl_lbl}\right) = \frac{{|{sub_num}|}}{{{sub_den}}} = \frac{{|{_tex(num_val)}|}}{{\sqrt{{{_tex(den_sq)}}}}} = {_tex(dist)}",
        connector_km="គេបាន",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    final_tex = rf"d\left({pt_name},\; {pl_lbl}\right) = {_tex(dist)}"
    ctx.results["point_to_plane_distance"] = {
        "point": pt_name,
        "plane_label": plane_label,
        "plane_coeffs": [_tex(a), _tex(b), _tex(c), _tex(d)],
        "distance_latex": _tex(dist),
    }
    ctx.conclusions.append(final_tex)


def _exec_sphere_equation(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )

    sphere_label = (op.label or "S").strip().strip("()") or "S"
    sp_lbl = f"({sphere_label})"
    sp_km, sp_en = kp.vec3d_sphere_equation_explanation()
    surface_check_pts: list[VecN] = []

    # Mode 1: Center + Radius
    if op.radius is not None:
        c_name = (op.center or op.point or (op.points[0] if op.points else "")).strip()
        if not c_name:
            raise VectorInputError(
                "ខ្វះចំណុចផ្ចិតស្វ៊ែរ។",
                "Missing center point for sphere_equation.",
            )
        center_pt = ctx.get_point(c_name)
        radius = parse_exact_scalar_input(op.radius)
        if not radius.is_real or radius <= 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_KM,
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_EN,
            )
        r_sq = sp.simplify(radius**2)
        ctx.add_step(
            rf"{c_name}{_plain_tuple_tex(center_pt)},\; R = {_tex(radius)}",
            connector_km="ដោយ",
            inline_note_km=f"ស្វ៊ែរ {sp_lbl} មានផ្ចិត {c_name} និងកាំ R",
            inline_note_en=f"sphere {sp_lbl} has center {c_name} and radius R",
            explanation_km=sp_km,
            explanation_en=sp_en,
        )

    # Mode 2: Center + Point on Sphere
    elif op.surface_point or (op.center and (op.to_pt or (op.points and len(op.points) == 1))):
        c_name = (op.center or op.point or "").strip()
        s_name = (op.surface_point or op.to_pt or (op.points[0] if op.points else "")).strip()
        if not c_name or not s_name:
            raise VectorInputError(
                "ខ្វះផ្ចិត ឬចំណុចលើស្វ៊ែរ។",
                "Missing center or surface point for sphere_equation.",
            )
        center_pt = ctx.get_point(c_name)
        surf_pt = ctx.get_point(s_name)
        surface_check_pts.append(surf_pt)
        _, rad_vec = ctx.resolve_vector(f"{c_name}{s_name}", emit_if_point_pair=True)
        r_sq = sp.simplify(sum(c**2 for c in rad_vec))
        if r_sq == 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_KM,
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_EN,
            )
        radius = sp.simplify(sp.sqrt(r_sq))
        raw_sq = " + ".join(f"{_paren_if_neg(c)}^2" for c in rad_vec)
        ctx.add_step(
            rf"R = {c_name}{s_name} = \sqrt{{{raw_sq}}} = {_tex(radius)} \Rightarrow R^2 = {_tex(r_sq)}",
            connector_km="គេបាន",
            explanation_km=sp_km,
            explanation_en=sp_en,
        )

    # Mode 3: Diameter AB
    elif op.diameter or (op.points and len(op.points) == 2) or (op.from_pt and op.to_pt):
        if op.diameter:
            a_n, b_n = op.diameter[0].strip(), op.diameter[1].strip()
        elif op.points and len(op.points) == 2:
            a_n, b_n = op.points[0].strip(), op.points[1].strip()
        else:
            a_n, b_n = (op.from_pt or "").strip(), (op.to_pt or "").strip()
        a_pt = ctx.get_point(a_n)
        b_pt = ctx.get_point(b_n)
        surface_check_pts.extend([a_pt, b_pt])

        mid_mat = (_mat(a_pt) + _mat(b_pt)) * sp.Rational(1, 2)
        center_pt = tuple(sp.simplify(mid_mat[i]) for i in range(3))
        diff_ab = _vec_sub(b_pt, a_pt)
        ab_sq = sp.simplify(sum(c**2 for c in diff_ab))
        if ab_sq == 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_KM,
                kp.UNSUPPORTED_VEC3D_INVALID_RADIUS_EN,
            )
        r_sq = sp.simplify(ab_sq * sp.Rational(1, 4))
        radius = sp.simplify(sp.sqrt(r_sq))

        mid_sub = r",\; ".join(
            rf"\frac{{{_add_expr_tex(ai, bi)}}}{{2}}" for ai, bi in zip(a_pt, b_pt)
        )
        ctx.add_step(
            rf"I\left({mid_sub}\right) = I{_plain_tuple_tex(center_pt)}",
            connector_km="គេបាន",
            inline_note_km=f"ផ្ចិតស្វ៊ែរជាចំណុចកណ្តាលនៃអង្កត់ផ្ចិត {a_n}{b_n}",
            inline_note_en=f"center is midpoint of diameter {a_n}{b_n}",
            explanation_km=sp_km,
            explanation_en=sp_en,
        )
        ctx.add_step(
            rf"R = \frac{{{a_n}{b_n}}}{{2}} = \frac{{\sqrt{{{_tex(ab_sq)}}}}}{{2}} = {_tex(radius)} \Rightarrow R^2 = {_tex(r_sq)}",
            connector_km="គេបាន",
            explanation_km=sp_km,
            explanation_en=sp_en,
        )
    else:
        raise VectorInputError(
            "ខ្វះទិន្នន័យសម្រាប់សរសេរសមីការស្វ៊ែរ (ផ្ចិត+កាំ, ផ្ចិត+ចំណុច, ឬអង្កត់ផ្ចិត AB)។",
            "Missing sphere definition (center+radius, center+surface_point, or diameter AB).",
        )

    cx, cy, cz = center_pt
    d_c = sp.simplify(-2 * cx)
    e_c = sp.simplify(-2 * cy)
    f_c = sp.simplify(-2 * cz)
    g_c = sp.simplify(cx**2 + cy**2 + cz**2 - r_sq)

    # Independent SymPy algebraic equivalence + surface point verification
    xs, ys, zs = sp.symbols("x y z", real=True)
    std_poly = (xs - cx) ** 2 + (ys - cy) ** 2 + (zs - cz) ** 2 - r_sq
    gen_poly = xs**2 + ys**2 + zs**2 + d_c * xs + e_c * ys + f_c * zs + g_c
    if sp.expand(std_poly - gen_poly) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    for pt in surface_check_pts:
        if sp.simplify(std_poly.subs({xs: pt[0], ys: pt[1], zs: pt[2]})) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

    std_eq = (
        f"{_format_sphere_sq_term('x', cx)} + "
        f"{_format_sphere_sq_term('y', cy)} + "
        f"{_format_sphere_sq_term('z', cz)} = {_tex(r_sq)}"
    )
    gen_eq = _sphere_general_eq_tex(d_c, e_c, f_c, g_c)

    ctx.add_step(
        rf"{sp_lbl}:\; {std_eq}",
        connector_km="គេបាន",
        inline_note_km="ទម្រង់ស្តង់ដា",
        inline_note_en="standard form",
        explanation_km=sp_km,
        explanation_en=sp_en,
    )
    ctx.add_step(
        rf"\Rightarrow {sp_lbl}:\; {gen_eq}",
        is_continuation=True,
        inline_note_km="ទម្រង់ទូទៅ",
        inline_note_en="general form",
        explanation_km=sp_km,
        explanation_en=sp_en,
    )

    final_tex = rf"{sp_lbl}:\; {std_eq} \iff {gen_eq}"
    ctx.results["sphere_equation"] = {
        "label": sphere_label,
        "center": [_tex(cx), _tex(cy), _tex(cz)],
        "radius_latex": _tex(radius),
        "radius_sq_latex": _tex(r_sq),
        "standard_latex": std_eq,
        "general_latex": gen_eq,
    }
    ctx.conclusions.append(final_tex)


# ---------------------------------------------------------------------------
# BacII Proof & Solid-Geometry Operations (Triangle Type, Coplanar, Volume, Quad)
# ---------------------------------------------------------------------------

def _exec_triangle_type(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 3:
        raise VectorInputError(
            "ត្រូវការចំណុច ៣ សម្រាប់ពិនិត្យប្រភេទត្រីកោណ។",
            "triangle_type requires exactly 3 point names.",
        )

    a_n, b_n, c_n = (p.strip() for p in op.points)
    if len({a_n, b_n, c_n}) < 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_KM,
            kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_EN,
        )

    ab_key, ac_key, bc_key = f"{a_n}{b_n}", f"{a_n}{c_n}", f"{b_n}{c_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    _, bc_vec = ctx.resolve_vector(bc_key, emit_if_point_pair=True)

    # Guard degenerate / collinear triangle
    if ctx.dimension == 3:
        if _is_zero_vec(_vec_cross3(ab_vec, ac_vec)):
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_KM,
                kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_EN,
            )
    else:
        if sp.simplify(_vec_det2(ab_vec, ac_vec)) == 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_KM,
                kp.UNSUPPORTED_VEC3D_DEGENERATE_TRIANGLE_EN,
            )

    # Exact side lengths + independent SymPy Matrix norm verification
    sides_data = [
        (ab_key, ab_vec),
        (ac_key, ac_vec),
        (bc_key, bc_vec),
    ]
    lengths: list[sp.Expr] = []
    sq_exprs: list[str] = []
    for _, v in sides_data:
        sq_sum = sp.simplify(sum(c**2 for c in v))
        norm_val = sp.simplify(sp.sqrt(sq_sum))
        if sp.simplify(norm_val - _mat(v).norm()) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        lengths.append(norm_val)
        sq_exprs.append(" + ".join(f"{_paren_if_neg(c)}^2" for c in v))

    len_ab, len_ac, len_bc = lengths
    tt_km, tt_en = kp.vec3d_triangle_type_explanation()

    for idx_s, ((s_key, _), norm_val, raw_sq) in enumerate(
        zip(sides_data, lengths, sq_exprs)
    ):
        ctx.add_step(
            rf"{s_key} = \|{_vec_sym(s_key)}\| = \sqrt{{{raw_sq}}} = {_tex(norm_val)}",
            connector_km="គេបាន" if idx_s == 0 else "",
            is_continuation=(idx_s > 0),
            explanation_km=tt_km,
            explanation_en=tt_en,
        )

    # Exact equality checks
    eq_ab_ac = sp.simplify(len_ab - len_ac) == 0
    eq_ab_bc = sp.simplify(len_ab - len_bc) == 0
    eq_ac_bc = sp.simplify(len_ac - len_bc) == 0
    is_equilateral = eq_ab_ac and eq_ab_bc

    # Exact right-angle check at every vertex (verify via Matrix.dot)
    ba_vec = tuple(sp.simplify(-c) for c in ab_vec)
    ca_vec = tuple(sp.simplify(-c) for c in ac_vec)
    cb_vec = tuple(sp.simplify(-c) for c in bc_vec)
    vertex_dots = [
        (a_n, ab_key, ac_key, ab_vec, ac_vec, _vec_dot(ab_vec, ac_vec)),
        (b_n, f"{b_n}{a_n}", bc_key, ba_vec, bc_vec, _vec_dot(ba_vec, bc_vec)),
        (c_n, f"{c_n}{a_n}", f"{c_n}{b_n}", ca_vec, cb_vec, _vec_dot(ca_vec, cb_vec)),
    ]
    right_entry = None
    for entry in vertex_dots:
        _, _, _, v1, v2, dval = entry
        if sp.simplify(dval - _mat(v1).dot(_mat(v2))) != 0:
            raise VectorInputError(
                kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )
        if dval == 0 and right_entry is None:
            right_entry = entry

    right_vertex = right_entry[0] if right_entry else None
    iso_apex: Optional[str] = None
    if not is_equilateral:
        if eq_ab_ac:
            iso_apex = a_n
        elif eq_ab_bc:
            iso_apex = b_n
        elif eq_ac_bc:
            iso_apex = c_n

    is_right_isosceles = bool(right_vertex and iso_apex == right_vertex)

    if is_equilateral:
        actual_type = "equilateral"
        actual_desc_km = "ជាត្រីកោណសម័ង្ស"
    elif is_right_isosceles:
        actual_type = "right_isosceles"
        actual_desc_km = f"ជាត្រីកោណកែងសមបាតត្រង់ {right_vertex}"
    elif right_vertex:
        actual_type = "right"
        actual_desc_km = f"ជាត្រីកោណកែងត្រង់ {right_vertex}"
    elif iso_apex:
        actual_type = "isosceles"
        actual_desc_km = f"ជាត្រីកោណសមបាតត្រង់ {iso_apex}"
    else:
        actual_type = "scalene"
        actual_desc_km = "ជាត្រីកោណសាមញ្ញ"

    expected_mode = op.expected if op.expected in ("equilateral", "isosceles", "right_isosceles", "right", "auto") else "auto"

    # Emit exact side comparison / orthogonality step
    if is_equilateral:
        ctx.add_step(
            rf"{ab_key} = {ac_key} = {bc_key} = {_tex(len_ab)}",
            connector_km="ដោយ",
            explanation_km=tt_km,
            explanation_en=tt_en,
        )
    else:
        if eq_ab_ac:
            cmp_tex = rf"{ab_key} = {ac_key} = {_tex(len_ab)} \neq {bc_key} = {_tex(len_bc)}"
        elif eq_ab_bc:
            cmp_tex = rf"{ab_key} = {bc_key} = {_tex(len_ab)} \neq {ac_key} = {_tex(len_ac)}"
        elif eq_ac_bc:
            cmp_tex = rf"{ac_key} = {bc_key} = {_tex(len_ac)} \neq {ab_key} = {_tex(len_ab)}"
        else:
            cmp_tex = rf"{ab_key} \neq {ac_key} \neq {bc_key}"
        ctx.add_step(
            cmp_tex,
            connector_km="ដោយ",
            explanation_km=tt_km,
            explanation_en=tt_en,
        )

    if right_entry is not None and (
        expected_mode in ("right_isosceles", "right", "auto") or is_right_isosceles
    ):
        _, k1, k2, v1, v2, dval = right_entry
        dot_terms = " + ".join(
            f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(v1, v2)
        )
        ctx.add_step(
            rf"{_vec_sym(k1)} \cdot {_vec_sym(k2)} = {dot_terms} = {_tex(dval)} \Rightarrow {_vec_sym(k1)} \perp {_vec_sym(k2)}",
            connector_km="ហើយ",
            explanation_km=tt_km,
            explanation_en=tt_en,
        )

    tri = f"{a_n}{b_n}{c_n}"
    if expected_mode == "equilateral":
        matches = is_equilateral
        if matches:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ ជាត្រីកោណសម័ង្ស}}"
        else:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ មិនមែនជាត្រីកោណសម័ង្សទេ ({actual_desc_km})}}"
    elif expected_mode == "isosceles":
        matches = is_equilateral or is_right_isosceles or (iso_apex is not None)
        if matches:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ {actual_desc_km}}}"
        else:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ មិនមែនជាត្រីកោណសមបាតទេ ({actual_desc_km})}}"
    elif expected_mode == "right":
        matches = right_vertex is not None
        if matches:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ {actual_desc_km}}}"
        else:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ មិនមែនជាត្រីកោណកែងទេ ({actual_desc_km})}}"
    elif expected_mode == "right_isosceles":
        matches = is_right_isosceles
        if matches:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ ជាត្រីកោណកែងសមបាតត្រង់ }} {right_vertex}"
        else:
            final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ មិនមែនជាត្រីកោណកែងសមបាតទេ ({actual_desc_km})}}"
    else:
        matches = True
        final_tex = rf"\text{{ត្រីកោណ }} {tri} \text{{ {actual_desc_km}}}"

    ctx.results["triangle_type"] = {
        "triangle": tri,
        "expected": expected_mode,
        "actual_type": actual_type,
        "matches_expected": matches,
        "apex_vertex": iso_apex,
        "right_vertex": right_vertex,
        "sides": {
            ab_key: _tex(len_ab),
            ac_key: _tex(len_ac),
            bc_key: _tex(len_bc),
        },
    }
    ctx.conclusions.append(final_tex)


def _exec_coplanar(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )
    if op.u and op.v and op.w:
        v3d.exec_coplanar_three_vectors(ctx, op, VectorInputError)
        return
    if not op.points or len(op.points) != 4:
        raise VectorInputError(
            "ត្រូវការចំណុច ៤ ឬវ៉ិចទ័រ ៣ សម្រាប់ពិនិត្យភាពរួមប្លង់។",
            "coplanar requires 4 point names or 3 vectors (u, v, w).",
        )

    a_n, b_n, c_n, d_n = (p.strip() for p in op.points)
    ab_key, ac_key, ad_key = f"{a_n}{b_n}", f"{a_n}{c_n}", f"{a_n}{d_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    _, ad_vec = ctx.resolve_vector(ad_key, emit_if_point_pair=True)
    v_ab, v_ac, v_ad = _vec_sym(ab_key), _vec_sym(ac_key), _vec_sym(ad_key)

    cr = _vec_cross3(ab_vec, ac_vec)
    tp = _vec_dot(cr, ad_vec)
    truth_det = sp.simplify(sp.Matrix([list(ab_vec), list(ac_vec), list(ad_vec)]).det())
    if sp.simplify(tp - truth_det) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    cop_km, cop_en = kp.vec3d_coplanar_explanation()
    dot_terms = " + ".join(
        f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(cr, ad_vec)
    )

    ctx.add_step(
        rf"{v_ab} \times {v_ac} = {_cross_dets_tex(ab_vec, ac_vec)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    ctx.add_step(
        rf"\left({v_ab} \times {v_ac}\right) \cdot {v_ad} = {dot_terms} = {_tex(tp)}",
        connector_km="គេបាន",
        explanation_km=cop_km,
        explanation_en=cop_en,
    )

    is_cop = bool(tp == 0)
    pts_str = f"{a_n}, {b_n}, {c_n}, {d_n}"
    if is_cop:
        ctx.add_step(
            rf"\Rightarrow \left({v_ab} \times {v_ac}\right) \cdot {v_ad} = 0",
            is_continuation=True,
            explanation_km=cop_km,
            explanation_en=cop_en,
        )
        final_tex = rf"\text{{បួនចំណុច }} {pts_str} \text{{ នៅក្នុងប្លង់តែមួយ}}"
    else:
        ctx.add_step(
            rf"\Rightarrow \left({v_ab} \times {v_ac}\right) \cdot {v_ad} \neq 0",
            is_continuation=True,
            explanation_km=cop_km,
            explanation_en=cop_en,
        )
        final_tex = rf"\text{{បួនចំណុច }} {pts_str} \text{{ មិននៅក្នុងប្លង់តែមួយទេ}}"

    ctx.results["coplanar"] = {
        "points": [a_n, b_n, c_n, d_n],
        "triple_product_latex": _tex(tp),
        "is_coplanar": is_cop,
    }
    ctx.conclusions.append(final_tex)


def _exec_tetrahedron_volume(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if ctx.dimension != 3:
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ONLY_3D_KM,
            kp.UNSUPPORTED_VEC3D_ONLY_3D_EN,
        )
    if not op.points or len(op.points) != 4:
        raise VectorInputError(
            "ត្រូវការចំណុច ៤ សម្រាប់គណនាមាឌតេត្រាអែត។",
            "tetrahedron_volume requires exactly 4 point names.",
        )

    a_n, b_n, c_n, d_n = (p.strip() for p in op.points)
    ab_key, ac_key, ad_key = f"{a_n}{b_n}", f"{a_n}{c_n}", f"{a_n}{d_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, ac_vec = ctx.resolve_vector(ac_key, emit_if_point_pair=True)
    _, ad_vec = ctx.resolve_vector(ad_key, emit_if_point_pair=True)
    v_ab, v_ac, v_ad = _vec_sym(ab_key), _vec_sym(ac_key), _vec_sym(ad_key)

    cr = _vec_cross3(ab_vec, ac_vec)
    tp = _vec_dot(cr, ad_vec)
    vol = sp.simplify(sp.Rational(1, 6) * sp.Abs(tp))
    truth_vol = sp.simplify(
        sp.Abs(sp.Matrix([list(ab_vec), list(ac_vec), list(ad_vec)]).det())
        * sp.Rational(1, 6)
    )
    if sp.simplify(vol - truth_vol) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    cr_km, cr_en = kp.vec3d_cross_formula_explanation()
    vol_km, vol_en = kp.vec3d_tetrahedron_volume_explanation()
    dot_terms = " + ".join(
        f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(cr, ad_vec)
    )
    tet_lbl = f"{a_n}{b_n}{c_n}{d_n}"

    ctx.add_step(
        rf"{v_ab} \times {v_ac} = {_cross_dets_tex(ab_vec, ac_vec)} = {_plain_tuple_tex(cr)}",
        connector_km="គេបាន",
        explanation_km=cr_km,
        explanation_en=cr_en,
    )
    ctx.add_step(
        rf"\left({v_ab} \times {v_ac}\right) \cdot {v_ad} = {dot_terms} = {_tex(tp)}",
        connector_km="គេបាន",
        explanation_km=vol_km,
        explanation_en=vol_en,
    )
    ctx.add_step(
        rf"V_{{{tet_lbl}}} = \frac{{1}}{{6}}\left|\left({v_ab} \times {v_ac}\right) \cdot {v_ad}\right| = \frac{{1}}{{6}}|{_tex(tp)}| = {_tex(vol)}",
        connector_km="តាមរូបមន្ត",
        explanation_km=vol_km,
        explanation_en=vol_en,
    )

    if vol == 0:
        final_tex = rf"V_{{{tet_lbl}}} = 0 \text{{ ឯកតាមាឌ (បួនចំណុចរួមប្លង់)}}"
    else:
        final_tex = rf"V_{{{tet_lbl}}} = {_tex(vol)} \text{{ ឯកតាមាឌ}}"

    ctx.results["tetrahedron_volume"] = {
        "tetrahedron": tet_lbl,
        "triple_product_latex": _tex(tp),
        "volume_latex": _tex(vol),
    }
    ctx.conclusions.append(final_tex)


def _exec_quadrilateral_type(ctx: _VectorContext, op: VectorOperationInput) -> None:
    if not op.points or len(op.points) != 4:
        raise VectorInputError(
            "ត្រូវការកំពូល ៤ តាមលំដាប់ (A, B, C, D) សម្រាប់ពិនិត្យប្រភេទចតុកោណ។",
            "quadrilateral_type requires 4 ordered vertex names (A, B, C, D).",
        )

    a_n, b_n, c_n, d_n = (p.strip() for p in op.points)
    if len({a_n, b_n, c_n, d_n}) < 4:
        raise VectorInputError(
            "កំពូលទាំង ៤ នៃចតុកោណត្រូវតែផ្សេងគ្នា។",
            "All 4 vertices of the quadrilateral must be distinct.",
        )

    ab_key, dc_key, ad_key = f"{a_n}{b_n}", f"{d_n}{c_n}", f"{a_n}{d_n}"
    _, ab_vec = ctx.resolve_vector(ab_key, emit_if_point_pair=True)
    _, dc_vec = ctx.resolve_vector(dc_key, emit_if_point_pair=True)
    _, ad_vec = ctx.resolve_vector(ad_key, emit_if_point_pair=True)
    v_ab, v_dc, v_ad = _vec_sym(ab_key), _vec_sym(dc_key), _vec_sym(ad_key)

    if _is_zero_vec(ab_vec) or _is_zero_vec(ad_vec):
        raise VectorInputError(
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
            kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
        )

    # Check non-collinearity of adjacent sides AB and AD
    if ctx.dimension == 3:
        non_collinear_adj = not _is_zero_vec(_vec_cross3(ab_vec, ad_vec))
    else:
        non_collinear_adj = sp.simplify(_vec_det2(ab_vec, ad_vec)) != 0

    is_para = _vectors_equal_sympy(ab_vec, dc_vec) and non_collinear_adj

    dot_ab_ad = _vec_dot(ab_vec, ad_vec)
    if sp.simplify(dot_ab_ad - _mat(ab_vec).dot(_mat(ad_vec))) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    is_right = bool(dot_ab_ad == 0)

    ab_sq = sp.simplify(sum(c**2 for c in ab_vec))
    ad_sq = sp.simplify(sum(c**2 for c in ad_vec))
    len_ab = sp.simplify(sp.sqrt(ab_sq))
    len_ad = sp.simplify(sp.sqrt(ad_sq))
    if sp.simplify(len_ab - _mat(ab_vec).norm()) != 0 or sp.simplify(len_ad - _mat(ad_vec).norm()) != 0:
        raise VectorInputError(
            kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )
    is_equal_adj = sp.simplify(len_ab - len_ad) == 0

    if not is_para:
        actual_type = "not_parallelogram"
        actual_desc_km = "មិនមែនជាប្រលេឡូក្រាមទេ"
    elif is_right and is_equal_adj:
        actual_type = "square"
        actual_desc_km = "ជាការេ"
    elif is_right:
        actual_type = "rectangle"
        actual_desc_km = "ជាចតុកោណកែង"
    elif is_equal_adj:
        actual_type = "rhombus"
        actual_desc_km = "ជាចតុកោណស្មើ"
    else:
        actual_type = "parallelogram"
        actual_desc_km = "ជាប្រលេឡូក្រាម"

    expected_mode = (
        op.expected
        if op.expected in ("parallelogram", "rectangle", "rhombus", "square", "auto")
        else "auto"
    )
    qd_km, qd_en = kp.vec3d_quadrilateral_type_explanation()
    quad_lbl = f"{a_n}{b_n}{c_n}{d_n}"

    if is_para:
        ctx.add_step(
            rf"{v_ab} = {v_dc} = {_plain_tuple_tex(ab_vec)} \Rightarrow {quad_lbl} \text{{ ជាប្រលេឡូក្រាម}}",
            connector_km="ដោយ",
            explanation_km=qd_km,
            explanation_en=qd_en,
        )
        if expected_mode != "parallelogram":
            dot_terms = " + ".join(
                f"{_wrap_factor(a)}{_wrap_factor(b)}" for a, b in zip(ab_vec, ad_vec)
            )
            if is_right:
                ctx.add_step(
                    rf"{v_ab} \cdot {v_ad} = {dot_terms} = 0 \Rightarrow {v_ab} \perp {v_ad}",
                    connector_km="គេបាន",
                    explanation_km=qd_km,
                    explanation_en=qd_en,
                )
            else:
                ctx.add_step(
                    rf"{v_ab} \cdot {v_ad} = {dot_terms} = {_tex(dot_ab_ad)} \neq 0",
                    connector_km="គេបាន",
                    explanation_km=qd_km,
                    explanation_en=qd_en,
                )
            rel = "=" if is_equal_adj else r"\neq"
            ctx.add_step(
                rf"{ab_key} = {_tex(len_ab)},\; {ad_key} = {_tex(len_ad)} \Rightarrow {ab_key} {rel} {ad_key}",
                connector_km="ហើយ",
                explanation_km=qd_km,
                explanation_en=qd_en,
            )
    else:
        ctx.add_step(
            rf"{v_ab} = {_plain_tuple_tex(ab_vec)} \neq {v_dc} = {_plain_tuple_tex(dc_vec)}",
            connector_km="ដោយ",
            explanation_km=qd_km,
            explanation_en=qd_en,
        )

    expected_labels_km = {
        "parallelogram": "ប្រលេឡូក្រាម",
        "rectangle": "ចតុកោណកែង",
        "rhombus": "ចតុកោណស្មើ",
        "square": "ការេ",
    }
    if expected_mode == "parallelogram":
        matches = is_para
    elif expected_mode == "rectangle":
        matches = actual_type in ("rectangle", "square")
    elif expected_mode == "rhombus":
        matches = actual_type in ("rhombus", "square")
    elif expected_mode == "square":
        matches = actual_type == "square"
    else:
        matches = True

    if expected_mode == "auto" or matches:
        final_tex = rf"\text{{ចតុកោណ }} {quad_lbl} \text{{ {actual_desc_km}}}"
    else:
        exp_km = expected_labels_km[expected_mode]
        final_tex = rf"\text{{ចតុកោណ }} {quad_lbl} \text{{ មិនមែនជា{exp_km}ទេ ({actual_desc_km})}}"

    ctx.results["quadrilateral_type"] = {
        "quadrilateral": quad_lbl,
        "expected": expected_mode,
        "actual_type": actual_type,
        "matches_expected": matches,
        "is_parallelogram": is_para,
        "dot_latex": _tex(dot_ab_ad),
        "ab_latex": _tex(len_ab),
        "ad_latex": _tex(len_ad),
    }
    ctx.conclusions.append(final_tex)


def run_vector_solve(request: VectorSolveRequest) -> VectorSolveResponse:
    """Execute a structured 2D/3D vector request with full SymPy verification."""
    ctx = _validate_and_build_context(request)

    for op in request.operations:
        if op.kind == "point_vector":
            _exec_point_vector(ctx, op)
        elif op.kind == "magnitude":
            _exec_magnitude(ctx, op)
        elif op.kind == "linear_combination":
            _exec_linear_combination(ctx, op)
        elif op.kind == "midpoint":
            _exec_midpoint(ctx, op)
        elif op.kind == "parallelogram_vertex":
            _exec_parallelogram_vertex(ctx, op)
        elif op.kind == "dot":
            _exec_dot_or_orthogonal(ctx, op, explicit_orthogonal_check=False)
        elif op.kind == "orthogonal":
            _exec_dot_or_orthogonal(ctx, op, explicit_orthogonal_check=True)
        elif op.kind == "right_triangle":
            _exec_right_triangle(ctx, op)
        elif op.kind == "angle":
            _exec_angle(ctx, op)
        elif op.kind == "cross":
            _exec_cross(ctx, op)
        elif op.kind == "collinear":
            _exec_collinear(ctx, op)
        elif op.kind == "triangle_area":
            _exec_triangle_area(ctx, op)
        elif op.kind == "parallelogram_area":
            _exec_parallelogram_area(ctx, op)
        elif op.kind == "plane_equation":
            _exec_plane_equation(ctx, op)
        elif op.kind == "line_equation":
            _exec_line_equation(ctx, op)
        elif op.kind == "point_to_plane_distance":
            _exec_point_to_plane_distance(ctx, op)
        elif op.kind == "sphere_equation":
            _exec_sphere_equation(ctx, op)
        elif op.kind == "triangle_type":
            _exec_triangle_type(ctx, op)
        elif op.kind == "coplanar":
            _exec_coplanar(ctx, op)
        elif op.kind == "tetrahedron_volume":
            _exec_tetrahedron_volume(ctx, op)
        elif op.kind == "quadrilateral_type":
            _exec_quadrilateral_type(ctx, op)
        elif op.kind == "unit_vector":
            v3d.exec_unit_vector(ctx, op, VectorInputError)
        elif op.kind == "scalar_triple_product":
            v3d.exec_scalar_triple_product(ctx, op, VectorInputError)
        elif op.kind == "parallelepiped_volume":
            v3d.exec_parallelepiped_volume(ctx, op, VectorInputError)
        elif op.kind == "plane_relation":
            v3d.exec_plane_relation(ctx, op, parse_exact_scalar_input, VectorInputError)
        elif op.kind == "point_to_line_distance":
            v3d.exec_point_to_line_distance(
                ctx, op, parse_exact_scalar_input, VectorInputError
            )
        elif op.kind == "parallel_planes_distance":
            v3d.exec_parallel_planes_distance(
                ctx, op, parse_exact_scalar_input, VectorInputError
            )
        elif op.kind == "line_plane_intersection":
            v3d.exec_line_plane_intersection(
                ctx,
                op,
                parse_exact_scalar_input,
                _compute_plane_from_three_points,
                VectorInputError,
            )

    final_answer = r", \quad ".join(ctx.conclusions)
    exp_km, exp_en = kp.vec3d_vectors_from_points_explanation()
    ctx.add_step(
        final_answer,
        connector_km="ដូចនេះ",
        explanation_km=exp_km,
        explanation_en=exp_en,
    )

    return VectorSolveResponse(
        status="solved",
        dimension=ctx.dimension,
        verified=True,
        steps=ctx.steps,
        final_answer_latex=final_answer,
        results=ctx.results,
    )


# ---------------------------------------------------------------------------
# Natural / LaTeX / Khmer Text Query Parser for `/api/solve`
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class VectorQueryParseResult:
    request: Optional[VectorSolveRequest] = None
    error: Optional[VectorInputError] = None


def _normalize_query_text(raw: str) -> str:
    s = raw.strip()
    s = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{[^}]*\}", "", s)
    s = s.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
    s = re.sub(
        r"\\(displaystyle|textstyle|scriptstyle|scriptscriptstyle|"
        r"mleft|mright|left|right|bigl|bigr|Bigl|Bigr|big|Big|bigg|Bigg)(?![a-zA-Z])",
        "",
        s,
    )
    for spacer in (r"\qquad", r"\quad", r"\,", r"\;", r"\:", r"\!", r"\ "):
        s = s.replace(spacer, " ")
    s = s.replace("−", "-").replace("·", r" \cdot ").replace("×", r" \times ")
    s = s.replace("‖", r"\|").replace("∠", r"\angle ")
    s = s.replace(r"\lVert", r"\|").replace(r"\rVert", r"\|").replace(r"\Vert", r"\|")
    # Normalize `vec(AB)` / `vec(u)` -> `\overrightarrow{AB}` / `\vec{u}`
    s = re.sub(
        r"\bvec\s*\(\s*([A-Za-z][A-Za-z0-9_]*)\s*\)",
        lambda m: (
            rf"\overrightarrow{{{m.group(1)}}}"
            if len(m.group(1)) > 1
            else rf"\vec{{{m.group(1)}}}"
        ),
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _has_explicit_vector_signal(s: str) -> bool:
    """Strict routing guard: only true when explicit vector syntax or Khmer vector terms appear."""
    if _NON_VECTOR_FORBIDDEN_RE.search(s):
        return False
    if r"\vec" in s or r"\overrightarrow" in s:
        return True
    if any(kw in s for kw in _KHMER_VECTOR_KEYWORDS):
        return True
    if re.search(
        r"\b(midpoint|collinear|orthogonal|perpendicular|right\s+triangle|parallelogram)\b",
        s,
        re.IGNORECASE,
    ):
        return True
    # Explicit tuple-to-tuple dot/cross/angle/norm (2D or 3D)
    if re.search(r"\([^()]+\)\s*(?:\\cdot|\\times|\\wedge)\s*\([^()]+\)", s):
        return True
    if re.search(r"(?:\\\||\|)\s*\([^()]+,[^()]+\)\s*(?:\\\||\|)", s):
        return True
    if re.search(r"\\angle\s*\(\s*\([^()]+,[^()]+\)\s*,\s*\([^()]+,[^()]+\)\s*\)", s):
        return True
    return False


def _extract_vec_token(expr: str) -> Optional[str]:
    m = re.fullmatch(
        r"(?:\\vec|\\overrightarrow)\s*(?:\{\s*([A-Za-z0-9_]+)\s*\}|([A-Za-z]))",
        expr.strip(),
    )
    if not m:
        return None
    return m.group(1) or m.group(2)


def _extract_definitions_and_remainder(
    s: str,
) -> tuple[dict[str, list[ScalarInput]], dict[str, list[ScalarInput]], str]:
    r"""
    Extract all point definitions `A(1, -2, 0)` and vector definitions `\vec{u} = (1, 2, 3)`
    from a mixed Khmer/LaTeX/English string, returning `(points, vectors, remainder)`.
    """
    points: dict[str, list[ScalarInput]] = {}
    vectors: dict[str, list[ScalarInput]] = {}

    def _collect_vec(m: re.Match[str]) -> str:
        name = m.group(1) or m.group(2)
        tup = _parse_tuple_nd_str(m.group(3))
        if tup is not None:
            vectors[name] = [_tex(c) for c in tup]
            return " ; "
        return m.group(0)

    # 1. Extract `\vec{u} = (a, b[, c])` or `\overrightarrow{u} = (a, b[, c])`
    rem = re.sub(
        r"(?:\\vec|\\overrightarrow)\s*(?:\{\s*([A-Za-z0-9_]+)\s*\}|([A-Za-z]))\s*=\s*(\([^()]+\))",
        _collect_vec,
        s,
    )

    # 2. Extract `A(a, b[, c])` or `A = (a, b[, c])` (excluding function-like keywords `d(...)`, `mid(...)`)
    def _collect_pt(m: re.Match[str]) -> str:
        name = m.group(1)
        tup_str = m.group(2)
        tup = _parse_tuple_nd_str(tup_str)
        if tup is not None:
            points[name] = [_tex(c) for c in tup]
            return " ; "
        return m.group(0)

    rem = re.sub(
        r"(?<![A-Za-z\\])([A-Z](?:_[0-9]+)?)\s*=?\s*(\([^()]+\))",
        _collect_pt,
        rem,
    )

    return points, vectors, rem


def _parse_linear_comb_terms(clause: str) -> Optional[list[LinearCombinationTerm]]:
    r"""
    Parse linear combination like `2\vec{u} - 3\vec{v}` or `\vec{u} + \vec{v}` or
    `2\overrightarrow{AB} - \overrightarrow{AC}`.
    """
    c = clause.strip()
    if not c or "=" in c or r"\cdot" in c or r"\times" in c or r"\wedge" in c:
        return None
    if r"\vec" not in c and r"\overrightarrow" not in c:
        return None

    # Tokenize signed terms of form `[+-]? [coeff]? (\vec{...} | \overrightarrow{...})`
    term_pat = re.compile(
        r"([+-])?\s*([0-9./\\frac{}sqrt()]*)\s*(?:\\vec|\\overrightarrow)\s*(?:\{\s*([A-Za-z0-9_]+)\s*\}|([A-Za-z]))"
    )
    matches = list(term_pat.finditer(c))
    if not matches:
        return None

    # Ensure the entire clause is consumed (only spaces/optional `*`/`\cdot` between coeff & vec)
    reconstructed = term_pat.sub("", c).strip()
    if reconstructed:
        return None

    # Single bare vector `\overrightarrow{AB}` without scalar != 1 is a point_vector, not linear comb
    if len(matches) == 1 and not (matches[0].group(1) or matches[0].group(2).strip()):
        return None

    terms: list[LinearCombinationTerm] = []
    for idx, m in enumerate(matches):
        sign = m.group(1) or "+"
        if idx > 0 and not m.group(1):
            return None
        raw_coeff = m.group(2).strip()
        vname = m.group(3) or m.group(4)
        coeff_str = f"{'-' if sign == '-' else ''}{raw_coeff or '1'}"
        terms.append(LinearCombinationTerm(coeff=coeff_str, vec=vname))
    return terms


def parse_mof_vector_query(raw_latex: str) -> VectorQueryParseResult:
    """
    Parse natural / LaTeX / Khmer 2D & 3D vector queries for `/api/solve`.
    Returns empty `VectorQueryParseResult()` (both fields None) if the query is NOT a vector problem.
    """
    cleaned = _normalize_query_text(raw_latex)
    if not cleaned or not _has_explicit_vector_signal(cleaned):
        return VectorQueryParseResult()

    # Handle direct 2D/3D inline tuple operations without named definitions:
    # e.g., `(1, 2) \cdot (3, -1)`, `\|(3, 4)\|`, `\angle((1, 0), (1, 1))`, `(1, 2) \times (3, 4)` (2D cross error)
    m_bin_inline = re.fullmatch(
        r"(\([^()]+\))\s*(\\cdot|\\times|\\wedge)\s*(\([^()]+\))",
        cleaned,
    )
    if m_bin_inline:
        u_t = _parse_tuple_nd_str(m_bin_inline.group(1))
        v_t = _parse_tuple_nd_str(m_bin_inline.group(3))
        if u_t is not None and v_t is not None:
            if len(u_t) != len(v_t):
                return VectorQueryParseResult(
                    error=VectorInputError(
                        kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                        kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
                    )
                )
            op_kind: Literal["dot", "cross"] = (
                "dot" if m_bin_inline.group(2) == r"\cdot" else "cross"
            )
            return VectorQueryParseResult(
                request=VectorSolveRequest(
                    vectors={"u": [_tex(c) for c in u_t], "v": [_tex(c) for c in v_t]},
                    operations=[VectorOperationInput(kind=op_kind, u="u", v="v")],
                )
            )

    m_norm_inline = re.fullmatch(r"(?:\\\||\|)\s*(\([^()]+\))\s*(?:\\\||\|)", cleaned)
    if m_norm_inline:
        u_t = _parse_tuple_nd_str(m_norm_inline.group(1))
        if u_t is not None:
            return VectorQueryParseResult(
                request=VectorSolveRequest(
                    vectors={"u": [_tex(c) for c in u_t]},
                    operations=[VectorOperationInput(kind="magnitude", vec="u")],
                )
            )

    m_ang_inline = re.fullmatch(r"\\angle\s*\(\s*(\([^()]+\))\s*,\s*(\([^()]+\))\s*\)", cleaned)
    if m_ang_inline:
        u_t = _parse_tuple_nd_str(m_ang_inline.group(1))
        v_t = _parse_tuple_nd_str(m_ang_inline.group(2))
        if u_t is not None and v_t is not None:
            if len(u_t) != len(v_t):
                return VectorQueryParseResult(
                    error=VectorInputError(
                        kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                        kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
                    )
                )
            return VectorQueryParseResult(
                request=VectorSolveRequest(
                    vectors={"u": [_tex(c) for c in u_t], "v": [_tex(c) for c in v_t]},
                    operations=[VectorOperationInput(kind="angle", u="u", v="v")],
                )
            )

    # Extract all named points and vectors from the text
    points, vectors, remainder = _extract_definitions_and_remainder(cleaned)
    if not points and not vectors:
        return VectorQueryParseResult()

    # Check mixed 2D/3D definitions upfront so we return a clean error immediately
    dims = {len(c) for c in points.values()} | {len(c) for c in vectors.values()}
    if len(dims) > 1:
        return VectorQueryParseResult(
            error=VectorInputError(
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_KM,
                kp.UNSUPPORTED_VEC3D_DIM_MISMATCH_EN,
            )
        )

    operations: list[VectorOperationInput] = []
    consumed_spans: list[tuple[int, int]] = []

    def _is_overlapping(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in consumed_spans)

    def _consume(start: int, end: int) -> None:
        consumed_spans.append((start, end))

    # 1. Right-triangle check: `ត្រីកោណ ACE កែងត្រង់ A` or `right triangle ACE at A`
    for m in re.finditer(
        r"(?:ត្រីកោណ|(?i:right\s+triangle))\s*([A-Z])\s*([A-Z])\s*([A-Z])\s*(?:កែងត្រង់|(?i:at))\s*([A-Z])",
        remainder,
    ):
        _consume(m.start(), m.end())
        operations.append(
            VectorOperationInput(
                kind="right_triangle",
                points=[m.group(1), m.group(2), m.group(3)],
                at_vertex=m.group(4),
            )
        )

    # 2. Collinearity check: `រត់ត្រង់ជួរ` / `collinear`
    if re.search(r"រត់ត្រង់ជួរ|រត់ត្រង់គ្នា|\bcollinear\b", remainder, re.IGNORECASE):
        m_pts = re.search(r"\b([A-Z])\s*,?\s*([A-Z])\s*(?:,|និង|and)?\s*([A-Z])\b", remainder)
        if m_pts:
            col_pts = [m_pts.group(1), m_pts.group(2), m_pts.group(3)]
        else:
            col_pts = list(points.keys())[:3]
        if len(col_pts) == 3:
            operations.append(VectorOperationInput(kind="collinear", points=col_pts))

    # 3. Triangle area: `S_{\triangle ABC}`, `S_{ABC}`, `ផ្ទៃក្រឡាត្រីកោណ ABC`, `ក្រឡាផ្ទៃត្រីកោណ ABC`
    for m in re.finditer(
        r"(?:S\s*_\s*\{\s*(?:\\triangle\s*)?([A-Z])([A-Z])([A-Z])\s*\}|(?:ផ្ទៃក្រឡាត្រីកោណ|ក្រឡាផ្ទៃត្រីកោណ|triangle\s+area)\s*([A-Z])([A-Z])([A-Z]))",
        remainder,
        re.IGNORECASE,
    ):
        _consume(m.start(), m.end())
        p1 = m.group(1) or m.group(4)
        p2 = m.group(2) or m.group(5)
        p3 = m.group(3) or m.group(6)
        operations.append(VectorOperationInput(kind="triangle_area", points=[p1, p2, p3]))

    if not any(op.kind == "triangle_area" for op in operations) and re.search(
        r"ផ្ទៃក្រឡាត្រីកោណ|ក្រឡាផ្ទៃត្រីកោណ|triangle\s+area", remainder, re.IGNORECASE
    ):
        if len(points) >= 3:
            operations.append(
                VectorOperationInput(kind="triangle_area", points=list(points.keys())[:3])
            )

    # 4. Parallelogram area vs 4th vertex
    if re.search(
        r"ផ្ទៃក្រឡាប្រលេឡូក្រាម|ក្រឡាផ្ទៃប្រលេឡូក្រាម|parallelogram\s+area",
        remainder,
        re.IGNORECASE,
    ):
        m_pa = re.search(r"\b([A-Z])([A-Z])([A-Z])([A-Z])\b", remainder)
        if m_pa:
            operations.append(
                VectorOperationInput(
                    kind="parallelogram_area",
                    points=[m_pa.group(1), m_pa.group(2), m_pa.group(3), m_pa.group(4)],
                )
            )
        elif len(vectors) >= 2:
            vkeys = list(vectors.keys())
            operations.append(
                VectorOperationInput(kind="parallelogram_area", u=vkeys[0], v=vkeys[1])
            )
        elif len(points) >= 3:
            operations.append(
                VectorOperationInput(kind="parallelogram_area", points=list(points.keys())[:4])
            )
    elif re.search(r"ប្រលេឡូក្រាម|\bparallelogram\b", remainder, re.IGNORECASE):
        m_pv = re.search(r"\b([A-Z])([A-Z])([A-Z])([A-Z])\b", remainder)
        if m_pv:
            verts4 = [m_pv.group(1), m_pv.group(2), m_pv.group(3), m_pv.group(4)]
            missing = [v for v in verts4 if v not in points]
            if len(missing) == 1 and missing[0] == verts4[3]:
                operations.append(
                    VectorOperationInput(
                        kind="parallelogram_vertex",
                        points=verts4[:3],
                        label=verts4[3],
                    )
                )
        elif len(points) == 3:
            operations.append(
                VectorOperationInput(
                    kind="parallelogram_vertex",
                    points=list(points.keys())[:3],
                    label="D",
                )
            )

    # 5. Midpoint: `ចំណុចកណ្តាល AB`, `midpoint(A, B)`
    for m in re.finditer(
        r"(?:ចំណុចកណ្តាល(?:\s*នៃ)?\s*([A-Z])\s*([A-Z])|\bmidpoint\s*\(\s*([A-Z])\s*,\s*([A-Z])\s*\))",
        remainder,
        re.IGNORECASE,
    ):
        _consume(m.start(), m.end())
        p1 = m.group(1) or m.group(3)
        p2 = m.group(2) or m.group(4)
        operations.append(VectorOperationInput(kind="midpoint", from_pt=p1, to_pt=p2))

    # 6. Angle: `\angle(\vec{u}, \vec{v})` or `មុំរវាង \vec{u} និង \vec{v}`
    vec_pat = r"(?:\\vec|\\overrightarrow)\s*(?:\{\s*([A-Za-z0-9_]+)\s*\}|([A-Za-z]))"
    for m in re.finditer(
        rf"(?:\\angle|\\widehat)\s*\{{?\s*\(\s*{vec_pat}\s*,\s*{vec_pat}\s*\)\s*\}}?",
        remainder,
    ):
        _consume(m.start(), m.end())
        u_n = m.group(1) or m.group(2)
        v_n = m.group(3) or m.group(4)
        operations.append(VectorOperationInput(kind="angle", u=u_n, v=v_n))

    for m in re.finditer(
        rf"មុំរវាង\s*{vec_pat}\s*(?:និង|,)\s*{vec_pat}",
        remainder,
    ):
        _consume(m.start(), m.end())
        u_n = m.group(1) or m.group(2)
        v_n = m.group(3) or m.group(4)
        operations.append(VectorOperationInput(kind="angle", u=u_n, v=v_n))

    # 7. Dot product & Cross product: `\overrightarrow{AC} \cdot \overrightarrow{AE}`, `\vec{u} \times \vec{v}`
    is_orth_query = bool(re.search(r"កែងគ្នា|\borthogonal\b|\bperpendicular\b", remainder, re.IGNORECASE))
    for m in re.finditer(
        rf"{vec_pat}\s*(\\cdot|\\times|\\wedge)\s*{vec_pat}",
        remainder,
    ):
        if _is_overlapping(m.start(), m.end()):
            continue
        _consume(m.start(), m.end())
        u_n = m.group(1) or m.group(2)
        op_tok = m.group(3)
        v_n = m.group(4) or m.group(5)
        if op_tok == r"\cdot":
            operations.append(
                VectorOperationInput(
                    kind="orthogonal" if is_orth_query else "dot",
                    u=u_n,
                    v=v_n,
                )
            )
        else:
            operations.append(VectorOperationInput(kind="cross", u=u_n, v=v_n))

    # 8. Magnitude: `\|\overrightarrow{AC}\|`, `\|\vec{u}\|`, `ប្រវែង \overrightarrow{AC}`, `ប្រវែង AC`
    for m in re.finditer(rf"(?:\\\||\|)\s*{vec_pat}\s*(?:\\\||\|)", remainder):
        if _is_overlapping(m.start(), m.end()):
            continue
        _consume(m.start(), m.end())
        v_n = m.group(1) or m.group(2)
        operations.append(VectorOperationInput(kind="magnitude", vec=v_n))

    for m in re.finditer(rf"ប្រវែង\s*{vec_pat}", remainder):
        if _is_overlapping(m.start(), m.end()):
            continue
        _consume(m.start(), m.end())
        v_n = m.group(1) or m.group(2)
        operations.append(VectorOperationInput(kind="magnitude", vec=v_n))

    for m in re.finditer(r"ប្រវែង\s*([A-Z])([A-Z])\b", remainder):
        if _is_overlapping(m.start(), m.end()):
            continue
        _consume(m.start(), m.end())
        operations.append(
            VectorOperationInput(kind="magnitude", from_pt=m.group(1), to_pt=m.group(2))
        )

    # 9. Linear combinations & standalone point-to-vector requests in remaining clauses
    # Mask already consumed spans so `\overrightarrow{AC}` inside `\overrightarrow{AC} \cdot \overrightarrow{AE}`
    # isn't added twice unless explicitly listed separately.
    rem_chars = list(remainder)
    for s_idx, e_idx in consumed_spans:
        for i in range(s_idx, min(e_idx, len(rem_chars))):
            rem_chars[i] = ";"
    masked_rem = "".join(rem_chars)

    batch_pairs: list[tuple[str, str]] = []
    for clause in _split_top_level(masked_rem, delimiters=(",", ";")):
        # Strip Khmer/English connector words before parsing clause
        cleaned_cl = re.sub(
            r"(?:ចំណុច|គណនាវ៉ិចទ័រ|គណនា|រកវ៉ិចទ័រ|រក|បង្ហាញថា|ផ្ទៀងផ្ទាត់ថា|និង|ផលគុណស្កាលែ|ផលគុណវ៉ិចទ័រ|វ៉ិចទ័រ|:|\?)",
            " ",
            clause,
        ).strip()
        if not cleaned_cl:
            continue

        lc_terms = _parse_linear_comb_terms(cleaned_cl)
        if lc_terms:
            operations.append(
                VectorOperationInput(kind="linear_combination", terms=lc_terms)
            )
            continue

        # Collect any explicit point-to-vector tokens like `\overrightarrow{AC}` in this clause
        for vm in re.finditer(vec_pat, cleaned_cl):
            vtok = vm.group(1) or vm.group(2)
            mp = re.fullmatch(r"([A-Z](?:_[0-9]+)?)([A-Z](?:_[0-9]+)?)", vtok)
            if mp:
                pair = (mp.group(1), mp.group(2))
                if pair not in batch_pairs:
                    batch_pairs.append(pair)

    if batch_pairs:
        # Place batch point-vector calculations BEFORE dependent checks (e.g. right_triangle)
        # so MOF 2026 multi-part problems flow naturally: compute vectors first, then prove!
        operations.insert(0, VectorOperationInput(kind="point_vector", pairs=batch_pairs))

    # Fallback Khmer keyword operations when vectors are defined without explicit operator
    if not operations and len(vectors) == 2:
        vkeys = list(vectors.keys())
        if re.search(r"ផលគុណស្កាលែ|កែងគ្នា|\borthogonal\b", remainder, re.IGNORECASE):
            operations.append(
                VectorOperationInput(
                    kind="orthogonal" if is_orth_query else "dot",
                    u=vkeys[0],
                    v=vkeys[1],
                )
            )
        elif re.search(r"ផលគុណវ៉ិចទ័រ", remainder):
            operations.append(
                VectorOperationInput(kind="cross", u=vkeys[0], v=vkeys[1])
            )
        elif re.search(r"មុំរវាង", remainder):
            operations.append(
                VectorOperationInput(kind="angle", u=vkeys[0], v=vkeys[1])
            )

    if not operations:
        return VectorQueryParseResult()

    return VectorQueryParseResult(
        request=VectorSolveRequest(
            points=points,
            vectors=vectors,
            operations=operations[:16],
        )
    )
