"""
LaTeX Parser for Limit Expressions — KhmerMath

Extracts `(variable, approach_point, body_expr)` from LaTeX strings such as:
    \\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2}
    \\lim_{x\\rightarrow 3}\\left(2x^2-5x+1\\right)

Uses `latex2sympy2` when available and falls back to a clean SymPy parser for
standard algebraic LaTeX so parsing remains reliable across environments.
"""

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

try:
    from latex2sympy2 import latex2sympy as _latex2sympy
except Exception:  # pragma: no cover - optional fallback if latex2sympy2 fails to load
    _latex2sympy = None


@dataclass(frozen=True)
class ParsedLimit:
    """Structured representation of a parsed limit problem."""

    var: sp.Symbol
    point: sp.Expr
    expr: sp.Expr
    direction: str  # "+-" (two-sided), "+", or "-"
    raw_latex: str
    expr_latex: str


@dataclass(frozen=True)
class ParsedEquation:
    """Structured representation of a parsed single-variable algebraic equation `lhs = rhs`."""

    var: sp.Symbol
    lhs: sp.Expr
    rhs: sp.Expr
    raw_latex: str


@dataclass(frozen=True)
class ParsedDerivative:
    """Structured representation of a parsed 1st or 2nd derivative expression."""

    var: sp.Symbol
    expr: sp.Expr
    raw_latex: str
    order: int = 1


@dataclass(frozen=True)
class ParsedIntegral:
    """Structured representation of an indefinite or definite integral."""

    var: sp.Symbol
    integrand: sp.Expr
    lower: Optional[sp.Expr]
    upper: Optional[sp.Expr]
    raw_latex: str


@dataclass(frozen=True)
class ParsedODE:
    """
    Structured representation of a constant-coefficient linear ODE in `y(x)`:
        `a * y'' + b * y' + c * y = d(x)` (order 1 if a == 0, order 2 if a != 0),
    with optional initial conditions `((deriv_order, x0, y0), ...)`.
    """

    var: sp.Symbol
    a: sp.Expr
    b: sp.Expr
    c: sp.Expr
    d: sp.Expr
    order: int  # 1 or 2
    lhs_raw_latex: str
    rhs_raw_latex: str
    raw_latex: str
    initial_conditions: tuple[tuple[int, sp.Expr, sp.Expr], ...] = ()


@dataclass(frozen=True)
class ParsedInequality:
    """Structured representation of a single-variable inequality `lhs <op> rhs`."""

    var: sp.Symbol
    lhs: sp.Expr
    rhs: sp.Expr
    op: str  # "<", "<=", ">", ">="
    raw_latex: str


@dataclass(frozen=True)
class ParsedSystem2x2:
    """Structured representation of a 2x2 system of linear equations."""

    x_var: sp.Symbol
    y_var: sp.Symbol
    eq1_lhs: sp.Expr
    eq1_rhs: sp.Expr
    eq2_lhs: sp.Expr
    eq2_rhs: sp.Expr
    eq1_raw: str
    eq2_raw: str
    raw_latex: str


@dataclass(frozen=True)
class ParsedPolynomial:
    """Structured representation of a single-variable polynomial or rational polynomial."""

    var: sp.Symbol
    expr: sp.Expr
    raw_latex: str
    cleaned_latex: str


@dataclass(frozen=True)
class ParsedNumberTheory:
    """Structured representation of a gcd / lcm / prime-factorization problem."""

    op: str  # "prime_factor", "gcd", "lcm"
    args: tuple[int, ...]
    raw_latex: str


@dataclass(frozen=True)
class ParsedExponential:
    """Structured representation of an exponential equation or inequality."""

    var: sp.Symbol
    lhs: sp.Expr
    rhs: sp.Expr
    op: str  # "=", "<", "<=", ">", ">="
    raw_latex: str


@dataclass(frozen=True)
class ParsedLogarithm:
    """Structured representation of a numeric log expression, log equation, or log inequality."""

    kind: str  # "numeric", "equation", "inequality"
    var: Optional[sp.Symbol]
    lhs: sp.Expr
    rhs: Optional[sp.Expr]
    op: Optional[str]  # None, "=", "<", "<=", ">", ">="
    raw_latex: str


@dataclass(frozen=True)
class ParsedComplex:
    """Structured representation of a complex algebraic/modulus/arg/trig/equation problem."""

    kind: str  # "algebraic", "modulus", "argument", "trig_form", "equation", "sqrt"
    expr: Optional[sp.Expr]
    lhs: Optional[sp.Expr]
    rhs: Optional[sp.Expr]
    var: Optional[sp.Symbol]
    raw_latex: str


@dataclass(frozen=True)
class ParsedCombinatorics:
    """Structured representation of a factorial, arrangement, combination, or comb equation."""

    kind: str  # "factorial", "ratio", "arrangement", "combination", "expr", "equation"
    expr: Optional[sp.Expr]
    lhs: Optional[sp.Expr]
    rhs: Optional[sp.Expr]
    var: Optional[sp.Symbol]
    min_domain: int
    n_val: Optional[int]
    k_val: Optional[int]
    ratio_pair: Optional[tuple[int, int]]
    raw_latex: str


@dataclass(frozen=True)
class ParsedTrigEq:
    """Structured representation of a trigonometric equation `lhs = rhs` in a single variable."""

    var: sp.Symbol
    lhs: sp.Expr
    rhs: sp.Expr
    raw_latex: str


@dataclass(frozen=True)
class ParsedSequence:
    """Structured representation of a finite sigma sum or arithmetic/geometric sequence."""

    kind: str  # "sigma", "arith", "geom"
    var: Optional[sp.Symbol]
    expr: Optional[sp.Expr]
    lower: Optional[int]
    upper: Optional[int]
    u1: Optional[sp.Expr]
    step_param: Optional[sp.Expr]
    n: Optional[int]
    target: str  # "sigma", "un", "sn", "both"
    raw_latex: str


_LIMIT_PREFIX_RE = re.compile(r"^\s*\\lim\s*_\s*\{")
_LEIBNIZ_DIFF_RE = re.compile(
    r"^\s*\\frac\s*\{\s*d\s*\}\s*\{\s*d\s*([a-zA-Z])\s*\}\s*(.+)$"
)
_LEIBNIZ_DIFF2_RE = re.compile(
    r"^\s*\\frac\s*\{\s*d\s*\^\s*\{?\s*2\s*\}?\s*\}\s*\{\s*d\s*([a-zA-Z])\s*\^\s*\{?\s*2\s*\}?\s*\}\s*(.+)$"
)


def is_limit_latex(latex: str) -> bool:
    """Quickly detect whether a LaTeX string represents a limit problem."""
    cleaned = _preprocess_latex(latex)
    return bool(re.search(r"\\lim(?![a-zA-Z])", cleaned))


def is_derivative_latex(latex: str) -> bool:
    r"""
    Detect whether a LaTeX string represents a 1st or 2nd derivative problem:
      - Leibniz notation: `\frac{d}{dx}(...)`, `\frac{d^2}{dx^2}(...)`, `[...]`
      - Prime notation: `(...)'`, `(...)''`, `^{\prime}`, `^{\prime\prime}`
    Excludes limits, integrals, and equations.
    """
    cleaned = _preprocess_latex(latex)
    if re.search(r"\\(lim|int|sum|prod)(?![a-zA-Z])", cleaned):
        return False
    if "=" in cleaned:
        return False
    if _LEIBNIZ_DIFF2_RE.match(cleaned) or _LEIBNIZ_DIFF_RE.match(cleaned):
        return True
    if cleaned.endswith("'") or cleaned.endswith(r"^{\prime}") or cleaned.endswith(r"^{\prime\prime}"):
        return True
    return False


def is_equation_latex(latex: str) -> bool:
    """
    Detect whether a LaTeX string represents a standalone equation (`lhs = rhs`),
    excluding calculus expressions like limits, integrals, derivatives, or sums.
    """
    cleaned = latex.strip()
    if "=" not in cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod)(?![a-zA-Z])", cleaned):
        return False
    if re.search(r"\\frac\s*\{\s*d\s*\}\s*\{\s*d[a-zA-Z]\s*\}", cleaned):
        return False
    return True


def is_integral_latex(latex: str) -> bool:
    """Detect indefinite or definite integral expressions containing `\\int`."""
    cleaned = _preprocess_latex(latex)
    if "=" in cleaned:
        return False
    return bool(re.search(r"\\int(?![a-zA-Z])", cleaned))


def is_ode_latex(latex: str) -> bool:
    """
    Detect ordinary differential equations containing `=` and derivative notation
    on `y` (`y'`, `y''`, `y^{\\prime}`, `\\frac{dy}{dx}`, `\\frac{d^2y}{dx^2}`).
    """
    cleaned = _preprocess_latex(latex)
    if "=" not in cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod)(?![a-zA-Z])", cleaned):
        return False
    if re.search(r"\\(le|ge|leq|geq|neq)(?![a-zA-Z])", cleaned) or any(
        op in cleaned for op in ("<", ">")
    ):
        return False
    return bool(
        re.search(
            r"y\s*''|y\s*'|y\s*\^\s*\{\s*\\prime\s*(?:\\prime)?\s*\}|"
            r"\\frac\s*\{\s*d\s*y\s*\}\s*\{\s*d\s*x\s*\}|"
            r"\\frac\s*\{\s*d\s*\^\s*\{?\s*2\s*\}?\s*y\s*\}\s*\{\s*d\s*x\s*\^\s*\{?\s*2\s*\}?\s*\}",
            cleaned,
        )
    )


def is_inequality_latex(latex: str) -> bool:
    """Detect single-variable inequalities containing `<`, `>`, `\\le`, `\\ge`, `\\leq`, `\\geq`."""
    cleaned = _preprocess_latex(latex)
    if re.search(r"\\(lim|int|sum|prod)(?![a-zA-Z])", cleaned):
        return False
    if "'" in cleaned or r"\prime" in cleaned:
        return False
    if re.search(r"\\(le|ge|leq|geq)(?![a-zA-Z])", cleaned):
        return True
    if "<" in cleaned or ">" in cleaned:
        return True
    return False


def _extract_braced_group(text: str, open_brace_idx: int) -> tuple[str, int]:
    """
    Extract the contents inside `{...}` starting at `open_brace_idx`.
    Returns `(inner_content, index_after_closing_brace)`.
    """
    depth = 0
    for idx in range(open_brace_idx, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : idx], idx + 1
    raise ValueError("Unmatched '{' in LaTeX expression.")


