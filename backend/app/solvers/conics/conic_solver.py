"""
Conic Sections Solver — KhmerMath (Batch 5A — MoEYS Grade 12 & BacII)

Handles axis-aligned (no `xy` rotation term) Grade 12 conic sections in both
standard canonical form and general expanded form via completing the square:
  1. Parabola  (`ប៉ារ៉ាបូល`): (y - k)^2 = 4p(x - h) and (x - h)^2 = 4p(y - k)
  2. Ellipse   (`អេលីប`):     (x - h)^2/a^2 + (y - k)^2/b^2 = 1 (horizontal / vertical)
  3. Hyperbola (`អ៊ីពែបូល`):  (x - h)^2/a^2 - (y - k)^2/b^2 = 1 and (y - k)^2/a^2 - (x - h)^2/b^2 = 1
  4. Circle    (`រង្វង់`):   (x - h)^2 + (y - k)^2 = R^2

Security & Exactness:
  - Uses controlled token-whitelisted LaTeX parsing (never raw `eval()` or unsafe `sympify()`).
  - Exact SymPy rational/radical arithmetic throughout (no floats).
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.core.models import SolutionStep
from app.core.parser import _extract_braced_group, _preprocess_latex, _replace_fracs, _replace_sqrt
from app.solvers.base import ConicDraft
from app.templates import khmer_phrases as kp


_X = sp.Symbol("x", real=True)
_Y = sp.Symbol("y", real=True)

_FORBIDDEN_CONIC_RE = re.compile(
    r"\\(lim|int|sum|prod|vec|overrightarrow|sin|cos|tan|cot|sec|csc|ln|log|exp|begin|end|le|ge|leq|geq|prime|bar|overline|binom)(?![a-zA-Z])"
    r"|[<>,'`;]"
    r"|\\\\",
)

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

_ALLOWED_CONIC_COMMANDS = {
    "frac",
    "sqrt",
    "pi",
    "cdot",
    "times",
    "div",
}


@dataclass(frozen=True)
class ParsedConic:
    """Structured representation of a parsed axis-aligned degree-2 equation in (x, y)."""

    x_var: sp.Symbol
    y_var: sp.Symbol
    lhs: sp.Expr
    rhs: sp.Expr
    poly_expr: sp.Expr  # sp.expand(lhs - rhs)
    A: sp.Expr  # coeff of x^2
    C: sp.Expr  # coeff of y^2
    D: sp.Expr  # coeff of x
    E: sp.Expr  # coeff of y
    F: sp.Expr  # constant term
    raw_latex: str


@dataclass(frozen=True)
class ConicRejection:
    """Specific degenerate/empty conic rejection carrying bilingual Khmer/EN explanation."""

    reason_km: str
    reason_en: str


def _convert_decimals_to_rationals(expr_str: str) -> str:
    """Replace decimal numbers like `1.5` with exact `Rational('1.5')` calls."""
    return re.sub(
        r"(?<![a-zA-Z0-9_])(\d+\.\d+)(?![a-zA-Z0-9_])",
        r"Rational('\1')",
        expr_str,
    )


def _safe_parse_conic_side(fragment: str) -> Optional[sp.Expr]:
    """
    Safely parse one side of a conic equation into an exact SymPy expression in (x, y).
    Strictly whitelists LaTeX commands and characters — never calls raw `eval()` or `sympify()`.
    """
    cleaned = _preprocess_latex(fragment)
    if not cleaned:
        return None
    if "__" in cleaned or len(cleaned) > 300:
        return None

    # Validate every LaTeX backslash command is in our strict whitelist
    for cmd in re.findall(r"\\([a-zA-Z]+)", cleaned):
        if cmd not in _ALLOWED_CONIC_COMMANDS:
            return None

    try:
        py_expr = _replace_fracs(cleaned)
        py_expr = _replace_sqrt(py_expr)
    except ValueError:
        return None

    py_expr = py_expr.replace(r"\pi", "pi")
    py_expr = py_expr.replace("{", "(").replace("}", ")")
    py_expr = _convert_decimals_to_rationals(py_expr)

    # Reject any unexpected characters (quotes allowed only from Rational('...'))
    stripped_rationals = re.sub(r"Rational\('\d+\.\d+'\)", "1", py_expr)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", stripped_rationals):
        return None

    # Validate every identifier token is strictly whitelisted
    for ident in re.findall(r"[a-zA-Z_]+", stripped_rationals):
        if ident not in {"x", "y", "sqrt", "pi"}:
            return None

    try:
        expr = parse_expr(
            py_expr,
            local_dict={"x": _X, "y": _Y, "sqrt": sp.sqrt, "pi": sp.pi},
            global_dict=_SAFE_GLOBAL_DICT,
            transformations=_SAFE_PARSE_TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception:
        return None

    if not isinstance(expr, sp.Expr):
        return None
    if expr.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
        return None
    return sp.nsimplify(expr, rational=False) if expr.has(sp.Float) else expr


def _has_disallowed_symbols_raw(cleaned: str) -> bool:
    """Fast pre-check rejecting complex `i`, `z`, `e^`, or non-conic identifiers."""
    # Remove whitelisted LaTeX commands before scanning bare variable letters
    no_cmds = re.sub(r"\\(frac|sqrt|pi|cdot|times|div)(?![a-zA-Z])", " ", cleaned)
    if re.search(r"(?<![a-zA-Z])[izetn](?![a-zA-Z])", no_cmds):
        return True
    if not re.search(r"(?<![a-zA-Z])x(?![a-zA-Z])", no_cmds):
        return True
    if not re.search(r"(?<![a-zA-Z])y(?![a-zA-Z])", no_cmds):
        return True
    return False


def parse_conic_latex(latex: str) -> Optional[ParsedConic]:
    """
    Parse an axis-aligned degree-2 equation in `x` and `y` (`B == 0`).
    Returns `None` if not a valid axis-aligned conic equation.
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned or cleaned.count("=") != 1:
        return None
    if _FORBIDDEN_CONIC_RE.search(cleaned):
        return None
    if _has_disallowed_symbols_raw(cleaned):
        return None

    lhs_str, rhs_str = cleaned.split("=", 1)
    lhs = _safe_parse_conic_side(lhs_str)
    rhs = _safe_parse_conic_side(rhs_str)
    if lhs is None or rhs is None:
        return None

    diff = sp.expand(lhs - rhs)
    if diff.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
        return None
    if _X not in diff.free_symbols or _Y not in diff.free_symbols:
        return None
    if not diff.free_symbols.issubset({_X, _Y}):
        return None

    try:
        poly = sp.Poly(diff, _X, _Y)
    except Exception:
        return None

    if poly.total_degree() != 2:
        return None

    # Reject rotated conics (non-zero xy cross term)
    B = sp.simplify(poly.coeff_monomial(_X * _Y))
    if B != 0:
        return None

    A = sp.simplify(poly.coeff_monomial(_X**2))
    C = sp.simplify(poly.coeff_monomial(_Y**2))
    D = sp.simplify(poly.coeff_monomial(_X))
    E = sp.simplify(poly.coeff_monomial(_Y))
    F = sp.simplify(poly.coeff_monomial(1))

    if A == 0 and C == 0:
        return None

    # For parabolas (A == 0 or C == 0), the linear partner variable must be non-zero
    if A == 0 and D == 0:
        return None
    if C == 0 and E == 0:
        return None

    # Ensure all coefficients are real finite exact values
    for coeff in (A, C, D, E, F):
        if coeff.has(sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan):
            return None

    return ParsedConic(
        x_var=_X,
        y_var=_Y,
        lhs=lhs,
        rhs=rhs,
        poly_expr=diff,
        A=A,
        C=C,
        D=D,
        E=E,
        F=F,
        raw_latex=latex.strip(),
    )


