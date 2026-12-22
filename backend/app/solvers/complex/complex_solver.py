r"""
Grade 12 Complex Numbers (`ចំនួនកុំផ្លិច`) Symbolic Solver Engine — KhmerMath

100% SymPy-verified symbolic engine implementing Cambodian MoEYS / BacII
(2022–2025) Grade 12 Complex Numbers exam solutions (`អត្រាកំណែ`):
  - Single-expression mode: algebraic simplification/expansion, conjugate,
    reciprocal `1/z`, real/imaginary parts, high powers of `i` (`i^n` mod 4),
    modulus & principal argument across all 4 quadrants and axes,
    trigonometric & exponential forms, De Moivre powers `z^n`, and `n`-th roots.
  - Equation mode: quadratic equations in `C` (`\Delta < 0`, `= 0`, `> 0`, and
    complex coefficients) with optional polar conversion of roots, linear
    equations containing both `z` and `\overline{z}` solved via `z = x + yi`
    2x2 real linear systems, linear equations in `z`, and `z^n = w` roots.
  - Multi-variable chained mode: sequential definitions (`z_1`, `z_2`, `Z`, ...)
    including BacII 2022–2025 polar quotients/products of powers (`Z = z_1^p / z_2^q`).
  - Structured `ArgandGraphPayload` for responsive SVG Argand plane rendering.

Security & Exactness:
  - Controlled token-whitelisted parser (NEVER raw `eval()` or unsafe `sympify()`).
  - Exact SymPy arithmetic (integers, simplified fractions, simplified radicals,
    exact multiples of `\pi`). Floats are emitted ONLY inside `ArgandGraphPayload`
    numeric SVG coordinates.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.core.models import SolutionStep
from app.core.parser import _replace_fracs, _replace_sqrt
from app.solvers.complex.schemas import (
    ArgandGraphPayload,
    ArgandPoint,
    ArgandViewport,
    ComplexInputMode,
    ComplexPowerQuery,
    ComplexQuestionBlock,
    ComplexQuestionId,
    ComplexRootQuery,
    ComplexSolveRequest,
    ComplexSolveResponse,
    ComplexVariableDef,
    ComplexVariableSummary,
)

# ---------------------------------------------------------------------------
# Constants & Safe Parser Config
# ---------------------------------------------------------------------------

_MAX_EXPR_LEN = 400
_MAX_LITERAL_ABS = 10**9
_MAX_POWER_EXP_DIRECT = 64
_MAX_POWER_EXP_DEMOIVRE = 100000

_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_GLOBALS: dict[str, object] = {
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Float": sp.Float,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
    "I": sp.I,
    "pi": sp.pi,
    "E": sp.E,
    "sqrt": sp.sqrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "exp": sp.exp,
    "conjugate": sp.conjugate,
}

_ALLOWED_LATEX_CMDS = {
    "frac",
    "dfrac",
    "tfrac",
    "sqrt",
    "pi",
    "cdot",
    "times",
    "div",
    "sin",
    "cos",
    "tan",
    "cot",
    "exp",
    "overline",
    "bar",
    "mathrm",
    "text",
}

_FORBIDDEN_RE = re.compile(
    r"(__|import|eval|exec|lambda|open|os\.|sys\.|subprocess|\\lim|\\int|\\sum|\\prod|\\vec|\\overrightarrow)"
)

_VAR_NAME_RE = re.compile(r"^[A-Za-z](?:_\{?[0-9]+\}?|[0-9]+)?$")

# TODO: Needs MoEYS verification (bilingual titles for Complex Numbers blocks)
BLOCK_TITLES: dict[ComplexQuestionId, tuple[str, str]] = {
    "algebraic_form": ("សរសេរជាទម្រង់ពិជគណិត a + bi", "Write in algebraic form a + bi"),
    "conjugate": ("រកចំនួនកុំផ្លិចឆ្លាស់", "Find the complex conjugate"),
    "reciprocal": ("រកចំនួនច្រាស 1/z", "Find the reciprocal 1/z"),
    "real_imag": ("កំណត់ផ្នែកពិត និងផ្នែកនិម្មិត", "Identify real & imaginary parts"),
    "modulus_arg": ("គណនាម៉ូឌុល និងអាគុយម៉ង់", "Find modulus and argument"),
    "trig_form": ("សរសេរជាទម្រង់ត្រីកោណមាត្រ", "Write in trigonometric form"),
    "exp_form": ("សរសេរជាទម្រង់អ៊ិចស្ប៉ូណង់ស្យែល", "Write in exponential form"),
    "power": ("គណនាស្វ័យគុណ (ទ្រឹស្តីបទដឺម័រ)", "Compute power (De Moivre's Theorem)"),
    "nth_roots": ("រកឫសទី n នៃចំនួនកុំផ្លិច", "Find the n-th roots"),
    "solve_equation": ("ដោះស្រាយសមីការក្នុង ℂ", "Solve equation in ℂ"),
    "chained_eval": ("គណនាចំនួនកុំផ្លិចតាមលំដាប់", "Evaluate chained complex expressions"),
    "argand_graph": ("តំណាងលើប្លង់កុំផ្លិច (Argand)", "Argand plane representation"),
}


class ComplexInputError(Exception):
    """Raised on malformed, unsupported, or mathematically invalid complex input."""

    def __init__(self, message_km: str, message_en: str) -> None:
        super().__init__(message_en)
        self.message_km = message_km
        self.message_en = message_en


# ---------------------------------------------------------------------------
# Step & Formatting Helpers
# ---------------------------------------------------------------------------


def _step(
    num: int,
    latex: str,
    *,
    connector_km: str = "",
    connector_en: Optional[str] = None,
    is_continuation: bool = False,
    explanation_km: str,
    explanation_en: str,
) -> SolutionStep:
    return SolutionStep(
        step_number=num,
        formal_latex=latex,
        formal_khmer_prefix=connector_km,
        connector_km=connector_km or None,
        connector_en=connector_en,
        is_continuation=is_continuation,
        explanation_km=explanation_km,
        explanation_en=explanation_en,
    )


def _canonical_var_name(name: str) -> str:
    """Normalize variable names like `z_{1}` or `z1` to clean `z_1`."""
    cleaned = name.strip().strip("$").replace(" ", "")
    m = re.fullmatch(r"([A-Za-z])_\{(\d+)\}", cleaned)
    if m:
        return f"{m.group(1)}_{m.group(2)}"
    m2 = re.fullmatch(r"([A-Za-z])(\d+)", cleaned)
    if m2:
        return f"{m2.group(1)}_{m2.group(2)}"
    return cleaned


def _var_to_latex(name: str) -> str:
    c = _canonical_var_name(name)
    m = re.fullmatch(r"([A-Za-z])_(\d+)", c)
    if m:
        return f"{m.group(1)}_{{{m.group(2)}}}"
    return c


def _conj_latex(name: str) -> str:
    return rf"\overline{{{_var_to_latex(name)}}}"


def _clean_real(val: sp.Expr) -> sp.Expr:
    """Simplify a real SymPy expression to clean exact rational/radical form."""
    s = sp.simplify(val)
    try:
        s = sp.radsimp(s)
    except Exception:
        pass
    try:
        s = sp.nsimplify(s, rational=False) if s.has(sp.Float) else s
    except Exception:
        pass
    return sp.simplify(s)


def _to_re_im(expr: sp.Expr) -> tuple[sp.Expr, sp.Expr]:
    """Extract exact real and imaginary parts `(a, b)` of a constant complex SymPy expr."""
    # Rewrite exponentials e^{i*theta} -> cos + i*sin first
    rewritten = expr
    if rewritten.has(sp.exp) or rewritten.has(sp.E):
        rewritten = sp.expand_complex(rewritten)
    expanded = sp.expand(rewritten, complex=True)
    a = _clean_real(sp.re(expanded))
    b = _clean_real(sp.im(expanded))
    if a.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or b.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
        raise ComplexInputError(
            "មិនអាចគណនាតម្លៃកុំផ្លិចពិតប្រាកដបានទេ (អាចមានការចែកនឹង 0)។",
            "Could not evaluate an exact complex value (possible division by zero).",
        )
    return a, b


def _tidy_latex(expr: sp.Expr) -> str:
    """Render SymPy LaTeX cleanly without spurious space after leading unary minus."""
    tex = sp.latex(expr)
    if tex.startswith("- "):
        tex = "-" + tex[2:]
    return tex


def _fmt_imag_coeff(coeff: sp.Expr) -> str:
    """Format positive imaginary coefficient cleanly before `i`."""
    c = _clean_real(coeff)
    if c == 1:
        return "i"
    if isinstance(c, sp.Add):
        return rf"\left({_tidy_latex(c)}\right)i"
    return f"{_tidy_latex(c)}i"


def _fmt_complex(a: sp.Expr, b: sp.Expr) -> str:
    """Format exact `a + bi` cleanly in MoEYS LaTeX style."""
    a_s = _clean_real(a)
    b_s = _clean_real(b)
    if b_s == 0:
        return _tidy_latex(a_s)
    if a_s == 0:
        if b_s == 1:
            return "i"
        if b_s == -1:
            return "-i"
        if b_s.is_real and b_s.is_number and float(sp.N(b_s)) < 0:
            return f"-{_fmt_imag_coeff(-b_s)}"
        return _fmt_imag_coeff(b_s)

    a_tex = _tidy_latex(a_s)
    if b_s.is_real and b_s.is_number and float(sp.N(b_s)) < 0:
        return f"{a_tex} - {_fmt_imag_coeff(-b_s)}"
    return f"{a_tex} + {_fmt_imag_coeff(b_s)}"


def _normalize_principal_angle(theta: sp.Expr) -> sp.Expr:
    """Normalize an exact angle into the principal interval `(-pi, pi]`."""
    th = sp.simplify(theta)
    # Check if theta is a rational multiple of pi: theta = q * pi
    ratio = sp.simplify(th / sp.pi)
    if ratio.is_Rational:
        # Bring ratio into (-1, 1]
        p_int, q_int = int(ratio.p), int(ratio.q)
        two_q = 2 * q_int
        rem = p_int % two_q
        if rem > q_int:
            rem -= two_q
        return sp.Rational(rem, q_int) * sp.pi

    # General symbolic real angle: reduce via numeric quotient of 2*pi
    try:
        val = float(sp.N(th, 15))
        k = math.floor((val + math.pi) / (2.0 * math.pi))
        shifted = sp.simplify(th - 2 * sp.Integer(k) * sp.pi)
        sval = float(sp.N(shifted, 15))
        if sval <= -math.pi + 1e-12:
            shifted = sp.simplify(shifted + 2 * sp.pi)
        elif sval > math.pi + 1e-12:
            shifted = sp.simplify(shifted - 2 * sp.pi)
        return shifted
    except Exception:
        return th


def _modulus_and_arg(a: sp.Expr, b: sp.Expr) -> tuple[sp.Expr, sp.Expr, sp.Expr]:
    """Return `(r_sq, r, theta)` with exact simplified modulus `r` and principal `theta` in `(-pi, pi]`."""
    a_s = _clean_real(a)
    b_s = _clean_real(b)
    r_sq = _clean_real(a_s**2 + b_s**2)
    r = _clean_real(sp.sqrt(r_sq))
    if r == 0:
        return sp.Integer(0), sp.Integer(0), sp.Integer(0)
    theta = _normalize_principal_angle(sp.simplify(sp.atan2(b_s, a_s)))
    return r_sq, r, theta


def _fmt_angle_in_trig(theta: sp.Expr) -> str:
    """Format angle argument for `cos(...)` / `sin(...)`, parenthesizing negative angles."""
    th = sp.simplify(theta)
    tex = sp.latex(th)
    if tex.startswith("-") or isinstance(th, sp.Add):
        return rf"\left({tex}\right)"
    return tex


def _fmt_trig_form(r: sp.Expr, theta: sp.Expr) -> str:
    """Format Cambodian MoEYS trigonometric form `r(cos theta + i sin theta)`."""
    r_s = _clean_real(r)
    if r_s == 0:
        return "0"
    ang = _fmt_angle_in_trig(theta)
    inner = rf"\cos {ang} + i\sin {ang}" if not ang.startswith(r"\left(") else rf"\cos{ang} + i\sin{ang}"
    if r_s == 1:
        return inner
    r_tex = sp.latex(r_s)
    if isinstance(r_s, sp.Add):
        r_tex = rf"\left({r_tex}\right)"
    return rf"{r_tex}\left({inner}\right)"


def _fmt_exp_form(r: sp.Expr, theta: sp.Expr) -> str:
    """Format exponential form `r e^{i theta}` cleanly."""
    r_s = _clean_real(r)
    th = sp.simplify(theta)
    if r_s == 0:
        return "0"
    r_tex = "" if r_s == 1 else (
        rf"\left({sp.latex(r_s)}\right)" if isinstance(r_s, sp.Add) else sp.latex(r_s)
    )
    if th == 0:
        return sp.latex(r_s)
    th_tex = sp.latex(th)
    if th_tex.startswith("-"):
        pos_tex = sp.latex(sp.simplify(-th))
        exp_part = rf"e^{{-i{pos_tex}}}" if not pos_tex.startswith(r"\frac") else rf"e^{{-i{pos_tex}}}"
    else:
        exp_part = rf"e^{{i{th_tex}}}"
    return f"{r_tex}{exp_part}"


def _build_var_summary(name: str, a: sp.Expr, b: sp.Expr) -> ComplexVariableSummary:
    _, r, theta = _modulus_and_arg(a, b)
    is_zero = bool(r == 0)
    return ComplexVariableSummary(
        name=_canonical_var_name(name),
        algebraic_latex=_fmt_complex(a, b),
        re_latex=sp.latex(_clean_real(a)),
        im_latex=sp.latex(_clean_real(b)),
        modulus_latex=sp.latex(r),
        arg_latex=r"\text{មិនកំណត់}" if is_zero else sp.latex(theta),
        trig_latex=None if is_zero else _fmt_trig_form(r, theta),
        exp_latex=None if is_zero else _fmt_exp_form(r, theta),
    )


def _make_argand_point(
    label: str,
    a: sp.Expr,
    b: sp.Expr,
    role: str,
) -> ArgandPoint:
    a_s = _clean_real(a)
    b_s = _clean_real(b)
    _, r, theta = _modulus_and_arg(a_s, b_s)
    re_f = float(sp.N(a_s, 12))
    im_f = float(sp.N(b_s, 12))
    r_f = float(sp.N(r, 12))
    arg_f = 0.0 if r == 0 else float(sp.N(theta, 12))
    if abs(re_f) < 1e-12:
        re_f = 0.0
    if abs(im_f) < 1e-12:
        im_f = 0.0
    return ArgandPoint(
        label=label,
        re=round(re_f, 6),
        im=round(im_f, 6),
        re_latex=sp.latex(a_s),
        im_latex=sp.latex(b_s),
        alg_latex=_fmt_complex(a_s, b_s),
        modulus=round(r_f, 6),
        modulus_latex=sp.latex(r),
        arg_rad=round(arg_f, 6),
        arg_latex="0" if r == 0 else sp.latex(theta),
        role=role,  # type: ignore[arg-type]
    )


def _compute_argand_viewport(
    points: list[ArgandPoint],
    unit_circle_radius: Optional[float] = None,
) -> ArgandViewport:
    xs = [0.0, *(p.re for p in points)]
    ys = [0.0, *(p.im for p in points)]
    if unit_circle_radius is not None and unit_circle_radius > 0:
        xs.extend([-unit_circle_radius, unit_circle_radius])
        ys.extend([-unit_circle_radius, unit_circle_radius])

    max_abs_x = max(abs(v) for v in xs) if xs else 2.0
    max_abs_y = max(abs(v) for v in ys) if ys else 2.0
    span = max(max_abs_x, max_abs_y, 1.5)
    pad = max(1.0, span * 0.35)
    bound = math.ceil((span + pad) * 2.0) / 2.0
    # Keep tight nice viewport around asymmetric clusters while always including origin
    x_min = min(-bound * 0.35, min(xs) - pad)
    x_max = max(bound * 0.35, max(xs) + pad)
    y_min = min(-bound * 0.35, min(ys) - pad)
    y_max = max(bound * 0.35, max(ys) + pad)
    # Keep balanced square-ish range so Argand angles aren't visually distorted
    half = max(
        (x_max - x_min) / 2.0,
        (y_max - y_min) / 2.0,
        2.0,
    )
    cx = (x_min + x_max) / 2.0
    cy = (y_min + y_max) / 2.0
    if abs(cx) < half * 0.35:
        cx = 0.0
    if abs(cy) < half * 0.35:
        cy = 0.0
    return ArgandViewport(
        x_min=round(cx - half, 3),
        x_max=round(cx + half, 3),
        y_min=round(cy - half, 3),
        y_max=round(cy + half, 3),
    )


# ---------------------------------------------------------------------------
# Controlled Safe Expression Parser (ZERO eval / ZERO unsafe sympify)
# ---------------------------------------------------------------------------


def _normalize_latex_input(raw: str) -> str:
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
    s = (
        s.replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("·", "*")
        .replace("÷", "/")
        .replace("π", r"\pi ")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
    )
    s = re.sub(r"√\s*\(([^()]+)\)", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*\{([^{}]+)\}", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"\\sqrt{\1}", s)
    return re.sub(r"\s+", " ", s).strip()


def _replace_conjugate_macros(s: str) -> str:
    """Convert `\\overline{...}` and `\\bar{...}` (or `\\bar z`) into `conjugate(...)`."""
    out = s
    # Handle braced \overline{...} and \bar{...} iteratively (innermost first)
    for _ in range(12):
        nxt = re.sub(
            r"\\(?:overline|bar)\s*\{([^{}]+)\}",
            r"conjugate(\1)",
            out,
        )
        if nxt == out:
            break
        out = nxt
    # Handle unbraced \bar z or \bar z_1
    out = re.sub(
        r"\\(?:overline|bar)\s+([A-Za-z](?:_\{?\d+\}?|\d+)?)",
        r"conjugate(\1)",
        out,
    )
    # Handle plain `conj(...)`
    out = re.sub(r"\bconj\s*\(", "conjugate(", out)
    return out


def _reduce_high_i_powers_in_expr(s: str) -> str:
    """
    Safely pre-reduce explicit integer powers `i^(n)` or `i^n` using `n mod 4`
    so expressions like `i^{2025}` evaluate instantaneously without huge expansion.
    """
    def _repl(match: re.Match[str]) -> str:
        exp_int = int(match.group(1))
        rem = exp_int % 4
        if rem == 0:
            return "(1)"
        if rem == 1:
            return "(I)"
        if rem == 2:
            return "(-1)"
        return "(-I)"

    # Matches standalone `i^(2025)`, `i^2025`, `i^(-3)`
    s = re.sub(r"(?<![a-zA-Z0-9_])i\s*\^\s*\(\s*(-?\d+)\s*\)", _repl, s)
    s = re.sub(r"(?<![a-zA-Z0-9_])i\s*\^\s*(-?\d+)(?!\d)", _repl, s)
    return s


def parse_complex_expression(
    raw: str,
    *,
    extra_symbols: Optional[dict[str, sp.Symbol]] = None,
    reduce_high_i: bool = True,
) -> sp.Expr:
    """
    Strictly whitelisted complex expression parser.
    Supports exact integers, rationals, radicals, `pi`, `e`, `i`, trig functions,
    `conjugate(...)` / `\\overline{...}` / `\\bar{...}`, and caller-supplied
    named variable symbols (`z`, `z_1`, `z_2`, `Z`, ...).
    """
    if not isinstance(raw, str) or not raw.strip():
        raise ComplexInputError(
            "សូមបញ្ចូលកន្សោមចំនួនកុំផ្លិច។",
            "Please enter a complex number expression.",
        )
    if len(raw) > _MAX_EXPR_LEN:
        raise ComplexInputError(
            "កន្សោមវែងពេក មិនអាចដំណើរការបានទេ។",
            "Expression is too long to parse.",
        )

    s = _normalize_latex_input(raw)
    if _FORBIDDEN_RE.search(s):
        raise ComplexInputError(
            "កន្សោមមានសញ្ញា ឬពាក្យបញ្ជាមិនត្រូវបានអនុញ្ញាត។",
            "Expression contains disallowed tokens.",
        )
    if "=" in s:
        raise ComplexInputError(
            "កន្សោមមិនត្រូវមានសញ្ញា `=` ទេ (សូមប្រើរបៀបសមីការ)។",
            "Expression must not contain `=` (use equation mode instead).",
        )

    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_LATEX_CMDS:
            raise ComplexInputError(
                f"មិនគាំទ្រសញ្ញា LaTeX `\\{cmd}` ក្នុងម៉ូឌុលចំនួនកុំផ្លិចទេ។",
                f"Unsupported LaTeX command `\\{cmd}` in complex numbers module.",
            )

    # Strip \mathrm{i} / \text{i}
    s = re.sub(r"\\(?:mathrm|text)\s*\{([^{}]+)\}", r"\1", s)
    s = _replace_conjugate_macros(s)
    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    for fn in ("sin", "cos", "tan", "cot", "exp"):
        s = s.replace(f"\\{fn}", fn)

    try:
        s = _replace_fracs(s)
        s = _replace_sqrt(s)
    except ValueError:
        raise ComplexInputError(
            "ទម្រង់ប្រភាគ ឬរ៉ាឌីកាល់មិនត្រឹមត្រូវ។",
            "Malformed fraction or square root syntax.",
        ) from None

    s = s.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")

    # Map extra variable names (longest first) to safe alphanumeric tokens so
    # subscripts like `z_1` / `z1` never collide with implicit multiplication.
    token_to_sym: dict[str, sp.Symbol] = {}
    if extra_symbols:
        # Build aliases: e.g. `z_1` also accepts `z_(1)` and `z1`
        ordered_keys = sorted(extra_symbols.keys(), key=len, reverse=True)
        for idx, vname in enumerate(ordered_keys):
            sym = extra_symbols[vname]
            tok = f"CVAR{idx}X"
            token_to_sym[tok] = sym
            canon = _canonical_var_name(vname)
            m = re.fullmatch(r"([A-Za-z])_(\d+)", canon)
            if m:
                letter, digits = m.group(1), m.group(2)
                # Replace z_(1), z_1, z1 (allowing preceding digits like `2z_1`)
                pat = rf"(?<![A-Za-z_]){re.escape(letter)}(?:_\(\s*{digits}\s*\)|_{digits}|{digits})(?![A-Za-z0-9_])"
                s = re.sub(pat, f" {tok} ", s)
            else:
                pat = rf"(?<![A-Za-z_]){re.escape(canon)}(?![A-Za-z0-9_])"
                s = re.sub(pat, f" {tok} ", s)

    if reduce_high_i:
        s = _reduce_high_i_powers_in_expr(s)

    # Convert decimal literals to exact Rationals
    s = re.sub(
        r"(?<![a-zA-Z0-9_])(\d+\.\d+)(?![a-zA-Z0-9_])",
        r"Rational('\1')",
        s,
    )

    # Insert explicit `*` to prevent `i(3+2i)` or `(2+i)(3+i)` or `CVAR0X(...)` from being parsed as calls!
    s = re.sub(r"\)\s*\(", ")*(", s)
    s = re.sub(r"\)\s*([A-Za-z0-9])", r")*\1", s)
    s = re.sub(r"(?<![a-zA-Z0-9_])(\d+)\s*\(", r"\1*(", s)
    # Standalone `i` or `I` or `e` or `pi` or `CVARnX` followed immediately by `(`
    s = re.sub(r"(?<![A-Za-z0-9_])(i|I|e|pi|CVAR\d+X)\s*\(", r"\1*(", s)
    # Standalone digit followed by `CVARnX` or `i` or `pi`
    s = re.sub(r"(\d)\s*(CVAR\d+X)", r"\1*\2", s)
    s = re.sub(r"(CVAR\d+X)\s*(CVAR\d+X)", r"\1*\2", s)
    s = re.sub(r"(CVAR\d+X)\s*(?<![A-Za-z0-9_])(i|I)(?![A-Za-z0-9_])", r"\1*\2", s)
    s = re.sub(r"(?<![A-Za-z0-9_])(i|I)\s*(CVAR\d+X)", r"\1*\2", s)

    # Reject any remaining unexpected characters or identifiers
    allowed_idents = {
        "sqrt",
        "pi",
        "i",
        "I",
        "e",
        "E",
        "sin",
        "cos",
        "tan",
        "cot",
        "exp",
        "conjugate",
        *token_to_sym.keys(),
    }
    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", s)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^(),.\s]+", stripped):
        raise ComplexInputError(
            "ទម្រង់កន្សោមចំនួនកុំផ្លិចមិនត្រឹមត្រូវ។",
            "Invalid characters in complex expression.",
        )
    for ident in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", stripped):
        if ident not in allowed_idents:
            # Could be an implicit product like `2i` (digit stripped already) or unknown variable
            raise ComplexInputError(
                f"មិនស្គាល់អថេរ `{ident}` ក្នុងកន្សោមនេះទេ។",
                f"Unknown identifier `{ident}` in complex expression.",
            )

    local_dict: dict[str, object] = {
        "i": sp.I,
        "I": sp.I,
        "e": sp.E,
        "E": sp.E,
        "pi": sp.pi,
        "sqrt": sp.sqrt,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "cot": sp.cot,
        "exp": sp.exp,
        "conjugate": sp.conjugate,
        **token_to_sym,
    }

    try:
        expr = parse_expr(
            s,
            local_dict=local_dict,
            global_dict=dict(_SAFE_GLOBALS),
            transformations=_TRANSFORMATIONS,
            evaluate=False,
        )
    except Exception:
        raise ComplexInputError(
            "មិនអាចបកប្រែកន្សោមចំនួនកុំផ្លិចនេះបានទេ។ សូមពិនិត្យវង់ក្រចក និងសញ្ញាឡើងវិញ។",
            "Could not parse complex expression. Please check parentheses and operators.",
        ) from None

    if not isinstance(expr, sp.Expr):
        raise ComplexInputError(
            "កន្សោមមិនត្រឹមត្រូវ។",
            "Invalid expression.",
        )

    # Guard against DoS via absurd literal integers or huge non-i numeric powers
    for num in expr.atoms(sp.Integer):
        if abs(int(num)) > _MAX_LITERAL_ABS:
            raise ComplexInputError(
                "តម្លៃលេខធំពេក មិនអាចគណនាបានទេ។",
                "Numeric literal is too large.",
            )
    for pw in expr.atoms(sp.Pow):
        if pw.exp.is_Integer and abs(int(pw.exp)) > _MAX_POWER_EXP_DIRECT:
            if pw.base != sp.I and not pw.base.free_symbols:
                raise ComplexInputError(
                    "និទស្សន្តធំពេកសម្រាប់ការពង្រីកផ្ទាល់ (សូមប្រើសំណួរស្វ័យគុណដឺម័រ)។",
                    "Exponent is too large for direct expansion (use De Moivre power mode).",
                )

    # Now evaluate safely
    try:
        val = expr.doit()
    except Exception:
        raise ComplexInputError(
            "មិនអាចគណនាកន្សោមនេះបានទេ។",
            "Failed to evaluate complex expression.",
        ) from None

    if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
        raise ComplexInputError(
            "កន្សោមគ្មានន័យ (ចែកនឹង 0)។",
            "Expression is undefined (division by zero).",
        )
    return val


# ---------------------------------------------------------------------------
# Pure High Power of `i` Detector & Step Builder
# ---------------------------------------------------------------------------

_PURE_I_POWER_RE = re.compile(
    r"^(?:[A-Za-z](?:_\{?\d+\}?)?\s*=\s*)?i\s*\^\s*(?:\{\s*(-?\d+)\s*\}|\(\s*(-?\d+)\s*\)|(-?\d+))$"
)


def _match_pure_i_power(raw: str) -> Optional[int]:
    s = _normalize_latex_input(raw)
    m = _PURE_I_POWER_RE.fullmatch(s)
    if not m:
        return None
    exp_str = m.group(1) or m.group(2) or m.group(3)
    return int(exp_str)


def _build_pure_i_power_block(
    exponent: int,
    var_latex: str = "z",
) -> tuple[ComplexQuestionBlock, sp.Expr, sp.Expr]:
    q, rem = divmod(exponent, 4)
    val_map = {
        0: (sp.Integer(1), sp.Integer(0), "1"),
        1: (sp.Integer(0), sp.Integer(1), "i"),
        2: (sp.Integer(-1), sp.Integer(0), "-1"),
        3: (sp.Integer(0), sp.Integer(-1), "-i"),
    }
    a, b, res_tex = val_map[rem]
    # Independent SymPy check
    assert sp.simplify(sp.I**exponent - (a + b * sp.I)) == 0

    rem_part = "" if rem == 0 else f" + {rem}"
    steps: list[SolutionStep] = [
        _step(
            1,
            rf"{var_latex} = i^{{{exponent}}}",
            connector_km="គេមាន",
            explanation_km="សរសេរស្វ័យគុណនៃឯកតានិម្មិត i ។",
            explanation_en="Write the power of the imaginary unit i.",
        ),
        _step(
            2,
            rf"{exponent} = 4({q}){rem_part}",
            connector_km="ដោយ",
            explanation_km="ចែកនិទស្សន្តនឹង 4 ដើម្បីប្រើលក្ខណៈ i⁴ = 1 ។",
            explanation_en="Divide the exponent by 4 to apply the periodic identity i⁴ = 1.",
        ),
    ]
    if rem == 0:
        derivation = rf"i^{{{exponent}}} = i^{{4({q})}} = (i^4)^{{{q}}} = 1^{{{q}}} = 1"
    elif rem == 1:
        derivation = rf"i^{{{exponent}}} = i^{{4({q})+1}} = (i^4)^{{{q}}} \cdot i = 1^{{{q}}} \cdot i = i"
    else:
        derivation = (
            rf"i^{{{exponent}}} = i^{{4({q})+{rem}}} = (i^4)^{{{q}}} \cdot i^{{{rem}}} "
            rf"= 1^{{{q}}} \cdot ({res_tex}) = {res_tex}"
        )

    steps.append(
        _step(
            3,
            derivation,
            connector_km="គេបាន",
            explanation_km="ជំនួស i⁴ = 1 រួចគណនា i ស្វ័យគុណសំណល់។",
            explanation_en="Substitute i⁴ = 1 and simplify the remaining power of i.",
        )
    )
    final_tex = rf"i^{{{exponent}}} = {res_tex}"
    steps.append(
        _step(
            4,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ចម្លើយចុងក្រោយនៃស្វ័យគុណ i ។",
            explanation_en="Final simplified value of the power of i.",
        )
    )
    return (
        ComplexQuestionBlock(
            question_id="algebraic_form",
            title_km=BLOCK_TITLES["algebraic_form"][0],
            title_en=BLOCK_TITLES["algebraic_form"][1],
            steps=steps,
            final_answer_latex=final_tex,
        ),
        a,
        b,
    )


# ---------------------------------------------------------------------------
# Single-Expression Question Block Builders (Authentic MoEYS Style)
# ---------------------------------------------------------------------------


def _build_algebraic_block(
    raw_expr: str,
    var_name: str,
    a: sp.Expr,
    b: sp.Expr,
    *,
    extra_symbols: Optional[dict[str, sp.Symbol]] = None,
    subst_map: Optional[dict[sp.Symbol, sp.Expr]] = None,
) -> ComplexQuestionBlock:
    var_tex = _var_to_latex(var_name)
    res_tex = _fmt_complex(a, b)
    cleaned_raw = _normalize_latex_input(raw_expr)
    steps: list[SolutionStep] = [
        _step(
            1,
            rf"{var_tex} = {cleaned_raw}",
            connector_km="គេមាន",
            explanation_km="កន្សោមចំនួនកុំផ្លិចដែលត្រូវគណនា។",
            explanation_en="Given complex expression to simplify.",
        )
    ]

    # Check if this is a clean quotient `num / den` with complex denominator
    parsed_sym = parse_complex_expression(raw_expr, extra_symbols=extra_symbols)
    if subst_map:
        parsed_sym = parsed_sym.subs(subst_map)
    num, den = sp.fraction(sp.together(parsed_sym))
    den_a, den_b = _to_re_im(den)
    num_a, num_b = _to_re_im(num)

    step_idx = 2
    if den_b != 0:
        # Authentic MoEYS rationalization by conjugate of denominator
        num_tex = _fmt_complex(num_a, num_b)
        den_tex = _fmt_complex(den_a, den_b)
        conj_den_tex = _fmt_complex(den_a, -den_b)
        den_norm_sq = _clean_real(den_a**2 + den_b**2)
        prod_a, prod_b = _to_re_im((num_a + num_b * sp.I) * (den_a - den_b * sp.I))
        prod_tex = _fmt_complex(prod_a, prod_b)

        steps.append(
            _step(
                step_idx,
                rf"{var_tex} = \frac{{\left({num_tex}\right)\left({conj_den_tex}\right)}}{{\left({den_tex}\right)\left({conj_den_tex}\right)}} = \frac{{{prod_tex}}}{{{sp.latex(den_norm_sq)}}}",
                connector_km="គេបាន",
                explanation_km="គុណភាគយក និងភាគបែងនឹងចំនួនកុំផ្លិចឆ្លាស់នៃភាគបែង ដើម្បីបំបាត់ i នៅភាគបែង។",
                explanation_en="Multiply numerator and denominator by the conjugate of the denominator.",
            )
        )
        step_idx += 1
        steps.append(
            _step(
                step_idx,
                rf"= {res_tex}",
                is_continuation=True,
                explanation_km="បំបែកផ្នែកពិត និងផ្នែកនិម្មិត ហើយសម្រួលប្រភាគ។",
                explanation_en="Separate real and imaginary parts and simplify fractions.",
            )
        )
        step_idx += 1
    else:
        # Check if raw expression has multiple factors or powers (like `i(3+2i)(2+i)^2`)
        if cleaned_raw.replace(" ", "") != res_tex.replace(" ", ""):
            # Show intermediate factor evaluations if parsed_sym is a product
            if isinstance(parsed_sym, sp.Mul):
                expanded_factors: list[str] = []
                for fac in parsed_sym.args:
                    fa, fb = _to_re_im(fac)
                    ftex = _fmt_complex(fa, fb)
                    if fa != 0 and fb != 0:
                        expanded_factors.append(rf"\left({ftex}\right)")
                    else:
                        expanded_factors.append(ftex)
                if len(expanded_factors) >= 2:
                    mid_prod = r" \cdot ".join(expanded_factors)
                    steps.append(
                        _step(
                            step_idx,
                            rf"{var_tex} = {mid_prod}",
                            connector_km="គេបាន",
                            explanation_km="ពង្រីកកត្តានីមួយៗជាទម្រង់ពិជគណិតដោយប្រើ i² = -1 ។",
                            explanation_en="Expand each factor into algebraic form using i² = -1.",
                        )
                    )
                    step_idx += 1
                    steps.append(
                        _step(
                            step_idx,
                            rf"= {res_tex}",
                            is_continuation=True,
                            explanation_km="គុណពន្លាត និងផ្គុំផ្នែកពិតជាមួយផ្នែកពិត ផ្នែកនិម្មិតជាមួយផ្នែកនិម្មិត។",
                            explanation_en="Multiply out and combine real and imaginary parts.",
                        )
                    )
                    step_idx += 1
                else:
                    steps.append(
                        _step(
                            step_idx,
                            rf"{var_tex} = {res_tex}",
                            connector_km="គេបាន",
                            explanation_km="ពង្រីក និងសម្រួលដោយប្រើ i² = -1 ។",
                            explanation_en="Expand and simplify using i² = -1.",
                        )
                    )
                    step_idx += 1
            else:
                steps.append(
                    _step(
                        step_idx,
                        rf"{var_tex} = {res_tex}",
                        connector_km="គេបាន",
                        explanation_km="ពង្រីក និងសម្រួលជាទម្រង់ពិជគណិត a + bi ។",
                        explanation_en="Simplify into algebraic form a + bi.",
                    )
                )
                step_idx += 1

    final_tex = rf"{var_tex} = {res_tex}"
    steps.append(
        _step(
            step_idx,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ទម្រង់ពិជគណិតចុងក្រោយ។",
            explanation_en="Final algebraic form.",
        )
    )
    return ComplexQuestionBlock(
        question_id="algebraic_form",
        title_km=BLOCK_TITLES["algebraic_form"][0],
        title_en=BLOCK_TITLES["algebraic_form"][1],
        steps=steps,
        final_answer_latex=final_tex,
    )


def _build_conjugate_block(var_name: str, a: sp.Expr, b: sp.Expr) -> ComplexQuestionBlock:
    var_tex = _var_to_latex(var_name)
    conj_var_tex = _conj_latex(var_name)
    orig_tex = _fmt_complex(a, b)
    conj_tex = _fmt_complex(a, -b)
    final_tex = rf"{conj_var_tex} = {conj_tex}"
    steps = [
        _step(
            1,
            rf"{var_tex} = {orig_tex}",
            connector_km="គេមាន",
            explanation_km="សរសេរចំនួនកុំផ្លិចក្នុងទម្រង់ a + bi ។",
            explanation_en="Start from the algebraic form a + bi.",
        ),
        _step(
            2,
            final_tex,
            connector_km="គេបាន",
            explanation_km="ប្ដូរសញ្ញានៃផ្នែកនិម្មិត (a + bi → a - bi) ។",
            explanation_en="Negate the imaginary part (a + bi → a - bi).",
        ),
        _step(
            3,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ចម្លើយចំនួនកុំផ្លិចឆ្លាស់។",
            explanation_en="Final complex conjugate.",
        ),
    ]
    return ComplexQuestionBlock(
        question_id="conjugate",
        title_km=BLOCK_TITLES["conjugate"][0],
        title_en=BLOCK_TITLES["conjugate"][1],
        steps=steps,
        final_answer_latex=final_tex,
    )


def _build_real_imag_block(var_name: str, a: sp.Expr, b: sp.Expr) -> ComplexQuestionBlock:
    var_tex = _var_to_latex(var_name)
    orig_tex = _fmt_complex(a, b)
    a_tex = sp.latex(_clean_real(a))
    b_tex = sp.latex(_clean_real(b))
    final_tex = rf"\operatorname{{Re}}({var_tex}) = {a_tex},\; \operatorname{{Im}}({var_tex}) = {b_tex}"
    steps = [
        _step(
            1,
            rf"{var_tex} = {orig_tex}",
            connector_km="គេមាន",
            explanation_km="ទម្រង់ពិជគណិត a + bi នៃចំនួនកុំផ្លិច។",
            explanation_en="Algebraic form a + bi of the complex number.",
        ),
        _step(
            2,
            final_tex,
            connector_km="គេបាន",
            explanation_km="ផ្នែកពិតគឺ a និងផ្នែកនិម្មិតគឺ b ។",
            explanation_en="The real part is a and the imaginary part is b.",
        ),
        _step(
            3,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ចម្លើយផ្នែកពិត និងផ្នែកនិម្មិត។",
            explanation_en="Final real and imaginary parts.",
        ),
    ]
    return ComplexQuestionBlock(
        question_id="real_imag",
        title_km=BLOCK_TITLES["real_imag"][0],
        title_en=BLOCK_TITLES["real_imag"][1],
        steps=steps,
        final_answer_latex=final_tex,
    )


def _build_reciprocal_block(var_name: str, a: sp.Expr, b: sp.Expr) -> ComplexQuestionBlock:
    var_tex = _var_to_latex(var_name)
    r_sq, _, _ = _modulus_and_arg(a, b)
    if r_sq == 0:
        raise ComplexInputError(
            f"មិនអាចរកចំនួនច្រាស 1/{var_name} បានទេ ព្រោះ {var_name} = 0 ។",
            f"Cannot compute reciprocal 1/{var_name} because {var_name} = 0.",
        )
    orig_tex = _fmt_complex(a, b)
    conj_tex = _fmt_complex(a, -b)
    inv_a = _clean_real(a / r_sq)
    inv_b = _clean_real(-b / r_sq)
    assert sp.simplify((a + b * sp.I) * (inv_a + inv_b * sp.I) - 1) == 0
    inv_tex = _fmt_complex(inv_a, inv_b)
    final_tex = rf"\frac{{1}}{{{var_tex}}} = {inv_tex}"

    steps = [
        _step(
            1,
            rf"{var_tex} = {orig_tex}",
            connector_km="គេមាន",
            explanation_km="ទម្រង់ពិជគណិតនៃចំនួនកុំផ្លិច។",
            explanation_en="Algebraic form of the complex number.",
        ),
        _step(
            2,
            rf"\frac{{1}}{{{var_tex}}} = \frac{{1}}{{{orig_tex}}} = \frac{{{conj_tex}}}{{\left({orig_tex}\right)\left({conj_tex}\right)}} = \frac{{{conj_tex}}}{{{sp.latex(r_sq)}}} = {inv_tex}",
            connector_km="គេបាន",
            explanation_km="គុណភាគយក និងភាគបែងនឹងចំនួនកុំផ្លិចឆ្លាស់ ដើម្បីបំបាត់ i នៅភាគបែង។",
            explanation_en="Multiply numerator and denominator by the conjugate to rationalize.",
        ),
        _step(
            3,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ចម្លើយចំនួនច្រាស។",
            explanation_en="Final reciprocal in algebraic form.",
        ),
    ]
    return ComplexQuestionBlock(
        question_id="reciprocal",
        title_km=BLOCK_TITLES["reciprocal"][0],
        title_en=BLOCK_TITLES["reciprocal"][1],
        steps=steps,
        final_answer_latex=final_tex,
    )


def _build_polar_steps_for_single(
    var_name: str,
    a: sp.Expr,
    b: sp.Expr,
    start_num: int = 1,
) -> tuple[list[SolutionStep], sp.Expr, sp.Expr]:
    """Return `(steps, r, theta)` computing exact modulus `r` and principal argument `theta`."""
    var_tex = _var_to_latex(var_name)
    orig_tex = _fmt_complex(a, b)
    r_sq, r, theta = _modulus_and_arg(a, b)
    if r == 0:
        raise ComplexInputError(
            f"ចំនួនកុំផ្លិច {var_name} = 0 គ្មានអាគុយម៉ង់ និងគ្មានទម្រង់ត្រីកោណមាត្រទេ។",
            f"Complex number {var_name} = 0 has undefined argument and no polar form.",
        )

    a_tex = sp.latex(_clean_real(a))
    b_tex = sp.latex(_clean_real(b))
    r_tex = sp.latex(r)
    cos_val = _clean_real(a / r)
    sin_val = _clean_real(b / r)
    theta_tex = sp.latex(theta)

    # Independent SymPy verification
    assert sp.simplify(r * (sp.cos(theta) + sp.I * sp.sin(theta)) - (a + b * sp.I)) == 0

    steps = [
        _step(
            start_num,
            rf"{var_tex} = {orig_tex}",
            connector_km="គេមាន",
            explanation_km="សរសេរចំនួនកុំផ្លិចជាទម្រង់ពិជគណិត a + bi ។",
            explanation_en="Start from algebraic form a + bi.",
        ),
        _step(
            start_num + 1,
            rf"r = \left|{var_tex}\right| = \sqrt{{({a_tex})^2 + ({b_tex})^2}} = \sqrt{{{sp.latex(r_sq)}}} = {r_tex}",
            connector_km="គេបាន",
            explanation_km="គណនាម៉ូឌុល r = |z| = √(a² + b²) ។",
            explanation_en="Compute the modulus r = |z| = √(a² + b²).",
        ),
        _step(
            start_num + 2,
            rf"\begin{{cases}} \cos\theta = \frac{{{a_tex}}}{{{r_tex}}} = {sp.latex(cos_val)} \\ \sin\theta = \frac{{{b_tex}}}{{{r_tex}}} = {sp.latex(sin_val)} \end{{cases}} \Rightarrow \theta = {theta_tex}",
            connector_km="គេបាន",
            explanation_km="កំណត់អាគុយម៉ង់គោល θ ∈ (-π, π] តាមប្រព័ន្ធ cos θ និង sin θ ។",
            explanation_en="Determine the principal argument θ ∈ (-π, π] from cos θ and sin θ.",
        ),
    ]
    return steps, r, theta


def _build_modulus_arg_block(
    targets: list[tuple[str, sp.Expr, sp.Expr]],
) -> ComplexQuestionBlock:
    all_steps: list[SolutionStep] = []
    answers: list[str] = []
    num = 1
    for var_name, a, b in targets:
        var_tex = _var_to_latex(var_name)
        sub_steps, r, theta = _build_polar_steps_for_single(var_name, a, b, start_num=num)
        all_steps.extend(sub_steps)
        num += len(sub_steps)
        answers.append(rf"\left|{var_tex}\right| = {sp.latex(r)},\; \arg({var_tex}) = {sp.latex(theta)}")

    final_tex = r" \quad;\quad ".join(answers)
    all_steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="សង្ខេបម៉ូឌុល និងអាគុយម៉ង់គោល។",
            explanation_en="Final modulus and principal argument.",
        )
    )
    return ComplexQuestionBlock(
        question_id="modulus_arg",
        title_km=BLOCK_TITLES["modulus_arg"][0],
        title_en=BLOCK_TITLES["modulus_arg"][1],
        steps=all_steps,
        final_answer_latex=final_tex,
    )


def _build_trig_form_block(
    targets: list[tuple[str, sp.Expr, sp.Expr]],
) -> ComplexQuestionBlock:
    all_steps: list[SolutionStep] = []
    answers: list[str] = []
    num = 1
    for var_name, a, b in targets:
        var_tex = _var_to_latex(var_name)
        sub_steps, r, theta = _build_polar_steps_for_single(var_name, a, b, start_num=num)
        all_steps.extend(sub_steps)
        num += len(sub_steps)
        trig_tex = rf"{var_tex} = {_fmt_trig_form(r, theta)}"
        answers.append(trig_tex)
        if len(targets) > 1:
            all_steps.append(
                _step(
                    num,
                    trig_tex,
                    connector_km="នោះ",
                    explanation_km="សរសេរជាទម្រង់ត្រីកោណមាត្រ r(cos θ + i sin θ) ។",
                    explanation_en="Write in trigonometric form r(cos θ + i sin θ).",
                )
            )
            num += 1

    final_tex = r" \quad;\quad ".join(answers)
    all_steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ទម្រង់ត្រីកោណមាត្រចុងក្រោយ។",
            explanation_en="Final trigonometric form.",
        )
    )
    return ComplexQuestionBlock(
        question_id="trig_form",
        title_km=BLOCK_TITLES["trig_form"][0],
        title_en=BLOCK_TITLES["trig_form"][1],
        steps=all_steps,
        final_answer_latex=final_tex,
    )


def _build_exp_form_block(
    targets: list[tuple[str, sp.Expr, sp.Expr]],
) -> ComplexQuestionBlock:
    all_steps: list[SolutionStep] = []
    answers: list[str] = []
    num = 1
    for var_name, a, b in targets:
        var_tex = _var_to_latex(var_name)
        sub_steps, r, theta = _build_polar_steps_for_single(var_name, a, b, start_num=num)
        all_steps.extend(sub_steps)
        num += len(sub_steps)
        exp_tex = rf"{var_tex} = {_fmt_exp_form(r, theta)}"
        answers.append(exp_tex)

    final_tex = r" \quad;\quad ".join(answers)
    all_steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ទម្រង់អ៊ិចស្ប៉ូណង់ស្យែលចុងក្រោយ z = re^{iθ} ។",
            explanation_en="Final exponential form z = re^{iθ}.",
        )
    )
    return ComplexQuestionBlock(
        question_id="exp_form",
        title_km=BLOCK_TITLES["exp_form"][0],
        title_en=BLOCK_TITLES["exp_form"][1],
        steps=all_steps,
        final_answer_latex=final_tex,
    )


# ---------------------------------------------------------------------------
# De Moivre Powers (`z^n`)
# ---------------------------------------------------------------------------


def _build_power_block(
    queries: list[tuple[str, sp.Expr, sp.Expr, int]],
) -> tuple[ComplexQuestionBlock, list[tuple[str, sp.Expr, sp.Expr]]]:
    """
    Compute one or more powers `target^n` using De Moivre's Theorem (or mod 4 for `i^n`).
    Returns `(block, [(label, res_a, res_b), ...])`.
    """
    all_steps: list[SolutionStep] = []
    final_parts: list[str] = []
    plotted_powers: list[tuple[str, sp.Expr, sp.Expr]] = []
    num = 1

    for target_name, a, b, n in queries:
        var_tex = _var_to_latex(target_name)
        if abs(n) > _MAX_POWER_EXP_DEMOIVRE:
            raise ComplexInputError(
                "និទស្សន្តធំពេក មិនអាចគណនាបានទេ។",
                "Exponent magnitude exceeds safe limit.",
            )

        # Special clean case: target == i
        if a == 0 and b == 1:
            q, rem = divmod(n, 4)
            val_map = {
                0: (sp.Integer(1), sp.Integer(0), "1"),
                1: (sp.Integer(0), sp.Integer(1), "i"),
                2: (sp.Integer(-1), sp.Integer(0), "-1"),
                3: (sp.Integer(0), sp.Integer(-1), "-i"),
            }
            pa, pb, ptex = val_map[rem]
            assert sp.simplify(sp.I**n - (pa + pb * sp.I)) == 0
            all_steps.append(
                _step(
                    num,
                    rf"{var_tex}^{{{n}}} = i^{{4({q})+{rem}}} = {ptex}",
                    connector_km="គេបាន",
                    explanation_km="ប្រើលក្ខណៈ i⁴ = 1 ដើម្បីសម្រួលស្វ័យគុណ i ។",
                    explanation_en="Apply i⁴ = 1 to reduce the power of i.",
                )
            )
            num += 1
            final_parts.append(rf"{var_tex}^{{{n}}} = {ptex}")
            plotted_powers.append((f"{var_tex}^{{{n}}}", pa, pb))
            continue

        _, r, theta = _modulus_and_arg(a, b)
        if r == 0:
            if n <= 0:
                raise ComplexInputError(
                    "មិនអាចគណនា 0 ស្វ័យគុណសូន្យ ឬអវិជ្ជមានបានទេ។",
                    "Cannot raise 0 to a zero or negative exponent.",
                )
            all_steps.append(
                _step(
                    num,
                    rf"{var_tex}^{{{n}}} = 0^{{{n}}} = 0",
                    connector_km="គេបាន",
                    explanation_km="0 ស្វ័យគុណវិជ្ជមានស្មើ 0 ។",
                    explanation_en="Any positive power of 0 equals 0.",
                )
            )
            num += 1
            final_parts.append(rf"{var_tex}^{{{n}}} = 0")
            plotted_powers.append((f"{var_tex}^{{{n}}}", sp.Integer(0), sp.Integer(0)))
            continue

        r_n = _clean_real(r**n)
        raw_angle = sp.simplify(sp.Integer(n) * theta)
        norm_angle = _normalize_principal_angle(raw_angle)
        res_a = _clean_real(r_n * sp.cos(norm_angle))
        res_b = _clean_real(r_n * sp.sin(norm_angle))
        # Independent SymPy check when exponent is moderate
        if abs(n) <= _MAX_POWER_EXP_DIRECT:
            direct = sp.expand((a + b * sp.I) ** n)
            assert sp.simplify(direct - (res_a + res_b * sp.I)) == 0

        res_tex = _fmt_complex(res_a, res_b)
        trig_base = _fmt_trig_form(r, theta)
        ang_raw_tex = _fmt_angle_in_trig(raw_angle)
        ang_norm_tex = _fmt_angle_in_trig(norm_angle)
        r_tex = sp.latex(r)
        r_n_tex = sp.latex(r_n)
        r_pow_tex = rf"\left({r_tex}\right)^{{{n}}}" if (r_tex.startswith(r"\sqrt") or r_tex.startswith(r"\frac") or isinstance(r, sp.Mul)) else rf"{r_tex}^{{{n}}}"

        all_steps.append(
            _step(
                num,
                rf"{var_tex} = {trig_base}",
                connector_km="គេមាន",
                explanation_km="សរសេរគោលក្នុងទម្រង់ត្រីកោណមាត្រ មុនពេលប្រើទ្រឹស្តីបទដឺម័រ។",
                explanation_en="Write the base in trigonometric form before applying De Moivre's Theorem.",
            )
        )
        num += 1
        all_steps.append(
            _step(
                num,
                rf"{var_tex}^{{{n}}} = {r_pow_tex}\left[\cos\left({n} \cdot {sp.latex(theta)}\right) + i\sin\left({n} \cdot {sp.latex(theta)}\right)\right]",
                connector_km="តាមរូបមន្ត",
                explanation_km="អនុវត្តទ្រឹស្តីបទដឺម័រ zⁿ = rⁿ[cos(nθ) + i sin(nθ)] ។",
                explanation_en="Apply De Moivre's Theorem zⁿ = rⁿ[cos(nθ) + i sin(nθ)].",
            )
        )
        num += 1
        if sp.simplify(raw_angle - norm_angle) != 0:
            all_steps.append(
                _step(
                    num,
                    rf"= {r_n_tex}\left(\cos {ang_raw_tex} + i\sin {ang_raw_tex}\right) = {r_n_tex}\left(\cos {ang_norm_tex} + i\sin {ang_norm_tex}\right) = {res_tex}",
                    is_continuation=True,
                    explanation_km="សម្រួលមុំម៉ូឌុល 2π រួចគណនាតម្លៃពិជគណិតពិតប្រាកដ។",
                    explanation_en="Reduce the angle modulo 2π and evaluate the exact algebraic value.",
                )
            )
        else:
            all_steps.append(
                _step(
                    num,
                    rf"= {r_n_tex}\left(\cos {ang_norm_tex} + i\sin {ang_norm_tex}\right) = {res_tex}",
                    is_continuation=True,
                    explanation_km="គណនាតម្លៃ cos និង sin រួចសម្រួលជាទម្រង់ពិជគណិត។",
                    explanation_en="Evaluate cos and sin to obtain the exact algebraic form.",
                )
            )
        num += 1
        final_parts.append(rf"{var_tex}^{{{n}}} = {res_tex}")
        plotted_powers.append((f"{var_tex}^{{{n}}}", res_a, res_b))

    final_tex = r" \quad;\quad ".join(final_parts)
    all_steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="ចម្លើយស្វ័យគុណចុងក្រោយ។",
            explanation_en="Final power result.",
        )
    )
    return (
        ComplexQuestionBlock(
            question_id="power",
            title_km=BLOCK_TITLES["power"][0],
            title_en=BLOCK_TITLES["power"][1],
            steps=all_steps,
            final_answer_latex=final_tex,
        ),
        plotted_powers,
    )


# ---------------------------------------------------------------------------
# n-th Roots (`z^n = w`)
# ---------------------------------------------------------------------------


def _build_nth_roots_block(
    degree: int,
    a: sp.Expr,
    b: sp.Expr,
    rhs_label: str = "w",
) -> tuple[ComplexQuestionBlock, list[tuple[str, sp.Expr, sp.Expr]], Optional[float]]:
    if degree < 2 or degree > 12:
        raise ComplexInputError(
            "ដឺក្រេឫស n ត្រូវស្ថិតនៅចន្លោះពី 2 ដល់ 12 ។",
            "Root degree n must be between 2 and 12.",
        )

    w_val = a + b * sp.I
    w_tex = _fmt_complex(a, b)
    _, r, theta = _modulus_and_arg(a, b)

    if r == 0:
        steps = [
            _step(
                1,
                rf"z^{{{degree}}} = 0",
                connector_km="គេមាន",
                explanation_km="សមីការរកឫសទី n នៃ 0 ។",
                explanation_en="Equation for the n-th roots of 0.",
            ),
            _step(
                2,
                r"\boxed{z = 0}",
                connector_km="ដូចនេះ",
                explanation_km="មានឫសតែមួយគឺ z = 0 ។",
                explanation_en="The only root is z = 0.",
            ),
        ]
        return (
            ComplexQuestionBlock(
                question_id="nth_roots",
                title_km=BLOCK_TITLES["nth_roots"][0],
                title_en=BLOCK_TITLES["nth_roots"][1],
                steps=steps,
                final_answer_latex="z = 0",
            ),
            [("w_0", sp.Integer(0), sp.Integer(0))],
            None,
        )

    r_root = _clean_real(sp.root(r, degree))
    r_root_tex = sp.latex(r_root)
    trig_w = _fmt_trig_form(r, theta)
    theta_tex = sp.latex(theta)

    steps: list[SolutionStep] = [
        _step(
            1,
            rf"z^{{{degree}}} = {w_tex} = {trig_w}",
            connector_km="គេមាន",
            explanation_km="សរសេរអង្គទី២ក្នុងទម្រង់ត្រីកោណមាត្រ។",
            explanation_en="Write the right-hand side in trigonometric form.",
        ),
        _step(
            2,
            rf"w_k = {r_root_tex}\left[\cos\left(\frac{{{theta_tex} + 2k\pi}}{{{degree}}}\right) + i\sin\left(\frac{{{theta_tex} + 2k\pi}}{{{degree}}}\right)\right],\; k \in \{{0, 1, \dots, {degree - 1}\}}",
            connector_km="តាមរូបមន្ត",
            explanation_km="អនុវត្តរូបមន្តឫសទី n នៃចំនួនកុំផ្លិច។",
            explanation_en="Apply the n-th roots formula in polar form.",
        ),
    ]

    roots_data: list[tuple[str, sp.Expr, sp.Expr]] = []
    root_tex_list: list[str] = []
    num = 3
    for k in range(degree):
        ang_k = _normalize_principal_angle(
            sp.simplify((theta + 2 * sp.Integer(k) * sp.pi) / sp.Integer(degree))
        )
        # Keep raw positive progression angle for polar display `theta_k = (theta + 2k*pi)/n`
        disp_ang_k = sp.simplify((theta + 2 * sp.Integer(k) * sp.pi) / sp.Integer(degree))
        rk_a = _clean_real(r_root * sp.cos(ang_k))
        rk_b = _clean_real(r_root * sp.sin(ang_k))
        # Verify w_k^n == w symbolically
        wk_polar = r_root * (sp.cos(disp_ang_k) + sp.I * sp.sin(disp_ang_k))
        assert sp.simplify(sp.expand_complex(wk_polar**degree) - w_val) == 0

        polar_tex = _fmt_trig_form(r_root, disp_ang_k)
        alg_tex = _fmt_complex(rk_a, rk_b)
        # Show algebraic form next to polar form if it doesn't contain unsimplified cos/sin
        if not (rk_a.has(sp.cos, sp.sin) or rk_b.has(sp.cos, sp.sin)):
            line_tex = rf"w_{{{k}}} = {polar_tex} = {alg_tex}"
            root_tex_list.append(rf"w_{{{k}}} = {alg_tex}")
        else:
            line_tex = rf"w_{{{k}}} = {polar_tex}"
            root_tex_list.append(line_tex)

        steps.append(
            _step(
                num,
                line_tex,
                connector_km=f"ចំពោះ k = {k}" if k == 0 else "",
                is_continuation=(k > 0),
                explanation_km=f"ជំនួស k = {k} ដើម្បីរកឫស w_{k} ។",
                explanation_en=f"Substitute k = {k} to obtain root w_{k}.",
            )
        )
        num += 1
        roots_data.append((f"w_{k}", rk_a, rk_b))

    final_tex = r",\;\; ".join(root_tex_list)
    steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km=f"ឫសទី {degree} ទាំង {degree} នៃ {rhs_label} ។",
            explanation_en=f"All {degree} distinct {degree}-th roots of {rhs_label}.",
        )
    )
    radius_float = round(float(sp.N(r_root, 12)), 6)
    return (
        ComplexQuestionBlock(
            question_id="nth_roots",
            title_km=BLOCK_TITLES["nth_roots"][0],
            title_en=BLOCK_TITLES["nth_roots"][1],
            steps=steps,
            final_answer_latex=final_tex,
        ),
        roots_data,
        radius_float,
    )


# ---------------------------------------------------------------------------
# Chained Polar Quotient / Product of Powers (BacII 2025 Pattern)
# ---------------------------------------------------------------------------

@dataclass
class _PolarRatioMatch:
    """Represents `Z = k * prod(var_j ** exp_j)` built strictly from defined variables."""

    scalar: sp.Expr
    factors: list[tuple[str, int]]  # (canonical_var_name, signed_int_exponent)


def _match_polar_power_product(
    parsed_expr: sp.Expr,
    sym_to_name: dict[sp.Symbol, str],
) -> Optional[_PolarRatioMatch]:
    """
    Detect expressions like `z_1^7 / z_2^6` or `z_1^3 * z_2^2` where exponents
    exceed 2 so we can render the official BacII polar/De Moivre derivation!
    """
    if not parsed_expr.free_symbols:
        return None
    # Express as a product of powers
    scalar = sp.Integer(1)
    factors: list[tuple[str, int]] = []
    args = parsed_expr.args if isinstance(parsed_expr, sp.Mul) else (parsed_expr,)
    has_high_power = False

    for arg in args:
        if not arg.free_symbols:
            scalar = sp.simplify(scalar * arg)
        elif isinstance(arg, sp.Symbol) and arg in sym_to_name:
            factors.append((sym_to_name[arg], 1))
        elif isinstance(arg, sp.Pow) and isinstance(arg.base, sp.Symbol) and arg.base in sym_to_name and arg.exp.is_Integer:
            exp_int = int(arg.exp)
            if abs(exp_int) >= 3:
                has_high_power = True
            factors.append((sym_to_name[arg.base], exp_int))
        else:
            return None

    if not factors or not has_high_power:
        return None
    return _PolarRatioMatch(scalar=scalar, factors=factors)


def _build_chained_eval_block(
    definitions: list[ComplexVariableDef],
) -> tuple[ComplexQuestionBlock, dict[str, tuple[sp.Expr, sp.Expr]], list[str]]:
    """
    Evaluate chained variable definitions sequentially (`z_1`, `z_2`, `Z`, ...).
    Automatically uses authentic BacII polar/De Moivre steps for power quotients
    like `Z = z_1^7 / z_2^6` and algebraic expansion for products/sums.
    """
    if not definitions:
        raise ComplexInputError(
            "សូមបញ្ចូលយ៉ាងតិចមួយនិយមន័យអថេរ (ឧ. z_1 = ...)។",
            "Please provide at least one variable definition (e.g. z_1 = ...).",
        )

    env_vals: dict[str, tuple[sp.Expr, sp.Expr]] = {}
    env_syms: dict[str, sp.Symbol] = {}
    sym_to_name: dict[sp.Symbol, str] = {}
    order: list[str] = []
    steps: list[SolutionStep] = []
    final_parts: list[str] = []
    num = 1

    for defn in definitions:
        cname = _canonical_var_name(defn.name)
        if not _VAR_NAME_RE.fullmatch(cname) or cname.lower() in ("i", "e"):
            raise ComplexInputError(
                f"ឈ្មោះអថេរ `{defn.name}` មិនត្រឹមត្រូវ។",
                f"Invalid variable name `{defn.name}`.",
            )
        var_tex = _var_to_latex(cname)

        # Check pure i^n shorthand first
        pure_i_exp = _match_pure_i_power(defn.expression)
        if pure_i_exp is not None and not env_syms:
            _, a, b = _build_pure_i_power_block(pure_i_exp, var_tex)
            q, rem = divmod(pure_i_exp, 4)
            res_tex = _fmt_complex(a, b)
            steps.append(
                _step(
                    num,
                    rf"{var_tex} = i^{{{pure_i_exp}}} = i^{{4({q})+{rem}}} = {res_tex}",
                    connector_km="គេបាន",
                    explanation_km="សម្រួលស្វ័យគុណនៃ i ដោយប្រើ i⁴ = 1 ។",
                    explanation_en="Simplify the power of i using i⁴ = 1.",
                )
            )
            num += 1
            env_vals[cname] = (a, b)
            sym = sp.Symbol(f"v_{len(env_syms)}")
            env_syms[cname] = sym
            sym_to_name[sym] = cname
            order.append(cname)
            final_parts.append(rf"{var_tex} = {res_tex}")
            continue

        parsed = parse_complex_expression(defn.expression, extra_symbols=env_syms)
        polar_match = _match_polar_power_product(parsed, sym_to_name)

        if polar_match is not None and all(
            _modulus_and_arg(*env_vals[fn])[1] != 0 for fn, _ in polar_match.factors
        ):
            # Official BacII 2025 Polar/De Moivre evaluation of Z = z_1^p / z_2^q
            sc_a, sc_b = _to_re_im(polar_match.scalar)
            _, sc_r, sc_th = _modulus_and_arg(sc_a, sc_b)
            if sc_r == 0:
                a_val, b_val = sp.Integer(0), sp.Integer(0)
            else:
                steps.append(
                    _step(
                        num,
                        rf"{var_tex} = {_normalize_latex_input(defn.expression)}",
                        connector_km="គេមាន",
                        explanation_km="កន្សោមស្វ័យគុណនៃចំនួនកុំផ្លិចដែលត្រូវគណនាតាមទម្រង់ត្រីកោណមាត្រ។",
                        explanation_en="Complex power expression to evaluate via polar / De Moivre form.",
                    )
                )
                num += 1

                # Show trig form of each referenced base variable
                mod_num_terms: list[str] = []
                mod_den_terms: list[str] = []
                arg_terms: list[str] = []
                total_r = sc_r
                total_th = sc_th

                if sc_r != 1:
                    mod_num_terms.append(sp.latex(sc_r))
                if sc_th != 0:
                    arg_terms.append(sp.latex(sc_th))

                for fname, fexp in polar_match.factors:
                    fa, fb = env_vals[fname]
                    _, fr, fth = _modulus_and_arg(fa, fb)
                    f_tex = _var_to_latex(fname)
                    steps.append(
                        _step(
                            num,
                            rf"{f_tex} = {_fmt_complex(fa, fb)} = {_fmt_trig_form(fr, fth)}",
                            connector_km="ដោយ",
                            explanation_km=f"សរសេរ {fname} ក្នុងទម្រង់ត្រីកោណមាត្រ (|z| និង arg(z)) ។",
                            explanation_en=f"Express {fname} in trigonometric form (modulus and argument).",
                        )
                    )
                    num += 1

                    total_r = _clean_real(total_r * (fr**fexp))
                    total_th = sp.simplify(total_th + sp.Integer(fexp) * fth)

                    fr_tex = sp.latex(fr)
                    base_pow = (
                        rf"\left({fr_tex}\right)^{{{abs(fexp)}}}"
                        if (fr_tex.startswith(r"\sqrt") or isinstance(fr, sp.Mul) or fr_tex.startswith(r"\frac"))
                        else rf"{fr_tex}^{{{abs(fexp)}}}"
                    )
                    if fexp > 0:
                        mod_num_terms.append(base_pow)
                        arg_terms.append(rf"{fexp}\left({sp.latex(fth)}\right)")
                    else:
                        mod_den_terms.append(base_pow)
                        arg_terms.append(rf"- {abs(fexp)}\left({sp.latex(fth)}\right)")

                norm_th = _normalize_principal_angle(total_th)
                num_str = r" \cdot ".join(mod_num_terms) or "1"
                den_str = r" \cdot ".join(mod_den_terms)
                mod_formula = (
                    rf"\frac{{{num_str}}}{{{den_str}}}"
                    if mod_den_terms
                    else num_str
                )
                steps.append(
                    _step(
                        num,
                        rf"\left|{var_tex}\right| = {mod_formula} = {sp.latex(total_r)}",
                        connector_km="គេបាន",
                        explanation_km="គណនាម៉ូឌុលតាមលក្ខណៈ |z₁ᵖ / z₂^q| = |z₁|ᵖ / |z₂|^q ។",
                        explanation_en="Compute modulus using |z₁ᵖ / z₂^q| = |z₁|ᵖ / |z₂|^q.",
                    )
                )
                num += 1

                arg_expr_str = " + ".join(arg_terms).replace("+ - ", "- ")
                if sp.simplify(total_th - norm_th) != 0:
                    arg_line = rf"\arg({var_tex}) = {arg_expr_str} = {sp.latex(total_th)} \equiv {sp.latex(norm_th)} \pmod{{2\pi}}"
                else:
                    arg_line = rf"\arg({var_tex}) = {arg_expr_str} = {sp.latex(norm_th)}"
                steps.append(
                    _step(
                        num,
                        arg_line,
                        is_continuation=True,
                        explanation_km="គណនាអាគុយម៉ង់តាមលក្ខណៈ arg(z₁ᵖ / z₂^q) = p·arg(z₁) - q·arg(z₂) ។",
                        explanation_en="Compute argument using arg(z₁ᵖ / z₂^q) = p·arg(z₁) - q·arg(z₂).",
                    )
                )
                num += 1

                a_val = _clean_real(total_r * sp.cos(norm_th))
                b_val = _clean_real(total_r * sp.sin(norm_th))

                # Independent SymPy direct verification!
                subst_direct = {env_syms[k]: v[0] + v[1] * sp.I for k, v in env_vals.items()}
                direct_a, direct_b = _to_re_im(parsed.subs(subst_direct))
                assert sp.simplify(a_val - direct_a) == 0 and sp.simplify(b_val - direct_b) == 0

                res_tex = _fmt_complex(a_val, b_val)
                trig_tex = _fmt_trig_form(total_r, norm_th)
                steps.append(
                    _step(
                        num,
                        rf"{var_tex} = {trig_tex} = {res_tex}",
                        connector_km="នោះ",
                        explanation_km="បំប្លែងពីទម្រង់ត្រីកោណមាត្រទៅជាទម្រង់ពិជគណិត។",
                        explanation_en="Convert from trigonometric form back to exact algebraic form.",
                    )
                )
                num += 1
        else:
            subst_map = {env_syms[k]: v[0] + v[1] * sp.I for k, v in env_vals.items()}
            evaluated = parsed.subs(subst_map)
            a_val, b_val = _to_re_im(evaluated)
            res_tex = _fmt_complex(a_val, b_val)
            raw_clean = _normalize_latex_input(defn.expression)

            if raw_clean.replace(" ", "") == res_tex.replace(" ", ""):
                steps.append(
                    _step(
                        num,
                        rf"{var_tex} = {res_tex}",
                        connector_km="គេមាន",
                        explanation_km=f"តម្លៃកំណត់នៃ {cname} ។",
                        explanation_en=f"Given value of {cname}.",
                    )
                )
                num += 1
            else:
                # Show substitution line if it references previous variables
                if parsed.free_symbols:
                    sub_preview = raw_clean
                    for fname in sorted(env_vals.keys(), key=len, reverse=True):
                        fa, fb = env_vals[fname]
                        ftex = _fmt_complex(fa, fb)
                        ftex_wrapped = rf"\left({ftex}\right)" if (fa != 0 and fb != 0) else ftex
                        f_lat = _var_to_latex(fname)
                        sub_preview = sub_preview.replace(f_lat, ftex_wrapped).replace(fname, ftex_wrapped)
                    steps.append(
                        _step(
                            num,
                            rf"{var_tex} = {raw_clean} = {sub_preview} = {res_tex}",
                            connector_km="គេបាន",
                            explanation_km=f"ជំនួសតម្លៃអថេរមុនៗ ដើម្បីគណនា {cname} ។",
                            explanation_en=f"Substitute previously computed values to evaluate {cname}.",
                        )
                    )
                else:
                    steps.append(
                        _step(
                            num,
                            rf"{var_tex} = {raw_clean} = {res_tex}",
                            connector_km="គេបាន",
                            explanation_km=f"ពង្រីក និងសម្រួល {cname} ជាទម្រង់ពិជគណិត a + bi ។",
                            explanation_en=f"Expand and simplify {cname} into algebraic form a + bi.",
                        )
                    )
                num += 1

        env_vals[cname] = (a_val, b_val)
        sym = sp.Symbol(f"v_{len(env_syms)}")
        env_syms[cname] = sym
        sym_to_name[sym] = cname
        order.append(cname)
        final_parts.append(rf"{var_tex} = {_fmt_complex(a_val, b_val)}")

    final_tex = r" \quad;\quad ".join(final_parts)
    steps.append(
        _step(
            num,
            rf"\boxed{{{final_tex}}}",
            connector_km="ដូចនេះ",
            explanation_km="លទ្ធផលទម្រង់ពិជគណិតនៃអថេរទាំងអស់។",
            explanation_en="Final algebraic values of all defined variables.",
        )
    )
    return (
        ComplexQuestionBlock(
            question_id="chained_eval",
            title_km=BLOCK_TITLES["chained_eval"][0],
            title_en=BLOCK_TITLES["chained_eval"][1],
            steps=steps,
            final_answer_latex=final_tex,
        ),
        env_vals,
        order,
    )


# ---------------------------------------------------------------------------
# Equation Solver in C (`solve_equation`)
# ---------------------------------------------------------------------------


def _exact_complex_sqrt(delta: sp.Expr) -> sp.Expr:
    """Return an exact symbolic square root `d` satisfying `d^2 == delta`."""
    da, db = _to_re_im(delta)
    if db == 0:
        if da.is_real and da.is_number and float(sp.N(da)) < 0:
            return _clean_real(sp.sqrt(-da)) * sp.I
        return _clean_real(sp.sqrt(da))
    _, r, _ = _modulus_and_arg(da, db)
    u = _clean_real(sp.sqrt((r + da) / 2))
    v = _clean_real(sp.sqrt((r - da) / 2))
    sgn = sp.Integer(1) if float(sp.N(db)) >= 0 else sp.Integer(-1)
    root = u + sgn * v * sp.I
    assert sp.simplify(sp.expand(root**2) - (da + db * sp.I)) == 0
    return root


def _solve_complex_equation(
    raw_eq: str,
) -> tuple[
    ComplexQuestionBlock,
    list[tuple[str, sp.Expr, sp.Expr]],
    Optional[float],
]:
    """
    Solve an equation in `z` (and optionally `\\overline{z}`) over `C`:
      1. Linear equation with `z` and `\\overline{z}` -> `z = x + yi`, 2x2 real system
      2. Pure power equation `z^n = w` -> n-th roots
      3. Quadratic equation `az^2 + bz + c = 0` -> exact discriminant `Delta`
      4. Linear equation `az + b = 0` -> exact rationalized `z = -b/a`
    Returns `(block, roots_list, optional_circle_radius)`.
    """
    cleaned = _normalize_latex_input(raw_eq)
    if cleaned.count("=") != 1:
        raise ComplexInputError(
            "សមីការត្រូវមានសញ្ញា `=` តែមួយគត់ (ឧ. z² + 4z + 16 = 0)។",
            "Equation must contain exactly one `=` sign (e.g. z² + 4z + 16 = 0).",
        )
    lhs_raw, rhs_raw = [part.strip() for part in cleaned.split("=", 1)]
    if not lhs_raw or not rhs_raw:
        raise ComplexInputError(
            "សមីការមិនពេញលេញ (ខ្វះអង្គទី១ ឬអង្គទី២)។",
            "Incomplete equation (missing left or right side).",
        )

    z_sym = sp.Symbol("z")
    lhs = parse_complex_expression(lhs_raw, extra_symbols={"z": z_sym})
    rhs = parse_complex_expression(rhs_raw, extra_symbols={"z": z_sym})
    diff = sp.expand(lhs - rhs)

    if not diff.has(z_sym):
        raise ComplexInputError(
            "សមីការត្រូវតែមានអញ្ញាត z ។",
            "Equation must contain the complex variable z.",
        )

    # Case 1: Contains `conjugate(z)` -> MoEYS `តាង z = x + yi (x, y in R)` method!
    if diff.has(sp.conjugate):
        x_sym = sp.Symbol("x", real=True)
        y_sym = sp.Symbol("y", real=True)
        sub_diff = sp.expand(
            diff.subs(sp.conjugate(z_sym), x_sym - y_sym * sp.I).subs(z_sym, x_sym + y_sym * sp.I)
        )
        re_eq = sp.expand(sp.re(sub_diff))
        im_eq = sp.expand(sp.im(sub_diff))

        # Verify linearity in (x, y)
        try:
            poly_re = sp.Poly(re_eq, x_sym, y_sym)
            poly_im = sp.Poly(im_eq, x_sym, y_sym)
            if poly_re.total_degree() > 1 or poly_im.total_degree() > 1:
                raise ComplexInputError(
                    "សមីការមាន z និង z̄ ដឺក្រេខ្ពស់ជាង 1 មិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។",
                    "Nonlinear equations mixing z and conjugate(z) are not yet supported.",
                )
        except sp.PolynomialError:
            raise ComplexInputError(
                "មិនអាចដោះស្រាយសមីការដែលមាន z និង z̄ នេះបានទេ។",
                "Could not solve this equation involving z and conjugate(z).",
            ) from None

        # Format clean `ax + by = c` for each equation in the 2x2 system
        def _fmt_lin(expr_zero: sp.Expr) -> str:
            c0 = sp.simplify(expr_zero.subs({x_sym: 0, y_sym: 0}))
            lhs_xy = sp.simplify(expr_zero - c0)
            rhs_c = sp.simplify(-c0)
            return rf"{sp.latex(lhs_xy)} = {sp.latex(rhs_c)}"

        sol_dict = sp.solve([re_eq, im_eq], [x_sym, y_sym], dict=True)
        steps: list[SolutionStep] = [
            _step(
                1,
                cleaned,
                connector_km="គេមាន",
                explanation_km="សមីការកុំផ្លិចដែលមានទាំង z និង z̄ ។",
                explanation_en="Given complex equation containing both z and its conjugate.",
            ),
            _step(
                2,
                r"z = x + yi \;\;(x, y \in \mathbb{R}) \Rightarrow \overline{z} = x - yi",
                connector_km="តាង",
                explanation_km="តាង z = x + yi ដោយ x, y ជាចំនួនពិត នោះ z̄ = x - yi ។",
                explanation_en="Let z = x + yi with real x, y, so conjugate(z) = x - yi.",
            ),
            _step(
                3,
                rf"\left({sp.latex(re_eq)}\right) + \left({sp.latex(im_eq)}\right)i = 0",
                connector_km="គេបាន",
                explanation_km="ជំនួស z និង z̄ ចូលសមីការ រួចផ្ដុំផ្នែកពិត និងផ្នែកនិម្មិត។",
                explanation_en="Substitute z and conjugate(z), then group real and imaginary parts.",
            ),
            _step(
                4,
                rf"\Leftrightarrow \begin{{cases}} {_fmt_lin(re_eq)} \\ {_fmt_lin(im_eq)} \end{{cases}}",
                is_continuation=True,
                explanation_km="ចំនួនកុំផ្លិចស្មើ 0 លុះត្រាតែផ្នែកពិតស្មើ 0 និងផ្នែកនិម្មិតស្មើ 0 ។",
                explanation_en="A complex number is 0 iff both its real and imaginary parts equal 0.",
            ),
        ]

        if not sol_dict:
            steps.append(
                _step(
                    5,
                    r"\boxed{S = \varnothing}",
                    connector_km="ដូចនេះ",
                    explanation_km="ប្រព័ន្ធសមីការគ្មានចម្លើយ ដូចនេះសមីការគ្មានឫស។",
                    explanation_en="The linear system is inconsistent, so there is no solution.",
                )
            )
            return (
                ComplexQuestionBlock(
                    question_id="solve_equation",
                    title_km=BLOCK_TITLES["solve_equation"][0],
                    title_en=BLOCK_TITLES["solve_equation"][1],
                    steps=steps,
                    final_answer_latex=r"S = \varnothing",
                ),
                [],
                None,
            )

        sol = sol_dict[0]
        if x_sym not in sol or y_sym not in sol or sol[x_sym].free_symbols or sol[y_sym].free_symbols:
            raise ComplexInputError(
                "សមីការមានចម្លើយអនន្ត (ប្រព័ន្ធមិនឯករាជ្យ)។",
                "Equation has infinitely many solutions (dependent system).",
            )

        x_val = _clean_real(sol[x_sym])
        y_val = _clean_real(sol[y_sym])
        z_val = x_val + y_val * sp.I
        # Independent SymPy verification back in original equation!
        check = sp.simplify(
            diff.subs(sp.conjugate(z_sym), sp.conjugate(z_val)).subs(z_sym, z_val)
        )
        assert check == 0

        z_tex = _fmt_complex(x_val, y_val)
        steps.append(
            _step(
                5,
                rf"\Leftrightarrow \begin{{cases}} x = {sp.latex(x_val)} \\ y = {sp.latex(y_val)} \end{{cases}}",
                is_continuation=True,
                explanation_km="ដោះស្រាយប្រព័ន្ធសមីការដឺក្រេទី១ មានពីរអញ្ញាត x និង y ។",
                explanation_en="Solve the 2×2 real linear system for x and y.",
            )
        )
        final_tex = rf"z = {z_tex}"
        steps.append(
            _step(
                6,
                rf"\boxed{{{final_tex}}}",
                connector_km="ដូចនេះ",
                explanation_km="ជំនួស x និង y ចូល z = x + yi ដើម្បីបានចម្លើយចុងក្រោយ។",
                explanation_en="Substitute x and y into z = x + yi for the final solution.",
            )
        )
        return (
            ComplexQuestionBlock(
                question_id="solve_equation",
                title_km=BLOCK_TITLES["solve_equation"][0],
                title_en=BLOCK_TITLES["solve_equation"][1],
                steps=steps,
                final_answer_latex=final_tex,
            ),
            [("z", x_val, y_val)],
            None,
        )

    # Polynomial equation in z
    try:
        poly = sp.Poly(diff, z_sym)
    except sp.PolynomialError:
        raise ComplexInputError(
            "សូមបញ្ចូលសមីការពហុធាដឺក្រេទី១ ទី២ ឬ zⁿ = w ក្នុង ℂ ។",
            "Please enter a linear, quadratic, or z^n = w polynomial equation in ℂ.",
        ) from None

    deg = poly.degree()
    coeffs = poly.all_coeffs()

    # Case 2: Linear `a*z + b = 0`
    if deg == 1:
        a_c, b_c = coeffs[0], coeffs[1]
        z_sol = sp.simplify(-b_c / a_c)
        ra, rb = _to_re_im(z_sol)
        assert sp.simplify(diff.subs(z_sym, ra + rb * sp.I)) == 0
        z_tex = _fmt_complex(ra, rb)
        final_tex = rf"z = {z_tex}"
        steps = [
            _step(
                1,
                cleaned,
                connector_km="គេមាន",
                explanation_km="សមីការដឺក្រេទី១ ក្នុង ℂ ។",
                explanation_en="Linear equation in ℂ.",
            ),
            _step(
                2,
                rf"z = \frac{{{sp.latex(sp.simplify(-b_c))}}}{{{sp.latex(sp.simplify(a_c))}}} = {z_tex}",
                connector_km="គេបាន",
                explanation_km="ញែកអញ្ញាត z និងបំបាត់ i នៅភាគបែង។",
                explanation_en="Isolate z and simplify to algebraic form.",
            ),
            _step(
                3,
                rf"\boxed{{{final_tex}}}",
                connector_km="ដូចនេះ",
                explanation_km="ឫសចុងក្រោយនៃសមីការ។",
                explanation_en="Final root of the equation.",
            ),
        ]
        return (
            ComplexQuestionBlock(
                question_id="solve_equation",
                title_km=BLOCK_TITLES["solve_equation"][0],
                title_en=BLOCK_TITLES["solve_equation"][1],
                steps=steps,
                final_answer_latex=final_tex,
            ),
            [("z", ra, rb)],
            None,
        )

    # Case 3: Pure power equation `a*z^n + c = 0` for `n >= 3` (or `n == 2` if `b == 0` and complex `w`)
    if deg >= 3 and all(c == 0 for c in coeffs[1:-1]):
        rhs_val = sp.simplify(-coeffs[-1] / coeffs[0])
        wa, wb = _to_re_im(rhs_val)
        root_block, roots_list, radius = _build_nth_roots_block(deg, wa, wb, rhs_label=_fmt_complex(wa, wb))
        # Return as `solve_equation` block so equation-mode UI shows it cleanly
        eq_block = ComplexQuestionBlock(
            question_id="solve_equation",
            title_km=BLOCK_TITLES["solve_equation"][0],
            title_en=BLOCK_TITLES["solve_equation"][1],
            steps=root_block.steps,
            final_answer_latex=root_block.final_answer_latex,
        )
        return eq_block, roots_list, radius

    # Case 4: Quadratic `a*z^2 + b*z + c = 0`
    if deg == 2:
        a_c, b_c, c_c = coeffs[0], coeffs[1], coeffs[2]
        delta = sp.expand(b_c**2 - 4 * a_c * c_c)
        da, db = _to_re_im(delta)
        delta_tex = _fmt_complex(da, db)

        steps = [
            _step(
                1,
                cleaned,
                connector_km="គេមាន",
                explanation_km="សមីការដឺក្រេទី២ ក្នុង ℂ ។",
                explanation_en="Quadratic equation in ℂ.",
            ),
            _step(
                2,
                rf"\Delta = ({sp.latex(b_c)})^2 - 4({sp.latex(a_c)})({sp.latex(c_c)}) = {delta_tex}",
                connector_km="គេបាន",
                explanation_km="គណនាឌីស្គ្រីមីណង់ Δ = b² - 4ac ។",
                explanation_en="Compute the discriminant Δ = b² - 4ac.",
            ),
        ]

        if da == 0 and db == 0:
            z0 = sp.simplify(-b_c / (2 * a_c))
            r0a, r0b = _to_re_im(z0)
            assert sp.simplify(diff.subs(z_sym, r0a + r0b * sp.I)) == 0
            z0_tex = _fmt_complex(r0a, r0b)
            final_tex = rf"z_1 = z_2 = {z0_tex}"
            steps.append(
                _step(
                    3,
                    rf"\Delta = 0 \Rightarrow {final_tex}",
                    connector_km="ដោយ",
                    explanation_km="Δ = 0 សមីការមានឫសឌុប z₁ = z₂ = -b/(2a) ។",
                    explanation_en="Δ = 0 gives a double root z₁ = z₂ = -b/(2a).",
                )
            )
            steps.append(
                _step(
                    4,
                    rf"\boxed{{{final_tex}}}",
                    connector_km="ដូចនេះ",
                    explanation_km="ចម្លើយឫសឌុប។",
                    explanation_en="Final double root.",
                )
            )
            return (
                ComplexQuestionBlock(
                    question_id="solve_equation",
                    title_km=BLOCK_TITLES["solve_equation"][0],
                    title_en=BLOCK_TITLES["solve_equation"][1],
                    steps=steps,
                    final_answer_latex=final_tex,
                ),
                [("z_1", r0a, r0b)],
                None,
            )

        sqrt_delta = _exact_complex_sqrt(da + db * sp.I)
        sda, sdb = _to_re_im(sqrt_delta)
        sd_tex = _fmt_complex(sda, sdb)

        if db == 0 and float(sp.N(da)) < 0:
            steps.append(
                _step(
                    3,
                    rf"\Delta = {delta_tex} = \left({sd_tex}\right)^2 < 0 \Rightarrow \sqrt{{\Delta}} = {sd_tex}",
                    connector_km="ដោយ",
                    explanation_km="ដោយ Δ < 0 សមីការមានឫសកុំផ្លិចឆ្លាស់គ្នាពីរ។",
                    explanation_en="Since Δ < 0, the quadratic has two complex conjugate roots.",
                )
            )
        else:
            steps.append(
                _step(
                    3,
                    rf"\delta^2 = \Delta = {delta_tex} \Rightarrow \delta = {sd_tex}",
                    connector_km="គេបាន",
                    explanation_km="រកឫសការេ δ នៃឌីស្គ្រីមីណង់ Δ ។",
                    explanation_en="Find a square root δ of the discriminant Δ.",
                )
            )

        z1 = sp.simplify((-b_c + sqrt_delta) / (2 * a_c))
        z2 = sp.simplify((-b_c - sqrt_delta) / (2 * a_c))
        z1a, z1b = _to_re_im(z1)
        z2a, z2b = _to_re_im(z2)
        # Independent SymPy verification of BOTH roots!
        assert sp.simplify(diff.subs(z_sym, z1a + z1b * sp.I)) == 0
        assert sp.simplify(diff.subs(z_sym, z2a + z2b * sp.I)) == 0

        z1_tex = _fmt_complex(z1a, z1b)
        z2_tex = _fmt_complex(z2a, z2b)
        steps.append(
            _step(
                4,
                rf"z_1 = \frac{{{sp.latex(sp.simplify(-b_c))} + {sd_tex}}}{{{sp.latex(sp.simplify(2 * a_c))}}} = {z1_tex}",
                connector_km="នោះ",
                explanation_km="គណនាឫសទី១ z₁ = (-b + √Δ) / (2a) ។",
                explanation_en="Compute the first root z₁ = (-b + √Δ) / (2a).",
            )
        )
        steps.append(
            _step(
                5,
                rf"z_2 = \frac{{{sp.latex(sp.simplify(-b_c))} - {sd_tex}}}{{{sp.latex(sp.simplify(2 * a_c))}}} = {z2_tex}",
                is_continuation=True,
                explanation_km="គណនាឫសទី២ z₂ = (-b - √Δ) / (2a) ។",
                explanation_en="Compute the second root z₂ = (-b - √Δ) / (2a).",
            )
        )
        final_tex = rf"z_1 = {z1_tex},\;\; z_2 = {z2_tex}"
        steps.append(
            _step(
                6,
                rf"\boxed{{{final_tex}}}",
                connector_km="ដូចនេះ",
                explanation_km="ឫសទាំងពីរនៃសមីការក្នុង ℂ ។",
                explanation_en="Both complex roots of the quadratic equation.",
            )
        )
        return (
            ComplexQuestionBlock(
                question_id="solve_equation",
                title_km=BLOCK_TITLES["solve_equation"][0],
                title_en=BLOCK_TITLES["solve_equation"][1],
                steps=steps,
                final_answer_latex=final_tex,
            ),
            [("z_1", z1a, z1b), ("z_2", z2a, z2b)],
            None,
        )

    raise ComplexInputError(
        f"សមីការដឺក្រេទី {deg} ទូទៅមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ (គាំទ្រដឺក្រេទី១ ទី២ និង zⁿ = w)។",
        f"General degree-{deg} complex polynomials are not yet supported (linear, quadratic, and z^n = w are supported).",
    )


# ---------------------------------------------------------------------------
# Public Entry Point (`solve_complex_request`)
# ---------------------------------------------------------------------------


def _split_inline_chained(raw: str) -> Optional[list[ComplexVariableDef]]:
    """
    If a user enters semicolon/newline-separated assignments in `expression`
    (e.g. `z_1 = \\sqrt{3} - i; z_2 = 2(1 - i); Z = z_1^7 / z_2^6`), parse them
    into structured `ComplexVariableDef` entries cleanly.
    """
    parts = [p.strip() for p in re.split(r"[;\n]+", raw.strip()) if p.strip()]
    if len(parts) < 2:
        return None
    defs: list[ComplexVariableDef] = []
    for part in parts:
        if "=" not in part:
            return None
        lhs, rhs = [s.strip() for s in part.split("=", 1)]
        cname = _canonical_var_name(lhs)
        if not _VAR_NAME_RE.fullmatch(cname) or not rhs:
            return None
        defs.append(ComplexVariableDef(name=cname, expression=rhs))
    return defs


def solve_complex_request(request: ComplexSolveRequest) -> ComplexSolveResponse:
    """Solve any Grade 12 Complex Numbers request with exact SymPy verification."""
    # Resolve effective input mode cleanly
    mode: ComplexInputMode = request.input_mode
    definitions = list(request.definitions)
    expr_str = (request.expression or "").strip()
    eq_str = (request.equation or "").strip()

    if definitions:
        mode = "chained"
    elif mode == "expression" and expr_str:
        inline_defs = _split_inline_chained(expr_str)
        if inline_defs:
            definitions = inline_defs
            mode = "chained"
        elif "=" in expr_str:
            # Distinguish `z = 2 + 3i` (assignment) vs `z^2 + 4z + 16 = 0` (equation)
            lhs_p, rhs_p = [p.strip() for p in expr_str.split("=", 1)]
            if _VAR_NAME_RE.fullmatch(_canonical_var_name(lhs_p)) and not re.search(r"(?<![A-Za-z])z(?![A-Za-z])", rhs_p):
                # Strip single leading `z = ` label
                expr_str = rhs_p
            else:
                mode = "equation"
                eq_str = expr_str
    elif mode == "equation" and not eq_str and expr_str:
        eq_str = expr_str

    # Collect power queries
    power_queries: list[ComplexPowerQuery] = list(request.power_queries)
    if request.power_exponent is not None and not power_queries:
        power_queries.append(
            ComplexPowerQuery(
                target=request.target_variable or "z",
                exponent=request.power_exponent,
            )
        )

    # Collect root query
    root_query: Optional[ComplexRootQuery] = request.root_query
    if root_query is None and request.root_degree is not None:
        root_query = ComplexRootQuery(
            degree=request.root_degree,
            target=request.target_variable,
        )

    # Default requested questions per mode
    if request.requested_questions is not None:
        req_qs: list[ComplexQuestionId] = list(request.requested_questions)
    elif mode == "equation":
        req_qs = ["solve_equation", "argand_graph"]
    elif mode == "chained":
        req_qs = ["chained_eval", "modulus_arg", "trig_form", "argand_graph"]
        if power_queries:
            req_qs.insert(3, "power")
    else:
        req_qs = ["algebraic_form", "conjugate", "modulus_arg", "trig_form", "argand_graph"]
        if power_queries:
            req_qs.append("power")
        if root_query:
            req_qs.append("nth_roots")

    if not req_qs:
        raise ComplexInputError(
            "សូមជ្រើសរើសយ៉ាងតិចមួយសំណួរដើម្បីដោះស្រាយ។",
            "Please select at least one question to solve.",
        )

    blocks: list[ComplexQuestionBlock] = []
    variables: dict[str, ComplexVariableSummary] = {}
    argand_points: list[ArgandPoint] = []
    unit_circle_radius: Optional[float] = None
    primary_latex: Optional[str] = None

    # -----------------------------------------------------------------------
    # MODE 1: EQUATION MODE
    # -----------------------------------------------------------------------
    if mode == "equation":
        if not eq_str:
            raise ComplexInputError(
                "សូមបញ្ចូលសមីការកុំផ្លិច (ឧ. z² + 4z + 16 = 0)។",
                "Please enter a complex equation (e.g. z² + 4z + 16 = 0).",
            )
        eq_block, roots_list, circle_r = _solve_complex_equation(eq_str)
        unit_circle_radius = circle_r
        primary_latex = eq_block.final_answer_latex

        for rname, ra, rb in roots_list:
            variables[rname] = _build_var_summary(rname, ra, rb)
            argand_points.append(_make_argand_point(rname, ra, rb, "root"))

        nonzero_roots = [(n, a, b) for n, a, b in roots_list if not (a == 0 and b == 0)]

        for qid in req_qs:
            if qid == "solve_equation":
                blocks.append(eq_block)
            elif qid == "modulus_arg" and nonzero_roots:
                blocks.append(_build_modulus_arg_block(nonzero_roots))
            elif qid == "trig_form" and nonzero_roots:
                blocks.append(_build_trig_form_block(nonzero_roots))
            elif qid == "exp_form" and nonzero_roots:
                blocks.append(_build_exp_form_block(nonzero_roots))
            elif qid == "conjugate" and roots_list:
                n0, a0, b0 = roots_list[0]
                blocks.append(_build_conjugate_block(n0, a0, b0))
                argand_points.append(_make_argand_point(f"conj({n0})", a0, -b0, "conjugate"))
            elif qid == "power" and power_queries and roots_list:
                root_map = {n: (a, b) for n, a, b in roots_list}
                resolved_pqs: list[tuple[str, sp.Expr, sp.Expr, int]] = []
                for pq in power_queries:
                    cname = _canonical_var_name(pq.target)
                    if cname in root_map:
                        ra, rb = root_map[cname]
                        resolved_pqs.append((cname, ra, rb, pq.exponent))
                    else:
                        n0, ra, rb = roots_list[0]
                        resolved_pqs.append((n0, ra, rb, pq.exponent))
                p_block, p_pts = _build_power_block(resolved_pqs)
                blocks.append(p_block)
                for plbl, pa, pb in p_pts:
                    argand_points.append(_make_argand_point(plbl, pa, pb, "power"))

    # -----------------------------------------------------------------------
    # MODE 2: CHAINED MULTI-VARIABLE MODE
    # -----------------------------------------------------------------------
    elif mode == "chained":
        chained_block, env_vals, order = _build_chained_eval_block(definitions)
        for vname in order:
            va, vb = env_vals[vname]
            variables[vname] = _build_var_summary(vname, va, vb)
            role = "result" if vname == order[-1] else "variable"
            argand_points.append(_make_argand_point(vname, va, vb, role))

        focus_name = (
            _canonical_var_name(request.target_variable)
            if request.target_variable
            else order[-1]
        )
        if focus_name not in env_vals:
            raise ComplexInputError(
                f"មិនឃើញអថេរ `{request.target_variable}` ក្នុងនិយមន័យទេ។",
                f"Target variable `{request.target_variable}` is not defined.",
            )
        fa, fb = env_vals[focus_name]
        primary_latex = rf"{_var_to_latex(focus_name)} = {_fmt_complex(fa, fb)}"

        for qid in req_qs:
            if qid == "chained_eval":
                blocks.append(chained_block)
            elif qid == "algebraic_form":
                blocks.append(
                    _build_algebraic_block(
                        definitions[order.index(focus_name)].expression,
                        focus_name,
                        fa,
                        fb,
                        extra_symbols={
                            k: sp.Symbol(f"s_{i}")
                            for i, k in enumerate(order[: order.index(focus_name)])
                        },
                        subst_map={
                            sp.Symbol(f"s_{i}"): env_vals[k][0] + env_vals[k][1] * sp.I
                            for i, k in enumerate(order[: order.index(focus_name)])
                        },
                    )
                )
            elif qid == "conjugate":
                blocks.append(_build_conjugate_block(focus_name, fa, fb))
                argand_points.append(
                    _make_argand_point(_conj_latex(focus_name), fa, -fb, "conjugate")
                )
            elif qid == "real_imag":
                blocks.append(_build_real_imag_block(focus_name, fa, fb))
            elif qid == "reciprocal":
                blocks.append(_build_reciprocal_block(focus_name, fa, fb))
            elif qid == "modulus_arg":
                if not (fa == 0 and fb == 0):
                    blocks.append(_build_modulus_arg_block([(focus_name, fa, fb)]))
            elif qid == "trig_form":
                if not (fa == 0 and fb == 0):
                    blocks.append(_build_trig_form_block([(focus_name, fa, fb)]))
            elif qid == "exp_form":
                if not (fa == 0 and fb == 0):
                    blocks.append(_build_exp_form_block([(focus_name, fa, fb)]))
            elif qid == "power" and power_queries:
                resolved_pqs = []
                for pq in power_queries:
                    cname = _canonical_var_name(pq.target)
                    if cname in env_vals:
                        pa, pb = env_vals[cname]
                        resolved_pqs.append((cname, pa, pb, pq.exponent))
                    elif cname.lower() == "i":
                        resolved_pqs.append(("i", sp.Integer(0), sp.Integer(1), pq.exponent))
                    else:
                        raise ComplexInputError(
                            f"មិនស្គាល់អថេរ `{pq.target}` សម្រាប់គណនាស្វ័យគុណ។",
                            f"Unknown variable `{pq.target}` in power query.",
                        )
                p_block, p_pts = _build_power_block(resolved_pqs)
                blocks.append(p_block)
                for plbl, pa, pb in p_pts:
                    argand_points.append(_make_argand_point(plbl, pa, pb, "power"))
            elif qid == "nth_roots" and root_query is not None:
                rt_name = (
                    _canonical_var_name(root_query.target)
                    if root_query.target
                    else focus_name
                )
                if rt_name in env_vals:
                    ra, rb = env_vals[rt_name]
                else:
                    r_expr = parse_complex_expression(root_query.target or "")
                    ra, rb = _to_re_im(r_expr)
                r_block, r_pts, circ_r = _build_nth_roots_block(
                    root_query.degree, ra, rb, rhs_label=rt_name
                )
                blocks.append(r_block)
                unit_circle_radius = circ_r
                for rlbl, xa, xb in r_pts:
                    argand_points.append(_make_argand_point(rlbl, xa, xb, "root"))

    # -----------------------------------------------------------------------
    # MODE 3: SINGLE EXPRESSION MODE
    # -----------------------------------------------------------------------
    else:
        if not expr_str:
            raise ComplexInputError(
                "សូមបញ្ចូលកន្សោមចំនួនកុំផ្លិច (ឧ. 2√3 + 2i ឬ i²⁰²⁵)។",
                "Please enter a complex expression (e.g. 2√3 + 2i or i^2025).",
            )
        var_name = _canonical_var_name(request.target_variable) if request.target_variable else "z"
        pure_i_exp = _match_pure_i_power(expr_str)
        if pure_i_exp is not None:
            alg_block, a_val, b_val = _build_pure_i_power_block(
                pure_i_exp, _var_to_latex(var_name)
            )
        else:
            parsed = parse_complex_expression(expr_str)
            a_val, b_val = _to_re_im(parsed)
            alg_block = _build_algebraic_block(expr_str, var_name, a_val, b_val)

        variables[var_name] = _build_var_summary(var_name, a_val, b_val)
        argand_points.append(_make_argand_point(var_name, a_val, b_val, "primary"))
        primary_latex = rf"{_var_to_latex(var_name)} = {_fmt_complex(a_val, b_val)}"

        for qid in req_qs:
            if qid == "algebraic_form":
                blocks.append(alg_block)
            elif qid == "conjugate":
                blocks.append(_build_conjugate_block(var_name, a_val, b_val))
                if b_val != 0:
                    argand_points.append(
                        _make_argand_point(_conj_latex(var_name), a_val, -b_val, "conjugate")
                    )
            elif qid == "real_imag":
                blocks.append(_build_real_imag_block(var_name, a_val, b_val))
            elif qid == "reciprocal":
                blocks.append(_build_reciprocal_block(var_name, a_val, b_val))
            elif qid == "modulus_arg":
                if not (a_val == 0 and b_val == 0):
                    blocks.append(_build_modulus_arg_block([(var_name, a_val, b_val)]))
            elif qid == "trig_form":
                if not (a_val == 0 and b_val == 0):
                    blocks.append(_build_trig_form_block([(var_name, a_val, b_val)]))
            elif qid == "exp_form":
                if not (a_val == 0 and b_val == 0):
                    blocks.append(_build_exp_form_block([(var_name, a_val, b_val)]))
            elif qid == "power" and power_queries:
                resolved_pqs = []
                for pq in power_queries:
                    resolved_pqs.append((var_name, a_val, b_val, pq.exponent))
                p_block, p_pts = _build_power_block(resolved_pqs)
                blocks.append(p_block)
                for plbl, pa, pb in p_pts:
                    argand_points.append(_make_argand_point(plbl, pa, pb, "power"))
            elif qid == "nth_roots" and root_query is not None:
                if root_query.target and root_query.target.strip() not in ("", var_name, "z"):
                    r_expr = parse_complex_expression(root_query.target)
                    ra, rb = _to_re_im(r_expr)
                else:
                    ra, rb = a_val, b_val
                r_block, r_pts, circ_r = _build_nth_roots_block(
                    root_query.degree, ra, rb, rhs_label=var_name
                )
                blocks.append(r_block)
                unit_circle_radius = circ_r
                for rlbl, xa, xb in r_pts:
                    argand_points.append(_make_argand_point(rlbl, xa, xb, "root"))

    # Build Argand graph payload when `argand_graph` is active and we have points
    argand_graph: Optional[ArgandGraphPayload] = None
    if "argand_graph" in req_qs and argand_points:
        # Deduplicate points by label while preserving order
        seen_labels: set[str] = set()
        unique_pts: list[ArgandPoint] = []
        for pt in argand_points:
            if pt.label not in seen_labels:
                seen_labels.add(pt.label)
                unique_pts.append(pt)
        argand_graph = ArgandGraphPayload(
            points=unique_pts,
            show_modulus_segments=True,
            show_argument_arcs=len(unique_pts) <= 6,
            unit_circle_radius=unit_circle_radius,
            viewport=_compute_argand_viewport(unique_pts, unit_circle_radius),
        )

    return ComplexSolveResponse(
        status="solved",
        input_mode=mode,
        verified=True,
        primary_latex=primary_latex,
        variables=variables,
        blocks=blocks,
        argand_graph=argand_graph,
    )