def _preprocess_latex(raw: str) -> str:
    """
    Normalize MathLive / KaTeX formatting wrappers, spacing commands, and
    operator aliases before parsing so any valid MathLive output parses cleanly.
    """
    cleaned = raw.strip()
    # Strip MathLive unused placeholder tokens like \placeholder{} or \placeholder[id]{}
    cleaned = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{[^}]*\}", "", cleaned)
    # Normalize \operatorname{lim} -> \lim
    cleaned = re.sub(r"\\operatorname\s*\{\s*lim\s*\}", r"\\lim", cleaned)
    # Normalize display/text fraction variants -> \frac
    cleaned = cleaned.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
    # Normalize arrow aliases FIRST (before stripping \right, so \rightarrow is never corrupted!)
    cleaned = re.sub(r"\\(longrightarrow|rightarrow)(?![a-zA-Z])", r"\\to", cleaned)
    # Strip style & sizing wrappers using negative lookahead so command prefixes aren't broken
    cleaned = re.sub(
        r"\\(displaystyle|textstyle|scriptstyle|scriptscriptstyle|limits|nolimits|"
        r"mleft|mright|left|right|bigl|bigr|Bigl|Bigr|big|Big|bigg|Bigg)(?![a-zA-Z])",
        "",
        cleaned,
    )
    # Normalize spacing commands
    for spacer in (r"\qquad", r"\quad", r"\,", r"\;", r"\:", r"\!", r"\ "):
        cleaned = cleaned.replace(spacer, " ")
    # Normalize operator aliases & unicode math symbols
    cleaned = cleaned.replace(r"\cdot", "*").replace(r"\times", "*")
    cleaned = cleaned.replace(r"\div", "/")
    cleaned = cleaned.replace("−", "-").replace("×", "*").replace("÷", "/")
    # Collapse repeated whitespace
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _replace_fracs(expr_str: str) -> str:
    """Convert nested `\\frac{a}{b}` into `((a)/(b))` for fallback SymPy parsing."""
    result = expr_str
    while r"\frac" in result:
        idx = result.find(r"\frac")
        pos = idx + len(r"\frac")
        while pos < len(result) and result[pos].isspace():
            pos += 1
        if pos >= len(result) or result[pos] != "{":
            raise ValueError("Malformed \\frac numerator")
        num, pos = _extract_braced_group(result, pos)
        while pos < len(result) and result[pos].isspace():
            pos += 1
        if pos >= len(result) or result[pos] != "{":
            raise ValueError("Malformed \\frac denominator")
        den, pos = _extract_braced_group(result, pos)
        result = f"{result[:idx]}(({num})/({den})){result[pos:]}"
    return result


def _replace_sqrt(expr_str: str) -> str:
    """Convert `\\sqrt{a}`, `\\sqrt[n]{a}`, and `\\sqrt x` for fallback SymPy parsing."""
    result = expr_str
    while r"\sqrt" in result:
        idx = result.find(r"\sqrt")
        pos = idx + len(r"\sqrt")
        while pos < len(result) and result[pos].isspace():
            pos += 1

        root_deg: Optional[str] = None
        if pos < len(result) and result[pos] == "[":
            close_bracket = result.find("]", pos + 1)
            if close_bracket == -1:
                raise ValueError("Malformed \\sqrt[n]")
            root_deg = result[pos + 1 : close_bracket].strip()
            pos = close_bracket + 1
            while pos < len(result) and result[pos].isspace():
                pos += 1

        if pos < len(result) and result[pos] == "{":
            inner, pos = _extract_braced_group(result, pos)
        elif pos < len(result) and (result[pos].isalnum()):
            inner = result[pos]
            pos += 1
        else:
            raise ValueError("Malformed \\sqrt")

        replacement = (
            f"(({inner})**(1/({root_deg})))" if root_deg else f"sqrt({inner})"
        )
        # Prevent adjacent identifiers like `i\sqrt{3}` from gluing into `isqrt(3)`
        sep = "*" if idx > 0 and (result[idx - 1].isalnum() or result[idx - 1] in ")}") else ""
        result = f"{result[:idx]}{sep}{replacement}{result[pos:]}"
    return result


def _extract_paren_group(text: str, open_idx: int) -> tuple[str, int]:
    """Extract balanced `(...)` starting at `open_idx`. Returns `(inner, next_idx)`."""
    depth = 0
    for idx in range(open_idx, len(text)):
        ch = text[idx]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : idx], idx + 1
    raise ValueError("Unmatched '(' in LaTeX expression.")


def _replace_logs(expr_str: str) -> str:
    """
    Convert LaTeX logarithm forms into SymPy `log(...)` calls:
      - `\\log_{base}^{p}(arg)` / `\\log_a(arg)` / `\\log_a arg` -> `(log((arg), (base)))**(p)`
      - `\\ln^{p}(arg)` / `\\ln^{p} arg` -> `(log((arg)))**(p)`
      - `\\log^{p}(arg)` / `\\log(arg)` / `\\log arg` (base 10) -> `(log((arg), (10)))**(p)`
    """
    result = expr_str
    # Handle \ln^{p}(arg) and \ln^{p} arg first
    ln_pow_re = re.compile(r"\\ln\s*\^\s*(?:\{([^}]+)\}|([0-9]+))\s*")
    while True:
        m = ln_pow_re.search(result)
        if not m:
            break
        pow_str = (m.group(1) or m.group(2)).strip()
        pos = m.end()
        if pos < len(result) and result[pos] == "(":
            arg, end_pos = _extract_paren_group(result, pos)
        else:
            am = re.match(r"([0-9]*[a-zA-Z](?:\^[0-9]+)?|\d+)", result[pos:])
            if not am:
                break
            arg = am.group(1)
            end_pos = pos + len(arg)
        result = f"{result[:m.start()]}((log(({arg})))**({pow_str})){result[end_pos:]}"

    # Handle \log with optional _{base} and optional ^{pow}
    log_re = re.compile(r"\\log(?![a-zA-Z])")
    search_from = 0
    while True:
        m = log_re.search(result, search_from)
        if not m:
            break
        pos = m.end()
        base_str = "10"
        pow_str: Optional[str] = None

        # Parse optional _{base} and ^{pow} in either order
        for _ in range(2):
            while pos < len(result) and result[pos].isspace():
                pos += 1
            if pos < len(result) and result[pos] == "_":
                pos += 1
                while pos < len(result) and result[pos].isspace():
                    pos += 1
                if pos < len(result) and result[pos] == "{":
                    base_str, pos = _extract_braced_group(result, pos)
                else:
                    bm = re.match(r"([0-9a-zA-Z.]+)", result[pos:])
                    if bm:
                        base_str = bm.group(1)
                        pos += len(base_str)
            elif pos < len(result) and result[pos] == "^":
                pos += 1
                while pos < len(result) and result[pos].isspace():
                    pos += 1
                if pos < len(result) and result[pos] == "{":
                    pow_str, pos = _extract_braced_group(result, pos)
                else:
                    pm = re.match(r"([0-9]+)", result[pos:])
                    if pm:
                        pow_str = pm.group(1)
                        pos += len(pow_str)

        while pos < len(result) and result[pos].isspace():
            pos += 1
        if pos < len(result) and result[pos] == "(":
            arg, end_pos = _extract_paren_group(result, pos)
        elif pos < len(result) and result[pos] == "|":
            close_bar = result.find("|", pos + 1)
            if close_bar == -1:
                search_from = m.end()
                continue
            arg = f"Abs({result[pos + 1 : close_bar]})"
            end_pos = close_bar + 1
        else:
            am = re.match(r"([0-9]*[a-zA-Z](?:\^\{?[0-9]+\}?)?|[0-9]+)", result[pos:])
            if not am:
                search_from = m.end()
                continue
            arg = am.group(1)
            end_pos = pos + len(arg)

        core = f"log(({arg}), ({base_str}))"
        repl = f"(({core})**({pow_str}))" if pow_str else core
        result = f"{result[:m.start()]}{repl}{result[end_pos:]}"
        search_from = m.start() + len(repl)

    return result