def is_conic_latex(latex: str) -> bool:
    """Router guard: return True strictly for valid axis-aligned conic equations in (x, y)."""
    return parse_conic_latex(latex) is not None


# ---------------------------------------------------------------------------
# LaTeX formatting helpers for clean MoEYS `អត្រាកំណែ` output
# ---------------------------------------------------------------------------

def _tex(expr: sp.Expr) -> str:
    return sp.latex(sp.simplify(expr))


def _shifted_var(var_name: str, offset: sp.Expr) -> str:
    """Format `x - h` cleanly: `x`, `x - 2`, or `x + 1`."""
    off = sp.simplify(offset)
    if off == 0:
        return var_name
    if off.is_real and off < 0:
        return f"{var_name} + {_tex(-off)}"
    return f"{var_name} - {_tex(off)}"


def _shifted_sq(var_name: str, offset: sp.Expr) -> str:
    """Format `(x - h)^2` cleanly: `x^2` if h = 0, else `(x - h)^2`."""
    off = sp.simplify(offset)
    if off == 0:
        return f"{var_name}^{{2}}"
    return f"\\left({_shifted_var(var_name, off)}\\right)^{{2}}"


def _shifted_lin(var_name: str, offset: sp.Expr) -> str:
    """Format `(x - h)` cleanly: `x` if h = 0, else `(x - h)`."""
    off = sp.simplify(offset)
    if off == 0:
        return var_name
    return f"\\left({_shifted_var(var_name, off)}\\right)"


def _point_tex(label: str, px: sp.Expr, py: sp.Expr) -> str:
    """Format a 2D point like `I(2,\\; -1)` or `F\\left(\\frac{1}{2},\\; 0\\right)`."""
    sx = _tex(px)
    sy = _tex(py)
    if r"\frac" in sx or r"\frac" in sy:
        return f"{label}\\left({sx},\\; {sy}\\right)"
    return f"{label}({sx},\\; {sy})"


