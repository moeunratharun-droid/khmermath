r"""
Grade 12 Conics (`កោនិក` / Conics) Symbolic Solver — KhmerMath

100% SymPy-verified solver for Cambodian MoEYS / BacII Grade 12 Conic Sections:
  - Parabola  (`ប៉ារ៉ាបូល`): (y - k)^2 = 4p(x - h)  and  (x - h)^2 = 4p(y - k)
  - Ellipse   (`អេលីប`):     (x - h)^2/a^2 + (y - k)^2/b^2 = 1  (horizontal/vertical)
  - Hyperbola (`អ៊ីពែបូល`):  (x - h)^2/a^2 - (y - k)^2/b^2 = 1  and  (y - k)^2/a^2 - (x - h)^2/b^2 = 1

Modes:
  1. Equation Mode:
     Parses general form `Ax^2 + Cy^2 + Dx + Ey + F = 0` or standard form,
     rejects non-conics/degenerates/rotated `xy`/circles with bilingual `km`/`en` errors,
     performs exact symbolic completing-the-square steps, and derives all elements.
  2. Conditions Mode:
     Derives exact standard equations symbolically from BacII exam givens
     (vertex + passing point, vertex + focus, vertex + directrix, focus + directrix,
     center + vertex + focus, center + vertex + co-vertex, vertices + foci/point,
     foci + major/minor axis/eccentricity/point, center + vertex/focus + eccentricity,
     hyperbola asymptote slope + vertex/center) and solves `unknown_point_queries`.

Security & Exactness:
  - Strictly token-whitelisted parser (NEVER raw `eval()` or unsafe `sympify()`).
  - Exact SymPy rationals and simplified radicals; floats appear ONLY in the `graph` payload.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Literal, Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.core.models import SolutionStep
from app.core.parser import _preprocess_latex, _replace_fracs, _replace_sqrt
from app.solvers.conics.schemas import (
    ALL_CONIC_QUESTION_IDS,
    ConicConditionsInput,
    ConicConstructRequest,
    ConicGraphAsymptote,
    ConicGraphLine,
    ConicGraphPayload,
    ConicGraphPoint,
    ConicGraphTangent,
    ConicGraphViewport,
    ConicOrientation,
    ConicPointInput,
    ConicQuestionBlock,
    ConicQuestionId,
    ConicSolveRequest,
    ConicSolveResponse,
    ConicTangentSpec,
    ConicType,
    ScalarInput,
    UnknownPointQuery,
)

_X = sp.Symbol("x", real=True)
_Y = sp.Symbol("y", real=True)
_MAX_LITERAL_ABS = 10**9

_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_GLOBALS = {
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Float": sp.Float,
    "sqrt": sp.sqrt,
    "pi": sp.pi,
}

_ALLOWED_COMMANDS = {"frac", "dfrac", "tfrac", "sqrt", "pi", "cdot", "times", "div"}

_FORBIDDEN_RE = re.compile(
    r"\\(lim|int|sum|prod|vec|overrightarrow|sin|cos|tan|cot|sec|csc|ln|log|exp|begin|end|le|ge|leq|geq|prime|bar|overline|binom)(?![a-zA-Z])"
    r"|[<>'`!;]|\\\\",
)

_UNKNOWN_VAR_RE = re.compile(r"^[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?$")


class ConicInputError(ValueError):
    """Clean, user-facing bilingual error (mapped to HTTP 400 — never 500)."""

    def __init__(self, message_km: str, message_en: str) -> None:
        super().__init__(message_en)
        self.message_km = message_km
        self.message_en = message_en


# ---------------------------------------------------------------------------
# Safe Whitelisted Parsers (Scalars, Points, Equations)
# ---------------------------------------------------------------------------

def _normalize_text(raw: str) -> str:
    s = raw.strip()
    # Strip empty MathLive placeholder tokens if present
    s = re.sub(r"\\placeholder\s*\{[^{}]*\}", "", s)
    s = _preprocess_latex(s)
    # Normalize compact single-token LaTeX emitted by MathLive (e.g. \frac13 -> \frac{1}{3}, \sqrt2 -> \sqrt{2})
    s = re.sub(r"\\(?:d|t)?frac\s*([0-9a-zA-Z])\s*([0-9a-zA-Z])", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\sqrt\s*([0-9a-zA-Z])(?![a-zA-Z])", r"\\sqrt{\1}", s)
    s = (
        s.replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("·", "*")
        .replace("÷", "/")
        .replace("²", "^2")
        .replace("³", "^3")
    )
    s = re.sub(r"√\s*\(([^()]+)\)", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*\{([^{}]+)\}", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"\\sqrt{\1}", s)
    return s.strip()


def _decimals_to_rationals(expr_str: str) -> str:
    return re.sub(
        r"(?<![a-zA-Z0-9_])(\d+\.\d+)(?![a-zA-Z0-9_])",
        r"Rational('\1')",
        expr_str,
    )


def parse_exact_scalar(raw: ScalarInput) -> sp.Expr:
    """Safely parse int, finite float, or exact rational/radical string into SymPy `Expr`."""
    if isinstance(raw, bool):
        raise ConicInputError(
            "តម្លៃលេខមិនត្រឹមត្រូវទេ។",
            "Boolean is not a valid numeric scalar.",
        )
    if isinstance(raw, int):
        if abs(raw) > _MAX_LITERAL_ABS:
            raise ConicInputError("តម្លៃលេខធំពេក។", "Numeric literal exceeds safe bounds.")
        return sp.Integer(raw)
    if isinstance(raw, float):
        if not math.isfinite(raw) or abs(raw) > _MAX_LITERAL_ABS:
            raise ConicInputError("តម្លៃលេខត្រូវតែជាចំនួនពិតកំណត់។", "Scalar must be a finite real number.")
        return sp.Rational(str(raw))
    if not isinstance(raw, str):
        raise ConicInputError("ប្រភេទតម្លៃមិនត្រឹមត្រូវទេ។", "Unsupported scalar value type.")

    s = _normalize_text(raw)
    if not s or "__" in s or len(s) > 120 or _FORBIDDEN_RE.search(s):
        raise ConicInputError(
            f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
            f"Could not safely parse scalar '{raw}'.",
        )
    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_COMMANDS:
            raise ConicInputError(
                f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
                f"Disallowed LaTeX command '\\{cmd}' in scalar.",
            )

    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    try:
        py = _replace_fracs(s)
        py = _replace_sqrt(py)
    except ValueError:
        raise ConicInputError(
            f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
            f"Malformed fraction or square root in '{raw}'.",
        ) from None

    py = py.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")
    py = re.sub(r"\)\s*\(", ")*(", py)
    py = _decimals_to_rationals(py)
    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", py)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", stripped):
        raise ConicInputError(
            f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
            f"Invalid characters in scalar '{raw}'.",
        )
    for ident in re.findall(r"[a-zA-Z_]+", stripped):
        if ident not in {"sqrt", "pi"}:
            raise ConicInputError(
                f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
                f"Unknown identifier '{ident}' in scalar '{raw}'.",
            )

    try:
        val = parse_expr(
            py,
            local_dict={"sqrt": sp.sqrt, "pi": sp.pi},
            global_dict=_SAFE_GLOBALS,
            transformations=_TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception:
        raise ConicInputError(
            f"មិនអាចបកប្រែតម្លៃ '{raw}' បានទេ។",
            f"Failed to parse scalar '{raw}'.",
        ) from None

    if not isinstance(val, sp.Expr) or val.free_symbols or val.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
        raise ConicInputError(
            f"តម្លៃ '{raw}' ត្រូវតែជាចំនួនពិត។",
            f"Scalar '{raw}' must evaluate to a finite real number.",
        )
    for num in val.atoms(sp.Integer):
        if abs(int(num)) > _MAX_LITERAL_ABS:
            raise ConicInputError("តម្លៃលេខធំពេក។", "Scalar literal exceeds safe bounds.")
    return sp.radsimp(sp.simplify(val))


def _parse_equation_side(fragment: str) -> sp.Expr:
    s = _normalize_text(fragment)
    if not s or "__" in s or len(s) > 300 or _FORBIDDEN_RE.search(s):
        raise ConicInputError(
            "សមីការកោនិកមិនត្រឹមត្រូវទេ។ សូមពិនិត្យទម្រង់សមីការឡើងវិញ។",
            "Invalid conic equation syntax.",
        )
    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_COMMANDS:
            raise ConicInputError(
                "សមីការកោនិកមានពាក្យបញ្ជាមិនគាំទ្រ។",
                f"Unsupported LaTeX command '\\{cmd}' in conic equation.",
            )
    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    try:
        py = _replace_fracs(s)
        py = _replace_sqrt(py)
    except ValueError:
        raise ConicInputError(
            "សមីការកោនិកមានប្រភាគ ឬរ៉ាឌីកាល់មិនត្រឹមត្រូវ។",
            "Malformed fraction or square root in conic equation.",
        ) from None

    py = py.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")
    # Support implicit multiplication for adjacent x/y variables (`2xy`, `-12xy`, `xy`, `yx`)
    # and adjacent variable-parenthesis products (`x(x-1)`, `)(`), while preserving
    # unknown identifiers like `a`, `z`, `t`, `k`, `ax`, `xyz` so they are rejected cleanly.
    py = re.sub(
        r"(?<![a-zA-Z_])([xy]{2,})(?![a-zA-Z_])",
        lambda m: "*".join(m.group(1)),
        py,
    )
    py = re.sub(r"\)\s*\(", ")*(", py)
    py = re.sub(r"(?<![a-zA-Z_])([xy])\s*\(", r"\1*(", py)
    py = _decimals_to_rationals(py)
    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", py)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", stripped):
        raise ConicInputError(
            "សមីការកោនិកមានតួអក្សរមិនគាំទ្រ។",
            "Disallowed characters in conic equation.",
        )
    for ident in re.findall(r"[a-zA-Z_]+", stripped):
        if ident not in {"x", "y", "sqrt", "pi"}:
            raise ConicInputError(
                f"សមីការកោនិកត្រូវប្រើតែអថេរ x និង y ប៉ុណ្ណោះ (រកឃើញ '{ident}')។",
                f"Conic equation must only use variables x and y (found '{ident}').",
            )
    try:
        val = parse_expr(
            py,
            local_dict={"x": _X, "y": _Y, "sqrt": sp.sqrt, "pi": sp.pi},
            global_dict=dict(_SAFE_GLOBALS),
            transformations=_TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception:
        raise ConicInputError(
            "មិនអាចបកប្រែសមីការកោនិកនេះបានទេ។",
            "Could not parse conic equation.",
        ) from None

    if not isinstance(val, sp.Expr) or val.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
        raise ConicInputError(
            "សមីការកោនិកត្រូវមានមេគុណជាចំនួនពិត។",
            "Conic equation must have real finite coefficients.",
        )
    return val


def _parse_point(pt: ConicPointInput) -> tuple[sp.Expr, sp.Expr]:
    return parse_exact_scalar(pt.x), parse_exact_scalar(pt.y)


# ---------------------------------------------------------------------------
# Exact Formatting Helpers (MoEYS Textbook LaTeX)
# ---------------------------------------------------------------------------

def _tex(expr: sp.Expr) -> str:
    return sp.latex(sp.radsimp(sp.simplify(expr)))


def _shifted(var: str, center: sp.Expr) -> str:
    c = sp.simplify(center)
    if c == 0:
        return var
    if c.is_real and c < 0:
        return f"({var} + {_tex(-c)})"
    return f"({var} - {_tex(c)})"


def _shifted_sq(var: str, center: sp.Expr) -> str:
    c = sp.simplify(center)
    if c == 0:
        return f"{var}^2"
    return f"{_shifted(var, c)}^2"


def _signed_const(val: sp.Expr) -> str:
    v = sp.simplify(val)
    if v == 0:
        return ""
    if v.is_real and v < 0:
        return f" - {_tex(-v)}"
    return f" + {_tex(v)}"


def _pt_tex(x: sp.Expr, y: sp.Expr, label: str = "") -> str:
    inner = rf"\left({_tex(x)},\; {_tex(y)}\right)"
    return f"{label}{inner}" if label else inner


def _step(
    num: int,
    latex: str,
    *,
    connector_km: str = "",
    is_continuation: bool = False,
    explanation_km: str,
    explanation_en: str,
) -> SolutionStep:
    return SolutionStep(
        step_number=num,
        formal_latex=latex,
        formal_khmer_prefix=connector_km,
        connector_km=connector_km or None,
        is_continuation=is_continuation,
        explanation_km=explanation_km,
        explanation_en=explanation_en,
    )


def _format_general_eq(A: sp.Expr, C: sp.Expr, D: sp.Expr, E: sp.Expr, F: sp.Expr) -> str:
    """Format `Ax^2 + Cy^2 + Dx + Ey + F = 0` with canonical integer-cleared leading positive sign."""
    coeffs = [sp.simplify(v) for v in (A, C, D, E, F)]
    # Clear denominators
    denoms = [sp.fraction(sp.together(v))[1] for v in coeffs if v != 0]
    lcm_den = sp.Integer(1)
    for d in denoms:
        if d.is_Integer:
            lcm_den = sp.ilcm(lcm_den, abs(int(d)))
    coeffs = [sp.simplify(v * lcm_den) for v in coeffs]
    # Divide by integer GCD if all are integers
    if all(v.is_Integer for v in coeffs):
        g = 0
        for v in coeffs:
            g = math.gcd(g, abs(int(v)))
        if g > 1:
            coeffs = [sp.Integer(int(v) // g) for v in coeffs]
    # Make first nonzero coefficient positive
    for v in coeffs:
        if v != 0:
            if v.is_real and v < 0:
                coeffs = [sp.simplify(-c) for c in coeffs]
            break

    A2, C2, D2, E2, F2 = coeffs
    terms: list[str] = []
    for coeff, sym_tex in ((A2, "x^2"), (C2, "y^2"), (D2, "x"), (E2, "y")):
        if coeff == 0:
            continue
        is_neg = bool(coeff.is_real and coeff < 0)
        mag = sp.simplify(-coeff) if is_neg else coeff
        mag_str = "" if mag == 1 else _tex(mag)
        if not terms:
            terms.append(f"-{mag_str}{sym_tex}" if is_neg else f"{mag_str}{sym_tex}")
        else:
            terms.append(f"- {mag_str}{sym_tex}" if is_neg else f"+ {mag_str}{sym_tex}")
    if F2 != 0:
        is_neg = bool(F2.is_real and F2 < 0)
        mag = sp.simplify(-F2) if is_neg else F2
        if not terms:
            terms.append(f"-{_tex(mag)}" if is_neg else _tex(mag))
        else:
            terms.append(f"- {_tex(mag)}" if is_neg else f"+ {_tex(mag)}")
    return (" ".join(terms) if terms else "0") + " = 0"


def _format_standard_equation(
    conic_type: ConicType,
    orientation: ConicOrientation,
    h: sp.Expr,
    k: sp.Expr,
    *,
    p: Optional[sp.Expr] = None,
    a_sq: Optional[sp.Expr] = None,
    b_sq: Optional[sp.Expr] = None,
) -> str:
    if conic_type == "parabola":
        assert p is not None
        four_p = sp.simplify(4 * p)
        if orientation == "horizontal":
            rhs = f"{_tex(four_p)}x" if h == 0 else f"{_tex(four_p)}{_shifted('x', h)}"
            return f"{_shifted_sq('y', k)} = {rhs}"
        rhs = f"{_tex(four_p)}y" if k == 0 else f"{_tex(four_p)}{_shifted('y', k)}"
        return f"{_shifted_sq('x', h)} = {rhs}"

    assert a_sq is not None and b_sq is not None
    x_part = rf"\frac{{{_shifted_sq('x', h)}}}{{{_tex(a_sq if orientation == 'horizontal' else b_sq)}}}"
    y_part = rf"\frac{{{_shifted_sq('y', k)}}}{{{_tex(b_sq if orientation == 'horizontal' else a_sq)}}}"
    if conic_type == "ellipse":
        return f"{x_part} + {y_part} = 1"
    # hyperbola
    if orientation == "horizontal":
        return f"{x_part} - {y_part} = 1"
    return f"{y_part} - {x_part} = 1"


def _format_line_from_mq(slope: sp.Expr, intercept: sp.Expr) -> tuple[str, float, float]:
    """Return `(latex, float_slope, float_intercept)` for `y = m*x + q`."""
    m = sp.radsimp(sp.simplify(slope))
    q = sp.radsimp(sp.simplify(intercept))
    if m == 0:
        eq_tex = f"y = {_tex(q)}"
    elif m == 1:
        eq_tex = f"y = x{_signed_const(q)}"
    elif m == -1:
        eq_tex = f"y = -x{_signed_const(q)}"
    else:
        eq_tex = f"y = {_tex(m)}x{_signed_const(q)}"
    return eq_tex, float(sp.N(m, 12)), float(sp.N(q, 12))


def _format_line_eq(slope: sp.Expr, h: sp.Expr, k: sp.Expr) -> tuple[str, float, float]:
    """Return `(latex, float_slope, float_intercept)` for `y - k = m(x - h)`."""
    m = sp.radsimp(sp.simplify(slope))
    intercept = sp.radsimp(sp.simplify(k - m * h))
    return _format_line_from_mq(m, intercept)


def _format_general_line_eq(a: sp.Expr, b: sp.Expr, c: sp.Expr) -> str:
    """Format `ax + by + c = 0` cleanly."""
    coeffs = [sp.simplify(v) for v in (a, b, c)]
    denoms = [sp.fraction(sp.together(v))[1] for v in coeffs if v != 0]
    lcm_den = sp.Integer(1)
    for d in denoms:
        if d.is_Integer:
            lcm_den = sp.ilcm(lcm_den, abs(int(d)))
    coeffs = [sp.simplify(v * lcm_den) for v in coeffs]
    if all(v.is_Integer for v in coeffs):
        g = 0
        for v in coeffs:
            g = math.gcd(g, abs(int(v)))
        if g > 1:
            coeffs = [sp.Integer(int(v) // g) for v in coeffs]
    for v in coeffs:
        if v != 0:
            if v.is_real and v < 0:
                coeffs = [sp.simplify(-x) for x in coeffs]
            break
    a2, b2, c2 = coeffs
    terms: list[str] = []
    for coeff, sym_tex in ((a2, "x"), (b2, "y")):
        if coeff == 0:
            continue
        is_neg = bool(coeff.is_real and coeff < 0)
        mag = sp.simplify(-coeff) if is_neg else coeff
        mag_str = "" if mag == 1 else _tex(mag)
        if not terms:
            terms.append(f"-{mag_str}{sym_tex}" if is_neg else f"{mag_str}{sym_tex}")
        else:
            terms.append(f"- {mag_str}{sym_tex}" if is_neg else f"+ {mag_str}{sym_tex}")
    if c2 != 0:
        is_neg = bool(c2.is_real and c2 < 0)
        mag = sp.simplify(-c2) if is_neg else c2
        if not terms:
            terms.append(f"-{_tex(mag)}" if is_neg else _tex(mag))
        else:
            terms.append(f"- {_tex(mag)}" if is_neg else f"+ {_tex(mag)}")
    return (" ".join(terms) if terms else "0") + " = 0"


def _parse_asymptote_slope_from_text(raw: str) -> sp.Expr:
    """Safely extract positive asymptote slope `m` from equations like `y = \\pm 2(x - 4)` or `2x - y - 8 = 0`."""
    cleaned = raw.strip()
    if not cleaned:
        raise ConicInputError(
            "សមីការអាស៊ីមតូតមិនអាចទទេបានទេ។",
            "Asymptote equation cannot be empty.",
        )
    # Strip ± / \pm / +- to parse the positive branch cleanly
    branch = re.sub(r"(\\pm|±|\+-|\-\+)", "+", cleaned)
    if "=" not in branch:
        # Allow a bare scalar slope like "2" or "3/2"
        m = sp.Abs(parse_exact_scalar(branch))
        if m == 0:
            raise ConicInputError(
                "មេគុណប្រាប់ទិសអាស៊ីមតូតត្រូវតែធំជាង 0 ។",
                "Asymptote slope must be positive.",
            )
        return sp.radsimp(sp.simplify(m))

    parts = branch.split("=")
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        raise ConicInputError(
            "សមីការអាស៊ីមតូតមិនត្រឹមត្រូវទេ។",
            "Invalid asymptote equation syntax.",
        )
    lhs = _parse_equation_side(parts[0])
    rhs = _parse_equation_side(parts[1])
    expr = sp.expand(lhs - rhs)
    try:
        p = sp.Poly(expr, _X, _Y)
    except Exception:
        raise ConicInputError(
            "សមីការអាស៊ីមតូតត្រូវតែជាបន្ទាត់ដឺក្រេទី ១ ។",
            "Asymptote equation must be linear in x and y.",
        ) from None
    if p.total_degree() != 1:
        raise ConicInputError(
            "សមីការអាស៊ីមតូតត្រូវតែជាបន្ទាត់ដឺក្រេទី ១ ។",
            "Asymptote equation must be a degree-1 line.",
        )
    cx = sp.simplify(p.coeff_monomial(_X))
    cy = sp.simplify(p.coeff_monomial(_Y))
    if cx == 0 or cy == 0:
        raise ConicInputError(
            "អាស៊ីមតូតនៃអ៊ីពែបូលស្របអ័ក្សមិនអាចជាបន្ទាត់ដេក ឬឈរទេ។",
            "Hyperbola asymptote cannot be horizontal or vertical.",
        )
    return sp.radsimp(sp.simplify(sp.Abs(-cx / cy)))


def _parse_reference_line(spec: ConicTangentSpec) -> tuple[sp.Expr, sp.Expr, sp.Expr, str]:
    """Parse reference line `ax + by + c = 0` from `spec` into exact `(a, b, c, display_tex)`."""
    if spec.line_equation and spec.line_equation.strip():
        eq_str = spec.line_equation.strip()
        if "=" in eq_str:
            parts = eq_str.split("=")
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                raise ConicInputError(
                    "សមីការបន្ទាត់យោងមិនត្រឹមត្រូវទេ (ឧ. 3x - 2y + 6 = 0)។",
                    "Invalid reference line equation (e.g. 3x - 2y + 6 = 0).",
                )
            expr = sp.expand(_parse_equation_side(parts[0]) - _parse_equation_side(parts[1]))
        else:
            expr = sp.expand(_parse_equation_side(eq_str))
        try:
            p = sp.Poly(expr, _X, _Y)
        except Exception:
            raise ConicInputError(
                "បន្ទាត់យោងត្រូវតែជាសមីការដឺក្រេទី ១ ។",
                "Reference line must be a degree-1 equation in x and y.",
            ) from None
        if p.total_degree() != 1:
            raise ConicInputError(
                "បន្ទាត់យោងត្រូវតែជាសមីការដឺក្រេទី ១ ។",
                "Reference line must be linear (degree 1).",
            )
        la = sp.radsimp(sp.simplify(p.coeff_monomial(_X)))
        lb = sp.radsimp(sp.simplify(p.coeff_monomial(_Y)))
        lc = sp.radsimp(sp.simplify(p.coeff_monomial(1)))
    elif spec.line_a is not None or spec.line_b is not None:
        la = parse_exact_scalar(spec.line_a) if spec.line_a is not None else sp.Integer(0)
        lb = parse_exact_scalar(spec.line_b) if spec.line_b is not None else sp.Integer(0)
        lc = parse_exact_scalar(spec.line_c) if spec.line_c is not None else sp.Integer(0)
    else:
        raise ConicInputError(
            "សូមបញ្ចូលសមីការបន្ទាត់យោង ax + by + c = 0 ។",
            "Please provide a reference line equation ax + by + c = 0.",
        )

    if la == 0 and lb == 0:
        raise ConicInputError(
            "មេគុណ a និង b នៃបន្ទាត់យោងមិនអាចស្មើ 0 ព្រមគ្នាបានទេ។",
            "Reference line coefficients a and b cannot both be zero.",
        )
    return la, lb, lc, _format_general_line_eq(la, lb, lc)


# ---------------------------------------------------------------------------
# Internal Solved Conic Representation
# ---------------------------------------------------------------------------

@dataclass
class _SolvedConic:
    conic_type: ConicType
    orientation: ConicOrientation
    h: sp.Expr
    k: sp.Expr
    p: Optional[sp.Expr] = None
    a: Optional[sp.Expr] = None
    b: Optional[sp.Expr] = None
    c: Optional[sp.Expr] = None
    poly_eq: sp.Expr = sp.Integer(0)  # F(x, y) = 0 exact SymPy polynomial
    standard_latex: str = ""
    general_latex: str = ""
    derivation_steps: list[SolutionStep] = None  # type: ignore[assignment]
    given_points: list[tuple[str, sp.Expr, sp.Expr]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.derivation_steps is None:
            self.derivation_steps = []
        if self.given_points is None:
            self.given_points = []


def _build_poly_eq(
    conic_type: ConicType,
    orientation: ConicOrientation,
    h: sp.Expr,
    k: sp.Expr,
    *,
    p: Optional[sp.Expr] = None,
    a_sq: Optional[sp.Expr] = None,
    b_sq: Optional[sp.Expr] = None,
) -> tuple[sp.Expr, str]:
    if conic_type == "parabola":
        assert p is not None
        if orientation == "horizontal":
            poly = sp.expand((_Y - k) ** 2 - 4 * p * (_X - h))
        else:
            poly = sp.expand((_X - h) ** 2 - 4 * p * (_Y - k))
    elif conic_type == "ellipse":
        assert a_sq is not None and b_sq is not None
        denom_x = a_sq if orientation == "horizontal" else b_sq
        denom_y = b_sq if orientation == "horizontal" else a_sq
        poly = sp.expand(denom_y * (_X - h) ** 2 + denom_x * (_Y - k) ** 2 - denom_x * denom_y)
    else:
        assert a_sq is not None and b_sq is not None
        if orientation == "horizontal":
            poly = sp.expand(b_sq * (_X - h) ** 2 - a_sq * (_Y - k) ** 2 - a_sq * b_sq)
        else:
            poly = sp.expand(b_sq * (_Y - k) ** 2 - a_sq * (_X - h) ** 2 - a_sq * b_sq)

    p_xy = sp.Poly(poly, _X, _Y)
    A = p_xy.coeff_monomial(_X**2)
    C = p_xy.coeff_monomial(_Y**2)
    D = p_xy.coeff_monomial(_X)
    E = p_xy.coeff_monomial(_Y)
    F = p_xy.coeff_monomial(1)
    return poly, _format_general_eq(A, C, D, E, F)


# ---------------------------------------------------------------------------
# Mode 1: Equation Mode (General & Standard Forms + Completing the Square)
# ---------------------------------------------------------------------------

def _solve_from_equation(
    equation_raw: str,
    requested_type: Optional[ConicType],
) -> _SolvedConic:
    if not equation_raw or "=" not in equation_raw:
        raise ConicInputError(
            "សូមបញ្ចូលសមីការកោនិកដែលមានសញ្ញា '=' (ឧ. y² = 8x ឬ x²/9 + y²/4 = 1)។",
            "Please provide a conic equation containing '=' (e.g. y^2 = 8x or x^2/9 + y^2/4 = 1).",
        )
    parts = equation_raw.split("=")
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        raise ConicInputError(
            "សមីការកោនិកត្រូវមានអង្គឆ្វេង និងអង្គស្តាំតែមួយគូប៉ុណ្ណោះ។",
            "Conic equation must have exactly one '=' with both left and right sides.",
        )

    lhs = _parse_equation_side(parts[0])
    rhs = _parse_equation_side(parts[1])
    diff_raw = sp.together(lhs - rhs)
    num_expr, den_expr = sp.fraction(diff_raw)
    if den_expr.free_symbols:
        raise ConicInputError(
            "សមីការមានអថេរ x ឬ y នៅភាគបែង មិនមែនជាសមីការកោនិកស្តង់ដាទេ។",
            "Equation has variables in the denominator and is not a polynomial conic.",
        )

    poly_expr = sp.expand(num_expr)
    try:
        p_xy = sp.Poly(poly_expr, _X, _Y)
    except Exception:
        raise ConicInputError(
            "សមីការនេះមិនមែនជាសមីការពហុធាដឺក្រេទី ២ ទេ។",
            "Equation is not a valid degree-2 polynomial in x and y.",
        ) from None

    deg = p_xy.total_degree()
    if deg != 2:
        raise ConicInputError(
            f"សមីការនេះមានដឺក្រេ {deg} មិនមែនជាសមីការកោនិកដឺក្រេទី ២ ទេ។",
            f"Equation has degree {deg}, not a degree-2 conic section.",
        )

    B = sp.simplify(p_xy.coeff_monomial(_X * _Y))
    if B != 0:
        raise ConicInputError(
            "សមីការមានតួ xy (កោនិកបង្វិល) មិនទាន់គាំទ្រក្នុងកម្មវិធីថ្នាក់ទី ១២ ទេ។",
            "Rotated conics with an xy term are not supported.",
        )

    A = sp.simplify(p_xy.coeff_monomial(_X**2))
    C = sp.simplify(p_xy.coeff_monomial(_Y**2))
    D = sp.simplify(p_xy.coeff_monomial(_X))
    E = sp.simplify(p_xy.coeff_monomial(_Y))
    F = sp.simplify(p_xy.coeff_monomial(1))

    if A == 0 and C == 0:
        raise ConicInputError(
            "នេះជាសមីការបន្ទាត់ដឺក្រេទី ១ មិនមែនជាកោនិកទេ។",
            "This is a linear equation, not a conic section.",
        )

    gen_tex = _format_general_eq(A, C, D, E, F)
    in_tex = f"{sp.latex(lhs)} = {sp.latex(rhs)}"
    steps: list[SolutionStep] = [
        _step(
            1,
            in_tex,
            connector_km="គេមាន",
            explanation_km="សរសេរសមីការកោនិកដែលគេបានឱ្យ។",
            explanation_en="Start with the given conic equation.",
        )
    ]

    # Show explicit expansion/cancellation step when either side expands (e.g. cancelling xy terms)
    lhs_exp = sp.expand(lhs)
    rhs_exp = sp.expand(rhs)
    exp_tex = f"{sp.latex(lhs_exp)} = {sp.latex(rhs_exp)}"
    if exp_tex != in_tex:
        had_cancelling_xy = (
            sp.Poly(lhs_exp, _X, _Y).coeff_monomial(_X * _Y) != 0
            or sp.Poly(rhs_exp, _X, _Y).coeff_monomial(_X * _Y) != 0
        )
        steps.append(
            _step(
                len(steps) + 1,
                exp_tex,
                connector_km="គេបាន",
                explanation_km=(
                    "ពន្លាតអង្គទាំងពីរ រួចទូទាត់តួ xy ដែលស្មើគ្នានៅអង្គទាំងពីរ។"
                    if had_cancelling_xy
                    else "ពន្លាតអង្គទាំងពីរនៃសមីការ។"
                ),
                explanation_en=(
                    "Expand both sides and cancel the matching xy cross-terms."
                    if had_cancelling_xy
                    else "Expand both sides of the equation."
                ),
            )
        )

    # Case A: Parabola (exactly one of A, C is 0)
    if A == 0 or C == 0:
        if requested_type and requested_type != "parabola":
            raise ConicInputError(
                "សមីការនេះជាប៉ារ៉ាបូល មិនត្រូវនឹងប្រភេទកោនិកដែលបានជ្រើសទេ។",
                f"This equation represents a parabola, not a {requested_type}.",
            )

        if C != 0:  # Horizontal parabola: C y^2 + D x + E y + F = 0
            if D == 0:
                raise ConicInputError(
                    "សមីការខ្វះតួ x (ជាបន្ទាត់ស្រប ឬគ្មានចម្លើយ) មិនមែនជាប៉ារ៉ាបូលទេ។",
                    "Degenerate equation (missing x term); not a parabola.",
                )
            # Divide by C -> y^2 + (E/C) y = -(D/C) x - F/C
            e1 = sp.simplify(E / C)
            d1 = sp.simplify(-D / C)
            f1 = sp.simplify(-F / C)
            k = sp.radsimp(sp.simplify(-e1 / 2))
            four_p = sp.radsimp(sp.simplify(d1))
            p_val = sp.radsimp(sp.simplify(four_p / 4))
            rhs_const = sp.radsimp(sp.simplify(f1 + k**2))
            h = sp.radsimp(sp.simplify(-rhs_const / four_p))
            orientation: ConicOrientation = "horizontal"
            std_tex = _format_standard_equation("parabola", orientation, h, k, p=p_val)
            # Independent SymPy verification
            check = sp.expand((_Y - k) ** 2 - 4 * p_val * (_X - h) - poly_expr / C)
            if sp.simplify(check) != 0:
                raise ConicInputError(
                    "ការផ្ទៀងផ្ទាត់និមិត្តសញ្ញាបរាជ័យ។",
                    "Symbolic verification of parabola standard form failed.",
                )

            if e1 != 0 or f1 != 0 or C != 1:
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\Leftrightarrow {_shifted_sq('y', k)} = {_tex(four_p)}x{_signed_const(rhs_const)}",
                        is_continuation=True,
                        explanation_km="បំពេញជាការេចំពោះអថេរ y ដើម្បីរកទម្រង់ស្តង់ដា (y - k)² = 4p(x - h) ។",
                        explanation_en="Complete the square in y to obtain (y - k)² = 4p(x - h).",
                    )
                )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\Leftrightarrow {std_tex}",
                    is_continuation=True,
                    explanation_km="ដាក់ 4p ជាកត្តា ដើម្បីអានកំពូល (h, k) និងប៉ារ៉ាម៉ែត្រ p ។",
                    explanation_en="Factor out 4p to read vertex (h, k) and parameter p.",
                )
            )
        else:  # Vertical parabola: A x^2 + D x + E y + F = 0
            if E == 0:
                raise ConicInputError(
                    "សមីការខ្វះតួ y (ជាបន្ទាត់ស្រប ឬគ្មានចម្លើយ) មិនមែនជាប៉ារ៉ាបូលទេ។",
                    "Degenerate equation (missing y term); not a parabola.",
                )
            d1 = sp.simplify(D / A)
            e1 = sp.simplify(-E / A)
            f1 = sp.simplify(-F / A)
            h = sp.radsimp(sp.simplify(-d1 / 2))
            four_p = sp.radsimp(sp.simplify(e1))
            p_val = sp.radsimp(sp.simplify(four_p / 4))
            rhs_const = sp.radsimp(sp.simplify(f1 + h**2))
            k = sp.radsimp(sp.simplify(-rhs_const / four_p))
            orientation = "vertical"
            std_tex = _format_standard_equation("parabola", orientation, h, k, p=p_val)
            check = sp.expand((_X - h) ** 2 - 4 * p_val * (_Y - k) - poly_expr / A)
            if sp.simplify(check) != 0:
                raise ConicInputError(
                    "ការផ្ទៀងផ្ទាត់និមិត្តសញ្ញាបរាជ័យ។",
                    "Symbolic verification of parabola standard form failed.",
                )

            if d1 != 0 or f1 != 0 or A != 1:
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\Leftrightarrow {_shifted_sq('x', h)} = {_tex(four_p)}y{_signed_const(rhs_const)}",
                        is_continuation=True,
                        explanation_km="បំពេញជាការេចំពោះអថេរ x ដើម្បីរកទម្រង់ស្តង់ដា (x - h)² = 4p(y - k) ។",
                        explanation_en="Complete the square in x to obtain (x - h)² = 4p(y - k).",
                    )
                )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\Leftrightarrow {std_tex}",
                    is_continuation=True,
                    explanation_km="ដាក់ 4p ជាកត្តា ដើម្បីអានកំពូល (h, k) និងប៉ារ៉ាម៉ែត្រ p ។",
                    explanation_en="Factor out 4p to read vertex (h, k) and parameter p.",
                )
            )

        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយកំពូលត្រង់ }} S\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)},\; 4p = {_tex(4 * p_val)} \Rightarrow p = {_tex(p_val)}",
                connector_km="គេបាន",
                explanation_km="ប្រៀបធៀបនឹងទម្រង់ស្តង់ដាដើម្បីទាញយក h, k និង p ។",
                explanation_en="Match against the standard form to extract h, k, and p.",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\boxed{{{std_tex}}}",
                connector_km="ដូច្នេះ",
                explanation_km="សមីការស្តង់ដានៃប៉ារ៉ាបូល។",
                explanation_en="Standard equation of the parabola.",
            )
        )
        canonical_poly, gen_clean = _build_poly_eq("parabola", orientation, h, k, p=p_val)
        return _SolvedConic(
            conic_type="parabola",
            orientation=orientation,
            h=h,
            k=k,
            p=p_val,
            poly_eq=canonical_poly,
            standard_latex=std_tex,
            general_latex=gen_clean,
            derivation_steps=steps,
        )

    # Case B: Central Conic (A != 0 and C != 0)
    h = sp.radsimp(sp.simplify(-D / (2 * A)))
    k = sp.radsimp(sp.simplify(-E / (2 * C)))
    # A(x - h)^2 + C(y - k)^2 = R where R = A*h^2 + C*k^2 - F
    R = sp.radsimp(sp.simplify(A * h**2 + C * k**2 - F))

    # Verify algebraic identity A(x-h)^2 + C(y-k)^2 - R == poly_expr
    if sp.simplify(sp.expand(A * (_X - h) ** 2 + C * (_Y - k) ** 2 - R - poly_expr)) != 0:
        raise ConicInputError(
            "ការផ្ទៀងផ្ទាត់ការបំពេញជាការេបរាជ័យ។",
            "Symbolic completing-the-square verification failed.",
        )

    same_sign = bool((A * C).is_real and (A * C) > 0)
    if same_sign:
        # Normalize so A > 0 and C > 0
        if A < 0:
            A, C, R = -A, -C, -R
        if R <= 0:
            raise ConicInputError(
                "សមីការកោនិកនេះគ្មានចំណុចពិត ឬជាចំណុចតែមួយ (កោនិកសាបសូន្យ) ទេ។",
                "Degenerate or empty conic (non-positive right-hand side after completing the square).",
            )
        if sp.simplify(A - C) == 0:
            raise ConicInputError(
                "សមីការនេះជារង្វង់ (មេគុណ x² និង y² ស្មើគ្នា) មិនមែនអេលីប ប៉ារ៉ាបូល ឬអ៊ីពែបូលទេ។",
                "This equation is a circle (A = C); Grade 12 Conics covers parabola, ellipse, and hyperbola.",
            )
        if requested_type and requested_type != "ellipse":
            raise ConicInputError(
                "សមីការនេះជាអេលីប មិនត្រូវនឹងប្រភេទកោនិកដែលបានជ្រើសទេ។",
                f"This equation represents an ellipse, not a {requested_type}.",
            )

        denom_x = sp.radsimp(sp.simplify(R / A))
        denom_y = sp.radsimp(sp.simplify(R / C))
        if denom_x > denom_y:
            orientation = "horizontal"
            a_sq, b_sq = denom_x, denom_y
        else:
            orientation = "vertical"
            a_sq, b_sq = denom_y, denom_x

        a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq)))
        b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq)))
        c_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq - b_sq)))
        std_tex = _format_standard_equation("ellipse", orientation, h, k, a_sq=a_sq, b_sq=b_sq)

        a_prefix = "" if A == 1 else _tex(A)
        c_prefix = "" if C == 1 else _tex(C)
        steps.append(
            _step(
                len(steps) + 1,
                rf"\Leftrightarrow {a_prefix}{_shifted_sq('x', h)} + {c_prefix}{_shifted_sq('y', k)} = {_tex(R)}",
                is_continuation=True,
                explanation_km="ផ្ដុំតួ x និង y រួចបំពេញជាការេពេញលេញ។",
                explanation_en="Group x and y terms and complete the square.",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\Leftrightarrow {std_tex}",
                is_continuation=True,
                explanation_km=f"ចែកអង្គទាំងពីរនឹង {_tex(R)} ដើម្បីបានទម្រង់ស្តង់ដាអេលីប។",
                explanation_en="Divide both sides by the constant to get standard ellipse form.",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយផ្ចិតត្រង់ }} I\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)},\; a = {_tex(a_val)},\; b = {_tex(b_val)},\; c = \sqrt{{a^2 - b^2}} = {_tex(c_val)}",
                connector_km="គេបាន",
                explanation_km="ទាញយកផ្ចិត (h, k), កន្លះអ័ក្សធំ a, កន្លះអ័ក្សតូច b និង c = √(a² - b²) ។",
                explanation_en="Extract center (h, k), semi-major a, semi-minor b, and focal distance c = √(a² - b²).",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\boxed{{{std_tex}}}",
                connector_km="ដូច្នេះ",
                explanation_km="សមីការស្តង់ដានៃអេលីប។",
                explanation_en="Standard equation of the ellipse.",
            )
        )
        canonical_poly, gen_clean = _build_poly_eq("ellipse", orientation, h, k, a_sq=a_sq, b_sq=b_sq)
        return _SolvedConic(
            conic_type="ellipse",
            orientation=orientation,
            h=h,
            k=k,
            a=a_val,
            b=b_val,
            c=c_val,
            poly_eq=canonical_poly,
            standard_latex=std_tex,
            general_latex=gen_clean,
            derivation_steps=steps,
        )

    # Hyperbola (A and C have opposite signs)
    if R == 0:
        raise ConicInputError(
            "សមីការនេះជាគូបន្ទាត់ប្រសព្វគ្នា (កោនិកសាបសូន្យ) មិនមែនជាអ៊ីពែបូលទេ។",
            "Degenerate hyperbola (pair of intersecting lines; RHS = 0).",
        )
    if requested_type and requested_type != "hyperbola":
        raise ConicInputError(
            "សមីការនេះជាអ៊ីពែបូល មិនត្រូវនឹងប្រភេទកោនិកដែលបានជ្រើសទេ។",
            f"This equation represents a hyperbola, not a {requested_type}.",
        )

    # Normalize so R > 0
    if R < 0:
        A, C, R = -A, -C, -R

    if A > 0:  # (x - h)^2 / a^2 - (y - k)^2 / b^2 = 1
        orientation = "horizontal"
        a_sq = sp.radsimp(sp.simplify(R / A))
        b_sq = sp.radsimp(sp.simplify(R / (-C)))
        lead_tex = ("" if A == 1 else _tex(A)) + _shifted_sq("x", h)
        trail_tex = ("" if -C == 1 else _tex(-C)) + _shifted_sq("y", k)
    else:  # (y - k)^2 / a^2 - (x - h)^2 / b^2 = 1
        orientation = "vertical"
        a_sq = sp.radsimp(sp.simplify(R / C))
        b_sq = sp.radsimp(sp.simplify(R / (-A)))
        lead_tex = ("" if C == 1 else _tex(C)) + _shifted_sq("y", k)
        trail_tex = ("" if -A == 1 else _tex(-A)) + _shifted_sq("x", h)

    a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq)))
    b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq)))
    c_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq + b_sq)))
    std_tex = _format_standard_equation("hyperbola", orientation, h, k, a_sq=a_sq, b_sq=b_sq)

    steps.append(
        _step(
            len(steps) + 1,
            rf"\Leftrightarrow {lead_tex} - {trail_tex} = {_tex(R)}",
            is_continuation=True,
            explanation_km="ផ្ដុំតួ x និង y រួចបំពេញជាការេពេញលេញ។",
            explanation_en="Group x and y terms and complete the square.",
        )
    )
    steps.append(
        _step(
            len(steps) + 1,
            rf"\Leftrightarrow {std_tex}",
            is_continuation=True,
            explanation_km=f"ចែកអង្គទាំងពីរនឹង {_tex(R)} ដើម្បីបានទម្រង់ស្តង់ដាអ៊ីពែបូល។",
            explanation_en="Divide both sides by the constant to get standard hyperbola form.",
        )
    )
    steps.append(
        _step(
            len(steps) + 1,
            rf"\text{{ដោយផ្ចិតត្រង់ }} I\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)},\; a = {_tex(a_val)},\; b = {_tex(b_val)},\; c = \sqrt{{a^2 + b^2}} = {_tex(c_val)}",
            connector_km="គេបាន",
            explanation_km="ទាញយកផ្ចិត (h, k), a, b និង c = √(a² + b²) ។",
            explanation_en="Extract center (h, k), a, b, and focal distance c = √(a² + b²).",
        )
    )
    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{std_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="សមីការស្តង់ដានៃអ៊ីពែបូល។",
            explanation_en="Standard equation of the hyperbola.",
        )
    )
    canonical_poly, gen_clean = _build_poly_eq("hyperbola", orientation, h, k, a_sq=a_sq, b_sq=b_sq)
    return _SolvedConic(
        conic_type="hyperbola",
        orientation=orientation,
        h=h,
        k=k,
        a=a_val,
        b=b_val,
        c=c_val,
        poly_eq=canonical_poly,
        standard_latex=std_tex,
        general_latex=gen_clean,
        derivation_steps=steps,
    )


# ---------------------------------------------------------------------------
# Mode 2: Conditions Mode (Derive Standard Equation from BacII Exam Givens)
# ---------------------------------------------------------------------------

def _derive_parabola_from_conditions(cond: ConicConditionsInput) -> _SolvedConic:
    steps: list[SolutionStep] = []
    given_pts: list[tuple[str, sp.Expr, sp.Expr]] = []

    h: Optional[sp.Expr] = None
    k: Optional[sp.Expr] = None
    p_val: Optional[sp.Expr] = None
    orientation: Optional[ConicOrientation] = cond.orientation

    if cond.vertex is not None:
        h, k = _parse_point(cond.vertex)
        v_lbl = cond.vertex.label or "S"
        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយកំពូលត្រង់ }} {v_lbl}\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)}",
                connector_km="គេមាន",
                explanation_km="កំណត់កូអរដោនេកំពូល (h, k) នៃប៉ារ៉ាបូលពីប្រធានលំហាត់។",
                explanation_en="Read the parabola vertex (h, k) from the given conditions.",
            )
        )

    # Case 2.1: Focus + Directrix (derives vertex and p directly)
    if cond.focus is not None and cond.directrix is not None and (h is None or p_val is None):
        fx, fy = _parse_point(cond.focus)
        d_val = parse_exact_scalar(cond.directrix.value)
        if cond.directrix.axis == "x":
            orientation = "horizontal"
            if sp.simplify(fx - d_val) == 0:
                raise ConicInputError(
                    "កំណុំមិនអាចស្ថិតនៅលើបន្ទាត់ប្រាប់ទិសបានទេ។",
                    "Focus cannot lie on the directrix.",
                )
            h = sp.radsimp(sp.simplify((fx + d_val) / 2))
            k = fy
            p_val = sp.radsimp(sp.simplify((fx - d_val) / 2))
            dir_tex = f"x = {_tex(d_val)}"
        else:
            orientation = "vertical"
            if sp.simplify(fy - d_val) == 0:
                raise ConicInputError(
                    "កំណុំមិនអាចស្ថិតនៅលើបន្ទាត់ប្រាប់ទិសបានទេ។",
                    "Focus cannot lie on the directrix.",
                )
            h = fx
            k = sp.radsimp(sp.simplify((fy + d_val) / 2))
            p_val = sp.radsimp(sp.simplify((fy - d_val) / 2))
            dir_tex = f"y = {_tex(d_val)}"

        steps.append(
            _step(
                len(steps) + 1,
                rf"F\left({_tex(fx)},\; {_tex(fy)}\right),\; (D):\; {dir_tex} \Rightarrow S\left({_tex(h)},\; {_tex(k)}\right),\; p = {_tex(p_val)}",
                connector_km="គេបាន",
                explanation_km="កំពូល S ជាចំណុចកណ្តាលរវាងកំណុំ F និងបន្ទាត់ប្រាប់ទិស D ហើយ p ជាចម្ងាយមានសញ្ញាពី S ទៅ F ។",
                explanation_en="Vertex S is midway between focus F and directrix D, and p is the signed distance from S to F.",
            )
        )

    # Case 2.2: Vertex + Focus
    elif h is not None and k is not None and cond.focus is not None:
        fx, fy = _parse_point(cond.focus)
        if sp.simplify(fx - h) == 0 and sp.simplify(fy - k) == 0:
            raise ConicInputError(
                "កំពូល និងកំណុំមិនអាចត្រួតស៊ីគ្នាបានទេ។",
                "Vertex and focus cannot coincide.",
            )
        if sp.simplify(fy - k) == 0:
            orientation = "horizontal"
            p_val = sp.radsimp(sp.simplify(fx - h))
        elif sp.simplify(fx - h) == 0:
            orientation = "vertical"
            p_val = sp.radsimp(sp.simplify(fy - k))
        else:
            raise ConicInputError(
                "កំពូល និងកំណុំត្រូវមានអាប់ស៊ីស ឬអរដោនេដូចគ្នា (ប៉ារ៉ាបូលស្របអ័ក្សកូអរដោនេ)។",
                "Vertex and focus must share x or y for an axis-aligned parabola.",
            )
        steps.append(
            _step(
                len(steps) + 1,
                rf"F\left({_tex(fx)},\; {_tex(fy)}\right) \Rightarrow p = {_tex(p_val)}",
                connector_km="គេបាន",
                explanation_km="ទាញយកប៉ារ៉ាម៉ែត្រ p ពីគម្លាតរវាងកំពូល និងកំណុំ។",
                explanation_en="Compute parameter p from the signed offset between vertex and focus.",
            )
        )

    # Case 2.3: Vertex + Directrix
    elif h is not None and k is not None and cond.directrix is not None:
        d_val = parse_exact_scalar(cond.directrix.value)
        if cond.directrix.axis == "x":
            orientation = "horizontal"
            p_val = sp.radsimp(sp.simplify(h - d_val))
            dir_tex = f"x = {_tex(d_val)}"
        else:
            orientation = "vertical"
            p_val = sp.radsimp(sp.simplify(k - d_val))
            dir_tex = f"y = {_tex(d_val)}"
        if p_val == 0:
            raise ConicInputError(
                "កំពូលមិនអាចស្ថិតនៅលើបន្ទាត់ប្រាប់ទិសបានទេ។",
                "Vertex cannot lie on the directrix.",
            )
        steps.append(
            _step(
                len(steps) + 1,
                rf"(D):\; {dir_tex} \Rightarrow p = {_tex(p_val)}",
                connector_km="គេបាន",
                explanation_km="ទាញយកប៉ារ៉ាម៉ែត្រ p ពីសមីការបន្ទាត់ប្រាប់ទិស។",
                explanation_en="Derive parameter p from the directrix equation.",
            )
        )

    # Case 2.4: Vertex + Passing Point (classic BacII: vertex (0,0), passes through A(2,4))
    elif h is not None and k is not None and (cond.passing_point is not None or (cond.passing_points and len(cond.passing_points) >= 1)):
        pt_obj = cond.passing_point or cond.passing_points[0]  # type: ignore[index]
        px, py = _parse_point(pt_obj)
        pt_lbl = pt_obj.label or "A"
        given_pts.append((pt_lbl, px, py))
        if sp.simplify(px - h) == 0 or sp.simplify(py - k) == 0:
            raise ConicInputError(
                "ចំណុចកាត់តាមមិនអាចស្ថិតនៅលើអ័ក្សឆ្លុះ ឬបន្ទាត់ប៉ះត្រង់កំពូលទេ។",
                "Passing point cannot share x or y with the vertex.",
            )
        if orientation is None:
            orientation = "horizontal"

        p_sym = sp.Symbol("p", real=True)
        if orientation == "horizontal":
            eq_p = sp.Eq((py - k) ** 2, 4 * p_sym * (px - h))
            template_tex = f"{_shifted_sq('y', k)} = 4p{_shifted('x', h)}" if h != 0 else f"{_shifted_sq('y', k)} = 4px"
            sub_tex = rf"\left({_tex(py - k)}\right)^2 = 4p\left({_tex(px - h)}\right)"
        else:
            eq_p = sp.Eq((px - h) ** 2, 4 * p_sym * (py - k))
            template_tex = f"{_shifted_sq('x', h)} = 4p{_shifted('y', k)}" if k != 0 else f"{_shifted_sq('x', h)} = 4py"
            sub_tex = rf"\left({_tex(px - h)}\right)^2 = 4p\left({_tex(py - k)}\right)"

        sols = sp.solve(eq_p, p_sym)
        if not sols or sols[0] == 0:
            raise ConicInputError(
                "មិនអាចរកប៉ារ៉ាម៉ែត្រ p ពីចំណុចដែលបានឱ្យទេ។",
                "Could not solve for a nonzero parabola parameter p.",
            )
        p_val = sp.radsimp(sp.simplify(sols[0]))
        steps.append(
            _step(
                len(steps) + 1,
                rf"(P):\; {template_tex}",
                connector_km="គេមាន",
                explanation_km="សរសេរទម្រង់ទូទៅស្តង់ដានៃប៉ារ៉ាបូលតាមទិសដៅអ័ក្សឆ្លុះ។",
                explanation_en="Write the standard parabola form matching the axis orientation.",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយ }} {pt_lbl}\left({_tex(px)},\; {_tex(py)}\right) \in (P) \Rightarrow {sub_tex} \Leftrightarrow p = {_tex(p_val)}",
                connector_km="គេបាន",
                explanation_km=f"ជំនួសកូអរដោនេចំណុច {pt_lbl} ទៅក្នុងសមីការប៉ារ៉ាបូល ដើម្បីរក p ។",
                explanation_en=f"Substitute passing point {pt_lbl} into the parabola equation to solve for p.",
            )
        )

    # Case 2.5: Vertex + explicit p
    elif h is not None and k is not None and cond.p is not None:
        p_val = parse_exact_scalar(cond.p)
        if p_val == 0:
            raise ConicInputError("ប៉ារ៉ាម៉ែត្រ p ត្រូវតែខុសពី 0 ។", "Parabola parameter p must be nonzero.")
        orientation = orientation or "horizontal"
    else:
        raise ConicInputError(
            "ទិន្នន័យមិនគ្រប់គ្រាន់ដើម្បីកំណត់ប៉ារ៉ាបូល (ត្រូវការ កំពូល+ចំណុចកាត់តាម, កំពូល+កំណុំ, កំពូល+បន្ទាត់ប្រាប់ទិស ឬ កំណុំ+បន្ទាត់ប្រាប់ទិស)។",
            "Insufficient conditions to determine the parabola (need vertex+passing_point, vertex+focus, vertex+directrix, or focus+directrix).",
        )

    assert h is not None and k is not None and p_val is not None and orientation is not None
    std_tex = _format_standard_equation("parabola", orientation, h, k, p=p_val)
    poly_eq, gen_tex = _build_poly_eq("parabola", orientation, h, k, p=p_val)
    # Verify any given passing points satisfy poly_eq == 0
    for _, gx, gy in given_pts:
        if sp.simplify(poly_eq.subs({_X: gx, _Y: gy})) != 0:
            raise ConicInputError(
                "ការផ្ទៀងផ្ទាត់ចំណុចកាត់តាមប៉ារ៉ាបូលបរាជ័យ។",
                "Verification failed: passing point does not satisfy derived parabola.",
            )

    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{std_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="ជំនួស h, k និង p ទៅក្នុងសមីការស្តង់ដា។",
            explanation_en="Substitute h, k, and p into the standard parabola equation.",
        )
    )
    return _SolvedConic(
        conic_type="parabola",
        orientation=orientation,
        h=h,
        k=k,
        p=p_val,
        poly_eq=poly_eq,
        standard_latex=std_tex,
        general_latex=gen_tex,
        derivation_steps=steps,
        given_points=given_pts,
    )


def _derive_central_conic_from_conditions(
    conic_type: Literal["ellipse", "hyperbola"],
    cond: ConicConditionsInput,
) -> _SolvedConic:
    steps: list[SolutionStep] = []
    given_pts: list[tuple[str, sp.Expr, sp.Expr]] = []

    h: Optional[sp.Expr] = None
    k: Optional[sp.Expr] = None
    a_val: Optional[sp.Expr] = parse_exact_scalar(cond.a) if cond.a is not None else None
    b_val: Optional[sp.Expr] = parse_exact_scalar(cond.b) if cond.b is not None else None
    c_val: Optional[sp.Expr] = parse_exact_scalar(cond.c) if cond.c is not None else None
    e_val: Optional[sp.Expr] = (
        parse_exact_scalar(cond.eccentricity) if cond.eccentricity is not None else None
    )
    orientation: Optional[ConicOrientation] = cond.orientation

    if cond.major_axis_length is not None and a_val is None:
        two_a = parse_exact_scalar(cond.major_axis_length)
        a_val = sp.radsimp(sp.simplify(two_a / 2))
        steps.append(
            _step(
                len(steps) + 1,
                rf"2a = {_tex(two_a)} \Rightarrow a = {_tex(a_val)}",
                connector_km="គេមាន",
                explanation_km="ទាញយកតម្លៃ a ពីប្រវែងអ័ក្សធំ 2a ។",
                explanation_en="Extract a from major/transverse axis length 2a.",
            )
        )
    if cond.distance_sum is not None and a_val is None:
        two_a = parse_exact_scalar(cond.distance_sum)
        a_val = sp.radsimp(sp.simplify(two_a / 2))
        steps.append(
            _step(
                len(steps) + 1,
                rf"2a = {_tex(two_a)} \Rightarrow a = {_tex(a_val)}",
                connector_km="គេមាន",
                explanation_km="ផលបូកចម្ងាយពីចំណុចលើអេលីបទៅកំណុំទាំងពីរស្មើ 2a ។",
                explanation_en="The constant distance sum to the two foci equals 2a.",
            )
        )
    if cond.distance_diff is not None and a_val is None:
        two_a = parse_exact_scalar(cond.distance_diff)
        a_val = sp.radsimp(sp.simplify(two_a / 2))
        steps.append(
            _step(
                len(steps) + 1,
                rf"2a = {_tex(two_a)} \Rightarrow a = {_tex(a_val)}",
                connector_km="គេមាន",
                explanation_km="ផលដកចម្ងាយពីចំណុចលើអ៊ីពែបូលទៅកំណុំទាំងពីរស្មើ 2a ។",
                explanation_en="The constant distance difference to the two foci equals 2a.",
            )
        )
    if cond.minor_axis_length is not None and b_val is None:
        two_b = parse_exact_scalar(cond.minor_axis_length)
        b_val = sp.radsimp(sp.simplify(two_b / 2))

    if cond.center is not None:
        h, k = _parse_point(cond.center)
        c_lbl = cond.center.label or "I"
        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយផ្ចិតត្រង់ }} {c_lbl}\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)}",
                connector_km="គេមាន",
                explanation_km="កំណត់កូអរដោនេផ្ចិត (h, k) ពីប្រធានលំហាត់។",
                explanation_en="Read center (h, k) from the given conditions.",
            )
        )

    # Infer center, orientation, and a from pair of vertices
    if cond.vertices and len(cond.vertices) == 2:
        v1x, v1y = _parse_point(cond.vertices[0])
        v2x, v2y = _parse_point(cond.vertices[1])
        if h is None or k is None:
            h = sp.radsimp(sp.simplify((v1x + v2x) / 2))
            k = sp.radsimp(sp.simplify((v1y + v2y) / 2))
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"I\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)}",
                    connector_km="គេបាន",
                    explanation_km="ផ្ចិតជាចំណុចកណ្តាលនៃកំពូលទាំងពីរ។",
                    explanation_en="Center is the midpoint of the two vertices.",
                )
            )
        if sp.simplify(v1y - v2y) == 0 and sp.simplify(v1x - v2x) != 0:
            orientation = "horizontal"
            a_val = sp.radsimp(sp.simplify(sp.Abs(v1x - v2x) / 2))
        elif sp.simplify(v1x - v2x) == 0 and sp.simplify(v1y - v2y) != 0:
            orientation = "vertical"
            a_val = sp.radsimp(sp.simplify(sp.Abs(v1y - v2y) / 2))

    # Infer center, orientation, and c from pair of foci
    if cond.foci and len(cond.foci) == 2:
        f1x, f1y = _parse_point(cond.foci[0])
        f2x, f2y = _parse_point(cond.foci[1])
        if h is None or k is None:
            h = sp.radsimp(sp.simplify((f1x + f2x) / 2))
            k = sp.radsimp(sp.simplify((f1y + f2y) / 2))
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"I\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)}",
                    connector_km="គេបាន",
                    explanation_km="ផ្ចិតជាចំណុចកណ្តាលនៃកំណុំទាំងពីរ។",
                    explanation_en="Center is the midpoint of the two foci.",
                )
            )
        if sp.simplify(f1y - f2y) == 0 and sp.simplify(f1x - f2x) != 0:
            orientation = orientation or "horizontal"
            c_val = sp.radsimp(sp.simplify(sp.Abs(f1x - f2x) / 2))
        elif sp.simplify(f1x - f2x) == 0 and sp.simplify(f1y - f2y) != 0:
            orientation = orientation or "vertical"
            c_val = sp.radsimp(sp.simplify(sp.Abs(f1y - f2y) / 2))

    # Infer center / b from pair of co-vertices
    if cond.co_vertices and len(cond.co_vertices) == 2:
        b1x, b1y = _parse_point(cond.co_vertices[0])
        b2x, b2y = _parse_point(cond.co_vertices[1])
        if h is None or k is None:
            h = sp.radsimp(sp.simplify((b1x + b2x) / 2))
            k = sp.radsimp(sp.simplify((b1y + b2y) / 2))
        if sp.simplify(b1y - b2y) == 0 and sp.simplify(b1x - b2x) != 0:
            b_val = b_val or sp.radsimp(sp.simplify(sp.Abs(b1x - b2x) / 2))
            orientation = orientation or "vertical"
        elif sp.simplify(b1x - b2x) == 0 and sp.simplify(b1y - b2y) != 0:
            b_val = b_val or sp.radsimp(sp.simplify(sp.Abs(b1y - b2y) / 2))
            orientation = orientation or "horizontal"

    # Infer semi-axes from x_intercepts & y_intercepts (Ellipse center + axis intercepts)
    if cond.x_intercepts and cond.y_intercepts:
        xs_int = [parse_exact_scalar(v) for v in cond.x_intercepts]
        ys_int = [parse_exact_scalar(v) for v in cond.y_intercepts]
        if h is None or k is None:
            h = sp.radsimp(sp.simplify((xs_int[0] + xs_int[1]) / 2)) if len(xs_int) == 2 else sp.Integer(0)
            k = sp.radsimp(sp.simplify((ys_int[0] + ys_int[1]) / 2)) if len(ys_int) == 2 else sp.Integer(0)
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"I\left({_tex(h)},\; {_tex(k)}\right) \Rightarrow h = {_tex(h)},\; k = {_tex(k)}",
                    connector_km="គេបាន",
                    explanation_km="កំណត់ផ្ចិត I(h, k) ពីចំណុចប្រសព្វអ័ក្ស។",
                    explanation_en="Determine center I(h, k) from the axis intercepts.",
                )
            )
        rx = (
            sp.radsimp(sp.simplify(sp.Abs(xs_int[1] - xs_int[0]) / 2))
            if len(xs_int) == 2
            else sp.radsimp(sp.simplify(sp.Abs(xs_int[0] - h)))
        )
        ry = (
            sp.radsimp(sp.simplify(sp.Abs(ys_int[1] - ys_int[0]) / 2))
            if len(ys_int) == 2
            else sp.radsimp(sp.simplify(sp.Abs(ys_int[0] - k)))
        )
        if rx <= 0 or ry <= 0:
            raise ConicInputError(
                "តម្លៃចំណុចប្រសព្វអ័ក្សមិនត្រឹមត្រូវទេ។",
                "Axis intercepts must define positive semi-axes.",
            )
        if conic_type == "ellipse":
            if sp.simplify(rx - ry) == 0:
                raise ConicInputError(
                    "កន្លះអ័ក្សទាំងពីរស្មើគ្នា (រង្វង់) មិនមែនអេលីបទេ។",
                    "Equal semi-axes define a circle, not an ellipse.",
                )
            if rx > ry:
                orientation = "horizontal"
                a_val, b_val = rx, ry
            else:
                orientation = "vertical"
                a_val, b_val = ry, rx
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"a = {_tex(a_val)},\; b = {_tex(b_val)}",
                    connector_km="គេបាន",
                    explanation_km="ទាញយកកន្លះអ័ក្សធំ a និងកន្លះអ័ក្សតូច b ពីចំណុចប្រសព្វអ័ក្ស។",
                    explanation_en="Read semi-major axis a and semi-minor axis b from the intercepts.",
                )
            )

    if h is None or k is None:
        raise ConicInputError(
            "ខ្វះផ្ចិត (ឬគូកំពូល / គូកំណុំ) ដើម្បីកំណត់ផ្ចិត (h, k) ។",
            "Missing center (or a pair of vertices/foci) to determine center (h, k).",
        )

    # Single vertex gives orientation and a
    if cond.vertex is not None and a_val is None:
        vx, vy = _parse_point(cond.vertex)
        if sp.simplify(vy - k) == 0 and sp.simplify(vx - h) != 0:
            orientation = orientation or "horizontal"
            a_val = sp.radsimp(sp.simplify(sp.Abs(vx - h)))
        elif sp.simplify(vx - h) == 0 and sp.simplify(vy - k) != 0:
            orientation = orientation or "vertical"
            a_val = sp.radsimp(sp.simplify(sp.Abs(vy - k)))
        else:
            raise ConicInputError(
                "កំពូលត្រូវស្ថិតនៅលើអ័ក្សដេក ឬអ័ក្សឈរដូចគ្នានឹងផ្ចិត។",
                "Vertex must be aligned horizontally or vertically with the center.",
            )

    # Single focus gives orientation and c
    if cond.focus is not None and c_val is None:
        fx, fy = _parse_point(cond.focus)
        if sp.simplify(fy - k) == 0 and sp.simplify(fx - h) != 0:
            orientation = orientation or "horizontal"
            c_val = sp.radsimp(sp.simplify(sp.Abs(fx - h)))
        elif sp.simplify(fx - h) == 0 and sp.simplify(fy - k) != 0:
            orientation = orientation or "vertical"
            c_val = sp.radsimp(sp.simplify(sp.Abs(fy - k)))
        else:
            raise ConicInputError(
                "កំណុំត្រូវស្ថិតនៅលើអ័ក្សដេក ឬអ័ក្សឈរដូចគ្នានឹងផ្ចិត។",
                "Focus must be aligned horizontally or vertically with the center.",
            )

    # Co-vertex gives b
    if cond.co_vertex is not None and b_val is None:
        bx, by = _parse_point(cond.co_vertex)
        if sp.simplify(by - k) == 0 and sp.simplify(bx - h) != 0:
            b_val = sp.radsimp(sp.simplify(sp.Abs(bx - h)))
            orientation = orientation or "vertical"
        elif sp.simplify(bx - h) == 0 and sp.simplify(by - k) != 0:
            b_val = sp.radsimp(sp.simplify(sp.Abs(by - k)))
            orientation = orientation or "horizontal"

    orientation = orientation or "horizontal"

    # Eccentricity e = c / a
    if e_val is not None:
        if conic_type == "ellipse" and not (0 < e_val < 1):
            raise ConicInputError(
                "អ៊ិចសង់ទ្រីស៊ីតេនៃអេលីបត្រូវតែ 0 < e < 1 ។",
                "Ellipse eccentricity must satisfy 0 < e < 1.",
            )
        if conic_type == "hyperbola" and not (e_val > 1):
            raise ConicInputError(
                "អ៊ិចសង់ទ្រីស៊ីតេនៃអ៊ីពែបូលត្រូវតែ e > 1 ។",
                "Hyperbola eccentricity must satisfy e > 1.",
            )
        if a_val is not None and c_val is None:
            c_val = sp.radsimp(sp.simplify(e_val * a_val))
        elif c_val is not None and a_val is None:
            a_val = sp.radsimp(sp.simplify(c_val / e_val))

    # Hyperbola asymptote slope or equation (supports vertices+asymptotes AND foci+asymptotes)
    asym_m: Optional[sp.Expr] = None
    if conic_type == "hyperbola":
        if cond.asymptote_slope is not None:
            asym_m = sp.Abs(parse_exact_scalar(cond.asymptote_slope))
        elif cond.asymptote_equation and cond.asymptote_equation.strip():
            asym_m = _parse_asymptote_slope_from_text(cond.asymptote_equation)
        elif cond.asymptote_equations and len(cond.asymptote_equations) >= 1:
            asym_m = _parse_asymptote_slope_from_text(cond.asymptote_equations[0])

    if conic_type == "hyperbola" and asym_m is not None:
        if asym_m == 0:
            raise ConicInputError(
                "មេគុណប្រាប់ទិសអាស៊ីមតូតត្រូវតែធំជាង 0 ។",
                "Asymptote slope must be positive.",
            )
        # horizontal: m = b/a; vertical: m = a/b
        if orientation == "horizontal":
            if a_val is not None and b_val is None:
                b_val = sp.radsimp(sp.simplify(asym_m * a_val))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{b}}{{a}} = {_tex(asym_m)} \Rightarrow b = {_tex(asym_m)} \cdot {_tex(a_val)} = {_tex(b_val)}",
                        connector_km="គេបាន",
                        explanation_km="ប្រើមេគុណប្រាប់ទិសអាស៊ីមតូត m = b/a ដើម្បីរក b ។",
                        explanation_en="Use asymptote slope m = b/a to find b.",
                    )
                )
            elif b_val is not None and a_val is None:
                a_val = sp.radsimp(sp.simplify(b_val / asym_m))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{b}}{{a}} = {_tex(asym_m)} \Rightarrow a = \frac{{{_tex(b_val)}}}{{{_tex(asym_m)}}} = {_tex(a_val)}",
                        connector_km="គេបាន",
                        explanation_km="ប្រើមេគុណប្រាប់ទិសអាស៊ីមតូត m = b/a ដើម្បីរក a ។",
                        explanation_en="Use asymptote slope m = b/a to find a.",
                    )
                )
            elif c_val is not None and a_val is None and b_val is None:
                # b = m*a and a^2 + b^2 = c^2 => a^2(1 + m^2) = c^2
                a_sq_sol = sp.radsimp(sp.simplify(c_val**2 / (1 + asym_m**2)))
                b_sq_sol = sp.radsimp(sp.simplify(asym_m**2 * a_sq_sol))
                a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq_sol)))
                b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq_sol)))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{b}}{{a}} = {_tex(asym_m)} \Rightarrow b = {_tex(asym_m)}a,\;\; c = {_tex(c_val)}",
                        connector_km="គេមាន",
                        explanation_km="ទំនាក់ទំនងមេគុណប្រាប់ទិសអាស៊ីមតូតនៃអ៊ីពែបូលដេក m = b/a ។",
                        explanation_en="Horizontal hyperbola asymptote slope satisfies m = b/a.",
                    )
                )
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"a^2 + b^2 = c^2 \Leftrightarrow a^2\left(1 + {_tex(sp.simplify(asym_m**2))}\right) = {_tex(sp.simplify(c_val**2))} \Rightarrow a^2 = {_tex(a_sq_sol)},\; b^2 = {_tex(b_sq_sol)}",
                        connector_km="គេបាន",
                        explanation_km="ជំនួស b = ma ទៅក្នុង a² + b² = c² ដើម្បីរក a² និង b² ។",
                        explanation_en="Substitute b = ma into a² + b² = c² to solve for exact a² and b².",
                    )
                )
        else:
            if a_val is not None and b_val is None:
                b_val = sp.radsimp(sp.simplify(a_val / asym_m))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{a}}{{b}} = {_tex(asym_m)} \Rightarrow b = \frac{{{_tex(a_val)}}}{{{_tex(asym_m)}}} = {_tex(b_val)}",
                        connector_km="គេបាន",
                        explanation_km="ប្រើមេគុណប្រាប់ទិសអាស៊ីមតូត m = a/b ដើម្បីរក b ។",
                        explanation_en="Use vertical asymptote slope m = a/b to find b.",
                    )
                )
            elif b_val is not None and a_val is None:
                a_val = sp.radsimp(sp.simplify(asym_m * b_val))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{a}}{{b}} = {_tex(asym_m)} \Rightarrow a = {_tex(asym_m)} \cdot {_tex(b_val)} = {_tex(a_val)}",
                        connector_km="គេបាន",
                        explanation_km="ប្រើមេគុណប្រាប់ទិសអាស៊ីមតូត m = a/b ដើម្បីរក a ។",
                        explanation_en="Use vertical asymptote slope m = a/b to find a.",
                    )
                )
            elif c_val is not None and a_val is None and b_val is None:
                # a = m*b and a^2 + b^2 = c^2 => b^2(m^2 + 1) = c^2
                b_sq_sol = sp.radsimp(sp.simplify(c_val**2 / (1 + asym_m**2)))
                a_sq_sol = sp.radsimp(sp.simplify(asym_m**2 * b_sq_sol))
                a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq_sol)))
                b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq_sol)))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{a}}{{b}} = {_tex(asym_m)} \Rightarrow a = {_tex(asym_m)}b,\;\; c = {_tex(c_val)}",
                        connector_km="គេមាន",
                        explanation_km="ទំនាក់ទំនងមេគុណប្រាប់ទិសអាស៊ីមតូតនៃអ៊ីពែបូលឈរ m = a/b ។",
                        explanation_en="Vertical hyperbola asymptote slope satisfies m = a/b.",
                    )
                )
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"a^2 + b^2 = c^2 \Leftrightarrow b^2\left({_tex(sp.simplify(asym_m**2))} + 1\right) = {_tex(sp.simplify(c_val**2))} \Rightarrow a^2 = {_tex(a_sq_sol)},\; b^2 = {_tex(b_sq_sol)}",
                        connector_km="គេបាន",
                        explanation_km="ជំនួស a = mb ទៅក្នុង a² + b² = c² ដើម្បីរក a² និង b² ។",
                        explanation_en="Substitute a = mb into a² + b² = c² to solve for exact a² and b².",
                    )
                )

    # Passing point solves remaining parameter (b when a known, a when b known, OR a,b when c known!)
    if (a_val is None or b_val is None) and (
        cond.passing_point is not None or (cond.passing_points and len(cond.passing_points) >= 1)
    ):
        pt_obj = cond.passing_point or cond.passing_points[0]  # type: ignore[index]
        px, py = _parse_point(pt_obj)
        pt_lbl = pt_obj.label or "P"
        given_pts.append((pt_lbl, px, py))
        dx_sq = sp.simplify((px - h) ** 2)
        dy_sq = sp.simplify((py - k) ** 2)
        u_sq = dx_sq if orientation == "horizontal" else dy_sq
        v_sq = dy_sq if orientation == "horizontal" else dx_sq

        if a_val is not None and b_val is None:
            if conic_type == "ellipse":
                rem = sp.simplify(1 - u_sq / a_val**2)
                if rem <= 0 or v_sq <= 0:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនត្រូវគ្នានឹងអេលីបទេ។",
                        "Passing point is incompatible with the given ellipse semi-major axis.",
                    )
                b_val = sp.radsimp(sp.simplify(sp.sqrt(v_sq / rem)))
            else:
                rem = sp.simplify(u_sq / a_val**2 - 1)
                if rem <= 0 or v_sq <= 0:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនត្រូវគ្នានឹងអ៊ីពែបូលទេ។",
                        "Passing point is incompatible with the given hyperbola semi-transverse axis.",
                    )
                b_val = sp.radsimp(sp.simplify(sp.sqrt(v_sq / rem)))
        elif b_val is not None and a_val is None:
            if conic_type == "ellipse":
                rem = sp.simplify(1 - v_sq / b_val**2)
                if rem <= 0 or u_sq <= 0:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនត្រូវគ្នានឹងអេលីបទេ។",
                        "Passing point is incompatible with the given ellipse semi-minor axis.",
                    )
                a_val = sp.radsimp(sp.simplify(sp.sqrt(u_sq / rem)))
            else:
                rem = sp.simplify(1 + v_sq / b_val**2)
                if rem <= 0 or u_sq <= 0:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនត្រូវគ្នានឹងអ៊ីពែបូលទេ។",
                        "Passing point is incompatible with the given hyperbola conjugate axis.",
                    )
                a_val = sp.radsimp(sp.simplify(sp.sqrt(u_sq / rem)))
        elif c_val is not None and a_val is None and b_val is None:
            # Center I(h, k) + focus F (gives c) + passing point P(px, py)
            t_sym = sp.Symbol("t", positive=True)
            c_sq = sp.simplify(c_val**2)
            if conic_type == "ellipse":
                # u^2/t + v^2/(t - c^2) = 1 with t = a^2 > c^2
                poly_t = sp.expand(t_sym * (t_sym - c_sq) - u_sq * (t_sym - c_sq) - v_sq * t_sym)
                roots_t = [
                    sp.radsimp(sp.simplify(r))
                    for r in sp.solve(poly_t, t_sym)
                    if r.is_real and sp.simplify(r - c_sq) > 0
                ]
                if not roots_t:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនអាចបង្កើតជាអេលីបជាមួយកំណុំដែលបានឱ្យទេ។",
                        "Passing point does not form a valid ellipse with the given focus.",
                    )
                a_sq_sol = roots_t[0]
                b_sq_sol = sp.radsimp(sp.simplify(a_sq_sol - c_sq))
                a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq_sol)))
                b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq_sol)))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\text{{ដោយ }} {pt_lbl}\left({_tex(px)},\; {_tex(py)}\right) \in (E),\; b^2 = a^2 - c^2 = a^2 - {_tex(c_sq)}",
                        connector_km="គេមាន",
                        explanation_km=f"ជំនួសចំណុច {pt_lbl} និង b² = a² - c² ទៅក្នុងសមីការអេលីប។",
                        explanation_en=f"Substitute point {pt_lbl} and b² = a² - c² into the ellipse equation.",
                    )
                )
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{{_tex(u_sq)}}}{{a^2}} + \frac{{{_tex(v_sq)}}}{{a^2 - {_tex(c_sq)}}} = 1 \Rightarrow a^2 = {_tex(a_sq_sol)},\; b^2 = {_tex(b_sq_sol)}",
                        connector_km="គេបាន",
                        explanation_km="ដោះស្រាយរកតម្លៃពិតនៃ a² > c² និង b² = a² - c² ។",
                        explanation_en="Solve for the unique root a² > c² and compute b² = a² - c².",
                    )
                )
            else:
                # Hyperbola: u^2/t - v^2/(c^2 - t) = 1 with 0 < t = a^2 < c^2
                poly_t = sp.expand(u_sq * (c_sq - t_sym) - v_sq * t_sym - t_sym * (c_sq - t_sym))
                roots_t = [
                    sp.radsimp(sp.simplify(r))
                    for r in sp.solve(poly_t, t_sym)
                    if r.is_real and sp.simplify(r) > 0 and sp.simplify(c_sq - r) > 0
                ]
                if not roots_t:
                    raise ConicInputError(
                        "ចំណុចកាត់តាមមិនអាចបង្កើតជាអ៊ីពែបូលជាមួយកំណុំដែលបានឱ្យទេ។",
                        "Passing point does not form a valid hyperbola with the given focus.",
                    )
                a_sq_sol = roots_t[0]
                b_sq_sol = sp.radsimp(sp.simplify(c_sq - a_sq_sol))
                a_val = sp.radsimp(sp.simplify(sp.sqrt(a_sq_sol)))
                b_val = sp.radsimp(sp.simplify(sp.sqrt(b_sq_sol)))
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\text{{ដោយ }} {pt_lbl}\left({_tex(px)},\; {_tex(py)}\right) \in (H),\; b^2 = c^2 - a^2 = {_tex(c_sq)} - a^2",
                        connector_km="គេមាន",
                        explanation_km=f"ជំនួសចំណុច {pt_lbl} និង b² = c² - a² ទៅក្នុងសមីការអ៊ីពែបូល។",
                        explanation_en=f"Substitute point {pt_lbl} and b² = c² - a² into the hyperbola equation.",
                    )
                )
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\frac{{{_tex(u_sq)}}}{{a^2}} - \frac{{{_tex(v_sq)}}}{{{_tex(c_sq)} - a^2}} = 1 \Rightarrow a^2 = {_tex(a_sq_sol)},\; b^2 = {_tex(b_sq_sol)}",
                        connector_km="គេបាន",
                        explanation_km="ដោះស្រាយរកតម្លៃពិតនៃ 0 < a² < c² និង b² = c² - a² ។",
                        explanation_en="Solve for 0 < a² < c² and compute b² = c² - a².",
                    )
                )

    # Complete (a, b, c) via exact relation
    if conic_type == "ellipse":
        if a_val is not None and c_val is not None and b_val is None:
            if a_val <= c_val or c_val <= 0:
                raise ConicInputError(
                    "ចំពោះអេលីប ត្រូវតែមាន a > c > 0 ។",
                    "For an ellipse, we must have a > c > 0.",
                )
            b_val = sp.radsimp(sp.simplify(sp.sqrt(a_val**2 - c_val**2)))
        elif b_val is not None and c_val is not None and a_val is None:
            if b_val <= 0 or c_val <= 0:
                raise ConicInputError("តម្លៃ b និង c ត្រូវតែធំជាង 0 ។", "b and c must be positive.")
            a_val = sp.radsimp(sp.simplify(sp.sqrt(b_val**2 + c_val**2)))
        elif a_val is not None and b_val is not None and c_val is None:
            if a_val <= b_val or b_val <= 0:
                raise ConicInputError(
                    "ចំពោះអេលីប ត្រូវតែមាន a > b > 0 ។",
                    "For an ellipse, semi-major axis a must exceed semi-minor axis b > 0.",
                )
            c_val = sp.radsimp(sp.simplify(sp.sqrt(a_val**2 - b_val**2)))
    else:
        if a_val is not None and c_val is not None and b_val is None:
            if c_val <= a_val or a_val <= 0:
                raise ConicInputError(
                    "ចំពោះអ៊ីពែបូល ត្រូវតែមាន c > a > 0 ។",
                    "For a hyperbola, we must have c > a > 0.",
                )
            b_val = sp.radsimp(sp.simplify(sp.sqrt(c_val**2 - a_val**2)))
        elif b_val is not None and c_val is not None and a_val is None:
            if c_val <= b_val or b_val <= 0:
                raise ConicInputError(
                    "ចំពោះអ៊ីពែបូល ត្រូវតែមាន c > b > 0 ។",
                    "For a hyperbola, we must have c > b > 0.",
                )
            a_val = sp.radsimp(sp.simplify(sp.sqrt(c_val**2 - b_val**2)))
        elif a_val is not None and b_val is not None and c_val is None:
            if a_val <= 0 or b_val <= 0:
                raise ConicInputError("តម្លៃ a និង b ត្រូវតែធំជាង 0 ។", "a and b must be positive.")
            c_val = sp.radsimp(sp.simplify(sp.sqrt(a_val**2 + b_val**2)))

    if a_val is None or b_val is None or c_val is None or a_val <= 0 or b_val <= 0:
        raise ConicInputError(
            "ទិន្នន័យមិនគ្រប់គ្រាន់ដើម្បីកំណត់ a, b, c នៃកោនិកទេ។",
            "Insufficient conditions to determine a, b, and c.",
        )

    a_sq = sp.radsimp(sp.simplify(a_val**2))
    b_sq = sp.radsimp(sp.simplify(b_val**2))
    std_tex = _format_standard_equation(conic_type, orientation, h, k, a_sq=a_sq, b_sq=b_sq)
    poly_eq, gen_tex = _build_poly_eq(conic_type, orientation, h, k, a_sq=a_sq, b_sq=b_sq)
    for _, gx, gy in given_pts:
        if sp.simplify(poly_eq.subs({_X: gx, _Y: gy})) != 0:
            raise ConicInputError(
                "ការផ្ទៀងផ្ទាត់ចំណុចកាត់តាមកោនិកបរាជ័យ។",
                "Verification failed: passing point does not satisfy derived conic.",
            )

    rel_tex = (
        rf"b^2 = a^2 - c^2 = {_tex(a_sq)} - {_tex(sp.simplify(c_val**2))} = {_tex(b_sq)}"
        if conic_type == "ellipse"
        else rf"b^2 = c^2 - a^2 = {_tex(sp.simplify(c_val**2))} - {_tex(a_sq)} = {_tex(b_sq)}"
    )
    steps.append(
        _step(
            len(steps) + 1,
            rf"a = {_tex(a_val)},\; c = {_tex(c_val)} \Rightarrow {rel_tex} \Rightarrow b = {_tex(b_val)}",
            connector_km="គេបាន",
            explanation_km="គណនាតម្លៃពិតនៃ a, b, c តាមទំនាក់ទំនងគ្រឹះនៃកោនិក។",
            explanation_en="Compute exact a, b, c using the fundamental conic relation.",
        )
    )
    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{std_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="សរសេរសមីការស្តង់ដានៃកោនិក។",
            explanation_en="Write the standard conic equation.",
        )
    )
    return _SolvedConic(
        conic_type=conic_type,
        orientation=orientation,
        h=h,
        k=k,
        a=a_val,
        b=b_val,
        c=c_val,
        poly_eq=poly_eq,
        standard_latex=std_tex,
        general_latex=gen_tex,
        derivation_steps=steps,
        given_points=given_pts,
    )


# ---------------------------------------------------------------------------
# Unknown Point Query Solver (e.g. B(x_1, -8) on y^2 = 8x -> x_1 = 8)
# ---------------------------------------------------------------------------

def _is_unknown_token(raw: ScalarInput) -> bool:
    if not isinstance(raw, str):
        return False
    s = raw.strip()
    if s == "?":
        return True
    try:
        parse_exact_scalar(s)
        return False
    except ConicInputError:
        return bool(_UNKNOWN_VAR_RE.fullmatch(s))


def _solve_unknown_point_queries(
    solved: _SolvedConic,
    queries: list[UnknownPointQuery],
) -> tuple[Optional[ConicQuestionBlock], list[dict[str, Any]], list[tuple[str, sp.Expr, sp.Expr]]]:
    if not queries:
        return None, [], []

    steps: list[SolutionStep] = []
    results_list: list[dict[str, Any]] = []
    solved_pts: list[tuple[str, sp.Expr, sp.Expr]] = []
    conclusions: list[str] = []

    conic_sym = "(P)" if solved.conic_type == "parabola" else "(E)" if solved.conic_type == "ellipse" else "(H)"

    for q in queries:
        x_unknown = _is_unknown_token(q.x)
        y_unknown = _is_unknown_token(q.y)
        if x_unknown == y_unknown:
            raise ConicInputError(
                f"ចំណុច {q.label} ត្រូវមានអញ្ញាតតែមួយគត់ (x ឬ y) ។",
                f"Point query {q.label} must have exactly one unknown coordinate (x or y).",
            )

        if x_unknown:
            var_tex = (q.unknown_var or str(q.x)).strip()
            if var_tex == "?":
                var_tex = "x_1"
            y_val = parse_exact_scalar(q.y)
            u_sym = sp.Symbol("u_unknown", real=True)
            sub_eq = sp.expand(solved.poly_eq.subs({_X: u_sym, _Y: y_val}))
            sols = [sp.radsimp(sp.simplify(s)) for s in sp.solve(sub_eq, u_sym) if s.is_real]
            # Verify every root symbolically
            for s in sols:
                if sp.simplify(solved.poly_eq.subs({_X: s, _Y: y_val})) != 0:
                    raise ConicInputError(
                        "ការផ្ទៀងផ្ទាត់ចំណុចលើកោនិកបរាជ័យ។",
                        "Symbolic verification of solved point failed.",
                    )
            if not sols:
                ans_tex = rf"\text{{គ្មានតម្លៃពិត }} {var_tex}"
            else:
                sol_str = r" \text{ ឬ } ".join(f"{var_tex} = {_tex(s)}" for s in sols)
                ans_tex = sol_str
                for s in sols:
                    solved_pts.append((q.label, s, y_val))
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\text{{ដោយ }} {q.label}\left({var_tex},\; {_tex(y_val)}\right) \in {conic_sym}",
                    connector_km="គេមាន",
                    explanation_km=f"ចំណុច {q.label} ស្ថិតនៅលើកោនិក {conic_sym} ដូច្នេះកូអរដោនេរបស់វាផ្ទៀងផ្ទាត់សមីការ។",
                    explanation_en=f"Point {q.label} lies on {conic_sym}, so its coordinates satisfy the equation.",
                )
            )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{sp.latex(sub_eq.subs(u_sym, sp.Symbol(var_tex)))} = 0 \Leftrightarrow {ans_tex}",
                    connector_km="គេបាន",
                    explanation_km=f"ជំនួស y = {_tex(y_val)} ទៅក្នុងសមីការ រួចដោះស្រាយរក {var_tex} ។",
                    explanation_en=f"Substitute y = {_tex(y_val)} into the equation and solve for {var_tex}.",
                )
            )
            results_list.append(
                {
                    "label": q.label,
                    "unknown": var_tex,
                    "axis": "x",
                    "values_latex": [_tex(s) for s in sols],
                    "points_latex": [_pt_tex(s, y_val, q.label) for s in sols],
                }
            )
            conclusions.append(ans_tex)
        else:
            var_tex = (q.unknown_var or str(q.y)).strip()
            if var_tex == "?":
                var_tex = "y_1"
            x_val = parse_exact_scalar(q.x)
            u_sym = sp.Symbol("u_unknown", real=True)
            sub_eq = sp.expand(solved.poly_eq.subs({_X: x_val, _Y: u_sym}))
            sols = [sp.radsimp(sp.simplify(s)) for s in sp.solve(sub_eq, u_sym) if s.is_real]
            for s in sols:
                if sp.simplify(solved.poly_eq.subs({_X: x_val, _Y: s})) != 0:
                    raise ConicInputError(
                        "ការផ្ទៀងផ្ទាត់ចំណុចលើកោនិកបរាជ័យ។",
                        "Symbolic verification of solved point failed.",
                    )
            if not sols:
                ans_tex = rf"\text{{គ្មានតម្លៃពិត }} {var_tex}"
            else:
                sol_str = r" \text{ ឬ } ".join(f"{var_tex} = {_tex(s)}" for s in sols)
                ans_tex = sol_str
                for s in sols:
                    solved_pts.append((q.label, x_val, s))
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\text{{ដោយ }} {q.label}\left({_tex(x_val)},\; {var_tex}\right) \in {conic_sym}",
                    connector_km="គេមាន",
                    explanation_km=f"ចំណុច {q.label} ស្ថិតនៅលើកោនិក {conic_sym} ដូច្នេះកូអរដោនេរបស់វាផ្ទៀងផ្ទាត់សមីការ។",
                    explanation_en=f"Point {q.label} lies on {conic_sym}, so its coordinates satisfy the equation.",
                )
            )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{sp.latex(sub_eq.subs(u_sym, sp.Symbol(var_tex)))} = 0 \Leftrightarrow {ans_tex}",
                    connector_km="គេបាន",
                    explanation_km=f"ជំនួស x = {_tex(x_val)} ទៅក្នុងសមីការ រួចដោះស្រាយរក {var_tex} ។",
                    explanation_en=f"Substitute x = {_tex(x_val)} into the equation and solve for {var_tex}.",
                )
            )
            results_list.append(
                {
                    "label": q.label,
                    "unknown": var_tex,
                    "axis": "y",
                    "values_latex": [_tex(s) for s in sols],
                    "points_latex": [_pt_tex(x_val, s, q.label) for s in sols],
                }
            )
            conclusions.append(ans_tex)

    final_tex = r",\; ".join(conclusions)
    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="តម្លៃកូអរដោនេអញ្ញាតដែលផ្ទៀងផ្ទាត់សមីការកោនិក។",
            explanation_en="Exact unknown coordinate value(s) satisfying the conic equation.",
        )
    )
    block = ConicQuestionBlock(
        question_id="unknown_points",
        title_km="រកកូអរដោនេចំណុចលើកោនិក",
        title_en="Find Unknown Point Coordinate(s)",
        steps=steps,
        final_answer_latex=final_tex,
    )
    return block, results_list, solved_pts


# ---------------------------------------------------------------------------
# Axis Intersections Solver (`axis_intersections` — Ox and Oy)
# ---------------------------------------------------------------------------

def _normalize_1d_poly_expr(expr: sp.Expr, var: sp.Symbol) -> sp.Expr:
    """Clear denominators, divide by integer GCD, and orient leading coefficient positive."""
    expanded = sp.expand(expr)
    if expanded == 0:
        return sp.Integer(0)
    p = sp.Poly(expanded, var)
    coeffs = [sp.simplify(c) for c in p.all_coeffs()]
    denoms = [sp.fraction(sp.together(c))[1] for c in coeffs if c != 0]
    lcm_den = sp.Integer(1)
    for d in denoms:
        if d.is_Integer:
            lcm_den = sp.ilcm(lcm_den, abs(int(d)))
    coeffs = [sp.simplify(c * lcm_den) for c in coeffs]
    if all(c.is_Integer for c in coeffs):
        g = 0
        for c in coeffs:
            g = math.gcd(g, abs(int(c)))
        if g > 1:
            coeffs = [sp.Integer(int(c) // g) for c in coeffs]
    if coeffs and coeffs[0].is_real and coeffs[0] < 0:
        coeffs = [sp.simplify(-c) for c in coeffs]
    deg = p.degree()
    return sum(c * var ** (deg - idx) for idx, c in enumerate(coeffs))


def _dedupe_sorted_reals(vals: list[sp.Expr]) -> list[sp.Expr]:
    cleaned: list[sp.Expr] = []
    for v in vals:
        if not v.is_real:
            continue
        sv = sp.radsimp(sp.simplify(v))
        if not any(sp.simplify(sv - ex) == 0 for ex in cleaned):
            cleaned.append(sv)
    cleaned.sort(key=lambda r: float(sp.N(r, 12)))
    return cleaned


def _solve_axis_intersections(
    solved: _SolvedConic,
) -> tuple[ConicQuestionBlock, dict[str, Any], list[ConicGraphPoint]]:
    """Solve exact intersections of the conic with Ox (y = 0) and Oy (x = 0)."""
    steps: list[SolutionStep] = [
        _step(
            1,
            solved.general_latex,
            connector_km="គេមាន",
            explanation_km="ប្រើសមីការកោនិកដើម្បីរកចំណុចប្រសព្វជាមួយអ័ក្ស Ox (y = 0) និង Oy (x = 0) ។",
            explanation_en="Use the conic equation to find intersections with Ox (y = 0) and Oy (x = 0).",
        )
    ]

    ox_pts: list[tuple[sp.Expr, sp.Expr]] = []
    oy_pts: list[tuple[sp.Expr, sp.Expr]] = []
    graph_pts: list[ConicGraphPoint] = []
    ox_tex_list: list[str] = []
    oy_tex_list: list[str] = []

    def _solve_one_axis(
        axis_name: str,
        zero_var_tex: str,
        solve_var: sp.Symbol,
        sub_expr: sp.Expr,
        point_prefix: str,
    ) -> tuple[list[sp.Expr], str]:
        norm_expr = _normalize_1d_poly_expr(sub_expr, solve_var)
        if not norm_expr.has(solve_var):
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{zero_var_tex} = 0 \Rightarrow {sp.latex(norm_expr)} = 0 \;\; (\text{{មិនពិត}}) \Rightarrow \text{{គ្មានចំណុចប្រសព្វជាមួយអ័ក្ស }} {axis_name}",
                    connector_km="គេបាន",
                    explanation_km=f"ជំនួស {zero_var_tex} = 0 ទទួលបានសមីការគ្មានឫសពិត ដូច្នេះក្រាបមិនកាត់អ័ក្ស {axis_name} ទេ។",
                    explanation_en=f"Substituting {zero_var_tex} = 0 gives an impossible equation, so there is no {axis_name}-intercept.",
                )
            )
            return [], rf"{axis_name}:\; \varnothing"

        poly1 = sp.Poly(norm_expr, solve_var)
        deg = poly1.degree()
        roots = _dedupe_sorted_reals(sp.solve(norm_expr, solve_var))

        if deg == 2:
            a_q = sp.simplify(poly1.nth(2))
            b_q = sp.simplify(poly1.nth(1))
            c_q = sp.simplify(poly1.nth(0))
            delta = sp.radsimp(sp.simplify(b_q**2 - 4 * a_q * c_q))
            if not roots or (delta.is_real and delta < 0):
                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"{zero_var_tex} = 0 \Rightarrow {sp.latex(norm_expr)} = 0,\;\; \Delta = {_tex(delta)} < 0 \Rightarrow \text{{គ្មានចំណុចប្រសព្វជាមួយអ័ក្ស }} {axis_name}",
                        connector_km="គេបាន",
                        explanation_km=f"ជំនួស {zero_var_tex} = 0 បានសមីការដឺក្រេទី ២ ដែលមាន Δ < 0 ដូច្នេះគ្មានចំណុចប្រសព្វពិតជាមួយ {axis_name} ទេ។",
                        explanation_en=f"Setting {zero_var_tex} = 0 yields a quadratic with Δ < 0, so there is no real {axis_name}-intercept.",
                    )
                )
                return [], rf"{axis_name}:\; \varnothing"

            var_name = str(solve_var)
            if len(roots) == 1:
                root_tex = f"{var_name} = {_tex(roots[0])}"
            else:
                root_tex = rf"{var_name}_1 = {_tex(roots[0])},\; {var_name}_2 = {_tex(roots[1])}"
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{zero_var_tex} = 0 \Rightarrow {sp.latex(norm_expr)} = 0 \Leftrightarrow {root_tex}",
                    connector_km="គេបាន",
                    explanation_km=f"ជំនួស {zero_var_tex} = 0 ទៅក្នុងសមីការ រួចដោះស្រាយរកឫសពិតលើអ័ក្ស {axis_name} ។",
                    explanation_en=f"Substitute {zero_var_tex} = 0 and solve for the exact real {axis_name}-intercept(s).",
                )
            )
        else:
            var_name = str(solve_var)
            root_tex = f"{var_name} = {_tex(roots[0])}"
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{zero_var_tex} = 0 \Rightarrow {sp.latex(norm_expr)} = 0 \Leftrightarrow {root_tex}",
                    connector_km="គេបាន",
                    explanation_km=f"ជំនួស {zero_var_tex} = 0 ទៅក្នុងសមីការ រួចដោះស្រាយរកចំណុចប្រសព្វលើអ័ក្ស {axis_name} ។",
                    explanation_en=f"Substitute {zero_var_tex} = 0 and solve for the exact {axis_name}-intercept.",
                )
            )

        # Independent SymPy verification for every intercept
        pts_tex: list[str] = []
        for idx, r in enumerate(roots):
            px, py = (r, sp.Integer(0)) if solve_var == _X else (sp.Integer(0), r)
            if sp.simplify(solved.poly_eq.subs({_X: px, _Y: py})) != 0:
                raise ConicInputError(
                    "ការផ្ទៀងផ្ទាត់ចំណុចប្រសព្វអ័ក្សបរាជ័យ។",
                    "Symbolic verification of axis intersection failed.",
                )
            lbl = point_prefix if len(roots) == 1 else f"{point_prefix}_{idx + 1}"
            pts_tex.append(_pt_tex(px, py, lbl))
            if solve_var == _X:
                ox_pts.append((px, py))
                ox_tex_list.append(_pt_tex(px, py))
            else:
                oy_pts.append((px, py))
                oy_tex_list.append(_pt_tex(px, py))
            graph_pts.append(
                ConicGraphPoint(
                    label=lbl,
                    x=float(sp.N(px, 12)),
                    y=float(sp.N(py, 12)),
                    latex=_pt_tex(px, py, lbl),
                    role="intercept",
                )
            )
        return roots, rf"{axis_name}:\; " + r",\; ".join(pts_tex)

    ox_roots, ox_summary = _solve_one_axis("Ox", "y", _X, solved.poly_eq.subs(_Y, 0), "M")
    oy_roots, oy_summary = _solve_one_axis("Oy", "x", _Y, solved.poly_eq.subs(_X, 0), "N")

    final_tex = rf"{ox_summary};\;\; {oy_summary}"
    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="ចំណុចប្រសព្វពិតនៃកោនិកជាមួយអ័ក្សកូអរដោនេ Ox និង Oy ។",
            explanation_en="Exact real intersections of the conic with the Ox and Oy axes.",
        )
    )

    block = ConicQuestionBlock(
        question_id="axis_intersections",
        title_km="ចំណុចប្រសព្វជាមួយអ័ក្សកូអរដោនេ",
        title_en="Axis Intersections (Ox, Oy)",
        steps=steps,
        final_answer_latex=final_tex,
    )
    res_dict = {
        "ox_coords_latex": [_tex(r) for r in ox_roots],
        "oy_coords_latex": [_tex(r) for r in oy_roots],
        "ox_points_latex": ox_tex_list,
        "oy_points_latex": oy_tex_list,
    }
    return block, res_dict, graph_pts


# ---------------------------------------------------------------------------
# Tangent Lines Solver (`tangent` — at_point / from_point / parallel / perpendicular)
# ---------------------------------------------------------------------------

def _solve_tangents(
    solved: _SolvedConic,
    spec: ConicTangentSpec,
) -> tuple[ConicQuestionBlock, dict[str, Any], list[ConicGraphTangent], list[ConicGraphPoint], list[ConicGraphPoint]]:
    """
    SymPy-verified MoEYS Grade 12 tangent line solver supporting:
      - `at_point`: M(x_0, y_0) on the conic (MoEYS splitting / implicit derivative)
      - `from_point`: M(x_0, y_0) outside the conic (Δ = 0 + vertical check)
      - `parallel` / `perpendicular`: to reference line ax + by + c = 0
    Returns: (block, params_dict, graph_tangents, contact_points, extra_given_points)
    """
    F = sp.expand(solved.poly_eq)
    Fx = sp.diff(F, _X)
    Fy = sp.diff(F, _Y)
    p_xy = sp.Poly(F, _X, _Y)
    A = sp.simplify(p_xy.coeff_monomial(_X**2))
    C = sp.simplify(p_xy.coeff_monomial(_Y**2))
    D = sp.simplify(p_xy.coeff_monomial(_X))
    E = sp.simplify(p_xy.coeff_monomial(_Y))
    F0 = sp.simplify(p_xy.coeff_monomial(1))

    steps: list[SolutionStep] = [
        _step(
            1,
            solved.general_latex,
            connector_km="គេមាន",
            explanation_km="សមីការទូទៅនៃកោនិកសម្រាប់រកសមីការបន្ទាត់ប៉ះ។",
            explanation_en="Start with the conic equation to derive the tangent line(s).",
        )
    ]

    graph_tangents: list[ConicGraphTangent] = []
    contact_pts: list[ConicGraphPoint] = []
    extra_given_pts: list[ConicGraphPoint] = []
    lines_latex: list[str] = []
    slopes_latex: list[str] = []
    contacts_latex: list[str] = []

    def _add_sloped_tangent(m_val: sp.Expr, q_val: sp.Expr, xc: sp.Expr, yc: sp.Expr, idx: int) -> None:
        # Independent SymPy verification: contact point on conic AND tangent normal condition
        if sp.simplify(F.subs({_X: xc, _Y: yc})) != 0:
            raise ConicInputError(
                "ការផ្ទៀងផ្ទាត់ចំណុចប៉ះបរាជ័យ។",
                "Verification failed: tangent contact point does not lie on the conic.",
            )
        if sp.simplify(Fx.subs({_X: xc, _Y: yc}) + m_val * Fy.subs({_X: xc, _Y: yc})) != 0:
            raise ConicInputError(
                "ការផ្ទៀងផ្ទាត់មេគុណប្រាប់ទិសបន្ទាត់ប៉ះបរាជ័យ។",
                "Verification failed: tangent slope does not match implicit derivative.",
            )
        eq_tex, mf, qf = _format_line_from_mq(m_val, q_val)
        lines_latex.append(eq_tex)
        slopes_latex.append(_tex(m_val))
        lbl = f"T_{idx}"
        contacts_latex.append(_pt_tex(xc, yc, lbl))
        graph_tangents.append(
            ConicGraphTangent(kind="sloped", slope=mf, intercept=qf, latex=eq_tex)
        )
        contact_pts.append(
            ConicGraphPoint(
                label=lbl,
                x=float(sp.N(xc, 12)),
                y=float(sp.N(yc, 12)),
                latex=_pt_tex(xc, yc, lbl),
                role="tangent_contact",
            )
        )

    def _add_vertical_tangent(x_val: sp.Expr, yc: sp.Expr, idx: int) -> None:
        if sp.simplify(F.subs({_X: x_val, _Y: yc})) != 0 or sp.simplify(Fy.subs({_X: x_val, _Y: yc})) != 0:
            raise ConicInputError(
                "ការផ្ទៀងផ្ទាត់បន្ទាត់ប៉ះឈរបរាជ័យ។",
                "Verification failed for vertical tangent line.",
            )
        eq_tex = f"x = {_tex(x_val)}"
        lines_latex.append(eq_tex)
        slopes_latex.append(r"\infty")
        lbl = f"T_{idx}"
        contacts_latex.append(_pt_tex(x_val, yc, lbl))
        graph_tangents.append(
            ConicGraphTangent(kind="vertical", x_val=float(sp.N(x_val, 12)), latex=eq_tex)
        )
        contact_pts.append(
            ConicGraphPoint(
                label=lbl,
                x=float(sp.N(x_val, 12)),
                y=float(sp.N(yc, 12)),
                latex=_pt_tex(x_val, yc, lbl),
                role="tangent_contact",
            )
        )

    def _solve_at_point_inner(x0: sp.Expr, y0: sp.Expr, lbl: str) -> None:
        fx0 = sp.radsimp(sp.simplify(Fx.subs({_X: x0, _Y: y0})))
        fy0 = sp.radsimp(sp.simplify(Fy.subs({_X: x0, _Y: y0})))
        if fx0 == 0 and fy0 == 0:
            raise ConicInputError(
                "ចំណុចនេះមិនមានបន្ទាត់ប៉ះកំណត់ទេ។",
                "Singular point: tangent line is undefined.",
            )
        split_expr = sp.expand(
            A * x0 * _X + C * y0 * _Y + D * (_X + x0) / 2 + E * (_Y + y0) / 2 + F0
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"\text{{ដោយ }} {lbl}\left({_tex(x0)},\; {_tex(y0)}\right) \in (C)",
                connector_km="គេមាន",
                explanation_km=f"ផ្ទៀងផ្ទាត់ថា {lbl} ស្ថិតនៅលើកោនិក រួចប្រើរូបមន្តបំបែកសមីការបន្ទាត់ប៉ះ។",
                explanation_en=f"Verify {lbl} lies on the conic and apply the MoEYS splitting tangent formula.",
            )
        )
        steps.append(
            _step(
                len(steps) + 1,
                rf"{sp.latex(split_expr)} = 0",
                connector_km="តាមរូបមន្ត",
                explanation_km="ជំនួស x² → x₀x, y² → y₀y, x → (x + x₀)/2, y → (y + y₀)/2 ។",
                explanation_en="Apply x² → x₀x, y² → y₀y, x → (x + x₀)/2, y → (y + y₀)/2.",
            )
        )
        if fy0 == 0:
            _add_vertical_tangent(x0, y0, 1)
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\Leftrightarrow x = {_tex(x0)}",
                    is_continuation=True,
                    explanation_km="បង្រួមសមីការបន្ទាត់ប៉ះឈរ។",
                    explanation_en="Simplify to the vertical tangent line.",
                )
            )
        else:
            m_val = sp.radsimp(sp.simplify(-fx0 / fy0))
            q_val = sp.radsimp(sp.simplify(y0 - m_val * x0))
            _add_sloped_tangent(m_val, q_val, x0, y0, 1)
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"\Leftrightarrow {lines_latex[-1]}",
                    is_continuation=True,
                    explanation_km="បង្រួមសមីការបន្ទាត់ប៉ះជាទម្រង់ y = mx + q ។",
                    explanation_en="Simplify the tangent equation to slope-intercept form.",
                )
            )

    if spec.mode == "at_point":
        if spec.point is None:
            raise ConicInputError(
                "សូមបញ្ចូលកូអរដោនេចំណុចប៉ះ M(x₀, y₀) ។",
                "Please provide the tangency point M(x₀, y₀).",
            )
        x0, y0 = _parse_point(spec.point)
        lbl = spec.point.label or "M"
        if sp.simplify(F.subs({_X: x0, _Y: y0})) != 0:
            raise ConicInputError(
                f"ចំណុច {lbl}({_tex(x0)}, {_tex(y0)}) មិនស្ថិតនៅលើកោនិកទេ។ សូមជ្រើស «កាត់តាម» សម្រាប់ចំណុចខាងក្រៅកោនិក។",
                f"Point {lbl}({x0}, {y0}) does not lie on the conic. Use 'from_point' for an external point.",
            )
        _solve_at_point_inner(x0, y0, lbl)

    elif spec.mode == "from_point":
        if spec.point is None:
            raise ConicInputError(
                "សូមបញ្ចូលកូអរដោនេចំណុច M(x₀, y₀) ដែលបន្ទាត់ប៉ះកាត់តាម។",
                "Please provide external point M(x₀, y₀).",
            )
        x0, y0 = _parse_point(spec.point)
        lbl = spec.point.label or "M"
        if sp.simplify(F.subs({_X: x0, _Y: y0})) == 0:
            _solve_at_point_inner(x0, y0, lbl)
        else:
            extra_given_pts.append(
                ConicGraphPoint(
                    label=lbl,
                    x=float(sp.N(x0, 12)),
                    y=float(sp.N(y0, 12)),
                    latex=_pt_tex(x0, y0, lbl),
                    role="given",
                )
            )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"(d):\; y - {_tex(y0)} = m\left(x - {_tex(x0)}\right) \Leftrightarrow y = mx{_signed_const(sp.simplify(y0 - sp.Integer(0)))}" if x0 == 0 else rf"(d):\; y - {_tex(y0)} = m\left(x - {_tex(x0)}\right)",
                    connector_km="តាង",
                    explanation_km=f"តាងសមីការបន្ទាត់ (d) កាត់តាម {lbl} មានមេគុណប្រាប់ទិស m ។",
                    explanation_en=f"Let line (d) through {lbl} have slope m.",
                )
            )
            # 1) Check vertical tangent x = x0
            sub_v = sp.expand(F.subs(_X, x0))
            if sub_v.has(_Y):
                pv = sp.Poly(sub_v, _Y)
                if pv.degree() == 2:
                    av, bv, cv = sp.simplify(pv.nth(2)), sp.simplify(pv.nth(1)), sp.simplify(pv.nth(0))
                    if sp.simplify(bv**2 - 4 * av * cv) == 0:
                        yc_v = sp.radsimp(sp.simplify(-bv / (2 * av)))
                        _add_vertical_tangent(x0, yc_v, len(lines_latex) + 1)
                        steps.append(
                            _step(
                                len(steps) + 1,
                                rf"x = {_tex(x0)} \Rightarrow \Delta_y = 0 \Rightarrow (d_v):\; x = {_tex(x0)}",
                                connector_km="គេបាន",
                                explanation_km=f"ពិនិត្យបន្ទាត់ឈរ x = {_tex(x0)} ឃើញថាប៉ះកោនិកត្រង់ {_pt_tex(x0, yc_v)} ។",
                                explanation_en=f"Vertical line x = {_tex(x0)} is tangent at {_pt_tex(x0, yc_v)}.",
                            )
                        )

            # 2) Check sloped tangents y = m(x - x0) + y0
            m_sym = sp.Symbol("m", real=True)
            sub_x = sp.expand(F.subs(_Y, m_sym * (_X - x0) + y0))
            px_poly = sp.Poly(sub_x, _X)
            if px_poly.degree() == 2:
                alpha = sp.simplify(px_poly.nth(2))
                beta = sp.simplify(px_poly.nth(1))
                gamma = sp.simplify(px_poly.nth(0))
                disc_m = sp.expand(beta**2 - 4 * alpha * gamma)
                raw_m_roots = _dedupe_sorted_reals(sp.solve(disc_m, m_sym))
                valid_ms = [r for r in raw_m_roots if sp.simplify(alpha.subs(m_sym, r)) != 0]

                steps.append(
                    _step(
                        len(steps) + 1,
                        rf"\left({sp.latex(alpha)}\right)x^2 + \left({sp.latex(beta)}\right)x + \left({sp.latex(gamma)}\right) = 0",
                        connector_km="គេបាន",
                        explanation_km="ជំនួស y = m(x - x₀) + y₀ ទៅក្នុងសមីការកោនិក រួចរៀបតាម x ។",
                        explanation_en="Substitute y = m(x - x₀) + y₀ into the conic and collect terms in x.",
                    )
                )
                if valid_ms:
                    m_sol_tex = r",\; ".join(f"m = {_tex(r)}" for r in valid_ms)
                    steps.append(
                        _step(
                            len(steps) + 1,
                            rf"\Delta = 0 \Leftrightarrow {sp.latex(sp.factor(disc_m))} = 0 \Leftrightarrow {m_sol_tex}",
                            is_continuation=True,
                            explanation_km="លក្ខខណ្ឌប៉ះ Δ = 0 ឱ្យតម្លៃពិតនៃមេគុណប្រាប់ទិស m ។",
                            explanation_en="Tangency condition Δ = 0 yields the exact real slope(s) m.",
                        )
                    )
                    for r in valid_ms:
                        xc = sp.radsimp(
                            sp.simplify(-beta.subs(m_sym, r) / (2 * alpha.subs(m_sym, r)))
                        )
                        yc = sp.radsimp(sp.simplify(r * (xc - x0) + y0))
                        q_val = sp.radsimp(sp.simplify(y0 - r * x0))
                        _add_sloped_tangent(r, q_val, xc, yc, len(lines_latex) + 1)
                else:
                    steps.append(
                        _step(
                            len(steps) + 1,
                            rf"\Delta = 0 \Leftrightarrow {sp.latex(sp.factor(disc_m))} = 0 \;\; (\text{{គ្មានឫសពិត }} m)",
                            is_continuation=True,
                            explanation_km="សមីការ Δ = 0 គ្មានឫសពិត m ។",
                            explanation_en="Equation Δ = 0 has no real slope m.",
                        )
                    )

    else:
        # parallel or perpendicular to reference line a0*x + b0*y + c0 = 0
        la, lb, lc, ref_tex = _parse_reference_line(spec)
        is_parallel = spec.mode == "parallel"
        rel_sym = r"\parallel" if is_parallel else r"\perp"
        steps.append(
            _step(
                len(steps) + 1,
                rf"(d_0):\; {ref_tex},\;\; (d) {rel_sym} (d_0)",
                connector_km="គេមាន",
                explanation_km="សរសេរសមីការបន្ទាត់យោង និងលក្ខខណ្ឌស្រប ឬកែង។",
                explanation_en="State the reference line and parallel/perpendicular condition.",
            )
        )

        is_vertical_target = (is_parallel and lb == 0) or ((not is_parallel) and la == 0)
        if is_vertical_target:
            k_sym = sp.Symbol("k_t", real=True)
            steps.append(
                _step(
                    len(steps) + 1,
                    r"(d):\; x = k",
                    connector_km="តាង",
                    explanation_km="បន្ទាត់ប៉ះត្រូវតែជាបន្ទាត់ឈរ x = k ។",
                    explanation_en="The target tangent line is vertical: x = k.",
                )
            )
            sub_y = sp.expand(F.subs(_X, k_sym))
            if sub_y.has(_Y):
                py_poly = sp.Poly(sub_y, _Y)
                if py_poly.degree() == 2:
                    ay, by, cy = sp.simplify(py_poly.nth(2)), sp.simplify(py_poly.nth(1)), sp.simplify(py_poly.nth(0))
                    disc_k = sp.expand(by**2 - 4 * ay * cy)
                    k_roots = _dedupe_sorted_reals(sp.solve(disc_k, k_sym))
                    if k_roots:
                        k_tex = r",\; ".join(f"k = {_tex(kv)}" for kv in k_roots)
                        steps.append(
                            _step(
                                len(steps) + 1,
                                rf"\Delta_y = 0 \Leftrightarrow {k_tex}",
                                connector_km="គេបាន",
                                explanation_km="ដោះស្រាយលក្ខខណ្ឌប៉ះ Δ = 0 ដើម្បីរក k ។",
                                explanation_en="Solve Δ = 0 for exact vertical tangent position(s) k.",
                            )
                        )
                        for kv in k_roots:
                            yc = sp.radsimp(sp.simplify(-by.subs(k_sym, kv) / (2 * ay)))
                            _add_vertical_tangent(kv, yc, len(lines_latex) + 1)
        else:
            m_target = (
                sp.radsimp(sp.simplify(-la / lb))
                if is_parallel
                else sp.radsimp(sp.simplify(lb / la))
            )
            m0_note = (
                rf"m = -\frac{{{_tex(la)}}}{{{_tex(lb)}}} = {_tex(m_target)}"
                if is_parallel
                else rf"m = \frac{{{_tex(lb)}}}{{{_tex(la)}}} = {_tex(m_target)}"
            )
            steps.append(
                _step(
                    len(steps) + 1,
                    rf"{m0_note} \Rightarrow (d):\; y = {_tex(m_target)}x + q",
                    connector_km="តាង",
                    explanation_km="គណនាមេគុណប្រាប់ទិស m នៃបន្ទាត់ប៉ះ ហើយតាង (d): y = mx + q ។",
                    explanation_en="Compute the target slope m and write (d): y = mx + q.",
                )
            )
            q_sym = sp.Symbol("q", real=True)
            sub_x = sp.expand(F.subs(_Y, m_target * _X + q_sym))
            px_poly = sp.Poly(sub_x, _X)
            if px_poly.degree() == 2:
                alpha = sp.simplify(px_poly.nth(2))
                beta = sp.simplify(px_poly.nth(1))
                gamma = sp.simplify(px_poly.nth(0))
                if alpha != 0:
                    disc_q = sp.expand(beta**2 - 4 * alpha * gamma)
                    q_roots = _dedupe_sorted_reals(sp.solve(disc_q, q_sym))
                    steps.append(
                        _step(
                            len(steps) + 1,
                            rf"\left({sp.latex(alpha)}\right)x^2 + \left({sp.latex(beta)}\right)x + \left({sp.latex(gamma)}\right) = 0",
                            connector_km="គេបាន",
                            explanation_km="ជំនួស y = mx + q ទៅក្នុងសមីការកោនិក។",
                            explanation_en="Substitute y = mx + q into the conic equation.",
                        )
                    )
                    if q_roots:
                        q_sol_tex = r",\; ".join(f"q = {_tex(qv)}" for qv in q_roots)
                        steps.append(
                            _step(
                                len(steps) + 1,
                                rf"\Delta = 0 \Leftrightarrow {sp.latex(sp.factor(disc_q))} = 0 \Leftrightarrow {q_sol_tex}",
                                is_continuation=True,
                                explanation_km="ដោះស្រាយលក្ខខណ្ឌប៉ះ Δ = 0 ដើម្បីរក q ។",
                                explanation_en="Solve tangency condition Δ = 0 for exact intercept(s) q.",
                            )
                        )
                        for qv in q_roots:
                            xc = sp.radsimp(sp.simplify(-beta.subs(q_sym, qv) / (2 * alpha)))
                            yc = sp.radsimp(sp.simplify(m_target * xc + qv))
                            _add_sloped_tangent(m_target, qv, xc, yc, len(lines_latex) + 1)

    if lines_latex:
        if len(lines_latex) == 1:
            final_tex = rf"(d):\; {lines_latex[0]}"
        else:
            final_tex = r";\;\; ".join(
                rf"(d_{i + 1}):\; {eq}" for i, eq in enumerate(lines_latex)
            )
        if contacts_latex:
            steps.append(
                _step(
                    len(steps) + 1,
                    r"\text{ចំណុចប៉ះ: }\; " + r",\; ".join(contacts_latex),
                    connector_km="គេបាន",
                    explanation_km="កូអរដោនេចំណុចប៉ះពិតលើកោនិក។",
                    explanation_en="Exact tangency contact point(s) on the conic.",
                )
            )
    else:
        final_tex = r"\text{គ្មានបន្ទាត់ប៉ះពិត}"

    steps.append(
        _step(
            len(steps) + 1,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូច្នេះ",
            explanation_km="សមីការបន្ទាត់ប៉ះកោនិកតាមលក្ខខណ្ឌដែលបានឱ្យ។",
            explanation_en="Exact tangent line equation(s) satisfying the given condition.",
        )
    )

    block = ConicQuestionBlock(
        question_id="tangent",
        title_km="សមីការបន្ទាត់ប៉ះកោនិក",
        title_en="Tangent Line(s) to Conic",
        steps=steps,
        final_answer_latex=final_tex,
    )
    res_dict = {
        "mode": spec.mode,
        "lines_latex": lines_latex,
        "slopes_latex": slopes_latex,
        "contact_points_latex": contacts_latex,
    }
    return block, res_dict, graph_tangents, contact_pts, extra_given_pts


# ---------------------------------------------------------------------------
# Assemble Elements, Directrix/Asymptotes, Eccentricity & Graph Payload
# ---------------------------------------------------------------------------

def _build_full_response(
    solved: _SolvedConic,
    unknown_queries: list[UnknownPointQuery],
    requested_questions: Optional[list[ConicQuestionId]],
    tangent_spec: Optional[ConicTangentSpec] = None,
) -> ConicSolveResponse:
    h, k = solved.h, solved.k
    hf, kf = float(sp.N(h, 12)), float(sp.N(k, 12))

    blocks_by_id: dict[ConicQuestionId, ConicQuestionBlock] = {}
    params: dict[str, Any] = {
        "h": _tex(h),
        "k": _tex(k),
        "orientation": solved.orientation,
    }

    # Block 1: Standard Equation
    blocks_by_id["standard_equation"] = ConicQuestionBlock(
        question_id="standard_equation",
        title_km="សមីការស្តង់ដានៃកោនិក",
        title_en="Standard Conic Equation",
        steps=solved.derivation_steps,
        final_answer_latex=solved.standard_latex,
    )

    vertices_g: list[ConicGraphPoint] = []
    co_vertices_g: list[ConicGraphPoint] = []
    foci_g: list[ConicGraphPoint] = []
    directrix_g: Optional[ConicGraphLine] = None
    asymptotes_g: list[ConicGraphAsymptote] = []
    notable_pts: list[ConicGraphPoint] = []

    if solved.conic_type == "parabola":
        assert solved.p is not None
        p = solved.p
        pf = float(sp.N(p, 12))
        e_val = sp.Integer(1)
        params["p"] = _tex(p)
        params["eccentricity"] = "1"

        if solved.orientation == "horizontal":
            fx, fy = sp.radsimp(sp.simplify(h + p)), k
            dir_axis: Literal["x", "y"] = "x"
            dir_val = sp.radsimp(sp.simplify(h - p))
            dir_tex = f"x = {_tex(dir_val)}"
            sym_axis: Literal["x", "y"] = "y"
            sym_val = k
            sym_tex = f"y = {_tex(k)}"
        else:
            fx, fy = h, sp.radsimp(sp.simplify(k + p))
            dir_axis = "y"
            dir_val = sp.radsimp(sp.simplify(k - p))
            dir_tex = f"y = {_tex(dir_val)}"
            sym_axis = "x"
            sym_val = h
            sym_tex = f"x = {_tex(h)}"

        v_pt = ConicGraphPoint(label="S", x=hf, y=kf, latex=_pt_tex(h, k, "S"), role="vertex")
        f_pt = ConicGraphPoint(
            label="F",
            x=float(sp.N(fx, 12)),
            y=float(sp.N(fy, 12)),
            latex=_pt_tex(fx, fy, "F"),
            role="focus",
        )
        vertices_g.append(v_pt)
        foci_g.append(f_pt)
        notable_pts.extend([v_pt, f_pt])
        directrix_g = ConicGraphLine(axis=dir_axis, value=float(sp.N(dir_val, 12)), latex=dir_tex)
        axis_sym_g = ConicGraphLine(axis=sym_axis, value=float(sp.N(sym_val, 12)), latex=sym_tex)

        params["vertex"] = _pt_tex(h, k, "S")
        params["focus"] = _pt_tex(fx, fy, "F")
        params["directrix"] = dir_tex
        params["axis_of_symmetry"] = sym_tex

        # Block 2: Elements (Vertex, Focus, Axis of Symmetry)
        elem_ans = rf"S\left({_tex(h)},\; {_tex(k)}\right),\; F\left({_tex(fx)},\; {_tex(fy)}\right),\; \Delta:\; {sym_tex}"
        blocks_by_id["elements"] = ConicQuestionBlock(
            question_id="elements",
            title_km="កំពូល កំណុំ និងអ័ក្សឆ្លុះ",
            title_en="Vertex, Focus & Axis of Symmetry",
            steps=[
                _step(
                    1,
                    rf"h = {_tex(h)},\; k = {_tex(k)},\; p = {_tex(p)}",
                    connector_km="គេមាន",
                    explanation_km="ប្រើតម្លៃ h, k, p ពីសមីការស្តង់ដា។",
                    explanation_en="Use h, k, p from the standard parabola equation.",
                ),
                _step(
                    2,
                    rf"S\left({_tex(h)},\; {_tex(k)}\right),\; F\left({_tex(fx)},\; {_tex(fy)}\right),\; \Delta:\; {sym_tex}",
                    connector_km="គេបាន",
                    explanation_km="កំណត់កំពូល S(h,k), កំណុំ F និងអ័ក្សឆ្លុះ Δ ។",
                    explanation_en="Determine vertex S(h,k), focus F, and axis of symmetry Δ.",
                ),
                _step(
                    3,
                    rf"\boxed{{{elem_ans}}}",
                    connector_km="ដូច្នេះ",
                    explanation_km="ធាតុសំខាន់ៗនៃប៉ារ៉ាបូល។",
                    explanation_en="Key geometric elements of the parabola.",
                ),
            ],
            final_answer_latex=elem_ans,
        )

        # Block 3: Directrix
        blocks_by_id["directrix_or_asymptotes"] = ConicQuestionBlock(
            question_id="directrix_or_asymptotes",
            title_km="បន្ទាត់ប្រាប់ទិស (D)",
            title_en="Directrix (D)",
            steps=[
                _step(
                    1,
                    rf"(D):\; {dir_axis} = {_tex(h if dir_axis == 'x' else k)} - ({_tex(p)}) = {_tex(dir_val)}",
                    connector_km="គេបាន",
                    explanation_km="បន្ទាត់ប្រាប់ទិសស្ថិតនៅចម្ងាយ |p| ផ្ទុយពីកំណុំធៀបនឹងកំពូល។",
                    explanation_en="The directrix sits at signed offset -p from the vertex.",
                ),
                _step(
                    2,
                    rf"\boxed{{(D):\; {dir_tex}}}",
                    connector_km="ដូច្នេះ",
                    explanation_km="សមីការបន្ទាត់ប្រាប់ទិស។",
                    explanation_en="Equation of the directrix.",
                ),
            ],
            final_answer_latex=f"(D):\\; {dir_tex}",
        )

        # Block 4: Eccentricity
        blocks_by_id["eccentricity"] = ConicQuestionBlock(
            question_id="eccentricity",
            title_km="អិចសង់ទ្រីស៊ីតេ e",
            title_en="Eccentricity e",
            steps=[
                _step(
                    1,
                    r"e = 1",
                    connector_km="តាមរូបមន្ត",
                    explanation_km="គ្រប់ប៉ារ៉ាបូលទាំងអស់មានអិចសង់ទ្រីស៊ីតេ e = 1 ជានិច្ច។",
                    explanation_en="By definition, every parabola has eccentricity e = 1.",
                ),
                _step(
                    2,
                    r"\boxed{e = 1}",
                    connector_km="ដូច្នេះ",
                    explanation_km="តម្លៃអិចសង់ទ្រីស៊ីតេនៃប៉ារ៉ាបូល។",
                    explanation_en="Eccentricity of the parabola.",
                ),
            ],
            final_answer_latex="e = 1",
        )

        p_float, a_float, b_float, c_float, e_float = pf, None, None, None, 1.0

    else:
        assert solved.a is not None and solved.b is not None and solved.c is not None
        a, b, c = solved.a, solved.b, solved.c
        e_val = sp.radsimp(sp.simplify(c / a))
        params.update(
            {
                "a": _tex(a),
                "b": _tex(b),
                "c": _tex(c),
                "eccentricity": _tex(e_val),
                "center": _pt_tex(h, k, "I"),
            }
        )

        center_pt = ConicGraphPoint(label="I", x=hf, y=kf, latex=_pt_tex(h, k, "I"), role="center")
        notable_pts.append(center_pt)

        if solved.orientation == "horizontal":
            v1 = (sp.radsimp(h - a), k)
            v2 = (sp.radsimp(h + a), k)
            f1 = (sp.radsimp(h - c), k)
            f2 = (sp.radsimp(h + c), k)
            cv1 = (h, sp.radsimp(k - b))
            cv2 = (h, sp.radsimp(k + b))
            sym_axis = "y"
            sym_val = k
            sym_tex = f"y = {_tex(k)}"
        else:
            v1 = (h, sp.radsimp(k - a))
            v2 = (h, sp.radsimp(k + a))
            f1 = (h, sp.radsimp(k - c))
            f2 = (h, sp.radsimp(k + c))
            cv1 = (sp.radsimp(h - b), k)
            cv2 = (sp.radsimp(h + b), k)
            sym_axis = "x"
            sym_val = h
            sym_tex = f"x = {_tex(h)}"

        v1_g = ConicGraphPoint(label="A_1", x=float(sp.N(v1[0], 12)), y=float(sp.N(v1[1], 12)), latex=_pt_tex(*v1, "A_1"), role="vertex")
        v2_g = ConicGraphPoint(label="A_2", x=float(sp.N(v2[0], 12)), y=float(sp.N(v2[1], 12)), latex=_pt_tex(*v2, "A_2"), role="vertex")
        f1_g = ConicGraphPoint(label="F_1", x=float(sp.N(f1[0], 12)), y=float(sp.N(f1[1], 12)), latex=_pt_tex(*f1, "F_1"), role="focus")
        f2_g = ConicGraphPoint(label="F_2", x=float(sp.N(f2[0], 12)), y=float(sp.N(f2[1], 12)), latex=_pt_tex(*f2, "F_2"), role="focus")
        vertices_g.extend([v1_g, v2_g])
        foci_g.extend([f1_g, f2_g])
        notable_pts.extend([v1_g, v2_g, f1_g, f2_g])

        if solved.conic_type == "ellipse":
            cv1_g = ConicGraphPoint(label="B_1", x=float(sp.N(cv1[0], 12)), y=float(sp.N(cv1[1], 12)), latex=_pt_tex(*cv1, "B_1"), role="co_vertex")
            cv2_g = ConicGraphPoint(label="B_2", x=float(sp.N(cv2[0], 12)), y=float(sp.N(cv2[1], 12)), latex=_pt_tex(*cv2, "B_2"), role="co_vertex")
            co_vertices_g.extend([cv1_g, cv2_g])
            notable_pts.extend([cv1_g, cv2_g])
            params["co_vertices"] = [cv1_g.latex, cv2_g.latex]

        axis_sym_g = ConicGraphLine(axis=sym_axis, value=float(sp.N(sym_val, 12)), latex=sym_tex)
        params["vertices"] = [v1_g.latex, v2_g.latex]
        params["foci"] = [f1_g.latex, f2_g.latex]
        params["axis_of_symmetry"] = sym_tex

        elem_ans = rf"I\left({_tex(h)},\; {_tex(k)}\right),\; {v1_g.latex},\; {v2_g.latex},\; {f1_g.latex},\; {f2_g.latex}"
        blocks_by_id["elements"] = ConicQuestionBlock(
            question_id="elements",
            title_km="ផ្ចិត កំពូល និងកំណុំ",
            title_en="Center, Vertices & Foci",
            steps=[
                _step(
                    1,
                    rf"I\left({_tex(h)},\; {_tex(k)}\right),\; a = {_tex(a)},\; b = {_tex(b)},\; c = {_tex(c)}",
                    connector_km="គេមាន",
                    explanation_km="ប្រើផ្ចិត (h, k) និងតម្លៃ a, b, c ។",
                    explanation_en="Use center (h, k) and exact parameters a, b, c.",
                ),
                _step(
                    2,
                    rf"{v1_g.latex},\; {v2_g.latex},\; {f1_g.latex},\; {f2_g.latex}",
                    connector_km="គេបាន",
                    explanation_km="គណនាកូអរដោនេកំពូល និងកំណុំតាមអ័ក្សធំ/អ័ក្សទទឹង។",
                    explanation_en="Compute vertices and foci along the principal axis.",
                ),
                _step(
                    3,
                    rf"\boxed{{{elem_ans}}}",
                    connector_km="ដូច្នេះ",
                    explanation_km="ធាតុសំខាន់ៗនៃកោនិក។",
                    explanation_en="Center, vertices, and foci.",
                ),
            ],
            final_answer_latex=elem_ans,
        )

        # Directrix (ellipse) or Asymptotes (hyperbola)
        if solved.conic_type == "hyperbola":
            m_pos = sp.radsimp(sp.simplify(b / a if solved.orientation == "horizontal" else a / b))
            eq1_tex, sl1, ic1 = _format_line_eq(m_pos, h, k)
            eq2_tex, sl2, ic2 = _format_line_eq(-m_pos, h, k)
            asymptotes_g.append(ConicGraphAsymptote(slope=sl1, intercept=ic1, latex=eq1_tex))
            asymptotes_g.append(ConicGraphAsymptote(slope=sl2, intercept=ic2, latex=eq2_tex))
            params["asymptotes"] = [eq1_tex, eq2_tex]
            asym_ans = rf"y - {_tex(k)} = \pm {_tex(m_pos)}\left(x - {_tex(h)}\right)" if (h != 0 or k != 0) else rf"y = \pm {_tex(m_pos)}x"
            blocks_by_id["directrix_or_asymptotes"] = ConicQuestionBlock(
                question_id="directrix_or_asymptotes",
                title_km="សមីការអាស៊ីមតូត",
                title_en="Asymptotes",
                steps=[
                    _step(
                        1,
                        rf"d_1:\; {eq1_tex},\;\; d_2:\; {eq2_tex}",
                        connector_km="គេបាន",
                        explanation_km="សរសេរសមីការអាស៊ីមតូតទាំងពីរកាត់តាមផ្ចិត I(h, k) ។",
                        explanation_en="Write both asymptotes passing through center I(h, k).",
                    ),
                    _step(
                        2,
                        rf"\boxed{{{asym_ans}}}",
                        connector_km="ដូច្នេះ",
                        explanation_km="សមីការអាស៊ីមតូតនៃអ៊ីពែបូល។",
                        explanation_en="Asymptote equations of the hyperbola.",
                    ),
                ],
                final_answer_latex=asym_ans,
            )
        else:
            # Ellipse directrices: x = h ± a^2/c (horizontal) or y = k ± a^2/c (vertical)
            d_offset = sp.radsimp(sp.simplify(a**2 / c))
            d_axis_e: Literal["x", "y"] = "x" if solved.orientation == "horizontal" else "y"
            base_c = h if d_axis_e == "x" else k
            d1_val = sp.radsimp(sp.simplify(base_c - d_offset))
            d2_val = sp.radsimp(sp.simplify(base_c + d_offset))
            dir_e_tex = rf"{d_axis_e} = {_tex(d1_val)},\; {d_axis_e} = {_tex(d2_val)}"
            params["directrices"] = [f"{d_axis_e} = {_tex(d1_val)}", f"{d_axis_e} = {_tex(d2_val)}"]
            blocks_by_id["directrix_or_asymptotes"] = ConicQuestionBlock(
                question_id="directrix_or_asymptotes",
                title_km="បន្ទាត់ប្រាប់ទិស",
                title_en="Directrices",
                steps=[
                    _step(
                        1,
                        rf"{d_axis_e} = {_tex(base_c)} \pm \frac{{a^2}}{{c}} = {_tex(base_c)} \pm {_tex(d_offset)}",
                        connector_km="គេបាន",
                        explanation_km="បន្ទាត់ប្រាប់ទិសនៃអេលីបមានចម្ងាយ a²/c ពីផ្ចិត។",
                        explanation_en="Ellipse directrices lie at distance a²/c from the center.",
                    ),
                    _step(
                        2,
                        rf"\boxed{{{dir_e_tex}}}",
                        connector_km="ដូច្នេះ",
                        explanation_km="សមីការបន្ទាត់ប្រាប់ទិសទាំងពីរ។",
                        explanation_en="Equations of the two directrices.",
                    ),
                ],
                final_answer_latex=dir_e_tex,
            )

        # Eccentricity block
        ecc_c_formula = (
            rf"c = \sqrt{{a^2 - b^2}} = \sqrt{{{_tex(sp.simplify(a**2))} - {_tex(sp.simplify(b**2))}}} = {_tex(c)}"
            if solved.conic_type == "ellipse"
            else rf"c = \sqrt{{a^2 + b^2}} = \sqrt{{{_tex(sp.simplify(a**2))} + {_tex(sp.simplify(b**2))}}} = {_tex(c)}"
        )
        ecc_range_note = r"(0 < e < 1)" if solved.conic_type == "ellipse" else r"(e > 1)"
        blocks_by_id["eccentricity"] = ConicQuestionBlock(
            question_id="eccentricity",
            title_km="អិចសង់ទ្រីស៊ីតេ e",
            title_en="Eccentricity e",
            steps=[
                _step(
                    1,
                    rf"a = {_tex(a)},\; b = {_tex(b)} \Rightarrow {ecc_c_formula}",
                    connector_km="គេមាន",
                    explanation_km="ប្រើតម្លៃពិតនៃ a និង b ដើម្បីកំណត់ c ។",
                    explanation_en="Use exact semi-axes a and b to compute focal distance c.",
                ),
                _step(
                    2,
                    rf"e = \frac{{c}}{{a}} = \frac{{{_tex(c)}}}{{{_tex(a)}}} = {_tex(e_val)} \;\; {ecc_range_note}",
                    connector_km="តាមរូបមន្ត",
                    explanation_km="គណនាអិចសង់ទ្រីស៊ីតេតាមរូបមន្ត e = c / a និងសម្រួលរ៉ាឌីកាល់។",
                    explanation_en="Compute eccentricity via e = c / a and simplify radicals.",
                ),
                _step(
                    3,
                    rf"\boxed{{e = {_tex(e_val)}}}",
                    connector_km="ដូច្នេះ",
                    explanation_km="តម្លៃអិចសង់ទ្រីស៊ីតេពិតប្រាកដ។",
                    explanation_en="Exact symbolic eccentricity value.",
                ),
            ],
            final_answer_latex=f"e = {_tex(e_val)}",
        )

        p_float = None
        a_float = float(sp.N(a, 12))
        b_float = float(sp.N(b, 12))
        c_float = float(sp.N(c, 12))
        e_float = float(sp.N(e_val, 12))

    # Unknown point queries block (if any)
    unk_block, unk_results, solved_extra_pts = _solve_unknown_point_queries(solved, unknown_queries)
    if unk_block is not None:
        blocks_by_id["unknown_points"] = unk_block
        params["unknown_points"] = unk_results

    # Axis intersections block (computed when requested or when requested_questions is None)
    axis_intersections_g: list[ConicGraphPoint] = []
    want_axis_intersections = (
        requested_questions is not None and "axis_intersections" in requested_questions
    )
    if want_axis_intersections:
        axis_block, axis_res, axis_pts_g = _solve_axis_intersections(solved)
        blocks_by_id["axis_intersections"] = axis_block
        params["axis_intersections"] = axis_res
        axis_intersections_g.extend(axis_pts_g)
        notable_pts.extend(axis_pts_g)

    # Tangent lines block (computed when tangent_spec is given or "tangent" is requested)
    tangents_g: list[ConicGraphTangent] = []
    tangent_contacts_g: list[ConicGraphPoint] = []
    want_tangent = (
        tangent_spec is not None
        or (requested_questions is not None and "tangent" in requested_questions)
    )
    if want_tangent:
        if tangent_spec is None:
            raise ConicInputError(
                "សូមបញ្ចូលលក្ខខណ្ឌបន្ទាត់ប៉ះ (ចំណុចប៉ះ ចំណុចខាងក្រៅ ឬបន្ទាត់ស្រប/កែង) ជាមុនសិន។",
                "Please provide tangent_spec (point or parallel/perpendicular line) for tangent lines.",
            )
        tan_block, tan_res, tan_lines_g, tan_contacts_g, tan_given_g = _solve_tangents(
            solved, tangent_spec
        )
        blocks_by_id["tangent"] = tan_block
        params["tangents"] = tan_res
        tangents_g.extend(tan_lines_g)
        tangent_contacts_g.extend(tan_contacts_g)
        notable_pts.extend(tan_contacts_g)
        notable_pts.extend(tan_given_g)

    # Add given passing points and solved unknown points to graph notable_points
    for lbl, gx, gy in solved.given_points:
        notable_pts.append(
            ConicGraphPoint(
                label=lbl,
                x=float(sp.N(gx, 12)),
                y=float(sp.N(gy, 12)),
                latex=_pt_tex(gx, gy, lbl),
                role="given",
            )
        )
    for lbl, sx, sy in solved_extra_pts:
        notable_pts.append(
            ConicGraphPoint(
                label=lbl,
                x=float(sp.N(sx, 12)),
                y=float(sp.N(sy, 12)),
                latex=_pt_tex(sx, sy, lbl),
                role="solved",
            )
        )

    # Compute suggested symmetric-padded SVG viewport bounds from all features
    xs = [pt.x for pt in notable_pts] + [hf]
    ys = [pt.y for pt in notable_pts] + [kf]
    if directrix_g is not None:
        if directrix_g.axis == "x":
            xs.append(directrix_g.value)
        else:
            ys.append(directrix_g.value)
    if solved.conic_type == "parabola" and p_float is not None:
        span = max(abs(p_float) * 3.5, 4.0)
        xs.extend([hf - span, hf + span])
        ys.extend([kf - span, kf + span])
    elif a_float is not None and b_float is not None and c_float is not None:
        span = max(a_float, b_float, c_float) * 1.8
        xs.extend([hf - span, hf + span])
        ys.extend([kf - span, kf + span])

    x_lo, x_hi = min(xs), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    pad_x = max((x_hi - x_lo) * 0.22, 2.0)
    pad_y = max((y_hi - y_lo) * 0.22, 2.0)
    viewport = ConicGraphViewport(
        x_min=round(x_lo - pad_x, 2),
        x_max=round(x_hi + pad_x, 2),
        y_min=round(y_lo - pad_y, 2),
        y_max=round(y_hi + pad_y, 2),
    )

    graph_payload = ConicGraphPayload(
        conic_type=solved.conic_type,
        orientation=solved.orientation,
        center=(hf, kf),
        p=p_float,
        a=a_float,
        b=b_float,
        c=c_float,
        eccentricity=e_float,
        vertices=vertices_g,
        co_vertices=co_vertices_g,
        foci=foci_g,
        directrix=directrix_g,
        axis_of_symmetry=axis_sym_g,
        asymptotes=asymptotes_g,
        axis_intersections=axis_intersections_g,
        tangents=tangents_g,
        tangent_contacts=tangent_contacts_g,
        notable_points=notable_pts,
        viewport=viewport,
    )

    # Filter output blocks to active/non-removed requested_questions IDs
    active_ids: list[ConicQuestionId] = (
        list(requested_questions)
        if requested_questions is not None and len(requested_questions) > 0
        else [qid for qid in ALL_CONIC_QUESTION_IDS if qid in blocks_by_id]
    )
    if tangent_spec is not None and "tangent" not in active_ids and requested_questions is None:
        active_ids.append("tangent")
    filtered_blocks = [blocks_by_id[qid] for qid in active_ids if qid in blocks_by_id]
    include_graph = requested_questions is None or len(requested_questions) == 0 or ("graph" in active_ids)

    return ConicSolveResponse(
        status="solved",
        conic_type=solved.conic_type,
        orientation=solved.orientation,
        verified=True,
        standard_equation_latex=solved.standard_latex,
        general_equation_latex=solved.general_latex,
        parameters=params,
        blocks=filtered_blocks,
        graph=graph_payload if include_graph else None,
    )


# ---------------------------------------------------------------------------
# Public Entry Points (`POST /api/conics/solve` & `POST /api/conics/construct`)
# ---------------------------------------------------------------------------

def solve_conics_request(request: ConicSolveRequest) -> ConicSolveResponse:
    """Solve a Grade 12 Conics request in Equation Mode or Conditions/Construct Mode with SymPy."""
    merged_queries: list[UnknownPointQuery] = list(request.unknown_point_queries)
    if request.conditions and request.conditions.unknown_point_queries:
        for q in request.conditions.unknown_point_queries:
            if q not in merged_queries:
                merged_queries.append(q)

    if request.input_mode == "equation":
        if not request.equation or not request.equation.strip():
            raise ConicInputError(
                "សូមបញ្ចូលសមីការកោនិកជាមុនសិន។",
                "Equation is required when input_mode is 'equation'.",
            )
        solved = _solve_from_equation(request.equation.strip(), request.conic_type)
        return _build_full_response(
            solved,
            merged_queries,
            request.requested_questions,
            tangent_spec=request.tangent_spec,
        )

    # Conditions / Construct Mode
    if request.conditions is None:
        raise ConicInputError(
            "សូមបញ្ចូលទិន្នន័យលក្ខខណ្ឌនៃកោនិក។",
            "Conditions object is required when input_mode is 'conditions' or 'construct'.",
        )
    ctype = request.conic_type
    if ctype is None:
        # Infer parabola if directrix or p is provided; hyperbola if asymptote/distance_diff provided
        if request.conditions.directrix is not None or request.conditions.p is not None:
            ctype = "parabola"
        elif (
            request.conditions.asymptote_slope is not None
            or request.conditions.asymptote_equation is not None
            or request.conditions.asymptote_equations is not None
            or request.conditions.distance_diff is not None
        ):
            ctype = "hyperbola"
        elif request.conditions.distance_sum is not None:
            ctype = "ellipse"
        else:
            raise ConicInputError(
                "សូមជ្រើសរើសប្រភេទកោនិក (ប៉ារ៉ាបូល អេលីប ឬអ៊ីពែបូល)។",
                "conic_type ('parabola', 'ellipse', or 'hyperbola') is required in conditions mode.",
            )

    if ctype == "parabola":
        solved = _derive_parabola_from_conditions(request.conditions)
    else:
        solved = _derive_central_conic_from_conditions(ctype, request.conditions)

    return _build_full_response(
        solved,
        merged_queries,
        request.requested_questions,
        tangent_spec=request.tangent_spec,
    )


def construct_conic_request(request: ConicConstructRequest) -> ConicSolveResponse:
    """Dedicated SymPy-verified inverse conic builder (`POST /api/conics/construct`)."""
    solve_req = ConicSolveRequest(
        conic_type=request.conic_type,
        input_mode="construct",
        conditions=request.conditions,
        tangent_spec=request.tangent_spec,
        unknown_point_queries=request.unknown_point_queries,
        requested_questions=request.requested_questions,
    )
    return solve_conics_request(solve_req)