def parse_latex_expression(latex_fragment: str) -> sp.Expr:
    """
    Parse a non-limit LaTeX expression fragment into a SymPy expression.
    Tries `latex2sympy2` first, then falls back to normalized `sympy.parse_expr`.
    """
    cleaned = _preprocess_latex(latex_fragment)
    if not cleaned:
        raise ValueError("Empty expression")

    # Handle infinity tokens explicitly
    if cleaned in (r"\infty", r"+\infty"):
        return sp.oo
    if cleaned == r"-\infty":
        return -sp.oo

    if _latex2sympy is not None:
        try:
            parsed = _latex2sympy(cleaned)
            if isinstance(parsed, sp.Basic) and not isinstance(parsed, sp.Equality):
                return parsed
        except Exception:
            pass

    # Fallback parser for clean algebraic, trig, exp, and log LaTeX
    py_expr = _replace_fracs(cleaned)
    py_expr = _replace_sqrt(py_expr)
    py_expr = _replace_logs(py_expr)
    # Convert \ln|u| or \ln(|u|) -> log(Abs(u))
    py_expr = re.sub(r"\\ln\s*\|\s*([^|]+?)\s*\|", r"log(Abs(\1))", py_expr)
    py_expr = re.sub(r"\|\s*([^|]+?)\s*\|", r"Abs(\1)", py_expr)
    # Convert trig powers \sin^n(u), \cos^n(u), \tan^n(u), \cot^n(u) -> (fn(u))**(n)
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot)\s*\^\s*\{?([0-9]+)\}?\s*\(([^)]+)\)",
        r"(\1(\3))**(\2)",
        py_expr,
    )
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot)\s*\^\s*\{?([0-9]+)\}?\s+([a-zA-Z])",
        r"(\1(\3))**(\2)",
        py_expr,
    )
    # Handle shorthand `\sin 3x`, `\cos x`, `\tan 2x`, `\cot 2x`, `\ln x` without parentheses
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot|ln)\s+(?![(\[{])([0-9]*[a-zA-Z](?:\^[0-9]+)?)",
        r"\1(\2)",
        py_expr,
    )
    py_expr = (
        py_expr.replace(r"\sin", "sin")
        .replace(r"\cos", "cos")
        .replace(r"\tan", "tan")
        .replace(r"\cot", "cot")
    )
    py_expr = py_expr.replace(r"\ln", "log").replace(r"\pi", "pi")
    py_expr = py_expr.replace("{", "(").replace("}", ")")

    transformations = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )
    return parse_expr(
        py_expr,
        local_dict={"e": sp.E, "Abs": sp.Abs, "cot": sp.cot},
        transformations=transformations,
    )


def parse_limit_latex(raw_latex: str) -> Optional[ParsedLimit]:
    """
    Parse a limit LaTeX string into a `ParsedLimit` object.
    Returns `None` if the string is not a valid limit or cannot be parsed cleanly.
    """
    cleaned = _preprocess_latex(raw_latex)
    match = _LIMIT_PREFIX_RE.match(cleaned)
    if not match:
        return None

    open_brace_idx = match.end() - 1
    try:
        subscript, after_sub_idx = _extract_braced_group(cleaned, open_brace_idx)
    except ValueError:
        return None

    body_latex = cleaned[after_sub_idx:].strip()
    if not body_latex:
        return None

    # Split subscript on `\to` (already normalized from `\rightarrow`)
    if r"\to" not in subscript:
        return None
    var_part, point_part = subscript.split(r"\to", 1)
    var_name = var_part.strip()
    point_raw = point_part.strip()

    if not re.fullmatch(r"[a-zA-Z]", var_name):
        return None

    # Detect one-sided notation like `0^{+}` or `2^-`
    direction = "+-"
    if re.search(r"\^\s*\{?\s*\+\s*\}?$", point_raw):
        direction = "+"
        point_raw = re.sub(r"\^\s*\{?\s*\+\s*\}?$", "", point_raw).strip()
    elif re.search(r"\^\s*\{?\s*-\s*\}?$", point_raw):
        direction = "-"
        point_raw = re.sub(r"\^\s*\{?\s*-\s*\}?$", "", point_raw).strip()

    try:
        var_symbol = sp.Symbol(var_name)
        point_expr = parse_latex_expression(point_raw)
        body_expr = parse_latex_expression(body_latex)
        # Ensure body uses the exact same Symbol instance for `var_name`
        for sym in list(body_expr.free_symbols):
            if sym.name == var_name and sym != var_symbol:
                body_expr = body_expr.subs(sym, var_symbol)
    except Exception:
        return None

    return ParsedLimit(
        var=var_symbol,
        point=point_expr,
        expr=body_expr,
        direction=direction,
        raw_latex=raw_latex.strip(),
        expr_latex=body_latex,
    )


def parse_equation_latex(raw_latex: str) -> Optional[ParsedEquation]:
    """
    Parse a single-variable equation `lhs = rhs` from LaTeX into a `ParsedEquation`.
    Returns `None` if there isn't exactly one `=`, if parsing fails, or if there
    isn't exactly one free variable.
    """
    cleaned = _preprocess_latex(raw_latex)
    # Reject inequalities containing `=` (like \le, \ge, \neq, <=, >=, !=)
    if re.search(r"\\(le|ge|neq|leq|geq)(?![a-zA-Z])", cleaned):
        return None
    if any(op in cleaned for op in ("<=", ">=", "!=")):
        return None

    parts = cleaned.split("=")
    if len(parts) != 2:
        return None

    lhs_str, rhs_str = parts[0].strip(), parts[1].strip()
    if not lhs_str or not rhs_str:
        return None

    try:
        lhs_expr = parse_latex_expression(lhs_str)
        rhs_expr = parse_latex_expression(rhs_str)
    except Exception:
        return None

    # Normalize symbols with the same name so lhs and rhs share exact Symbol instances
    all_symbols = list(lhs_expr.free_symbols | rhs_expr.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in all_symbols:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name)
        lhs_expr = lhs_expr.subs(sym, by_name[sym.name])
        rhs_expr = rhs_expr.subs(sym, by_name[sym.name])

    if len(by_name) != 1:
        return None

    var_symbol = next(iter(by_name.values()))

    return ParsedEquation(
        var=var_symbol,
        lhs=lhs_expr,
        rhs=rhs_expr,
        raw_latex=raw_latex.strip(),
    )


def _strip_matching_outer_delimiters(text: str) -> str:
    """Strip one pair of matching outer `(...)` or `[...]` if they enclose the whole string."""
    s = text.strip()
    if len(s) < 2:
        return s
    pairs = {"(": ")", "[": "]"}
    if s[0] not in pairs or s[-1] != pairs[s[0]]:
        return s
    open_ch, close_ch = s[0], pairs[s[0]]
    depth = 0
    for idx, ch in enumerate(s):
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0 and idx < len(s) - 1:
                return s
    return s[1:-1].strip() if depth == 0 else s


def parse_derivative_latex(raw_latex: str) -> Optional[ParsedDerivative]:
    """
    Parse a 1st or 2nd derivative LaTeX string in Leibniz
    (`\\frac{d}{dx}(...)`, `\\frac{d^2}{dx^2}(...)`, `[...]`)
    or prime notation (`(...)'`, `(...)''`) into a `ParsedDerivative`.
    """
    cleaned = _preprocess_latex(raw_latex)
    if not cleaned:
        return None

    var_name: Optional[str] = None
    body_str: Optional[str] = None
    order = 1

    leibniz2_match = _LEIBNIZ_DIFF2_RE.match(cleaned)
    leibniz_match = _LEIBNIZ_DIFF_RE.match(cleaned)
    if leibniz2_match:
        var_name = leibniz2_match.group(1)
        body_str = _strip_matching_outer_delimiters(leibniz2_match.group(2))
        order = 2
    elif leibniz_match:
        var_name = leibniz_match.group(1)
        body_str = _strip_matching_outer_delimiters(leibniz_match.group(2))
        order = 1
    elif cleaned.endswith(r"^{\prime\prime}"):
        body_str = _strip_matching_outer_delimiters(cleaned[: -len(r"^{\prime\prime}")])
        order = 2
    elif cleaned.endswith(r"^{\prime}"):
        body_str = _strip_matching_outer_delimiters(cleaned[: -len(r"^{\prime}")])
        order = 1
    elif cleaned.endswith("'''"):
        # 3rd+ derivatives are unsupported
        return None
    elif cleaned.endswith("''"):
        body_str = _strip_matching_outer_delimiters(cleaned[:-2])
        order = 2
    elif cleaned.endswith("'"):
        body_str = _strip_matching_outer_delimiters(cleaned[:-1])
        order = 1
    else:
        return None

    if not body_str:
        return None

    try:
        body_expr = parse_latex_expression(body_str)
    except Exception:
        return None

    if var_name is not None:
        var_symbol = sp.Symbol(var_name)
        for sym in list(body_expr.free_symbols):
            if sym.name == var_name and sym != var_symbol:
                body_expr = body_expr.subs(sym, var_symbol)
    else:
        free_syms = sorted(body_expr.free_symbols, key=lambda s: s.name)
        if len(free_syms) == 0:
            var_symbol = sp.Symbol("x")
        elif len(free_syms) == 1:
            var_symbol = free_syms[0]
        else:
            x_matches = [s for s in free_syms if s.name == "x"]
            if len(x_matches) == 1:
                var_symbol = x_matches[0]
            else:
                return None

    return ParsedDerivative(
        var=var_symbol,
        expr=body_expr,
        raw_latex=raw_latex.strip(),
        order=order,
    )


def _normalize_differential_tokens(text: str) -> str:
    """Normalize `\\mathrm{d}x`, `\\text{d}x`, `\\operatorname{d}x` -> `dx`."""
    s = re.sub(r"\\(?:mathrm|text|operatorname)\s*\{\s*d\s*\}\s*([a-zA-Z])", r"d\1", text)
    s = re.sub(r"\\(?:mathrm|text|operatorname)\s*\{\s*d\s*([a-zA-Z])\s*\}", r"d\1", s)
    return s


def _extract_sub_or_sup(text: str, pos: int) -> tuple[str, int]:
    """Read either a braced `{...}` group or single token following `_` or `^`."""
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos >= len(text):
        raise ValueError("Missing subscript/superscript")
    if text[pos] == "{":
        return _extract_braced_group(text, pos)
    # Single token (e.g., `0`, `1`, `\pi`, `a`)
    m = re.match(r"(\\[a-zA-Z]+|-?\d+|[a-zA-Z])", text[pos:])
    if not m:
        raise ValueError("Invalid bound token")
    return m.group(1), pos + len(m.group(1))


def parse_integral_latex(raw_latex: str) -> Optional[ParsedIntegral]:
    """
    Parse an indefinite (`\\int f(x) dx`) or definite (`\\int_{a}^{b} f(x) dx`)
    integral expression from LaTeX into a `ParsedIntegral`.
    """
    cleaned = _normalize_differential_tokens(_preprocess_latex(raw_latex))
    m = re.match(r"^\s*\\int(?![a-zA-Z])", cleaned)
    if not m:
        return None

    pos = m.end()
    lower_raw: Optional[str] = None
    upper_raw: Optional[str] = None

    # Optional definite bounds `_{a}^{b}` or `^{b}_{a}`
    for _ in range(2):
        while pos < len(cleaned) and cleaned[pos].isspace():
            pos += 1
        if pos < len(cleaned) and cleaned[pos] == "_":
            try:
                lower_raw, pos = _extract_sub_or_sup(cleaned, pos + 1)
            except ValueError:
                return None
        elif pos < len(cleaned) and cleaned[pos] == "^":
            try:
                upper_raw, pos = _extract_sub_or_sup(cleaned, pos + 1)
            except ValueError:
                return None

    if (lower_raw is None) != (upper_raw is None):
        return None

    body = cleaned[pos:].strip()
    if not body:
        return None

    # Extract differential `dx` (or `dt`, `du`) from the end of body
    diff_match = re.search(r"(?:^|\s|\)|\}|\*)d\s*([a-zA-Z])\s*$", body)
    if not diff_match:
        # Also allow compact `x^2dx` or `\frac{1}{x}dx`
        diff_match = re.search(r"d([a-zA-Z])\s*$", body)
    if not diff_match:
        return None

    var_name = diff_match.group(1)
    # Remove the trailing `d<var>` cleanly
    d_idx = body.rfind("d" + var_name)
    if d_idx == -1:
        d_idx = re.search(rf"d\s*{var_name}\s*$", body).start()  # type: ignore[union-attr]
    integrand_str = body[:d_idx].strip()
    if integrand_str.endswith("*"):
        integrand_str = integrand_str[:-1].strip()
    if not integrand_str:
        integrand_str = "1"
    # Strip wrapping outer parentheses only if they enclose the whole integrand cleanly
    integrand_str = _strip_matching_outer_delimiters(integrand_str)

    try:
        var_symbol = sp.Symbol(var_name)
        integrand_expr = parse_latex_expression(integrand_str)
        for sym in list(integrand_expr.free_symbols):
            if sym.name == var_name and sym != var_symbol:
                integrand_expr = integrand_expr.subs(sym, var_symbol)

        lower_expr: Optional[sp.Expr] = None
        upper_expr: Optional[sp.Expr] = None
        if lower_raw is not None and upper_raw is not None:
            lower_expr = parse_latex_expression(lower_raw)
            upper_expr = parse_latex_expression(upper_raw)
    except Exception:
        return None

    return ParsedIntegral(
        var=var_symbol,
        integrand=integrand_expr,
        lower=lower_expr,
        upper=upper_expr,
        raw_latex=raw_latex.strip(),
    )


def _split_top_level_ode_parts(text: str) -> list[str]:
    """Split an ODE + optional initial conditions on top-level `,` or `;`."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch in "({[":
            depth += 1
            buf.append(ch)
        elif ch in ")}]":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch in (",", ";") and depth == 0:
            segment = "".join(buf).strip()
            if segment:
                parts.append(segment)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


_ODE_IC_RE = re.compile(
    r"^y\s*(?:(')|\^\s*\{\s*\\prime\s*\})?\s*\((.+)\)\s*=\s*(.+)$"
)


def parse_ode_latex(raw_latex: str) -> Optional[ParsedODE]:
    """
    Parse a 1st- or 2nd-order constant-coefficient linear ODE in `y(x)`:
        `a * y'' + b * y' + c * y = d(x)`
    Supports homogeneous, non-homogeneous (`d(x)` poly/exp/trig), and optional
    comma/semicolon-separated initial conditions (`y(x0) = y0`, `y'(x0) = y0'`).
    """
    cleaned = _preprocess_latex(raw_latex)
    segments = _split_top_level_ode_parts(cleaned)
    if not segments:
        return None

    ode_part = segments[0]
    ic_parts = segments[1:]

    parts = ode_part.split("=")
    if len(parts) != 2:
        return None
    lhs_raw, rhs_raw = parts[0].strip(), parts[1].strip()
    if not lhs_raw or not rhs_raw:
        return None

    # Parse optional initial conditions
    parsed_ics: list[tuple[int, sp.Expr, sp.Expr]] = []
    for ic_str in ic_parts:
        m = _ODE_IC_RE.match(ic_str.strip())
        if not m:
            return None
        is_deriv = bool(m.group(1)) or (r"\prime" in ic_str.split("(", 1)[0])
        x0_raw = m.group(2).strip()
        y0_raw = m.group(3).strip()
        try:
            x0_val = sp.simplify(parse_latex_expression(x0_raw))
            y0_val = sp.simplify(parse_latex_expression(y0_raw))
        except Exception:
            return None
        if x0_val.free_symbols or y0_val.free_symbols:
            return None
        parsed_ics.append((1 if is_deriv else 0, x0_val, y0_val))

    def _replace_y_derivs(side: str) -> str:
        s = side
        # 2nd derivative tokens FIRST
        s = re.sub(
            r"\\frac\s*\{\s*d\s*\^\s*\{?\s*2\s*\}?\s*y\s*\}\s*\{\s*d\s*x\s*\^\s*\{?\s*2\s*\}?\s*\}",
            " __Y2__ ",
            s,
        )
        s = re.sub(r"y\s*\^\s*\{\s*\\prime\s*\\prime\s*\}", " __Y2__ ", s)
        s = re.sub(r"y\s*''", " __Y2__ ", s)
        # 1st derivative tokens SECOND
        s = re.sub(r"\\frac\s*\{\s*d\s*y\s*\}\s*\{\s*d\s*x\s*\}", " __Y1__ ", s)
        s = re.sub(r"y\s*\^\s*\{\s*\\prime\s*\}", " __Y1__ ", s)
        s = re.sub(r"y\s*'", " __Y1__ ", s)
        # Plain `y` THIRD (not part of another word)
        s = re.sub(r"(?<![a-zA-Z_])y(?![a-zA-Z_])", " __Y0__ ", s)
        return s

    try:
        lhs_expr = parse_latex_expression(_replace_y_derivs(lhs_raw))
        rhs_expr = parse_latex_expression(_replace_y_derivs(rhs_raw))
    except Exception:
        return None

    x = sp.Symbol("x")
    y2 = sp.Symbol("__Y2__")
    y1 = sp.Symbol("__Y1__")
    y0 = sp.Symbol("__Y0__")
    for name, target in (("__Y2__", y2), ("__Y1__", y1), ("__Y0__", y0), ("x", x)):
        for sym in list(lhs_expr.free_symbols | rhs_expr.free_symbols):
            if sym.name == name and sym != target:
                lhs_expr = lhs_expr.subs(sym, target)
                rhs_expr = rhs_expr.subs(sym, target)

    diff_expr = sp.expand(lhs_expr - rhs_expr)
    # Allow __Y2__, __Y1__, __Y0__, and independent variable `x` (for non-homogeneous RHS f(x))
    allowed = {y2, y1, y0, x}
    if not diff_expr.free_symbols.issubset(allowed):
        return None

    # Verify linearity in y2, y1, y0 with CONSTANT coefficients a, b, c
    a = sp.simplify(diff_expr.coeff(y2))
    b = sp.simplify(diff_expr.coeff(y1))
    c = sp.simplify(diff_expr.coeff(y0))
    const_term = sp.simplify(diff_expr.subs({y2: 0, y1: 0, y0: 0}))
    rebuilt = sp.expand(a * y2 + b * y1 + c * y0 + const_term)
    if sp.simplify(rebuilt - diff_expr) != 0:
        return None
    if any(v.has(y2, y1, y0, x) for v in (a, b, c)):
        return None
    if const_term.has(y2, y1, y0):
        return None

    # Standard form: a*y'' + b*y' + c*y = d(x)  (where d = -const_term)
    d = sp.simplify(-const_term)

    if a != 0:
        order = 2
    elif b != 0:
        order = 1
    else:
        return None

    if parsed_ics and len(parsed_ics) != order:
        return None

    return ParsedODE(
        var=x,
        a=a,
        b=b,
        c=c,
        d=d,
        order=order,
        lhs_raw_latex=lhs_raw,
        rhs_raw_latex=rhs_raw,
        raw_latex=raw_latex.strip(),
        initial_conditions=tuple(parsed_ics),
    )


def parse_inequality_latex(raw_latex: str) -> Optional[ParsedInequality]:
    """
    Parse a single-variable inequality `lhs <op> rhs` supporting
    `<`, `>`, `\\le`, `\\ge`, `\\leq`, `\\geq`, `<=`, `>=`.
    """
    cleaned = _preprocess_latex(raw_latex)
    # Normalize operator variants to canonical tokens
    normalized = re.sub(r"\\leq(?![a-zA-Z])", r"\\le", cleaned)
    normalized = re.sub(r"\\geq(?![a-zA-Z])", r"\\ge", normalized)
    normalized = normalized.replace("<=", r"\le").replace(">=", r"\ge")

    op_matches = list(re.finditer(r"\\le(?![a-zA-Z])|\\ge(?![a-zA-Z])|<|>", normalized))
    if len(op_matches) != 1:
        return None

    m = op_matches[0]
    raw_op = m.group(0)
    op_map = {r"\le": "<=", r"\ge": ">=", "<": "<", ">": ">"}
    op = op_map[raw_op]

    lhs_str = normalized[: m.start()].strip()
    rhs_str = normalized[m.end() :].strip()
    if not lhs_str or not rhs_str:
        return None

    try:
        lhs_expr = parse_latex_expression(lhs_str)
        rhs_expr = parse_latex_expression(rhs_str)
    except Exception:
        return None

    all_symbols = list(lhs_expr.free_symbols | rhs_expr.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in all_symbols:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name)
        lhs_expr = lhs_expr.subs(sym, by_name[sym.name])
        rhs_expr = rhs_expr.subs(sym, by_name[sym.name])

    if len(by_name) != 1:
        return None

    var_symbol = next(iter(by_name.values()))
    return ParsedInequality(
        var=var_symbol,
        lhs=lhs_expr,
        rhs=rhs_expr,
        op=op,
        raw_latex=raw_latex.strip(),
    )


# ---------------------------------------------------------------------------
# Batch 2 Detectors & Parsers: Systems (2x2), Polynomials, Number Theory
# ---------------------------------------------------------------------------

_NT_FUNC_RE = re.compile(
    r"^\s*(?:\\(?:operatorname|text|mathrm)\s*\{\s*(gcd|lcm|pgcd|ppcm|factor|prime)\s*\}|"
    r"\\(gcd)\b|"
    r"(gcd|lcm|pgcd|ppcm|factor|prime))\s*"
    r"(?:\\left\s*)?\(\s*(.*?)\s*(?:\\right\s*)?\)\s*$",
    re.IGNORECASE,
)

_CASES_BLOCK_RE = re.compile(
    r"^\s*(?:\\left\s*\\\{\s*)?\\begin\s*\{\s*(?:cases|aligned|array|matrix)\s*\}(?:\{[lrc|]+\})?"
    r"(.*?)\\end\s*\{\s*(?:cases|aligned|array|matrix)\s*\}(?:\s*\\right\s*\.)?\s*$",
    re.DOTALL,
)


def is_system_latex(latex: str) -> bool:
    """
    Detect a 2-equation system separated by `,`, `;`, or LaTeX `\\begin{cases} ... \\\\ ... \\end{cases}`.
    Excludes calculus operators, inequalities, and differential equations.
    """
    raw = latex.strip()
    if not raw or raw.count("=") != 2:
        return False
    if re.search(r"\\(lim|int|sum|prod|le|ge|leq|geq)(?![a-zA-Z])", raw):
        return False
    if any(tok in raw for tok in ("<", ">", "'", r"\prime")):
        return False
    if _CASES_BLOCK_RE.match(raw):
        return True
    if "," in raw or ";" in raw:
        return True
    return False


def parse_system_latex(raw_latex: str) -> Optional[ParsedSystem2x2]:
    """
    Parse a 2x2 system of linear equations from:
      - `\\begin{cases} eq1 \\\\ eq2 \\end{cases}`
      - `eq1, eq2` or `eq1; eq2`
    """
    raw = raw_latex.strip()
    if not is_system_latex(raw):
        return None

    m_cases = _CASES_BLOCK_RE.match(raw)
    if m_cases:
        inner = m_cases.group(1).strip()
        eq_parts = [p.strip() for p in re.split(r"\\\\", inner) if p.strip()]
    else:
        sep = ";" if ";" in raw else ","
        eq_parts = [p.strip() for p in raw.split(sep) if p.strip()]

    if len(eq_parts) != 2:
        return None

    parsed_sides: list[tuple[sp.Expr, sp.Expr, str]] = []
    for eq_str in eq_parts:
        # Remove alignment `&` markers from `\begin{cases}` or `\begin{aligned}`
        eq_clean = _preprocess_latex(eq_str.replace("&", ""))
        sides = eq_clean.split("=")
        if len(sides) != 2:
            return None
        lhs_s, rhs_s = sides[0].strip(), sides[1].strip()
        if not lhs_s or not rhs_s:
            return None
        try:
            lhs_e = parse_latex_expression(lhs_s)
            rhs_e = parse_latex_expression(rhs_s)
        except Exception:
            return None
        parsed_sides.append((lhs_e, rhs_e, eq_clean))

    (l1, r1, raw1), (l2, r2, raw2) = parsed_sides

    # Unify symbols by name across both equations
    all_syms = list(l1.free_symbols | r1.free_symbols | l2.free_symbols | r2.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in all_syms:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name)
        target = by_name[sym.name]
        l1 = l1.subs(sym, target)
        r1 = r1.subs(sym, target)
        l2 = l2.subs(sym, target)
        r2 = r2.subs(sym, target)

    if len(by_name) != 2:
        return None

    if "x" in by_name and "y" in by_name:
        x_var, y_var = by_name["x"], by_name["y"]
    else:
        ordered = sorted(by_name.keys())
        x_var, y_var = by_name[ordered[0]], by_name[ordered[1]]

    # Verify both equations are linear in (x_var, y_var) with finite real coefficients
    for diff in (sp.expand(l1 - r1), sp.expand(l2 - r2)):
        try:
            poly = sp.Poly(diff, x_var, y_var)
        except sp.PolynomialError:
            return None
        if poly.total_degree() > 1:
            return None
        for coeff in poly.coeffs():
            if coeff.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or coeff.is_finite is not True:
                return None

    return ParsedSystem2x2(
        x_var=x_var,
        y_var=y_var,
        eq1_lhs=l1,
        eq1_rhs=r1,
        eq2_lhs=l2,
        eq2_rhs=r2,
        eq1_raw=raw1,
        eq2_raw=raw2,
        raw_latex=raw,
    )


def is_number_theory_latex(latex: str) -> bool:
    """Detect `gcd(...)`, `\\gcd(...)`, `PGCD(...)`, `lcm(...)`, `PPCM(...)`, `factor(...)`, `prime(...)`."""
    cleaned = latex.strip()
    if not cleaned or "=" in cleaned:
        return False
    return bool(_NT_FUNC_RE.match(cleaned))


def parse_number_theory_latex(raw_latex: str) -> Optional[ParsedNumberTheory]:
    """
    Parse `gcd(a, b[, c])`, `lcm(a, b[, c])`, or `factor(n)` / `prime(n)` on positive integers.
    Returns `None` for non-integer, zero, negative, or out-of-range inputs.
    """
    m = _NT_FUNC_RE.match(raw_latex.strip())
    if not m:
        return None

    func_name = (m.group(1) or m.group(2) or m.group(3) or "").lower()
    args_body = m.group(4).strip()
    if not args_body:
        return None

    # Allow comma or semicolon argument separation; strip LaTeX spacing tokens
    args_clean = re.sub(r"\\[,;:!\s]", "", args_body)
    raw_args = [a.strip() for a in re.split(r"[,;]", args_clean)]
    if any(not a for a in raw_args):
        return None

    parsed_ints: list[int] = []
    for a in raw_args:
        if not re.fullmatch(r"\d+", a):
            return None
        val = int(a)
        if val <= 0 or val > 10**12:
            return None
        parsed_ints.append(val)

    if func_name in ("factor", "prime"):
        if len(parsed_ints) != 1 or parsed_ints[0] < 2:
            return None
        return ParsedNumberTheory(
            op="prime_factor",
            args=(parsed_ints[0],),
            raw_latex=raw_latex.strip(),
        )

    if func_name in ("gcd", "pgcd"):
        if len(parsed_ints) not in (2, 3):
            return None
        return ParsedNumberTheory(
            op="gcd",
            args=tuple(parsed_ints),
            raw_latex=raw_latex.strip(),
        )

    if func_name in ("lcm", "ppcm"):
        if len(parsed_ints) not in (2, 3):
            return None
        return ParsedNumberTheory(
            op="lcm",
            args=tuple(parsed_ints),
            raw_latex=raw_latex.strip(),
        )

    return None


def is_polynomial_latex(latex: str) -> bool:
    """
    Detect standalone single-variable polynomial or rational polynomial expressions
    (no `=`, no inequality, no calculus operator, no number-theory function, no trig/exp/log).
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if is_number_theory_latex(latex):
        return False
    if any(tok in cleaned for tok in ("=", "<", ">", "'", ";", ",")):
        return False
    if re.search(
        r"\\(lim|int|sum|prod|le|ge|leq|geq|neq|prime|begin|end|sin|cos|tan|cot|sec|csc|ln|log|exp|sqrt|gcd|operatorname|text)(?![a-zA-Z])",
        cleaned,
    ):
        return False
    if re.search(r"\b(sin|cos|tan|cot|ln|log|exp|sqrt|gcd|lcm|pgcd|ppcm|factor|prime)\b", cleaned, re.IGNORECASE):
        return False
    # Must contain at least one variable letter
    if not re.search(r"[a-zA-Z]", cleaned):
        return False
    return parse_polynomial_latex(latex) is not None


def parse_polynomial_latex(raw_latex: str) -> Optional[ParsedPolynomial]:
    """
    Parse a standalone single-variable polynomial or rational polynomial `P(x)` or `P(x)/Q(x)`
    with rational coefficients over Q.
    """
    cleaned = _preprocess_latex(raw_latex)
    if not cleaned:
        return None
    try:
        expr = parse_latex_expression(cleaned)
    except Exception:
        return None

    # Disallow transcendental / radical / non-rational functions
    if expr.atoms(sp.sin, sp.cos, sp.tan, sp.cot, sp.exp, sp.log, sp.Abs):
        return None

    # Must have exactly 1 variable symbol
    free_syms = list(expr.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in free_syms:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name)
        expr = expr.subs(sym, by_name[sym.name])

    if len(by_name) != 1:
        return None

    var_symbol = next(iter(by_name.values()))
    if not re.fullmatch(r"[a-zA-Z]", var_symbol.name):
        return None

    try:
        together_expr = sp.together(expr)
        num, den = sp.fraction(together_expr)
        num_poly = sp.Poly(sp.expand(num), var_symbol)
        den_poly = sp.Poly(sp.expand(den), var_symbol)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None

    if den_poly.is_zero:
        return None

    for coeff in num_poly.all_coeffs() + den_poly.all_coeffs():
        if not coeff.is_rational:
            return None

    return ParsedPolynomial(
        var=var_symbol,
        expr=expr,
        raw_latex=raw_latex.strip(),
        cleaned_latex=cleaned,
    )


# ---------------------------------------------------------------------------
# Batch 3 Detectors & Parsers: Complex Numbers, Exponentials, Logarithms
# ---------------------------------------------------------------------------

_COMPLEX_FUNC_RE = re.compile(
    r"^\s*(?:\\(?:operatorname|text|mathrm)\s*\{\s*(arg|trig|polar)\s*\}|"
    r"\\(arg)(?![a-zA-Z])|"
    r"(arg|trig|polar))\s*\((.*)\)\s*$",
    re.IGNORECASE,
)


def _strip_latex_commands_for_ident_scan(cleaned: str) -> str:
    """
    Remove all LaTeX command names (`\\sin`, `\\lim`, `\\pi`, `\\infty`, `\\div`, `\\right`)
    and `\\text{...}`/`\\operatorname{...}` words so scanning for standalone `i` or `z`
    has zero false positives.
    """
    s = re.sub(r"\\(?:text|operatorname|mathrm)\s*\{[^}]*\}", " ", cleaned)
    s = re.sub(r"\\[a-zA-Z]+", " ", s)
    return s


def _replace_conjugate_bars(expr_str: str) -> str:
    """Convert `\\bar{...}`, `\\overline{...}`, `\\bar z`, `\\overline z` into `conjugate(...)`."""
    s = expr_str
    for cmd in (r"\overline", r"\bar"):
        while True:
            m = re.search(re.escape(cmd) + r"\s*\{", s)
            if not m:
                break
            open_idx = s.find("{", m.start())
            try:
                inner, end_idx = _extract_braced_group(s, open_idx)
            except ValueError:
                break
            s = s[: m.start()] + f"conjugate({inner})" + s[end_idx:]
        s = re.sub(re.escape(cmd) + r"\s+([a-zA-Z])", r"conjugate(\1)", s)
    return s


def parse_complex_expression(latex_fragment: str) -> sp.Expr:
    """Parse a LaTeX expression treating standalone `i` as SymPy's imaginary unit `sp.I`."""
    cleaned = _preprocess_latex(latex_fragment)
    if not cleaned:
        raise ValueError("Empty complex expression")

    py_expr = _replace_conjugate_bars(cleaned)
    py_expr = _replace_fracs(py_expr)
    py_expr = _replace_sqrt(py_expr)
    py_expr = _replace_logs(py_expr)
    py_expr = re.sub(r"\|\s*([^|]+?)\s*\|", r"Abs(\1)", py_expr)
    py_expr = (
        py_expr.replace(r"\sin", "sin")
        .replace(r"\cos", "cos")
        .replace(r"\tan", "tan")
        .replace(r"\cot", "cot")
        .replace(r"\ln", "log")
        .replace(r"\pi", "pi")
        .replace("{", "(")
        .replace("}", ")")
    )

    transformations = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )
    return parse_expr(
        py_expr,
        local_dict={
            "e": sp.E,
            "i": sp.I,
            "I": sp.I,
            "Abs": sp.Abs,
            "arg": sp.arg,
            "cot": sp.cot,
            "conjugate": sp.conjugate,
        },
        transformations=transformations,
    )