def _coeff_group_tex(coeff: sp.Expr, var_name: str, lin_coeff: sp.Expr, is_first: bool) -> str:
    """Format grouped quadratic+linear term `A(x^2 + (D/A)x)` or `x^2 - 4x`."""
    c = sp.simplify(coeff)
    inner_lin = sp.simplify(lin_coeff / c)
    if inner_lin == 0:
        inner = f"{var_name}^{{2}}"
    elif inner_lin == 1:
        inner = f"{var_name}^{{2}} + {var_name}"
    elif inner_lin == -1:
        inner = f"{var_name}^{{2}} - {var_name}"
    elif inner_lin.is_real and inner_lin < 0:
        inner = f"{var_name}^{{2}} - {_tex(-inner_lin)}{var_name}"
    else:
        inner = f"{var_name}^{{2}} + {_tex(inner_lin)}{var_name}"

    if c == 1:
        core = f"({inner})" if inner_lin != 0 else inner
        return core if is_first else f"+ {core}"
    if c == -1:
        core = f"({inner})" if inner_lin != 0 else inner
        return f"-{core}" if is_first else f"- {core}"
    if c.is_real and c < 0:
        return f"-{_tex(-c)}({inner})" if is_first else f"- {_tex(-c)}({inner})"
    return f"{_tex(c)}({inner})" if is_first else f"+ {_tex(c)}({inner})"


def _completed_bracket_tex(coeff: sp.Expr, var_name: str, offset: sp.Expr, is_first: bool) -> str:
    """Format `A[(x - h)^2 - h^2]` cleanly."""
    c = sp.simplify(coeff)
    off = sp.simplify(offset)
    sq_str = _shifted_sq(var_name, off)
    if off == 0:
        inner = sq_str
        wrapped = inner
    else:
        h2 = sp.simplify(off**2)
        inner = f"{sq_str} - {_tex(h2)}"
        wrapped = f"\\left[{inner}\\right]" if c != 1 and c != -1 else f"\\left({inner}\\right)"

    if c == 1:
        return inner if is_first else f"+ {inner}"
    if c == -1:
        return f"-{wrapped}" if is_first else f"- {wrapped}"
    if c.is_real and c < 0:
        return f"-{_tex(-c)}{wrapped}" if is_first else f"- {_tex(-c)}{wrapped}"
    return f"{_tex(c)}{wrapped}" if is_first else f"+ {_tex(c)}{wrapped}"


def _scaled_sq_tex(coeff: sp.Expr, var_name: str, offset: sp.Expr, is_first: bool) -> str:
    """Format `A(x - h)^2` cleanly."""
    c = sp.simplify(coeff)
    sq_str = _shifted_sq(var_name, offset)
    if c == 1:
        return sq_str if is_first else f"+ {sq_str}"
    if c == -1:
        return f"-{sq_str}" if is_first else f"- {sq_str}"
    if c.is_real and c < 0:
        return f"-{_tex(-c)}{sq_str}" if is_first else f"- {_tex(-c)}{sq_str}"
    return f"{_tex(c)}{sq_str}" if is_first else f"+ {_tex(c)}{sq_str}"


def _frac_sq_tex(var_name: str, offset: sp.Expr, denom: sp.Expr) -> str:
    """Format `\\frac{(x - h)^2}{a^2}` (or `(x - h)^2` if denom == 1)."""
    d = sp.simplify(denom)
    sq = _shifted_sq(var_name, offset)
    if d == 1:
        return sq
    return f"\\frac{{{sq}}}{{{_tex(d)}}}"


def _is_already_standard(parsed: ParsedConic, kind: str) -> bool:
    """Heuristic check for whether the input equation is already written in standard form."""
    cleaned = _preprocess_latex(parsed.raw_latex)
    if kind == "parabola":
        # e.g. y^2 = 8x, (y-2)^2 = 8(x-1), x^2 = -12y
        lhs_s, rhs_s = cleaned.split("=", 1)
        lhs_has_x = "x" in lhs_s
        lhs_has_y = "y" in lhs_s
        rhs_has_x = "x" in rhs_s
        rhs_has_y = "y" in rhs_s
        return (lhs_has_y and not lhs_has_x and rhs_has_x and not rhs_has_y) or (
            lhs_has_x and not lhs_has_y and rhs_has_y and not rhs_has_x
        )
    if kind in ("ellipse", "hyperbola"):
        _, rhs_s = cleaned.split("=", 1)
        if rhs_s.strip() == "1" and parsed.D == 0 and parsed.E == 0:
            return True
        if rhs_s.strip() == "1" and (r"\frac" in cleaned):
            return True
        return False
    if kind == "circle":
        lhs_s, rhs_s = cleaned.split("=", 1)
        if "x" not in rhs_s and "y" not in rhs_s and rhs_s.strip() != "0":
            # Check no stray linear x or y outside parentheses (e.g. (x-h)^2 + (y-k)^2 = R^2)
            if parsed.D == 0 and parsed.E == 0:
                return True
            if "(" in lhs_s and "^" in lhs_s:
                return True
    return False


