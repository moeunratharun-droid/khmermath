"""
3D Vectors & Space Geometry Solver — KhmerMath (Batch 5A — MoEYS Grade 12 & BacII)

Covers official MoEYS Grade 12 space geometry (`វ៉ិចទ័រក្នុងលំហ`):
  1. Dot Product (`ផលគុណស្កាលែ`): u · v + perpendicularity check (u ⊥ v)
  2. Cross Product (`ផលគុណវ៉ិចទ័រ`): u × v via exact 2x2 minor determinants
  3. Magnitude (`ប្រវែង / ណម`): ‖u‖ = √(a² + b² + c²)
  4. Angle (`មុំរវាងវ៉ិចទ័រពីរ`): cos θ = (u·v)/(‖u‖‖v‖) with exact special angles
  5. Triangle Area (`ក្រឡាផ្ទៃត្រីកោណ`): S_ABC = (1/2)‖AB × AC‖ (collinear check)
  6. Plane Equation (`សមីការប្លង់`): Point + Normal and 3 Non-Collinear Points
  7. Point-to-Plane Distance (`ចម្ងាយពីចំណុចទៅប្លង់`): d(M,(P)) = |ax₀+by₀+cz₀+d|/√(a²+b²+c²)

Security & Exactness:
  - Controlled token-whitelisted parser (never raw `eval()` or unsafe `sympify()`).
  - Exact SymPy rational & radical arithmetic (no floating-point rounding).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd as _int_gcd
import re
from typing import Literal, Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.core.models import SolutionStep
from app.core.parser import _replace_fracs, _replace_sqrt
from app.solvers.base import Vector3DDraft
from app.templates import khmer_phrases as kp


_X = sp.Symbol("x", real=True)
_Y = sp.Symbol("y", real=True)
_Z = sp.Symbol("z", real=True)

Vec3 = tuple[sp.Expr, sp.Expr, sp.Expr]

_SAFE_PARSE_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_GLOBAL_DICT = {
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Float": sp.Float,
    "sqrt": sp.sqrt,
    "pi": sp.pi,
}

_ALLOWED_SCALAR_COMMANDS = {"frac", "sqrt", "pi", "cdot", "times", "div"}

_FORBIDDEN_VEC3D_RE = re.compile(
    r"\\(lim|int|sum|prod|sin|cos|tan|cot|sec|csc|ln|log|exp|begin|end|le|ge|leq|geq|prime|bar|overline|binom)(?![a-zA-Z])"
    r"|[<>']|\\frac\s*\{\s*d",
)

# Exact special values of cos(theta) for theta in [0, pi]
_SPECIAL_COS_ANGLES: list[tuple[sp.Expr, sp.Expr, str]] = [
    (sp.Integer(1), sp.Integer(0), r"0 = 0^\circ"),
    (sp.sqrt(3) / 2, sp.pi / 6, r"\frac{\pi}{6} = 30^\circ"),
    (sp.sqrt(2) / 2, sp.pi / 4, r"\frac{\pi}{4} = 45^\circ"),
    (sp.Rational(1, 2), sp.pi / 3, r"\frac{\pi}{3} = 60^\circ"),
    (sp.Integer(0), sp.pi / 2, r"\frac{\pi}{2} = 90^\circ"),
    (-sp.Rational(1, 2), 2 * sp.pi / 3, r"\frac{2\pi}{3} = 120^\circ"),
    (-sp.sqrt(2) / 2, 3 * sp.pi / 4, r"\frac{3\pi}{4} = 135^\circ"),
    (-sp.sqrt(3) / 2, 5 * sp.pi / 6, r"\frac{5\pi}{6} = 150^\circ"),
    (sp.Integer(-1), sp.pi, r"\pi = 180^\circ"),
]


@dataclass(frozen=True)
class ParsedVector3D:
    """Structured representation of a parsed 3D vector / space geometry problem."""

    kind: Literal[
        "dot",
        "cross",
        "magnitude",
        "angle",
        "triangle_area",
        "plane_point_normal",
        "plane_three_points",
        "point_plane_distance",
    ]
    vec_u: Optional[Vec3] = None
    vec_v: Optional[Vec3] = None
    vec_u_name: str = "u"
    vec_v_name: str = "v"
    points: Optional[list[tuple[str, Vec3]]] = None
    plane_label: str = "P"
    plane_coeffs: Optional[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]] = None
    raw_latex: str = ""


@dataclass(frozen=True)
class Vector3DRejection:
    """Specific degenerate/invalid 3D geometry rejection carrying bilingual explanation."""

    reason_km: str
    reason_en: str


# ---------------------------------------------------------------------------
# Safe Preprocessing & Token-Validated Parsers
# ---------------------------------------------------------------------------

def _preprocess_vec3d_latex(raw: str) -> str:
    """
    Normalize MathLive/KaTeX wrappers while PRESERVING `\\cdot`, `\\times`,
    `\\wedge`, `\\vec`, `\\overrightarrow`, `\\|`, `\\lVert`, `\\rVert`, `\\angle`.
    """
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
    s = s.replace("−", "-").replace("·", r"\cdot ").replace("×", r"\times ")
    s = s.replace("‖", r"\|").replace("∠", r"\angle ")
    s = s.replace(r"\lVert", r"\|").replace(r"\rVert", r"\|")
    s = s.replace(r"\Vert", r"\|")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _split_top_level(text: str, delimiters: tuple[str, ...] = (",", ";")) -> list[str]:
    """Split `text` by top-level delimiters (respecting (), {}, [])."""
    parts: list[str] = []
    depth_p = depth_b = depth_s = 0
    start = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p = max(0, depth_p - 1)
        elif ch == "{":
            depth_b += 1
        elif ch == "}":
            depth_b = max(0, depth_b - 1)
        elif ch == "[":
            depth_s += 1
        elif ch == "]":
            depth_s = max(0, depth_s - 1)
        elif ch in delimiters and depth_p == 0 and depth_b == 0 and depth_s == 0:
            part = text[start:idx].strip()
            if part:
                parts.append(part)
            start = idx + 1
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _convert_decimals_to_rationals(expr_str: str) -> str:
    return re.sub(
        r"(?<![a-zA-Z0-9_])(\d+\.\d+)(?![a-zA-Z0-9_])",
        r"Rational('\1')",
        expr_str,
    )


def _safe_parse_exact_scalar(fragment: str) -> Optional[sp.Expr]:
    """Safely parse a real exact constant expression (no variables, no eval/sympify)."""
    s = fragment.strip()
    if not s or "__" in s or len(s) > 120:
        return None
    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_SCALAR_COMMANDS:
            return None

    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    try:
        py = _replace_fracs(s)
        py = _replace_sqrt(py)
    except ValueError:
        return None

    py = py.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")
    py = _convert_decimals_to_rationals(py)
    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", py)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", stripped):
        return None
    for ident in re.findall(r"[a-zA-Z_]+", stripped):
        if ident not in {"sqrt", "pi"}:
            return None

    try:
        val = parse_expr(
            py,
            local_dict={"sqrt": sp.sqrt, "pi": sp.pi},
            global_dict=_SAFE_GLOBAL_DICT,
            transformations=_SAFE_PARSE_TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception:
        return None

    if not isinstance(val, sp.Expr) or val.free_symbols:
        return None
    if val.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
        return None
    val = sp.nsimplify(val, rational=False) if val.has(sp.Float) else val
    return sp.simplify(val)


def _safe_parse_plane_linear(eq_str: str) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]]:
    """
    Safely parse a 3D plane equation like `2x - y + 2z - 5 = 0` or `2x - y + 2z = 5`
    into exact `(a, b, c, d)` for `ax + by + cz + d = 0`.
    """
    s = eq_str.strip()
    if s.count("=") != 1:
        return None
    # Strip optional leading plane label like `(P):` or `(P) :`
    s = re.sub(r"^\(\s*[A-Za-z\\]+\s*\)\s*:?\s*", "", s).strip()
    lhs_s, rhs_s = s.split("=", 1)

    def _parse_side(side: str) -> Optional[sp.Expr]:
        t = side.strip()
        if not t or "__" in t or len(t) > 200:
            return None
        for cmd in re.findall(r"\\([a-zA-Z]+)", t):
            if cmd not in _ALLOWED_SCALAR_COMMANDS:
                return None
        t = t.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
        try:
            py = _replace_fracs(t)
            py = _replace_sqrt(py)
        except ValueError:
            return None
        py = py.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")
        py = _convert_decimals_to_rationals(py)
        stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", py)
        if not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", stripped):
            return None
        for ident in re.findall(r"[a-zA-Z_]+", stripped):
            if ident not in {"x", "y", "z", "sqrt", "pi"}:
                return None
        try:
            ex = parse_expr(
                py,
                local_dict={"x": _X, "y": _Y, "z": _Z, "sqrt": sp.sqrt, "pi": sp.pi},
                global_dict=_SAFE_GLOBAL_DICT,
                transformations=_SAFE_PARSE_TRANSFORMATIONS,
                evaluate=True,
            )
        except Exception:
            return None
        if not isinstance(ex, sp.Expr) or ex.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
            return None
        return sp.nsimplify(ex, rational=False) if ex.has(sp.Float) else ex

    lhs = _parse_side(lhs_s)
    rhs = _parse_side(rhs_s)
    if lhs is None or rhs is None:
        return None

    diff = sp.expand(lhs - rhs)
    if not diff.free_symbols.issubset({_X, _Y, _Z}):
        return None
    if not diff.free_symbols:
        return None
    try:
        poly = sp.Poly(diff, _X, _Y, _Z)
    except Exception:
        return None
    if poly.total_degree() != 1:
        return None

    a = sp.simplify(poly.coeff_monomial(_X))
    b = sp.simplify(poly.coeff_monomial(_Y))
    c = sp.simplify(poly.coeff_monomial(_Z))
    d = sp.simplify(poly.coeff_monomial(1))
    return (a, b, c, d)


def _parse_tuple3(text: str) -> Optional[Vec3]:
    """Parse `(a, b, c)` into an exact 3-tuple of SymPy expressions."""
    s = text.strip()
    if not (s.startswith("(") and s.endswith(")")):
        return None
    inner = s[1:-1].strip()
    comps = _split_top_level(inner, delimiters=(",", ";"))
    if len(comps) != 3:
        return None
    parsed: list[sp.Expr] = []
    for comp in comps:
        val = _safe_parse_exact_scalar(comp)
        if val is None:
            return None
        parsed.append(val)
    return (parsed[0], parsed[1], parsed[2])


def _extract_vec_name(token: str) -> Optional[str]:
    """Match `\\vec{u}`, `\\vec u`, `\\overrightarrow{u}` and return `u`."""
    t = token.strip()
    m = re.fullmatch(
        r"(?:\\vec|\\overrightarrow)\s*(?:\{\s*([A-Za-z0-9_]+)\s*\}|([A-Za-z]))",
        t,
    )
    if not m:
        return None
    return m.group(1) or m.group(2)


def _parse_named_vector_def(clause: str) -> Optional[tuple[str, Vec3]]:
    """Match `\\vec{u} = (a, b, c)` or `\\overrightarrow{n} = (a, b, c)`."""
    if "=" not in clause:
        return None
    lhs, rhs = clause.split("=", 1)
    name = _extract_vec_name(lhs)
    if not name:
        return None
    vec = _parse_tuple3(rhs)
    if vec is None:
        return None
    return (name, vec)


def _parse_named_point_def(clause: str) -> Optional[tuple[str, Vec3]]:
    """Match `A(1, 0, 2)` or `M = (1, -2, 3)`."""
    s = clause.strip()
    m = re.fullmatch(r"([A-Z](?:_[0-9]+)?)\s*=?\s*(\(.*\))", s)
    if not m:
        return None
    name = m.group(1)
    vec = _parse_tuple3(m.group(2))
    if vec is None:
        return None
    return (name, vec)


def _has_vec3d_marker(cleaned: str) -> bool:
    """Fast cheap syntax pre-filter so non-3D expressions fail in microseconds."""
    if _FORBIDDEN_VEC3D_RE.search(cleaned):
        return False
    if r"\vec" in cleaned or r"\overrightarrow" in cleaned:
        return True
    if re.search(r"\([^()]*,[^()]*,[^()]*\)", cleaned):
        return True
    return False


def parse_vectors_3d_latex(latex: str) -> Optional[ParsedVector3D]:
    """
    Parse all supported MoEYS Grade 12 3D vector & space geometry inputs.
    Returns `None` if input is not a recognized 3D vector / space geometry problem.
    """
    cleaned = _preprocess_vec3d_latex(latex)
    if not cleaned or not _has_vec3d_marker(cleaned):
        return None

    # 1. Direct single-clause forms (no top-level commas)
    clauses = _split_top_level(cleaned, delimiters=(",", ";"))

    if len(clauses) == 1:
        c0 = clauses[0]

        # 1a. Direct point-to-plane distance: d(M(1,-2,3), 2x - y + 2z - 5 = 0) or d((1,-2,3), ...)
        m_dist = re.fullmatch(r"d\s*\((.*)\)", c0)
        if m_dist:
            inner_parts = _split_top_level(m_dist.group(1), delimiters=(",", ";"))
            if len(inner_parts) == 2:
                pt = _parse_named_point_def(inner_parts[0])
                if pt is None:
                    t3 = _parse_tuple3(inner_parts[0])
                    if t3 is not None:
                        pt = ("M", t3)
                plane = _safe_parse_plane_linear(inner_parts[1])
                if pt is not None and plane is not None:
                    # Extract optional plane label like (P): ...
                    pl_match = re.match(r"^\(\s*([A-Za-z]+)\s*\)", inner_parts[1].strip())
                    pl_label = pl_match.group(1) if pl_match else "P"
                    return ParsedVector3D(
                        kind="point_plane_distance",
                        points=[pt],
                        plane_label=pl_label,
                        plane_coeffs=plane,
                        raw_latex=latex.strip(),
                    )

        # 1b. Direct binary dot/cross product of two 3-tuples: (a,b,c) \cdot (d,e,f) or \times / \wedge
        for op_pat, kind in (
            (r"\\cdot", "dot"),
            (r"\\times|\\wedge", "cross"),
        ):
            m_bin = re.fullmatch(
                rf"(\([^()]+\))\s*(?:{op_pat})\s*(\([^()]+\))",
                c0,
            )
            if m_bin:
                u = _parse_tuple3(m_bin.group(1))
                v = _parse_tuple3(m_bin.group(2))
                if u is not None and v is not None:
                    return ParsedVector3D(
                        kind=kind,
                        vec_u=u,
                        vec_v=v,
                        vec_u_name="u",
                        vec_v_name="v",
                        raw_latex=latex.strip(),
                    )

        # 1c. Direct magnitude of a 3-tuple: \|(a,b,c)\| or |(a,b,c)|
        m_norm = re.fullmatch(r"(?:\\\||\|)\s*(\([^()]+\))\s*(?:\\\||\|)", c0)
        if m_norm:
            u = _parse_tuple3(m_norm.group(1))
            if u is not None:
                return ParsedVector3D(
                    kind="magnitude",
                    vec_u=u,
                    vec_u_name="u",
                    raw_latex=latex.strip(),
                )

        # 1d. Direct angle between two 3-tuples: \angle((a,b,c), (d,e,f))
        m_ang = re.fullmatch(r"\\angle\s*\((.*)\)", c0)
        if m_ang:
            ang_parts = _split_top_level(m_ang.group(1), delimiters=(",", ";"))
            if len(ang_parts) == 2:
                u = _parse_tuple3(ang_parts[0])
                v = _parse_tuple3(ang_parts[1])
                if u is not None and v is not None:
                    return ParsedVector3D(
                        kind="angle",
                        vec_u=u,
                        vec_v=v,
                        vec_u_name="u",
                        vec_v_name="v",
                        raw_latex=latex.strip(),
                    )

        return None

    # 2. Multi-clause structured problems (definitions + query)
    vectors: dict[str, Vec3] = {}
    points: dict[str, Vec3] = {}
    point_order: list[str] = []
    planes: dict[str, tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]] = {}
    queries: list[str] = []

    for cl in clauses:
        vdef = _parse_named_vector_def(cl)
        if vdef is not None:
            vectors[vdef[0]] = vdef[1]
            continue

        pdef = _parse_named_point_def(cl)
        if pdef is not None:
            points[pdef[0]] = pdef[1]
            if pdef[0] not in point_order:
                point_order.append(pdef[0])
            continue

        # Plane equation definition: `(P): 2x - y + 2z - 5 = 0` or `2x - y + 2z - 5 = 0`
        if "=" in cl and not cl.startswith("d("):
            pl = _safe_parse_plane_linear(cl)
            if pl is not None:
                pl_m = re.match(r"^\(\s*([A-Za-z]+)\s*\)", cl.strip())
                pl_name = pl_m.group(1) if pl_m else "P"
                planes[pl_name] = pl
                continue

        queries.append(cl)

    if len(queries) != 1:
        return None
    q = queries[0].strip()

    # 2a. Named vector dot or cross product: \vec{u} \cdot \vec{v} or \vec{u} \times \vec{v}
    for op_pat, kind in ((r"\\cdot", "dot"), (r"\\times|\\wedge", "cross")):
        m_vq = re.fullmatch(rf"(.+?)\s*(?:{op_pat})\s*(.+)", q)
        if m_vq:
            n1 = _extract_vec_name(m_vq.group(1))
            n2 = _extract_vec_name(m_vq.group(2))
            if n1 and n2 and n1 in vectors and n2 in vectors:
                return ParsedVector3D(
                    kind=kind,
                    vec_u=vectors[n1],
                    vec_v=vectors[n2],
                    vec_u_name=n1,
                    vec_v_name=n2,
                    raw_latex=latex.strip(),
                )

    # 2b. Named vector magnitude: \|\vec{u}\| or |\vec{u}|
    m_vnorm = re.fullmatch(r"(?:\\\||\|)\s*(.+?)\s*(?:\\\||\|)", q)
    if m_vnorm:
        n1 = _extract_vec_name(m_vnorm.group(1))
        if n1 and n1 in vectors:
            return ParsedVector3D(
                kind="magnitude",
                vec_u=vectors[n1],
                vec_u_name=n1,
                raw_latex=latex.strip(),
            )

    # 2c. Named vector angle: \angle(\vec{u}, \vec{v}) or \widehat{(\vec{u}, \vec{v})}
    m_vang = re.fullmatch(r"(?:\\angle|\\widehat)\s*\{?\s*\((.*)\)\s*\}?", q)
    if m_vang:
        ap = _split_top_level(m_vang.group(1), delimiters=(",", ";"))
        if len(ap) == 2:
            n1 = _extract_vec_name(ap[0])
            n2 = _extract_vec_name(ap[1])
            if n1 and n2 and n1 in vectors and n2 in vectors:
                return ParsedVector3D(
                    kind="angle",
                    vec_u=vectors[n1],
                    vec_v=vectors[n2],
                    vec_u_name=n1,
                    vec_v_name=n2,
                    raw_latex=latex.strip(),
                )

    # 2d. Triangle area from 3 points: S_{ABC} or S_{\triangle ABC}
    m_area = re.fullmatch(r"S\s*_\s*\{\s*(?:\\triangle\s*)?([A-Z])([A-Z])([A-Z])\s*\}", q)
    if m_area and len(points) >= 3:
        p1, p2, p3 = m_area.group(1), m_area.group(2), m_area.group(3)
        if p1 in points and p2 in points and p3 in points:
            return ParsedVector3D(
                kind="triangle_area",
                points=[(p1, points[p1]), (p2, points[p2]), (p3, points[p3])],
                raw_latex=latex.strip(),
            )

    # 2e. Point-to-plane distance query: d(M, P) or d(M, (P))
    m_dq = re.fullmatch(r"d\s*\(\s*([A-Z](?:_[0-9]+)?)\s*,\s*\(?\s*([A-Za-z]+)\s*\)?\s*\)", q)
    if m_dq:
        pt_name, pl_name = m_dq.group(1), m_dq.group(2)
        if pt_name in points and pl_name in planes:
            return ParsedVector3D(
                kind="point_plane_distance",
                points=[(pt_name, points[pt_name])],
                plane_label=pl_name,
                plane_coeffs=planes[pl_name],
                raw_latex=latex.strip(),
            )
        if pt_name in points and len(planes) == 1:
            only_pl_name, only_pl_coeffs = next(iter(planes.items()))
            return ParsedVector3D(
                kind="point_plane_distance",
                points=[(pt_name, points[pt_name])],
                plane_label=pl_name or only_pl_name,
                plane_coeffs=only_pl_coeffs,
                raw_latex=latex.strip(),
            )

    # 2f. Plane equation from 3 points: (ABC) or (P) with 3 points & no normal vector
    m_pl3 = re.fullmatch(r"\(\s*([A-Z])([A-Z])([A-Z])\s*\)", q)
    if m_pl3 and len(points) >= 3:
        p1, p2, p3 = m_pl3.group(1), m_pl3.group(2), m_pl3.group(3)
        if p1 in points and p2 in points and p3 in points:
            return ParsedVector3D(
                kind="plane_three_points",
                points=[(p1, points[p1]), (p2, points[p2]), (p3, points[p3])],
                plane_label=f"{p1}{p2}{p3}",
                raw_latex=latex.strip(),
            )

    m_pl_label = re.fullmatch(r"\(\s*([A-Za-z]+)\s*\)", q)
    if m_pl_label:
        label = m_pl_label.group(1)
        # Point + Normal vector -> Plane equation
        if len(points) == 1 and len(vectors) == 1:
            pt_name, pt_val = next(iter(points.items()))
            vn_name, vn_val = next(iter(vectors.items()))
            return ParsedVector3D(
                kind="plane_point_normal",
                points=[(pt_name, pt_val)],
                vec_u=vn_val,
                vec_u_name=vn_name,
                plane_label=label,
                raw_latex=latex.strip(),
            )
        # 3 Points + generic label (P) -> Plane equation
        if len(points) == 3 and len(vectors) == 0:
            pts = [(nm, points[nm]) for nm in point_order[:3]]
            return ParsedVector3D(
                kind="plane_three_points",
                points=pts,
                plane_label=label,
                raw_latex=latex.strip(),
            )

    return None


def is_vectors_3d_latex(latex: str) -> bool:
    """Router guard: return True strictly for valid 3D vector / space geometry problems."""
    return parse_vectors_3d_latex(latex) is not None


# ---------------------------------------------------------------------------
# Formatting & Exact Vector Helpers
# ---------------------------------------------------------------------------

def _tex(expr: sp.Expr) -> str:
    return sp.latex(sp.simplify(expr))


def _paren_if_neg(expr: sp.Expr) -> str:
    val = sp.simplify(expr)
    s = _tex(val)
    if val.is_real and val < 0:
        return f"({s})"
    if "+" in s or "-" in s[1:]:
        return f"({s})"
    return s


def _vec_tex(v: Vec3) -> str:
    return f"\\left({_tex(v[0])},\\; {_tex(v[1])},\\; {_tex(v[2])}\\right)"


def _vec_sym(name: str) -> str:
    return f"\\overrightarrow{{{name}}}" if len(name) > 1 else f"\\vec{{{name}}}"


def _dot(u: Vec3, v: Vec3) -> sp.Expr:
    return sp.simplify(u[0] * v[0] + u[1] * v[1] + u[2] * v[2])


def _cross(u: Vec3, v: Vec3) -> Vec3:
    return (
        sp.simplify(u[1] * v[2] - u[2] * v[1]),
        sp.simplify(u[2] * v[0] - u[0] * v[2]),
        sp.simplify(u[0] * v[1] - u[1] * v[0]),
    )


def _norm(u: Vec3) -> sp.Expr:
    return sp.simplify(sp.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2))


def _is_zero_vec(u: Vec3) -> bool:
    return u[0] == 0 and u[1] == 0 and u[2] == 0


def _det2_tex(a: sp.Expr, b: sp.Expr, c: sp.Expr, d: sp.Expr) -> str:
    return f"\\begin{{vmatrix}} {_tex(a)} & {_tex(b)} \\\\ {_tex(c)} & {_tex(d)} \\end{{vmatrix}}"


def _cross_dets_tex(u: Vec3, v: Vec3) -> str:
    d1 = _det2_tex(u[1], u[2], v[1], v[2])
    d2 = _det2_tex(u[2], u[0], v[2], v[0])
    d3 = _det2_tex(u[0], u[1], v[0], v[1])
    return f"\\left({d1},\\; {d2},\\; {d3}\\right)"


def _simplify_plane_coeffs(
    a: sp.Expr, b: sp.Expr, c: sp.Expr, d: sp.Expr
) -> tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]:
    """
    Simplify plane equation `ax + by + cz + d = 0`:
    clear rational denominators, divide by integer GCD, and make leading coeff positive.
    """
    coeffs = [sp.simplify(a), sp.simplify(b), sp.simplify(c), sp.simplify(d)]
    # Clear rational denominators if all coefficients are rational
    if all(co.is_Rational for co in coeffs):
        lcm_den = sp.Integer(1)
        for co in coeffs:
            lcm_den = sp.ilcm(lcm_den, sp.fraction(co)[1])
        coeffs = [sp.simplify(co * lcm_den) for co in coeffs]
        int_vals = [abs(int(co)) for co in coeffs if co != 0]
        if int_vals:
            g = int_vals[0]
            for val in int_vals[1:]:
                g = _int_gcd(g, val)
            if g > 1:
                coeffs = [sp.Integer(int(co) // g) for co in coeffs]

    # Normalize leading non-zero coefficient among (a, b, c) to positive
    for co in coeffs[:3]:
        if co != 0:
            if co.is_real and co < 0:
                coeffs = [sp.simplify(-x) for x in coeffs]
            break

    return (coeffs[0], coeffs[1], coeffs[2], coeffs[3])


def _plane_eq_tex(a: sp.Expr, b: sp.Expr, c: sp.Expr, d: sp.Expr) -> str:
    """Format `ax + by + cz + d = 0` cleanly in standard MoEYS order."""
    terms: list[str] = []
    for coeff, var_name in ((a, "x"), (b, "y"), (c, "z")):
        co = sp.simplify(coeff)
        if co == 0:
            continue
        is_neg = bool(co.is_real and co < 0)
        mag = sp.simplify(-co) if is_neg else co
        mag_str = "" if mag == 1 else _tex(mag)
        if not terms:
            terms.append(f"-{mag_str}{var_name}" if is_neg else f"{mag_str}{var_name}")
        else:
            terms.append(f"- {mag_str}{var_name}" if is_neg else f"+ {mag_str}{var_name}")

    d_s = sp.simplify(d)
    if d_s != 0:
        is_neg = bool(d_s.is_real and d_s < 0)
        mag = sp.simplify(-d_s) if is_neg else d_s
        if not terms:
            terms.append(f"-{_tex(mag)}" if is_neg else _tex(mag))
        else:
            terms.append(f"- {_tex(mag)}" if is_neg else f"+ {_tex(mag)}")

    lhs = " ".join(terms) if terms else "0"
    return f"{lhs} = 0"


def _shifted_term_plane(coeff: sp.Expr, var_name: str, coord: sp.Expr, is_first: bool) -> str:
    """Format `a(x - x_0)` cleanly for plane substitution step."""
    co = sp.simplify(coeff)
    c0 = sp.simplify(coord)
    if c0 == 0:
        inner = var_name
        wrapped = var_name
    elif c0.is_real and c0 < 0:
        inner = f"{var_name} + {_tex(-c0)}"
        wrapped = f"({inner})"
    else:
        inner = f"{var_name} - {_tex(c0)}"
        wrapped = f"({inner})"

    if co == 0:
        return ""
    is_neg = bool(co.is_real and co < 0)
    mag = sp.simplify(-co) if is_neg else co
    mag_str = "" if mag == 1 else _tex(mag)
    piece = f"{mag_str}{wrapped}" if mag_str else wrapped
    if is_first:
        return f"-{piece}" if is_neg else piece
    return f"- {piece}" if is_neg else f"+ {piece}"


# ---------------------------------------------------------------------------
# Main 3D Vectors & Space Geometry Solver
# ---------------------------------------------------------------------------

class Vectors3DSolver:
    """Pure MoEYS Grade 12 3D Vectors & Space Geometry solver (`អត្រាកំណែ` style)."""

    def try_solve(self, parsed: ParsedVector3D) -> Vector3DDraft | Vector3DRejection | None:
        if parsed.kind == "dot":
            return self._solve_dot(parsed)
        if parsed.kind == "cross":
            return self._solve_cross(parsed)
        if parsed.kind == "magnitude":
            return self._solve_magnitude(parsed)
        if parsed.kind == "angle":
            return self._solve_angle(parsed)
        if parsed.kind == "triangle_area":
            return self._solve_triangle_area(parsed)
        if parsed.kind == "plane_point_normal":
            return self._solve_plane_point_normal(parsed)
        if parsed.kind == "plane_three_points":
            return self._solve_plane_three_points(parsed)
        if parsed.kind == "point_plane_distance":
            return self._solve_point_plane_distance(parsed)
        return None

    # ------------------------------------------------------------------
    # 1. DOT PRODUCT (`ផលគុណស្កាលែ`)
    # ------------------------------------------------------------------
    def _solve_dot(self, parsed: ParsedVector3D) -> Vector3DDraft:
        assert parsed.vec_u is not None and parsed.vec_v is not None
        u, v = parsed.vec_u, parsed.vec_v
        us, vs = _vec_sym(parsed.vec_u_name), _vec_sym(parsed.vec_v_name)
        dot_val = _dot(u, v)
        p1, p2, p3 = sp.simplify(u[0] * v[0]), sp.simplify(u[1] * v[1]), sp.simplify(u[2] * v[2])
        exp_km, exp_en = kp.vec3d_dot_formula_explanation()

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{us} = {_vec_tex(u)},\\; {vs} = {_vec_tex(v)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"{us} \\cdot {vs} = x_1 x_2 + y_1 y_2 + z_1 z_2",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=(
                    f"{us} \\cdot {vs} = {_paren_if_neg(u[0])}\\cdot{_paren_if_neg(v[0])} "
                    f"+ {_paren_if_neg(u[1])}\\cdot{_paren_if_neg(v[1])} "
                    f"+ {_paren_if_neg(u[2])}\\cdot{_paren_if_neg(v[2])}"
                ),
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=4,
                is_continuation=True,
                formal_latex=(
                    f"= {_tex(p1)} + {_paren_if_neg(p2)} + {_paren_if_neg(p3)} = {_tex(dot_val)}"
                ),
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
        ]

        if dot_val == 0:
            final_tex = f"{us} \\cdot {vs} = 0 \\Rightarrow {us} \\perp {vs}"
            steps.append(
                SolutionStep(
                    step_number=5,
                    connector_km="ដូចនេះ",
                    formal_latex=final_tex,
                    inline_note_km="វ៉ិចទ័រទាំងពីរកែងគ្នា",
                    inline_note_en="the two vectors are perpendicular",
                    explanation_km=exp_km,
                    explanation_en=exp_en,
                )
            )
        else:
            final_tex = f"{us} \\cdot {vs} = {_tex(dot_val)}"
            steps.append(
                SolutionStep(
                    step_number=5,
                    connector_km="ដូចនេះ",
                    formal_latex=final_tex,
                    explanation_km=exp_km,
                    explanation_en=exp_en,
                )
            )

        return Vector3DDraft(
            steps=steps,
            kind="dot",
            vec_u=u,
            vec_v=v,
            scalar_result=dot_val,
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 2. CROSS PRODUCT (`ផលគុណវ៉ិចទ័រ`)
    # ------------------------------------------------------------------
    def _solve_cross(self, parsed: ParsedVector3D) -> Vector3DDraft:
        assert parsed.vec_u is not None and parsed.vec_v is not None
        u, v = parsed.vec_u, parsed.vec_v
        us, vs = _vec_sym(parsed.vec_u_name), _vec_sym(parsed.vec_v_name)
        c = _cross(u, v)
        exp_km, exp_en = kp.vec3d_cross_formula_explanation()

        formula_dets = (
            r"\left(\begin{vmatrix} y_1 & z_1 \\ y_2 & z_2 \end{vmatrix},\; "
            r"\begin{vmatrix} z_1 & x_1 \\ z_2 & x_2 \end{vmatrix},\; "
            r"\begin{vmatrix} x_1 & y_1 \\ x_2 & y_2 \end{vmatrix}\right)"
        )
        raw_calc = (
            f"\\left({_paren_if_neg(u[1])}\\cdot{_paren_if_neg(v[2])} - {_paren_if_neg(u[2])}\\cdot{_paren_if_neg(v[1])},\\; "
            f"{_paren_if_neg(u[2])}\\cdot{_paren_if_neg(v[0])} - {_paren_if_neg(u[0])}\\cdot{_paren_if_neg(v[2])},\\; "
            f"{_paren_if_neg(u[0])}\\cdot{_paren_if_neg(v[1])} - {_paren_if_neg(u[1])}\\cdot{_paren_if_neg(v[0])}\\right)"
        )
        final_tex = f"{us} \\times {vs} = {_vec_tex(c)}"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{us} = {_vec_tex(u)},\\; {vs} = {_vec_tex(v)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"{us} \\times {vs} = {formula_dets}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=f"{us} \\times {vs} = {_cross_dets_tex(u, v)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=4,
                is_continuation=True,
                formal_latex=f"= {raw_calc} = {_vec_tex(c)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=5,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
        ]

        return Vector3DDraft(
            steps=steps,
            kind="cross",
            vec_u=u,
            vec_v=v,
            vector_result=c,
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 3. MAGNITUDE (`ប្រវែង / ណម`)
    # ------------------------------------------------------------------
    def _solve_magnitude(self, parsed: ParsedVector3D) -> Vector3DDraft:
        assert parsed.vec_u is not None
        u = parsed.vec_u
        us = _vec_sym(parsed.vec_u_name)
        sq_sum = sp.simplify(u[0] ** 2 + u[1] ** 2 + u[2] ** 2)
        mag = sp.simplify(sp.sqrt(sq_sum))
        exp_km, exp_en = kp.vec3d_magnitude_formula_explanation()
        final_tex = f"\\|{us}\\| = {_tex(mag)}"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{us} = {_vec_tex(u)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"\\|{us}\\| = \\sqrt{{a^2 + b^2 + c^2}}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=(
                    f"\\|{us}\\| = \\sqrt{{{_paren_if_neg(u[0])}^2 + {_paren_if_neg(u[1])}^2 + {_paren_if_neg(u[2])}^2}} "
                    f"= \\sqrt{{{_tex(sq_sum)}}} = {_tex(mag)}"
                    if _tex(mag) != f"\\sqrt{{{_tex(sq_sum)}}}"
                    else f"\\|{us}\\| = \\sqrt{{{_paren_if_neg(u[0])}^2 + {_paren_if_neg(u[1])}^2 + {_paren_if_neg(u[2])}^2}} = \\sqrt{{{_tex(sq_sum)}}}"
                ),
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=4,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
        ]

        return Vector3DDraft(
            steps=steps,
            kind="magnitude",
            vec_u=u,
            scalar_result=mag,
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 4. ANGLE BETWEEN TWO VECTORS (`មុំរវាងវ៉ិចទ័រពីរ`)
    # ------------------------------------------------------------------
    def _solve_angle(self, parsed: ParsedVector3D) -> Vector3DDraft | Vector3DRejection:
        assert parsed.vec_u is not None and parsed.vec_v is not None
        u, v = parsed.vec_u, parsed.vec_v
        if _is_zero_vec(u) or _is_zero_vec(v):
            return Vector3DRejection(
                reason_km=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                reason_en=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )

        us, vs = _vec_sym(parsed.vec_u_name), _vec_sym(parsed.vec_v_name)
        dot_val = _dot(u, v)
        nu, nv = _norm(u), _norm(v)
        cos_val = sp.radsimp(sp.simplify(dot_val / (nu * nv)))

        angle_rad: sp.Expr = sp.simplify(sp.acos(cos_val))
        angle_tex = f"\\arccos\\left({_tex(cos_val)}\\right)"
        for special_cos, rad_val, sp_tex in _SPECIAL_COS_ANGLES:
            if sp.simplify(cos_val - special_cos) == 0:
                angle_rad = rad_val
                angle_tex = sp_tex
                break

        exp_km, exp_en = kp.vec3d_angle_formula_explanation()
        final_tex = f"\\theta = {angle_tex}"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{us} = {_vec_tex(u)},\\; {vs} = {_vec_tex(v)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"\\cos\\theta = \\frac{{{us} \\cdot {vs}}}{{\\|{us}\\|\\cdot\\|{vs}\\|}}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=(
                    f"{us} \\cdot {vs} = {_tex(dot_val)},\\; "
                    f"\\|{us}\\| = {_tex(nu)},\\; \\|{vs}\\| = {_tex(nv)}"
                ),
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=4,
                connector_km="នោះ",
                formal_latex=f"\\cos\\theta = \\frac{{{_tex(dot_val)}}}{{{_tex(nu)} \\cdot {_tex(nv)}}} = {_tex(cos_val)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=5,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
        ]

        return Vector3DDraft(
            steps=steps,
            kind="angle",
            vec_u=u,
            vec_v=v,
            angle_cos=cos_val,
            angle_rad=angle_rad,
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 5. TRIANGLE AREA FROM 3 POINTS (`ក្រឡាផ្ទៃត្រីកោណ`)
    # ------------------------------------------------------------------
    def _solve_triangle_area(self, parsed: ParsedVector3D) -> Vector3DDraft:
        assert parsed.points is not None and len(parsed.points) == 3
        (nA, A), (nB, B), (nC, C) = parsed.points
        AB: Vec3 = (sp.simplify(B[0] - A[0]), sp.simplify(B[1] - A[1]), sp.simplify(B[2] - A[2]))
        AC: Vec3 = (sp.simplify(C[0] - A[0]), sp.simplify(C[1] - A[1]), sp.simplify(C[2] - A[2]))
        cross_v = _cross(AB, AC)
        norm_c = _norm(cross_v)
        area = sp.simplify(sp.Rational(1, 2) * norm_c)

        pts_km, pts_en = kp.vec3d_vectors_from_points_explanation()
        cr_km, cr_en = kp.vec3d_cross_formula_explanation()
        ar_km, ar_en = kp.vec3d_triangle_area_explanation()

        tri_lbl = f"{nA}{nB}{nC}"
        vAB_lbl = f"\\overrightarrow{{{nA}{nB}}}"
        vAC_lbl = f"\\overrightarrow{{{nA}{nC}}}"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{nA}{_vec_tex(A)},\\; {nB}{_vec_tex(B)},\\; {nC}{_vec_tex(C)}",
                explanation_km=pts_km,
                explanation_en=pts_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="គេបាន",
                formal_latex=f"{vAB_lbl} = {_vec_tex(AB)},\\; {vAC_lbl} = {_vec_tex(AC)}",
                explanation_km=pts_km,
                explanation_en=pts_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=f"{vAB_lbl} \\times {vAC_lbl} = {_cross_dets_tex(AB, AC)} = {_vec_tex(cross_v)}",
                explanation_km=cr_km,
                explanation_en=cr_en,
            ),
        ]

        if _is_zero_vec(cross_v):
            final_tex = f"S_{{{tri_lbl}}} = 0 \\; (\\text{{ចំណុចទាំងបីរត់ត្រង់គ្នា}})"
            steps.append(
                SolutionStep(
                    step_number=4,
                    connector_km="ដោយ",
                    formal_latex=f"{vAB_lbl} \\times {vAC_lbl} = \\vec{{0}} \\Rightarrow S_{{{tri_lbl}}} = 0",
                    inline_note_km="ចំណុចទាំងបីរត់ត្រង់គ្នា",
                    inline_note_en="the three points are collinear",
                    explanation_km=ar_km,
                    explanation_en=ar_en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=5,
                    connector_km="ដូចនេះ",
                    formal_latex=final_tex,
                    explanation_km=ar_km,
                    explanation_en=ar_en,
                )
            )
        else:
            sq_sum = sp.simplify(cross_v[0] ** 2 + cross_v[1] ** 2 + cross_v[2] ** 2)
            final_tex = f"S_{{{tri_lbl}}} = {_tex(area)}"
            steps.append(
                SolutionStep(
                    step_number=4,
                    connector_km="តាមរូបមន្ត",
                    formal_latex=f"S_{{{tri_lbl}}} = \\frac{{1}}{{2}}\\|{vAB_lbl} \\times {vAC_lbl}\\|",
                    explanation_km=ar_km,
                    explanation_en=ar_en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=5,
                    connector_km="គេបាន",
                    formal_latex=f"S_{{{tri_lbl}}} = \\frac{{1}}{{2}}\\sqrt{{{_tex(sq_sum)}}} = {_tex(area)}",
                    explanation_km=ar_km,
                    explanation_en=ar_en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=6,
                    connector_km="ដូចនេះ",
                    formal_latex=final_tex,
                    explanation_km=ar_km,
                    explanation_en=ar_en,
                )
            )

        return Vector3DDraft(
            steps=steps,
            kind="triangle_area",
            points=[A, B, C],
            vector_result=cross_v,
            scalar_result=area,
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 6a. PLANE EQUATION: POINT + NORMAL (`សមីការប្លង់`)
    # ------------------------------------------------------------------
    def _solve_plane_point_normal(
        self, parsed: ParsedVector3D
    ) -> Vector3DDraft | Vector3DRejection:
        assert parsed.points is not None and len(parsed.points) == 1 and parsed.vec_u is not None
        (pt_name, M) = parsed.points[0]
        n_vec = parsed.vec_u
        if _is_zero_vec(n_vec):
            return Vector3DRejection(
                reason_km=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                reason_en=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )

        a0, b0, c0 = n_vec
        d0 = sp.simplify(-(a0 * M[0] + b0 * M[1] + c0 * M[2]))
        a, b, c, d = _simplify_plane_coeffs(a0, b0, c0, d0)

        pl_lbl = f"({parsed.plane_label})"
        ns = _vec_sym(parsed.vec_u_name)
        pn_km, pn_en = kp.vec3d_plane_point_normal_explanation()
        gcd_km, gcd_en = kp.vec3d_plane_gcd_simplify_explanation()

        sub_parts: list[str] = []
        for coeff, vname, coord in ((a0, "x", M[0]), (b0, "y", M[1]), (c0, "z", M[2])):
            piece = _shifted_term_plane(coeff, vname, coord, is_first=(len(sub_parts) == 0))
            if piece:
                sub_parts.append(piece)
        sub_lhs = " ".join(sub_parts) + " = 0"
        raw_eq = _plane_eq_tex(a0, b0, c0, d0)
        simp_eq = _plane_eq_tex(a, b, c, d)

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{pt_name}{_vec_tex(M)},\\; {ns} = {_vec_tex(n_vec)}",
                explanation_km=pn_km,
                explanation_en=pn_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"{pl_lbl}:\\; a(x - x_0) + b(y - y_0) + c(z - z_0) = 0",
                explanation_km=pn_km,
                explanation_en=pn_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=sub_lhs,
                explanation_km=pn_km,
                explanation_en=pn_en,
            ),
            SolutionStep(
                step_number=4,
                is_continuation=True,
                formal_latex=f"\\Rightarrow {raw_eq}",
                explanation_km=pn_km,
                explanation_en=pn_en,
            ),
        ]

        step_num = 5
        if raw_eq != simp_eq:
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    is_continuation=True,
                    formal_latex=f"\\Rightarrow {simp_eq}",
                    inline_note_km="សម្រួលសមីការប្លង់",
                    inline_note_en="simplify coefficients",
                    explanation_km=gcd_km,
                    explanation_en=gcd_en,
                )
            )
            step_num += 1

        final_tex = f"{pl_lbl}:\\; {simp_eq}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=pn_km,
                explanation_en=pn_en,
            )
        )

        return Vector3DDraft(
            steps=steps,
            kind="plane_point_normal",
            vec_u=n_vec,
            points=[M],
            plane_coeffs=(a, b, c, d),
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 6b. PLANE EQUATION: 3 NON-COLLINEAR POINTS (`សមីការប្លង់ (ABC)`)
    # ------------------------------------------------------------------
    def _solve_plane_three_points(
        self, parsed: ParsedVector3D
    ) -> Vector3DDraft | Vector3DRejection:
        assert parsed.points is not None and len(parsed.points) == 3
        (nA, A), (nB, B), (nC, C) = parsed.points
        AB: Vec3 = (sp.simplify(B[0] - A[0]), sp.simplify(B[1] - A[1]), sp.simplify(B[2] - A[2]))
        AC: Vec3 = (sp.simplify(C[0] - A[0]), sp.simplify(C[1] - A[1]), sp.simplify(C[2] - A[2]))
        raw_n = _cross(AB, AC)

        if _is_zero_vec(raw_n):
            return Vector3DRejection(
                reason_km=kp.UNSUPPORTED_VEC3D_COLLINEAR_PLANE_KM,
                reason_en=kp.UNSUPPORTED_VEC3D_COLLINEAR_PLANE_EN,
            )

        # Simplify normal vector by GCD first (standard MoEYS practice)
        a_n, b_n, c_n, _ = _simplify_plane_coeffs(raw_n[0], raw_n[1], raw_n[2], sp.Integer(0))
        n_simp: Vec3 = (a_n, b_n, c_n)
        d_val = sp.simplify(-(a_n * A[0] + b_n * A[1] + c_n * A[2]))
        a, b, c, d = _simplify_plane_coeffs(a_n, b_n, c_n, d_val)

        pl_lbl = f"({parsed.plane_label})"
        vAB_lbl = f"\\overrightarrow{{{nA}{nB}}}"
        vAC_lbl = f"\\overrightarrow{{{nA}{nC}}}"

        pts_km, pts_en = kp.vec3d_vectors_from_points_explanation()
        cr_km, cr_en = kp.vec3d_cross_formula_explanation()
        pn_km, pn_en = kp.vec3d_plane_point_normal_explanation()
        gcd_km, gcd_en = kp.vec3d_plane_gcd_simplify_explanation()

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{nA}{_vec_tex(A)},\\; {nB}{_vec_tex(B)},\\; {nC}{_vec_tex(C)}",
                explanation_km=pts_km,
                explanation_en=pts_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="គេបាន",
                formal_latex=f"{vAB_lbl} = {_vec_tex(AB)},\\; {vAC_lbl} = {_vec_tex(AC)}",
                explanation_km=pts_km,
                explanation_en=pts_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=f"\\vec{{n}} = {vAB_lbl} \\times {vAC_lbl} = {_cross_dets_tex(AB, AC)} = {_vec_tex(raw_n)}",
                explanation_km=cr_km,
                explanation_en=cr_en,
            ),
        ]

        step_num = 4
        if n_simp != raw_n:
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="នោះ",
                    formal_latex=f"\\vec{{n}}_1 = {_vec_tex(n_simp)}",
                    inline_note_km="សម្រួលវ៉ិចទ័រណរម៉ាល់",
                    inline_note_en="simplify normal vector by GCD",
                    explanation_km=gcd_km,
                    explanation_en=gcd_en,
                )
            )
            step_num += 1

        sub_parts: list[str] = []
        for coeff, vname, coord in ((a, "x", A[0]), (b, "y", A[1]), (c, "z", A[2])):
            piece = _shifted_term_plane(coeff, vname, coord, is_first=(len(sub_parts) == 0))
            if piece:
                sub_parts.append(piece)
        sub_lhs = " ".join(sub_parts) + " = 0"
        simp_eq = _plane_eq_tex(a, b, c, d)

        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេបាន",
                formal_latex=f"{pl_lbl}:\\; {sub_lhs}",
                inline_note_km=f"កាត់តាម {nA}",
                inline_note_en=f"passing through {nA}",
                explanation_km=pn_km,
                explanation_en=pn_en,
            )
        )
        step_num += 1

        final_tex = f"{pl_lbl}:\\; {simp_eq}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=pn_km,
                explanation_en=pn_en,
            )
        )

        return Vector3DDraft(
            steps=steps,
            kind="plane_three_points",
            points=[A, B, C],
            vector_result=n_simp,
            plane_coeffs=(a, b, c, d),
            final_answer_latex=final_tex,
        )

    # ------------------------------------------------------------------
    # 7. POINT-TO-PLANE DISTANCE (`ចម្ងាយពីចំណុចទៅប្លង់`)
    # ------------------------------------------------------------------
    def _solve_point_plane_distance(
        self, parsed: ParsedVector3D
    ) -> Vector3DDraft | Vector3DRejection:
        assert (
            parsed.points is not None
            and len(parsed.points) == 1
            and parsed.plane_coeffs is not None
        )
        (pt_name, M) = parsed.points[0]
        a, b, c, d = parsed.plane_coeffs
        if _is_zero_vec((a, b, c)):
            return Vector3DRejection(
                reason_km=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_KM,
                reason_en=kp.UNSUPPORTED_VEC3D_ZERO_VECTOR_EN,
            )

        num_val = sp.simplify(a * M[0] + b * M[1] + c * M[2] + d)
        abs_num = sp.simplify(sp.Abs(num_val))
        den_sq = sp.simplify(a**2 + b**2 + c**2)
        den_val = sp.simplify(sp.sqrt(den_sq))
        dist = sp.radsimp(sp.simplify(abs_num / den_val))

        pl_lbl = f"({parsed.plane_label})"
        eq_tex = _plane_eq_tex(a, b, c, d)
        exp_km, exp_en = kp.vec3d_distance_formula_explanation()

        sub_num_tex = (
            f"{_paren_if_neg(a)}\\cdot{_paren_if_neg(M[0])} "
            f"+ {_paren_if_neg(b)}\\cdot{_paren_if_neg(M[1])} "
            f"+ {_paren_if_neg(c)}\\cdot{_paren_if_neg(M[2])} "
            f"+ {_paren_if_neg(d)}"
        )
        sub_den_tex = f"\\sqrt{{{_paren_if_neg(a)}^2 + {_paren_if_neg(b)}^2 + {_paren_if_neg(c)}^2}}"

        final_tex = f"d\\left({pt_name},\\; {pl_lbl}\\right) = {_tex(dist)}"

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                connector_km="គេមាន",
                formal_latex=f"{pt_name}{_vec_tex(M)},\\; {pl_lbl}:\\; {eq_tex}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=2,
                connector_km="តាមរូបមន្ត",
                formal_latex=f"d\\left({pt_name},\\; {pl_lbl}\\right) = \\frac{{|ax_0 + by_0 + cz_0 + d|}}{{\\sqrt{{a^2 + b^2 + c^2}}}}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=3,
                connector_km="គេបាន",
                formal_latex=f"d\\left({pt_name},\\; {pl_lbl}\\right) = \\frac{{|{sub_num_tex}|}}{{{sub_den_tex}}}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=4,
                is_continuation=True,
                formal_latex=f"= \\frac{{|{_tex(num_val)}|}}{{\\sqrt{{{_tex(den_sq)}}}}} = {_tex(dist)}",
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
            SolutionStep(
                step_number=5,
                connector_km="ដូចនេះ",
                formal_latex=final_tex,
                explanation_km=exp_km,
                explanation_en=exp_en,
            ),
        ]

        return Vector3DDraft(
            steps=steps,
            kind="point_plane_distance",
            points=[M],
            plane_coeffs=(a, b, c, d),
            scalar_result=dist,
            final_answer_latex=final_tex,
        )