def is_complex_latex(latex: str) -> bool:
    """
    Detect Complex Numbers problems (standalone `i`, complex equations in `z`,
    `|a + bi|`, `\\arg(...)`, `trig(...)`, `polar(...)`) with ZERO false positives
    on `\\sin`, `\\lim`, `\\int`, `\\pi`, `\\infty`, `\\div`, `\\right`, or `prime(...)`.
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    # Never steal calculus, inequalities, systems, or number theory
    if re.search(r"\\(lim|int|sum|prod|le|ge|leq|geq|begin)(?![a-zA-Z])", cleaned):
        return False
    if any(tok in cleaned for tok in ("<", ">", "'", r"\prime", ",", ";")):
        return False
    if cleaned.count("=") > 1:
        return False
    if re.search(r"\\frac\s*\{\s*d(?:\^\{?2\}?)?\s*\}\s*\{\s*d[a-zA-Z]", cleaned):
        return False
    if is_number_theory_latex(latex):
        return False

    # Explicit \arg(...), trig(...), polar(...)
    if _COMPLEX_FUNC_RE.match(cleaned):
        return True

    stripped = _strip_latex_commands_for_ident_scan(cleaned)

    # Standalone imaginary unit `i` (not part of any word like `sin`, `prime`, `pi`)
    if re.search(r"(?<![a-zA-Z])i(?![a-zA-Z])", stripped):
        return True

    # Equation in complex variable `z` (e.g. `z^2 - 2z + 5 = 0`, `z^2 + 4 = 0`)
    if cleaned.count("=") == 1 and re.search(r"(?<![a-zA-Z])z(?![a-zA-Z])", stripped):
        return True

    return False


def parse_complex_latex(raw_latex: str) -> Optional[ParsedComplex]:
    """Parse a complex number algebraic expression, modulus, argument, trig form, or z-equation."""
    cleaned = _preprocess_latex(raw_latex)
    if not cleaned:
        return None

    # 1. Explicit \arg(...), trig(...), polar(...)
    m_fn = _COMPLEX_FUNC_RE.match(cleaned)
    if m_fn:
        fn = (m_fn.group(1) or m_fn.group(2) or m_fn.group(3) or "").lower()
        inner = m_fn.group(4).strip()
        if not inner:
            return None
        try:
            inner_expr = parse_complex_expression(inner)
        except Exception:
            return None
        if inner_expr.free_symbols:
            return None
        kind = "argument" if fn == "arg" else "trig_form"
        return ParsedComplex(
            kind=kind,
            expr=inner_expr,
            lhs=None,
            rhs=None,
            var=None,
            raw_latex=raw_latex.strip(),
        )

    # 2. Complex equation in `z` (or single variable with `i`)
    if cleaned.count("=") == 1:
        lhs_s, rhs_s = (p.strip() for p in cleaned.split("=", 1))
        if not lhs_s or not rhs_s:
            return None
        try:
            lhs_e = parse_complex_expression(lhs_s)
            rhs_e = parse_complex_expression(rhs_s)
        except Exception:
            return None
        all_syms = list(lhs_e.free_symbols | rhs_e.free_symbols)
        by_name: dict[str, sp.Symbol] = {}
        for sym in all_syms:
            if sym.name not in by_name:
                by_name[sym.name] = sp.Symbol(sym.name)
            lhs_e = lhs_e.subs(sym, by_name[sym.name])
            rhs_e = rhs_e.subs(sym, by_name[sym.name])
        if len(by_name) != 1:
            return None
        var_sym = next(iter(by_name.values()))
        return ParsedComplex(
            kind="equation",
            expr=None,
            lhs=lhs_e,
            rhs=rhs_e,
            var=var_sym,
            raw_latex=raw_latex.strip(),
        )

    # 3. Modulus `|a + bi|` when entire expression is wrapped in a single pair of `|...|`
    if cleaned.startswith("|") and cleaned.endswith("|") and cleaned.count("|") == 2:
        inner = cleaned[1:-1].strip()
        if not inner:
            return None
        try:
            inner_expr = parse_complex_expression(inner)
        except Exception:
            return None
        if inner_expr.free_symbols:
            return None
        return ParsedComplex(
            kind="modulus",
            expr=inner_expr,
            lhs=None,
            rhs=None,
            var=None,
            raw_latex=raw_latex.strip(),
        )

    # 3b. Standalone complex square root `\sqrt{a + bi}` (`b != 0`)
    if cleaned.startswith(r"\sqrt{"):
        open_idx = cleaned.find("{")
        try:
            inner, end_idx = _extract_braced_group(cleaned, open_idx)
        except ValueError:
            inner, end_idx = "", -1
        if inner and end_idx == len(cleaned):
            try:
                radicand = parse_complex_expression(inner)
            except Exception:
                radicand = None
            if radicand is not None and not radicand.free_symbols:
                _re_p, im_p = sp.simplify(sp.expand_complex(radicand)).as_real_imag()
                if sp.simplify(im_p) != 0:
                    return ParsedComplex(
                        kind="sqrt",
                        expr=radicand,
                        lhs=None,
                        rhs=None,
                        var=None,
                        raw_latex=raw_latex.strip(),
                    )

    # 4. General complex algebraic expression (add, sub, mul, div, powers)
    try:
        expr = parse_complex_expression(cleaned)
    except Exception:
        return None
    if expr.free_symbols:
        return None
    return ParsedComplex(
        kind="algebraic",
        expr=expr,
        lhs=None,
        rhs=None,
        var=None,
        raw_latex=raw_latex.strip(),
    )


def _split_relation(cleaned: str) -> Optional[tuple[str, str, str]]:
    """Split a single `=`, `<`, `>`, `\\le`, `\\ge` relation into `(lhs, op, rhs)`."""
    normalized = re.sub(r"\\leq(?![a-zA-Z])", r"\\le", cleaned)
    normalized = re.sub(r"\\geq(?![a-zA-Z])", r"\\ge", normalized)
    normalized = normalized.replace("<=", r"\le").replace(">=", r"\ge")

    ineq_matches = list(re.finditer(r"\\le(?![a-zA-Z])|\\ge(?![a-zA-Z])|<|>", normalized))
    if len(ineq_matches) == 1:
        m = ineq_matches[0]
        if "=" in normalized:
            return None
        op_map = {r"\le": "<=", r"\ge": ">=", "<": "<", ">": ">"}
        return normalized[: m.start()].strip(), op_map[m.group(0)], normalized[m.end() :].strip()
    if len(ineq_matches) > 1:
        return None

    if normalized.count("=") == 1:
        lhs_s, rhs_s = normalized.split("=", 1)
        return lhs_s.strip(), "=", rhs_s.strip()

    return None


def _has_var_in_exponent(expr: sp.Expr, x: sp.Symbol) -> bool:
    for e_node in expr.atoms(sp.exp):
        if e_node.args[0].has(x):
            return True
    for p_node in expr.atoms(sp.Pow):
        if p_node.exp.has(x) and not p_node.base.has(x):
            return True
    return False


def is_exponential_latex(latex: str) -> bool:
    """Detect exponential equations or inequalities where the unknown appears in an exponent."""
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod|begin)(?![a-zA-Z])", cleaned):
        return False
    if any(tok in cleaned for tok in ("'", r"\prime", ",", ";")):
        return False
    if "^" not in cleaned:
        return False
    return parse_exponential_latex(latex) is not None


def parse_exponential_latex(raw_latex: str) -> Optional[ParsedExponential]:
    """Parse an exponential equation or inequality into `ParsedExponential`."""
    cleaned = _preprocess_latex(raw_latex)
    rel = _split_relation(cleaned)
    if rel is None:
        return None
    lhs_s, op, rhs_s = rel
    if not lhs_s or not rhs_s:
        return None

    try:
        lhs_e = parse_latex_expression(lhs_s)
        rhs_e = parse_latex_expression(rhs_s)
    except Exception:
        return None

    all_syms = list(lhs_e.free_symbols | rhs_e.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in all_syms:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name)
        lhs_e = lhs_e.subs(sym, by_name[sym.name])
        rhs_e = rhs_e.subs(sym, by_name[sym.name])

    if len(by_name) != 1:
        return None
    var_sym = next(iter(by_name.values()))

    # Do not steal logarithm equations/inequalities where variable is inside log
    for side in (lhs_e, rhs_e):
        if any(lg.has(var_sym) for lg in side.atoms(sp.log)):
            return None

    if not (_has_var_in_exponent(lhs_e, var_sym) or _has_var_in_exponent(rhs_e, var_sym)):
        return None

    return ParsedExponential(
        var=var_sym,
        lhs=lhs_e,
        rhs=rhs_e,
        op=op,
        raw_latex=raw_latex.strip(),
    )


def is_logarithm_latex(latex: str) -> bool:
    """Detect numeric log expressions, log equations, or log inequalities containing `\\ln`/`\\log`."""
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod|begin)(?![a-zA-Z])", cleaned):
        return False
    if any(tok in cleaned for tok in ("'", r"\prime", ",", ";")):
        return False
    if re.search(r"\\frac\s*\{\s*d(?:\^\{?2\}?)?\s*\}\s*\{\s*d[a-zA-Z]", cleaned):
        return False
    if not re.search(r"\\(ln|log)(?![a-zA-Z])", cleaned):
        return False
    return True


def parse_logarithm_latex(raw_latex: str) -> Optional[ParsedLogarithm]:
    """Parse a numeric log expression, log equation, or log inequality."""
    cleaned = _preprocess_latex(raw_latex)
    if not is_logarithm_latex(raw_latex):
        return None

    rel = _split_relation(cleaned)
    if rel is not None:
        lhs_s, op, rhs_s = rel
        if not lhs_s or not rhs_s:
            return None
        try:
            lhs_e = parse_latex_expression(lhs_s)
            rhs_e = parse_latex_expression(rhs_s)
        except Exception:
            return None

        all_syms = list(lhs_e.free_symbols | rhs_e.free_symbols)
        by_name: dict[str, sp.Symbol] = {}
        for sym in all_syms:
            if sym.name not in by_name:
                by_name[sym.name] = sp.Symbol(sym.name)
            lhs_e = lhs_e.subs(sym, by_name[sym.name])
            rhs_e = rhs_e.subs(sym, by_name[sym.name])

        if len(by_name) != 1:
            return None
        var_sym = next(iter(by_name.values()))
        kind = "equation" if op == "=" else "inequality"
        return ParsedLogarithm(
            kind=kind,
            var=var_sym,
            lhs=lhs_e,
            rhs=rhs_e,
            op=op,
            raw_latex=raw_latex.strip(),
        )

    # Numeric log simplification (no `=` and no inequality)
    if any(tok in cleaned for tok in ("=", "<", ">")):
        return None
    try:
        expr = parse_latex_expression(cleaned)
    except Exception:
        return None
    if expr.free_symbols:
        return None
    return ParsedLogarithm(
        kind="numeric",
        var=None,
        lhs=expr,
        rhs=None,
        op=None,
        raw_latex=raw_latex.strip(),
    )


# ---------------------------------------------------------------------------
# Batch 4 — Combinatorics Parser (`n!`, `A_n^k`, `P(n,k)`, `C_n^k`, `\binom{n}{k}`)
# ---------------------------------------------------------------------------

_COMB_AC_SUBSUP_RE = re.compile(
    r"(?<![a-zA-Z\\])([APC])\s*(?:(_)|(\^))"
)
_COMB_FUNC_CALL_RE = re.compile(r"(?<![a-zA-Z\\])([PC])\s*\(")
_COMB_BINOM_RE = re.compile(r"\\(?:d|t)?binom(?![a-zA-Z])")
_FACTORIAL_BANG_RE = re.compile(r"(?<![!])!(?!=)")


def is_combinatorics_latex(latex: str) -> bool:
    """
    Detect factorial, arrangement (A_n^k / P(n,k)), combination (C_n^k / \\binom{n}{k}),
    and combinatorial equations in `n`. Never triggers on `!=` or calculus operators.
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod|le|ge|leq|geq|begin)(?![a-zA-Z])", cleaned):
        return False
    if any(tok in cleaned for tok in ("<", ">", "'", r"\prime", ";")):
        return False
    if re.search(r"\\frac\s*\{\s*d(?:\^\{?2\}?)?\s*\}\s*\{\s*d[a-zA-Z]", cleaned):
        return False
    if cleaned.count("=") > 1:
        return False

    if _FACTORIAL_BANG_RE.search(cleaned):
        return True
    if _COMB_BINOM_RE.search(cleaned):
        return True
    # Check A_n^k, C_n^k, P_n^k (both sub-then-sup and sup-then-sub)
    if re.search(
        r"(?<![a-zA-Z\\])[APC]\s*(?:_\s*(?:\{[^}]+\}|[0-9a-zA-Z])\s*\^\s*(?:\{[^}]+\}|[0-9a-zA-Z])"
        r"|\^\s*(?:\{[^}]+\}|[0-9a-zA-Z])\s*_\s*(?:\{[^}]+\}|[0-9a-zA-Z]))",
        cleaned,
    ):
        return True
    # Check P(n, k) or C(n, k)
    if re.search(r"(?<![a-zA-Z\\])[PC]\s*\([^,()]+,[^,()]+\)", cleaned):
        return True
    return False