class ConicSolver:
    """Pure MoEYS Grade 12 Conic Sections solver (`អត្រាកំណែ` style)."""

    def try_solve(self, parsed: ParsedConic) -> ConicDraft | ConicRejection | None:
        A, C, D, E, F = parsed.A, parsed.C, parsed.D, parsed.E, parsed.F

        if A == 0 or C == 0:
            return self._solve_parabola(parsed)

        if sp.simplify(A - C) == 0:
            return self._solve_circle(parsed)

        prod = sp.simplify(A * C)
        if prod.is_real and prod > 0:
            return self._solve_ellipse(parsed)
        if prod.is_real and prod < 0:
            return self._solve_hyperbola(parsed)

        return None

    # ------------------------------------------------------------------
    # 1. PARABOLA (`ប៉ារ៉ាបូល`)
    # ------------------------------------------------------------------
    def _solve_parabola(self, parsed: ParsedConic) -> ConicDraft | None:
        A, C, D, E, F = parsed.A, parsed.C, parsed.D, parsed.E, parsed.F
        x, y = parsed.x_var, parsed.y_var
        steps: list[SolutionStep] = []
        step_num = 1

        is_horizontal = A == 0  # C y^2 + D x + E y + F = 0

        if is_horizontal:
            k = sp.simplify(-E / (2 * C))
            four_p = sp.simplify(-D / C)
            p = sp.simplify(four_p / 4)
            h = sp.simplify((C * k**2 - F) / D)
            canon_poly = sp.expand((y - k) ** 2 - 4 * p * (x - h))
            canon_tex = f"{_shifted_sq('y', k)} = {_tex(four_p)}{_shifted_lin('x', h)}"
            focus = (sp.simplify(h + p), k)
            dir_axis = "x"
            dir_val = sp.simplify(h - p)
            axis_tex = f"y = {_tex(k)}"
            dir_tex = f"D:\\; x = {_tex(dir_val)}"
        else:
            h = sp.simplify(-D / (2 * A))
            four_p = sp.simplify(-E / A)
            p = sp.simplify(four_p / 4)
            k = sp.simplify((A * h**2 - F) / E)
            canon_poly = sp.expand((x - h) ** 2 - 4 * p * (y - k))
            canon_tex = f"{_shifted_sq('x', h)} = {_tex(four_p)}{_shifted_lin('y', k)}"
            focus = (h, sp.simplify(k + p))
            dir_axis = "y"
            dir_val = sp.simplify(k - p)
            axis_tex = f"x = {_tex(h)}"
            dir_tex = f"D:\\; y = {_tex(dir_val)}"

        if p == 0:
            return None

        exp_km, exp_en = kp.conic_given_explanation("ប៉ារ៉ាបូល", "parabola")
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេមាន",
                formal_latex=parsed.raw_latex,
                explanation_km=exp_km,
                explanation_en=exp_en,
            )
        )
        step_num += 1

        if not _is_already_standard(parsed, "parabola"):
            cs_km, cs_en = kp.conic_group_complete_square_explanation()
            if is_horizontal:
                # Isolate y^2 + (E/C)y = (-D/C)x - F/C
                rhs_lin = sp.simplify((-D / C) * x - F / C)
                lhs_grp = _coeff_group_tex(sp.Integer(1), "y", sp.simplify(E / C), True)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        connector_km="គេបាន",
                        formal_latex=f"{lhs_grp} = {_tex(rhs_lin)}",
                        inline_note_km="បំពេញជាការ៉េ",
                        inline_note_en="complete the square",
                        explanation_km=cs_km,
                        explanation_en=cs_en,
                    )
                )
                step_num += 1
                if k != 0:
                    steps.append(
                        SolutionStep(
                            step_number=step_num,
                            is_continuation=True,
                            formal_latex=f"\\Rightarrow {_shifted_sq('y', k)} - {_tex(sp.simplify(k**2))} = {_tex(rhs_lin)}",
                            explanation_km=cs_km,
                            explanation_en=cs_en,
                        )
                    )
                    step_num += 1
            else:
                rhs_lin = sp.simplify((-E / A) * y - F / A)
                lhs_grp = _coeff_group_tex(sp.Integer(1), "x", sp.simplify(D / A), True)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        connector_km="គេបាន",
                        formal_latex=f"{lhs_grp} = {_tex(rhs_lin)}",
                        inline_note_km="បំពេញជាការ៉េ",
                        inline_note_en="complete the square",
                        explanation_km=cs_km,
                        explanation_en=cs_en,
                    )
                )
                step_num += 1
                if h != 0:
                    steps.append(
                        SolutionStep(
                            step_number=step_num,
                            is_continuation=True,
                            formal_latex=f"\\Rightarrow {_shifted_sq('x', h)} - {_tex(sp.simplify(h**2))} = {_tex(rhs_lin)}",
                            explanation_km=cs_km,
                            explanation_en=cs_en,
                        )
                    )
                    step_num += 1

            sf_km, sf_en = kp.conic_standard_form_explanation("ប៉ារ៉ាបូល", "parabola")
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="នោះ",
                    formal_latex=canon_tex,
                    inline_note_km="ទម្រង់ស្តង់ដាប៉ារ៉ាបូល",
                    inline_note_en="standard parabola form",
                    explanation_km=sf_km,
                    explanation_en=sf_en,
                )
            )
            step_num += 1

        param_km, param_en = kp.conic_parabola_params_explanation(is_horizontal)
        vertex_tex = _point_tex("S", h, k)
        focus_tex = _point_tex("F", focus[0], focus[1])

        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេបាន",
                formal_latex=f"{vertex_tex},\\; 4p = {_tex(four_p)} \\Rightarrow p = {_tex(p)}",
                explanation_km=param_km,
                explanation_en=param_en,
            )
        )
        step_num += 1

        final_latex = (
            f"{canon_tex};\\; {vertex_tex},\\; p = {_tex(p)},\\; "
            f"{focus_tex},\\; {dir_tex},\\; \\text{{អ័ក្សឆ្លុះ: }}\\; {axis_tex}"
        )
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=f"{vertex_tex},\\; {focus_tex},\\; {dir_tex},\\; \\text{{អ័ក្សឆ្លុះ: }}\\; {axis_tex}",
                explanation_km=param_km,
                explanation_en=param_en,
            )
        )

        return ConicDraft(
            steps=steps,
            conic_type="parabola",
            orientation="horizontal" if is_horizontal else "vertical",
            original_poly=parsed.poly_expr,
            canonical_poly=canon_poly,
            x_symbol=x,
            y_symbol=y,
            center_or_vertex=(h, k),
            vertices=[(h, k)],
            foci=[focus],
            p_val=p,
            directrix_axis=dir_axis,
            directrix_val=dir_val,
            final_answer_latex=final_latex,
        )

    # ------------------------------------------------------------------
    # 2. CIRCLE (`រង្វង់`)
    # ------------------------------------------------------------------
    def _solve_circle(self, parsed: ParsedConic) -> ConicDraft | ConicRejection:
        A, D, E, F = parsed.A, parsed.D, parsed.E, parsed.F
        x, y = parsed.x_var, parsed.y_var

        d_n = sp.simplify(D / A)
        e_n = sp.simplify(E / A)
        f_n = sp.simplify(F / A)
        h = sp.simplify(-d_n / 2)
        k = sp.simplify(-e_n / 2)
        r_sq = sp.simplify(h**2 + k**2 - f_n)

        if not r_sq.is_real or r_sq <= 0:
            return ConicRejection(
                reason_km=kp.UNSUPPORTED_CONIC_CIRCLE_EMPTY_KM,
                reason_en=kp.UNSUPPORTED_CONIC_CIRCLE_EMPTY_EN,
            )

        radius = sp.simplify(sp.sqrt(r_sq))
        canon_poly = sp.expand((x - h) ** 2 + (y - k) ** 2 - r_sq)
        canon_tex = f"{_shifted_sq('x', h)} + {_shifted_sq('y', k)} = {_tex(r_sq)}"

        steps: list[SolutionStep] = []
        step_num = 1
        g_km, g_en = kp.conic_given_explanation("រង្វង់", "circle")
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេមាន",
                formal_latex=parsed.raw_latex,
                explanation_km=g_km,
                explanation_en=g_en,
            )
        )
        step_num += 1

        if not _is_already_standard(parsed, "circle"):
            cs_km, cs_en = kp.conic_group_complete_square_explanation()
            grp_x = _coeff_group_tex(sp.Integer(1), "x", d_n, True)
            grp_y = _coeff_group_tex(sp.Integer(1), "y", e_n, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="គេបាន",
                    formal_latex=f"{grp_x} {grp_y} = {_tex(-f_n)}",
                    inline_note_km="បំពេញជាការ៉េ",
                    inline_note_en="complete the square",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            cb_x = _completed_bracket_tex(sp.Integer(1), "x", h, True)
            cb_y = _completed_bracket_tex(sp.Integer(1), "y", k, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    is_continuation=True,
                    formal_latex=f"\\Rightarrow {cb_x} {cb_y} = {_tex(-f_n)}",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            sf_km, sf_en = kp.conic_standard_form_explanation("រង្វង់", "circle")
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="នោះ",
                    formal_latex=canon_tex,
                    inline_note_km="ទម្រង់ស្តង់ដារង្វង់",
                    inline_note_en="standard circle form",
                    explanation_km=sf_km,
                    explanation_en=sf_en,
                )
            )
            step_num += 1

        cp_km, cp_en = kp.conic_circle_params_explanation()
        center_tex = _point_tex("I", h, k)
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=f"{center_tex},\\; R = \\sqrt{{{_tex(r_sq)}}} = {_tex(radius)}"
                if _tex(radius) != f"\\sqrt{{{_tex(r_sq)}}}"
                else f"{center_tex},\\; R = {_tex(radius)}",
                explanation_km=cp_km,
                explanation_en=cp_en,
            )
        )

        final_latex = f"{canon_tex};\\; {center_tex},\\; R = {_tex(radius)}"
        return ConicDraft(
            steps=steps,
            conic_type="circle",
            orientation="none",
            original_poly=parsed.poly_expr,
            canonical_poly=canon_poly,
            x_symbol=x,
            y_symbol=y,
            center_or_vertex=(h, k),
            vertices=[(sp.simplify(h + radius), k), (sp.simplify(h - radius), k)],
            foci=[(h, k)],
            radius_val=radius,
            final_answer_latex=final_latex,
        )

    # ------------------------------------------------------------------
    # 3. ELLIPSE (`អេលីប`)
    # ------------------------------------------------------------------
    def _solve_ellipse(self, parsed: ParsedConic) -> ConicDraft | ConicRejection:
        A, C, D, E, F = parsed.A, parsed.C, parsed.D, parsed.E, parsed.F
        x, y = parsed.x_var, parsed.y_var

        # Normalize so A > 0 and C > 0
        if A.is_real and A < 0:
            A, C, D, E, F = -A, -C, -D, -E, -F

        h = sp.simplify(-D / (2 * A))
        k = sp.simplify(-E / (2 * C))
        rhs_val = sp.simplify(A * h**2 + C * k**2 - F)

        if not rhs_val.is_real or rhs_val <= 0:
            return ConicRejection(
                reason_km=kp.UNSUPPORTED_CONIC_ELLIPSE_EMPTY_KM,
                reason_en=kp.UNSUPPORTED_CONIC_ELLIPSE_EMPTY_EN,
            )

        denom_x = sp.simplify(rhs_val / A)
        denom_y = sp.simplify(rhs_val / C)
        is_horizontal = bool(denom_x > denom_y)

        a_sq = denom_x if is_horizontal else denom_y
        b_sq = denom_y if is_horizontal else denom_x
        a_val = sp.simplify(sp.sqrt(a_sq))
        b_val = sp.simplify(sp.sqrt(b_sq))
        c_sq = sp.simplify(a_sq - b_sq)
        c_val = sp.simplify(sp.sqrt(c_sq))
        ecc = sp.simplify(c_val / a_val)

        canon_poly = sp.expand((x - h) ** 2 / denom_x + (y - k) ** 2 / denom_y - 1)
        canon_tex = f"{_frac_sq_tex('x', h, denom_x)} + {_frac_sq_tex('y', k, denom_y)} = 1"

        if is_horizontal:
            maj_v = [(sp.simplify(h - a_val), k), (sp.simplify(h + a_val), k)]
            min_v = [(h, sp.simplify(k - b_val)), (h, sp.simplify(k + b_val))]
            foci = [(sp.simplify(h - c_val), k), (sp.simplify(h + c_val), k)]
        else:
            maj_v = [(h, sp.simplify(k - a_val)), (h, sp.simplify(k + a_val))]
            min_v = [(sp.simplify(h - b_val), k), (sp.simplify(h + b_val), k)]
            foci = [(h, sp.simplify(k - c_val)), (h, sp.simplify(k + c_val))]

        steps: list[SolutionStep] = []
        step_num = 1
        g_km, g_en = kp.conic_given_explanation("អេលីប", "ellipse")
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេមាន",
                formal_latex=parsed.raw_latex,
                explanation_km=g_km,
                explanation_en=g_en,
            )
        )
        step_num += 1

        if not _is_already_standard(parsed, "ellipse"):
            cs_km, cs_en = kp.conic_group_complete_square_explanation()
            grp_x = _coeff_group_tex(A, "x", D, True)
            grp_y = _coeff_group_tex(C, "y", E, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="គេបាន",
                    formal_latex=f"{grp_x} {grp_y} = {_tex(-F)}",
                    inline_note_km="បំពេញជាការ៉េ",
                    inline_note_en="complete the square",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            if h != 0 or k != 0:
                cb_x = _completed_bracket_tex(A, "x", h, True)
                cb_y = _completed_bracket_tex(C, "y", k, False)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        is_continuation=True,
                        formal_latex=f"\\Rightarrow {cb_x} {cb_y} = {_tex(-F)}",
                        explanation_km=cs_km,
                        explanation_en=cs_en,
                    )
                )
                step_num += 1

            sc_x = _scaled_sq_tex(A, "x", h, True)
            sc_y = _scaled_sq_tex(C, "y", k, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    is_continuation=True,
                    formal_latex=f"\\Rightarrow {sc_x} {sc_y} = {_tex(rhs_val)}",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            sf_km, sf_en = kp.conic_standard_form_explanation("អេលីប", "ellipse")
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="នោះ",
                    formal_latex=canon_tex,
                    inline_note_km="ទម្រង់ស្តង់ដាអេលីប",
                    inline_note_en="standard ellipse form",
                    explanation_km=sf_km,
                    explanation_en=sf_en,
                )
            )
            step_num += 1

        ep_km, ep_en = kp.conic_ellipse_params_explanation(is_horizontal)
        center_tex = _point_tex("I", h, k)
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេបាន",
                formal_latex=(
                    f"{center_tex},\\; a = {_tex(a_val)},\\; b = {_tex(b_val)},\\; "
                    f"c = \\sqrt{{a^2 - b^2}} = {_tex(c_val)},\\; e = \\frac{{c}}{{a}} = {_tex(ecc)}"
                ),
                inline_note_km="អ័ក្សធំស្រប Ox" if is_horizontal else "អ័ក្សធំស្រប Oy",
                inline_note_en="horizontal major axis" if is_horizontal else "vertical major axis",
                explanation_km=ep_km,
                explanation_en=ep_en,
            )
        )
        step_num += 1

        v_tex = (
            f"{_point_tex('A_1', *maj_v[0])},\\; {_point_tex('A_2', *maj_v[1])},\\; "
            f"{_point_tex('B_1', *min_v[0])},\\; {_point_tex('B_2', *min_v[1])}"
        )
        f_tex = f"{_point_tex('F_1', *foci[0])},\\; {_point_tex('F_2', *foci[1])}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=f"{center_tex},\\; {v_tex},\\; {f_tex},\\; e = {_tex(ecc)}",
                explanation_km=ep_km,
                explanation_en=ep_en,
            )
        )

        final_latex = f"{canon_tex};\\; {center_tex},\\; {v_tex},\\; {f_tex},\\; e = {_tex(ecc)}"
        return ConicDraft(
            steps=steps,
            conic_type="ellipse",
            orientation="horizontal" if is_horizontal else "vertical",
            original_poly=parsed.poly_expr,
            canonical_poly=canon_poly,
            x_symbol=x,
            y_symbol=y,
            center_or_vertex=(h, k),
            vertices=maj_v + min_v,
            foci=foci,
            a_val=a_val,
            b_val=b_val,
            c_val=c_val,
            eccentricity=ecc,
            final_answer_latex=final_latex,
        )

    # ------------------------------------------------------------------
    # 4. HYPERBOLA (`អ៊ីពែបូល`)
    # ------------------------------------------------------------------
    def _solve_hyperbola(self, parsed: ParsedConic) -> ConicDraft | ConicRejection:
        A, C, D, E, F = parsed.A, parsed.C, parsed.D, parsed.E, parsed.F
        x, y = parsed.x_var, parsed.y_var

        h = sp.simplify(-D / (2 * A))
        k = sp.simplify(-E / (2 * C))
        rhs_val = sp.simplify(A * h**2 + C * k**2 - F)

        if rhs_val == 0:
            return ConicRejection(
                reason_km=kp.UNSUPPORTED_CONIC_HYPERBOLA_DEGEN_KM,
                reason_en=kp.UNSUPPORTED_CONIC_HYPERBOLA_DEGEN_EN,
            )

        q_x = sp.simplify(A / rhs_val)
        q_y = sp.simplify(C / rhs_val)
        is_horizontal = bool(q_x > 0)

        if is_horizontal:
            a_sq = sp.simplify(1 / q_x)
            b_sq = sp.simplify(-1 / q_y)
            canon_poly = sp.expand((x - h) ** 2 / a_sq - (y - k) ** 2 / b_sq - 1)
            canon_tex = f"{_frac_sq_tex('x', h, a_sq)} - {_frac_sq_tex('y', k, b_sq)} = 1"
        else:
            a_sq = sp.simplify(1 / q_y)
            b_sq = sp.simplify(-1 / q_x)
            canon_poly = sp.expand((y - k) ** 2 / a_sq - (x - h) ** 2 / b_sq - 1)
            canon_tex = f"{_frac_sq_tex('y', k, a_sq)} - {_frac_sq_tex('x', h, b_sq)} = 1"

        a_val = sp.simplify(sp.sqrt(a_sq))
        b_val = sp.simplify(sp.sqrt(b_sq))
        c_val = sp.simplify(sp.sqrt(a_sq + b_sq))
        ecc = sp.simplify(c_val / a_val)

        if is_horizontal:
            verts = [(sp.simplify(h - a_val), k), (sp.simplify(h + a_val), k)]
            foci = [(sp.simplify(h - c_val), k), (sp.simplify(h + c_val), k)]
            slope = sp.simplify(b_val / a_val)
        else:
            verts = [(h, sp.simplify(k - a_val)), (h, sp.simplify(k + a_val))]
            foci = [(h, sp.simplify(k - c_val)), (h, sp.simplify(k + c_val))]
            slope = sp.simplify(a_val / b_val)

        slope_tex = "" if slope == 1 else _tex(slope)
        asym_lhs = _shifted_var("y", k)
        asym_rhs = f"\\pm {slope_tex}{_shifted_lin('x', h)}"
        asym_tex = f"{asym_lhs} = {asym_rhs}"

        steps: list[SolutionStep] = []
        step_num = 1
        g_km, g_en = kp.conic_given_explanation("អ៊ីពែបូល", "hyperbola")
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេមាន",
                formal_latex=parsed.raw_latex,
                explanation_km=g_km,
                explanation_en=g_en,
            )
        )
        step_num += 1

        if not _is_already_standard(parsed, "hyperbola"):
            cs_km, cs_en = kp.conic_group_complete_square_explanation()
            grp_x = _coeff_group_tex(A, "x", D, True)
            grp_y = _coeff_group_tex(C, "y", E, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="គេបាន",
                    formal_latex=f"{grp_x} {grp_y} = {_tex(-F)}",
                    inline_note_km="បំពេញជាការ៉េ",
                    inline_note_en="complete the square",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            if h != 0 or k != 0:
                cb_x = _completed_bracket_tex(A, "x", h, True)
                cb_y = _completed_bracket_tex(C, "y", k, False)
                steps.append(
                    SolutionStep(
                        step_number=step_num,
                        is_continuation=True,
                        formal_latex=f"\\Rightarrow {cb_x} {cb_y} = {_tex(-F)}",
                        explanation_km=cs_km,
                        explanation_en=cs_en,
                    )
                )
                step_num += 1

            sc_x = _scaled_sq_tex(A, "x", h, True)
            sc_y = _scaled_sq_tex(C, "y", k, False)
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    is_continuation=True,
                    formal_latex=f"\\Rightarrow {sc_x} {sc_y} = {_tex(rhs_val)}",
                    explanation_km=cs_km,
                    explanation_en=cs_en,
                )
            )
            step_num += 1

            sf_km, sf_en = kp.conic_standard_form_explanation("អ៊ីពែបូល", "hyperbola")
            steps.append(
                SolutionStep(
                    step_number=step_num,
                    connector_km="នោះ",
                    formal_latex=canon_tex,
                    inline_note_km="ទម្រង់ស្តង់ដាអ៊ីពែបូល",
                    inline_note_en="standard hyperbola form",
                    explanation_km=sf_km,
                    explanation_en=sf_en,
                )
            )
            step_num += 1

        hp_km, hp_en = kp.conic_hyperbola_params_explanation(is_horizontal)
        center_tex = _point_tex("I", h, k)
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="គេបាន",
                formal_latex=(
                    f"{center_tex},\\; a = {_tex(a_val)},\\; b = {_tex(b_val)},\\; "
                    f"c = \\sqrt{{a^2 + b^2}} = {_tex(c_val)},\\; e = \\frac{{c}}{{a}} = {_tex(ecc)}"
                ),
                inline_note_km="អ័ក្សពិតស្រប Ox" if is_horizontal else "អ័ក្សពិតស្រប Oy",
                inline_note_en="horizontal transverse axis" if is_horizontal else "vertical transverse axis",
                explanation_km=hp_km,
                explanation_en=hp_en,
            )
        )
        step_num += 1

        v_tex = f"{_point_tex('A_1', *verts[0])},\\; {_point_tex('A_2', *verts[1])}"
        f_tex = f"{_point_tex('F_1', *foci[0])},\\; {_point_tex('F_2', *foci[1])}"
        steps.append(
            SolutionStep(
                step_number=step_num,
                connector_km="ដូចនេះ",
                formal_latex=f"{center_tex},\\; {v_tex},\\; {f_tex},\\; e = {_tex(ecc)},\\; \\text{{អាស៊ីមតូត: }}\\; {asym_tex}",
                explanation_km=hp_km,
                explanation_en=hp_en,
            )
        )

        final_latex = (
            f"{canon_tex};\\; {center_tex},\\; {v_tex},\\; {f_tex},\\; "
            f"e = {_tex(ecc)},\\; {asym_tex}"
        )
        return ConicDraft(
            steps=steps,
            conic_type="hyperbola",
            orientation="horizontal" if is_horizontal else "vertical",
            original_poly=parsed.poly_expr,
            canonical_poly=canon_poly,
            x_symbol=x,
            y_symbol=y,
            center_or_vertex=(h, k),
            vertices=verts,
            foci=foci,
            a_val=a_val,
            b_val=b_val,
            c_val=c_val,
            eccentricity=ecc,
            asymptote_slope=slope,
            final_answer_latex=final_latex,
        )