def _read_script_arg(text: str, pos: int) -> tuple[str, int]:
    """Read either a braced `{...}` group or a single alphanumeric token after `_` or `^`."""
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos >= len(text):
        raise ValueError("Missing script argument")
    if text[pos] == "{":
        return _extract_braced_group(text, pos)
    m = re.match(r"([0-9]+|[a-zA-Z])", text[pos:])
    if not m:
        raise ValueError("Invalid script argument")
    return m.group(1), pos + len(m.group(1))


def _replace_comb_notations(expr_str: str) -> str:
    """Convert `\\binom{n}{k}`, `A_n^k`, `C_n^k`, `P_n^k`, `P(n,k)`, `C(n,k)` into SymPy calls."""
    result = expr_str

    # 1. \binom{n}{k} / \dbinom{n}{k} / \tbinom{n}{k}
    while True:
        m = _COMB_BINOM_RE.search(result)
        if not m:
            break
        pos = m.end()
        while pos < len(result) and result[pos].isspace():
            pos += 1
        if pos >= len(result) or result[pos] != "{":
            raise ValueError("Malformed \\binom first arg")
        n_arg, pos = _extract_braced_group(result, pos)
        while pos < len(result) and result[pos].isspace():
            pos += 1
        if pos >= len(result) or result[pos] != "{":
            raise ValueError("Malformed \\binom second arg")
        k_arg, pos = _extract_braced_group(result, pos)
        sep = "*" if m.start() > 0 and (result[m.start() - 1].isalnum() or result[m.start() - 1] in ")}") else ""
        result = f"{result[:m.start()]}{sep}binomial(({n_arg}),({k_arg})){result[pos:]}"

    # 2. A_n^k, C_n^k, P_n^k (and superscript-first A^k_n, C^k_n, P^k_n)
    search_from = 0
    while True:
        m = _COMB_AC_SUBSUP_RE.search(result, search_from)
        if not m:
            break
        letter = m.group(1)
        first_kind = "_" if m.group(2) else "^"
        pos = m.end()
        try:
            arg1, pos = _read_script_arg(result, pos)
            while pos < len(result) and result[pos].isspace():
                pos += 1
            second_expected = "^" if first_kind == "_" else "_"
            if pos >= len(result) or result[pos] != second_expected:
                search_from = m.end()
                continue
            arg2, pos = _read_script_arg(result, pos + 1)
        except ValueError:
            search_from = m.end()
            continue

        n_arg, k_arg = (arg1, arg2) if first_kind == "_" else (arg2, arg1)
        fn_name = "binomial" if letter == "C" else "ff"
        sep = "*" if m.start() > 0 and (result[m.start() - 1].isalnum() or result[m.start() - 1] in ")}") else ""
        repl = f"{sep}{fn_name}(({n_arg}),({k_arg}))"
        result = f"{result[:m.start()]}{repl}{result[pos:]}"
        search_from = m.start() + len(repl)

    # 3. P(n, k) and C(n, k)
    search_from = 0
    while True:
        m = _COMB_FUNC_CALL_RE.search(result, search_from)
        if not m:
            break
        letter = m.group(1)
        open_idx = m.end() - 1
        try:
            inner, end_pos = _extract_paren_group(result, open_idx)
        except ValueError:
            search_from = m.end()
            continue
        if "," not in inner:
            search_from = m.end()
            continue
        parts = inner.split(",", 1)
        n_arg, k_arg = parts[0].strip(), parts[1].strip()
        fn_name = "binomial" if letter == "C" else "ff"
        sep = "*" if m.start() > 0 and (result[m.start() - 1].isalnum() or result[m.start() - 1] in ")}") else ""
        repl = f"{sep}{fn_name}(({n_arg}),({k_arg}))"
        result = f"{result[:m.start()]}{repl}{result[end_pos:]}"
        search_from = m.start() + len(repl)

    return result


def _replace_factorials(expr_str: str) -> str:
    """Replace postfix `x!` or `(n - 2)!` with `factorial(...)`, rejecting `!=` and `!!`."""
    result = expr_str
    while True:
        m = _FACTORIAL_BANG_RE.search(result)
        if not m:
            break
        idx = m.start()
        if idx + 1 < len(result) and result[idx + 1] == "!":
            raise ValueError("Double factorial unsupported")
        # Walk left skipping spaces
        end_op = idx - 1
        while end_op >= 0 and result[end_op].isspace():
            end_op -= 1
        if end_op < 0:
            raise ValueError("Missing factorial operand")

        if result[end_op] == ")":
            depth = 0
            start_op = -1
            for j in range(end_op, -1, -1):
                if result[j] == ")":
                    depth += 1
                elif result[j] == "(":
                    depth -= 1
                    if depth == 0:
                        start_op = j
                        break
            if start_op == -1:
                raise ValueError("Unmatched '(' before factorial")
            operand = result[start_op : end_op + 1]
        elif result[end_op].isalnum():
            start_op = end_op
            while start_op > 0 and result[start_op - 1].isalnum():
                start_op -= 1
            operand = result[start_op : end_op + 1]
        else:
            raise ValueError("Invalid factorial operand")

        repl = f"factorial({operand})"
        result = f"{result[:start_op]}{repl}{result[idx + 1:]}"
    return result


def _parse_comb_fragment(fragment: str) -> sp.Expr:
    cleaned = _preprocess_latex(fragment)
    if not cleaned:
        raise ValueError("Empty combinatorics fragment")
    py_expr = _replace_comb_notations(cleaned)
    py_expr = _replace_fracs(py_expr)
    py_expr = _replace_sqrt(py_expr)
    py_expr = py_expr.replace("{", "(").replace("}", ")")
    py_expr = _replace_factorials(py_expr)
    transformations = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )
    return parse_expr(
        py_expr,
        local_dict={
            "factorial": lambda x: sp.factorial(x, evaluate=False),
            "ff": lambda n, k: sp.ff(n, k, evaluate=False),
            "binomial": lambda n, k: sp.binomial(n, k, evaluate=False),
        },
        transformations=transformations,
        evaluate=False,
    )


def _validate_comb_atoms(
    expr: sp.Expr, var: Optional[sp.Symbol]
) -> Optional[int]:
    """
    Validate all `factorial`, `ff`, `binomial` atoms in `expr`.
    Returns minimum required integer domain `min_n` (>= 0), or `None` if invalid.
    """
    min_n = 0
    for atom in expr.atoms(sp.factorial):
        arg = sp.simplify(atom.args[0])
        if var is None or not arg.has(var):
            if not arg.is_Integer:
                return None
            iv = int(arg)
            if iv < 0 or iv > 200:
                return None
        else:
            poly = sp.Poly(arg, var)
            if poly.degree() != 1 or poly.LC() != 1:
                return None
            shift = sp.simplify(poly.eval(0))
            if not shift.is_Integer:
                return None
            min_n = max(min_n, -int(shift))

    for atom in expr.atoms(sp.ff) | expr.atoms(sp.binomial):
        n_arg = sp.simplify(atom.args[0])
        k_arg = sp.simplify(atom.args[1])
        if not k_arg.is_Integer:
            return None
        kv = int(k_arg)
        if kv < 0 or kv > 50:
            return None
        if var is None or not n_arg.has(var):
            if not n_arg.is_Integer:
                return None
            nv = int(n_arg)
            if nv < 0 or nv > 200 or kv > nv:
                return None
        else:
            poly = sp.Poly(n_arg, var)
            if poly.degree() != 1 or poly.LC() != 1:
                return None
            shift = sp.simplify(poly.eval(0))
            if not shift.is_Integer:
                return None
            min_n = max(min_n, kv - int(shift))
    return min_n


def parse_combinatorics_latex(raw_latex: str) -> Optional[ParsedCombinatorics]:
    """Parse a factorial, arrangement, combination, or combinatorial equation in `n`."""
    cleaned = _preprocess_latex(raw_latex)
    if not is_combinatorics_latex(raw_latex):
        return None

    # 1. Combinatorial equation in n (e.g. C_n^2 = 15, A_n^2 = 20, n!/(n-2)! = 30)
    if "=" in cleaned:
        if cleaned.count("=") != 1:
            return None
        lhs_s, rhs_s = [p.strip() for p in cleaned.split("=", 1)]
        if not lhs_s or not rhs_s:
            return None
        try:
            lhs_e = _parse_comb_fragment(lhs_s)
            rhs_e = _parse_comb_fragment(rhs_s)
        except Exception:
            return None

        all_syms = list(lhs_e.free_symbols | rhs_e.free_symbols)
        by_name: dict[str, sp.Symbol] = {}
        for sym in all_syms:
            if sym.name not in by_name:
                by_name[sym.name] = sp.Symbol(sym.name)
            lhs_e = lhs_e.subs(sym, by_name[sym.name])
            rhs_e = rhs_e.subs(sym, by_name[sym.name])
        if len(by_name) != 1:
            return None
        var_sym = next(iter(by_name.values()))
        m1 = _validate_comb_atoms(lhs_e, var_sym)
        m2 = _validate_comb_atoms(rhs_e, var_sym)
        if m1 is None or m2 is None:
            return None
        return ParsedCombinatorics(
            kind="equation",
            expr=None,
            lhs=lhs_e,
            rhs=rhs_e,
            var=var_sym,
            min_domain=max(m1, m2),
            n_val=None,
            k_val=None,
            ratio_pair=None,
            raw_latex=raw_latex.strip(),
        )

    # 2. Numeric combinatorics expression
    try:
        expr = _parse_comb_fragment(cleaned)
    except Exception:
        return None
    if expr.free_symbols:
        return None
    if _validate_comb_atoms(expr, None) is None:
        return None

    # Identify clean specialized forms for textbook-style step formatting
    # Direct single n!
    if isinstance(expr, sp.factorial) and expr.args[0].is_Integer:
        return ParsedCombinatorics(
            kind="factorial",
            expr=expr,
            lhs=None,
            rhs=None,
            var=None,
            min_domain=0,
            n_val=int(expr.args[0]),
            k_val=None,
            ratio_pair=None,
            raw_latex=raw_latex.strip(),
        )

    # Direct single A_n^k / P(n, k)
    if isinstance(expr, sp.ff) and expr.args[0].is_Integer and expr.args[1].is_Integer:
        return ParsedCombinatorics(
            kind="arrangement",
            expr=expr,
            lhs=None,
            rhs=None,
            var=None,
            min_domain=0,
            n_val=int(expr.args[0]),
            k_val=int(expr.args[1]),
            ratio_pair=None,
            raw_latex=raw_latex.strip(),
        )

    # Direct single C_n^k / \binom{n}{k}
    if isinstance(expr, sp.binomial) and expr.args[0].is_Integer and expr.args[1].is_Integer:
        return ParsedCombinatorics(
            kind="combination",
            expr=expr,
            lhs=None,
            rhs=None,
            var=None,
            min_domain=0,
            n_val=int(expr.args[0]),
            k_val=int(expr.args[1]),
            ratio_pair=None,
            raw_latex=raw_latex.strip(),
        )

    # Direct factorial ratio \frac{a!}{b!} (unevaluated Mul(factorial(a), Pow(factorial(b), -1)))
    if isinstance(expr, sp.Mul) and len(expr.args) == 2:
        f_num: Optional[sp.factorial] = None
        f_den: Optional[sp.factorial] = None
        for arg in expr.args:
            if isinstance(arg, sp.factorial):
                f_num = arg
            elif (
                isinstance(arg, sp.Pow)
                and isinstance(arg.base, sp.factorial)
                and arg.exp == -1
            ):
                f_den = arg.base
        if (
            f_num is not None
            and f_den is not None
            and sp.simplify(f_num.args[0]).is_Integer
            and sp.simplify(f_den.args[0]).is_Integer
        ):
            return ParsedCombinatorics(
                kind="ratio",
                expr=expr,
                lhs=None,
                rhs=None,
                var=None,
                min_domain=0,
                n_val=None,
                k_val=None,
                ratio_pair=(int(sp.simplify(f_num.args[0])), int(sp.simplify(f_den.args[0]))),
                raw_latex=raw_latex.strip(),
            )

    return ParsedCombinatorics(
        kind="expr",
        expr=expr,
        lhs=None,
        rhs=None,
        var=None,
        min_domain=0,
        n_val=None,
        k_val=None,
        ratio_pair=None,
        raw_latex=raw_latex.strip(),
    )


# ---------------------------------------------------------------------------
# Batch 4 — Trigonometric Equations Parser
# ---------------------------------------------------------------------------

def _parse_trig_side(fragment: str) -> sp.Expr:
    """Parse one side of a trigonometric equation cleanly (supports \\sin^2 x, \\cot, etc.)."""
    cleaned = _preprocess_latex(fragment)
    if not cleaned:
        raise ValueError("Empty trig expression")

    py_expr = _replace_fracs(cleaned)
    py_expr = _replace_sqrt(py_expr)
    # Normalize trig powers \sin^2(u), \sin^{2}(u), \sin^2 x, \sin^{2}x
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot)\s*\^\s*\{?([0-9]+)\}?\s*\(([^)]+)\)",
        r"(\1(\3))**(\2)",
        py_expr,
    )
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot)\s*\^\s*\{?([0-9]+)\}?\s*([0-9]*[a-zA-Z])",
        r"(\1(\3))**(\2)",
        py_expr,
    )
    # Shorthand \sin 2x, \cos x, \tan x, \cot x without parentheses
    py_expr = re.sub(
        r"\\(sin|cos|tan|cot)\s+(?![(\[{])([0-9]*[a-zA-Z])",
        r"\1(\2)",
        py_expr,
    )
    py_expr = (
        py_expr.replace(r"\sin", "sin")
        .replace(r"\cos", "cos")
        .replace(r"\tan", "tan")
        .replace(r"\cot", "cot")
        .replace(r"\pi", "pi")
        .replace("{", "(")
        .replace("}", ")")
    )

    transformations = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )
    return parse_expr(
        py_expr,
        local_dict={
            "e": sp.E,
            "pi": sp.pi,
            "sin": sp.sin,
            "cos": sp.cos,
            "tan": sp.tan,
            "cot": sp.cot,
        },
        transformations=transformations,
    )


def is_trig_eq_latex(latex: str) -> bool:
    """
    Detect trigonometric equations (`=`) containing `\\sin`, `\\cos`, `\\tan`, or `\\cot`.
    Never triggers on limits, integrals, derivatives, ODEs, inequalities, systems, or complex i/z.
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if re.search(r"\\(lim|int|sum|prod|le|ge|leq|geq|begin|ln|log)(?![a-zA-Z])", cleaned):
        return False
    if any(tok in cleaned for tok in ("<", ">", "'", r"\prime", ",", ";")):
        return False
    if re.search(r"\\frac\s*\{\s*d(?:\^\{?2\}?)?\s*\}\s*\{\s*d[a-zA-Z]", cleaned):
        return False
    if cleaned.count("=") != 1:
        return False
    if not re.search(r"\\(sin|cos|tan|cot)(?![a-zA-Z])", cleaned):
        return False
    stripped = _strip_latex_commands_for_ident_scan(cleaned)
    if re.search(r"(?<![a-zA-Z])[iz](?![a-zA-Z])", stripped):
        return False
    return True


def parse_trig_eq_latex(raw_latex: str) -> Optional[ParsedTrigEq]:
    """Parse a single-variable trigonometric equation `lhs = rhs`."""
    cleaned = _preprocess_latex(raw_latex)
    if not is_trig_eq_latex(raw_latex):
        return None
    lhs_s, rhs_s = [p.strip() for p in cleaned.split("=", 1)]
    if not lhs_s or not rhs_s:
        return None
    try:
        lhs_e = _parse_trig_side(lhs_s)
        rhs_e = _parse_trig_side(rhs_s)
    except Exception:
        return None

    all_syms = list(lhs_e.free_symbols | rhs_e.free_symbols)
    by_name: dict[str, sp.Symbol] = {}
    for sym in all_syms:
        if sym.name not in by_name:
            by_name[sym.name] = sp.Symbol(sym.name, real=True)
        lhs_e = lhs_e.subs(sym, by_name[sym.name])
        rhs_e = rhs_e.subs(sym, by_name[sym.name])
    if len(by_name) != 1:
        return None
    var_sym = next(iter(by_name.values()))

    diff = lhs_e - rhs_e
    trig_atoms = [
        a for a in diff.atoms(sp.sin, sp.cos, sp.tan, sp.cot) if a.has(var_sym)
    ]
    if not trig_atoms:
        return None
    # Ensure variable only appears inside trig calls (reject mixed `x + sin(x) = 1`)
    masked = diff
    for idx, atom in enumerate(trig_atoms):
        masked = masked.subs(atom, sp.Symbol(f"_T{idx}"))
    if masked.has(var_sym):
        return None

    return ParsedTrigEq(
        var=var_sym,
        lhs=lhs_e,
        rhs=rhs_e,
        raw_latex=raw_latex.strip(),
    )


# ---------------------------------------------------------------------------
# Batch 4 — Sequences & Finite Sums Parser (`\sum`, `arith`, `geom`, `u_1 = ...`)
# ---------------------------------------------------------------------------

_SEQ_FUNC_RE = re.compile(
    r"^\s*(?:\\(?:text|operatorname|mathrm)\s*\{\s*(arith|geom)\s*\}|(arith|geom))\s*\((.*)\)\s*$",
    re.IGNORECASE,
)


def is_sequence_latex(latex: str) -> bool:
    """
    Detect finite sigma sums (`\\sum`) OR explicit Arithmetic/Geometric sequence queries
    (`arith(...)`, `geom(...)`, `u_1 = ..., d = ..., u_{10}`). Never steals 2x2 linear systems.
    """
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return False
    if re.search(r"\\(lim|int|begin)(?![a-zA-Z])", cleaned):
        return False
    if re.search(r"\\sum(?![a-zA-Z])", cleaned):
        return True
    if _SEQ_FUNC_RE.match(cleaned):
        return True
    # Comma-separated MoEYS sequence notation: must have u_1 / u_{1} AND d= or q=
    if (
        re.search(r"(?<![a-zA-Z])u_\s*\{?\s*1\s*\}?\s*=", cleaned)
        and re.search(r"(?<![a-zA-Z])[dq]\s*=", cleaned)
    ):
        return True
    return False


def parse_sequence_latex(raw_latex: str) -> Optional[ParsedSequence]:
    """Parse a finite sigma sum or arithmetic/geometric sequence query."""
    cleaned = _preprocess_latex(raw_latex)
    if not is_sequence_latex(raw_latex):
        return None

    # 1. Finite Sigma Sum: \sum_{k=a}^{b} f(k) (or \sum^{b}_{k=a} f(k))
    m_sum = re.search(r"^\s*\\sum(?![a-zA-Z])", cleaned)
    if m_sum:
        pos = m_sum.end()
        sub_str: Optional[str] = None
        sup_str: Optional[str] = None
        for _ in range(2):
            while pos < len(cleaned) and cleaned[pos].isspace():
                pos += 1
            if pos < len(cleaned) and cleaned[pos] == "_":
                try:
                    sub_str, pos = _read_script_arg(cleaned, pos + 1)
                except ValueError:
                    return None
            elif pos < len(cleaned) and cleaned[pos] == "^":
                try:
                    sup_str, pos = _read_script_arg(cleaned, pos + 1)
                except ValueError:
                    return None
        if sub_str is None or sup_str is None or "=" not in sub_str:
            return None
        if r"\infty" in sub_str or r"\infty" in sup_str or "oo" in sup_str:
            return None

        var_name, lower_s = [p.strip() for p in sub_str.split("=", 1)]
        if not re.fullmatch(r"[a-zA-Z]", var_name):
            return None
        body_s = cleaned[pos:].strip()
        if not body_s or "=" in body_s:
            return None

        try:
            lower_e = sp.simplify(parse_latex_expression(lower_s))
            upper_e = sp.simplify(parse_latex_expression(sup_str))
            body_e = parse_latex_expression(body_s)
        except Exception:
            return None

        if not (lower_e.is_Integer and upper_e.is_Integer):
            return None
        a_int, b_int = int(lower_e), int(upper_e)
        if a_int > b_int or (b_int - a_int) > 100000:
            return None

        var_sym = sp.Symbol(var_name)
        for sym in list(body_e.free_symbols):
            if sym.name == var_name:
                body_e = body_e.subs(sym, var_sym)
        if not body_e.free_symbols.issubset({var_sym}):
            return None

        return ParsedSequence(
            kind="sigma",
            var=var_sym,
            expr=body_e,
            lower=a_int,
            upper=b_int,
            u1=None,
            step_param=None,
            n=None,
            target="sigma",
            raw_latex=raw_latex.strip(),
        )

    # 2. Functional form: arith(u1, d, n) or geom(u1, q, n)
    m_fn = _SEQ_FUNC_RE.match(cleaned)
    if m_fn:
        kind = (m_fn.group(1) or m_fn.group(2)).lower()
        args_str = m_fn.group(3).strip()
        parts = [p.strip() for p in args_str.split(",")]
        if len(parts) != 3:
            return None
        try:
            u1_e = sp.simplify(parse_latex_expression(parts[0]))
            param_e = sp.simplify(parse_latex_expression(parts[1]))
            n_e = sp.simplify(parse_latex_expression(parts[2]))
        except Exception:
            return None
        if u1_e.free_symbols or param_e.free_symbols or not n_e.is_Integer:
            return None
        n_int = int(n_e)
        if n_int < 1 or n_int > 10000:
            return None
        return ParsedSequence(
            kind=kind,
            var=None,
            expr=None,
            lower=None,
            upper=None,
            u1=u1_e,
            step_param=param_e,
            n=n_int,
            target="both",
            raw_latex=raw_latex.strip(),
        )

    # 3. MoEYS comma-separated: `u_1 = 2, d = 3, u_{10}` / `u_1 = 2, d = 3, S_{10}` / `u_1 = 3, q = 2, n = 5`
    chunks = [c.strip() for c in re.split(r"[,;]", cleaned) if c.strip()]
    if len(chunks) < 3:
        return None
    u1_val: Optional[sp.Expr] = None
    d_val: Optional[sp.Expr] = None
    q_val: Optional[sp.Expr] = None
    n_val: Optional[int] = None
    target: Optional[str] = None

    for ch in chunks:
        m_u1 = re.match(r"^u_\s*\{?\s*1\s*\}?\s*=\s*(.+)$", ch)
        if m_u1:
            try:
                u1_val = sp.simplify(parse_latex_expression(m_u1.group(1)))
            except Exception:
                return None
            continue
        m_d = re.match(r"^d\s*=\s*(.+)$", ch)
        if m_d:
            try:
                d_val = sp.simplify(parse_latex_expression(m_d.group(1)))
            except Exception:
                return None
            continue
        m_q = re.match(r"^q\s*=\s*(.+)$", ch)
        if m_q:
            try:
                q_val = sp.simplify(parse_latex_expression(m_q.group(1)))
            except Exception:
                return None
            continue
        m_n = re.match(r"^n\s*=\s*(.+)$", ch)
        if m_n:
            try:
                ne = sp.simplify(parse_latex_expression(m_n.group(1)))
            except Exception:
                return None
            if not ne.is_Integer:
                return None
            n_val = int(ne)
            target = "both"
            continue
        m_un = re.match(r"^u_\s*\{?\s*(\d+)\s*\}?(?:\s*=\s*\?)?$", ch)
        if m_un:
            n_val = int(m_un.group(1))
            target = "un"
            continue
        m_sn = re.match(r"^S_\s*\{?\s*(\d+)\s*\}?(?:\s*=\s*\?)?$", ch)
        if m_sn:
            n_val = int(m_sn.group(1))
            target = "sn"
            continue
        return None

    if u1_val is None or u1_val.free_symbols or n_val is None or target is None:
        return None
    if n_val < 1 or n_val > 10000:
        return None
    if (d_val is None) == (q_val is None):
        return None

    kind = "arith" if d_val is not None else "geom"
    param = d_val if d_val is not None else q_val
    assert param is not None
    if param.free_symbols:
        return None

    return ParsedSequence(
        kind=kind,
        var=None,
        expr=None,
        lower=None,
        upper=None,
        u1=u1_val,
        step_param=param,
        n=n_val,
        target=target,
        raw_latex=raw_latex.strip(),
    )
