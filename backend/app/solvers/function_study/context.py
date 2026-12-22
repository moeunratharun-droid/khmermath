"""
Shared Function Study Context, Safe LaTeX Parser, Domain & Sign Analyzer — KhmerMath (Batch 6A)

Security & Exactness:
  - Controlled token-whitelisted LaTeX/AST parser using `parse_expr(..., evaluate=False)`
    and AST inspection (NEVER raw `eval()` or unsafe `sympify()`).
  - Enforces single variable `x`, bounded string length, bounded exponents, and no
    power towers.
  - Carries proven facts across two-function chains (`g(x)` -> `f(x)`), exam hints
    (`positive_expr`, `limit_given`, `approx_value`), and verified plot artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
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

from app.core.parser import (
    _extract_braced_group,
    _preprocess_latex,
    _replace_fracs,
    _replace_logs,
    _replace_sqrt,
)
from app.solvers.function_study.schemas import (
    FunctionDef,
    MAX_LATEX_LENGTH,
    PlotLine,
    PlotMarker,
    StudyHint,
)


# Single real variable `x` used across all Function Study computations.
X_SYM = sp.Symbol("x", real=True)

_MAX_EXP_ABS = 20
_MAX_LITERAL_ABS = 10**9
_MAX_AST_NODES = 180

_SAFE_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_GLOBALS: dict[str, Any] = {
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Float": sp.Float,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
    "E": sp.E,
    "pi": sp.pi,
    "oo": sp.oo,
    "log": sp.log,
    "ln": sp.log,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "Abs": sp.Abs,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
}

_SAFE_LOCALS: dict[str, Any] = {
    "x": X_SYM,
    "e": sp.E,
    "E": sp.E,
    "pi": sp.pi,
    "ln": sp.log,
    "log": sp.log,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "Abs": sp.Abs,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
}

_FORBIDDEN_INPUT_RE = re.compile(
    r"__|import|exec|eval|lambda|open|os\.|sys\.|subprocess|class|builtins|globals|locals|getattr|setattr|delattr|compile|chr|ord|;",
    re.IGNORECASE,
)

_ALLOWED_LATEX_CMDS = frozenset(
    {
        "frac",
        "dfrac",
        "tfrac",
        "sqrt",
        "ln",
        "log",
        "exp",
        "sin",
        "cos",
        "tan",
        "cot",
        "pi",
        "cdot",
        "times",
        "div",
        "left",
        "right",
        "mleft",
        "mright",
        "bigl",
        "bigr",
        "Bigl",
        "Bigr",
        "big",
        "Big",
        "bigg",
        "Bigg",
        "displaystyle",
        "textstyle",
        "quad",
        "qquad",
        "infty",
        "to",
        "rightarrow",
        "longrightarrow",
        "mathrm",
        "text",
        "operatorname",
        "abs",
        "lvert",
        "rvert",
        "mid",
    }
)


class SafeParseError(ValueError):
    """Raised when an expression fails strict safety or syntax validation."""


def fs_latex(expr: sp.Expr) -> str:
    """Render SymPy expression using authentic MoEYS natural-log `\\ln` notation."""
    return sp.latex(expr, ln_notation=True)


def _replace_braced_exponents(expr_str: str) -> str:
    """Convert `^{...}` to `**(...)` cleanly for nested braces."""
    result = expr_str
    while "^{" in result:
        idx = result.find("^{")
        inner, end_pos = _extract_braced_group(result, idx + 1)
        result = f"{result[:idx]}**({inner}){result[end_pos:]}"
    return result


def _replace_exp_latex(expr_str: str) -> str:
    """Normalize LaTeX `\\exp(...)` and `\\ln(...)` / `\\ln x` / `\\sin x` etc."""
    s = expr_str
    s = re.sub(r"\\mathrm\s*\{\s*e\s*\}", "e", s)
    s = re.sub(r"\\text\s*\{\s*e\s*\}", "e", s)
    s = re.sub(r"\\operatorname\s*\{\s*(ln|log|exp|sin|cos|tan|cot)\s*\}", r"\\\1", s)
    # Replace \lvert ... \rvert or |...| (simple non-nested bars) -> Abs(...)
    s = s.replace(r"\lvert", "|").replace(r"\rvert", "|")
    if s.count("|") >= 2 and s.count("|") % 2 == 0:
        s = re.sub(r"\|([^|]+)\|", r"Abs(\1)", s)

    # Convert \ln{\left(...\right)} -> \ln(...), \ln(u) -> log(u), \ln u -> log(u)
    s = re.sub(r"\\ln\s*\{\s*\(([^}]*)\)\s*\}", r"log(\1)", s)
    s = re.sub(r"\\ln\s*\(", "log(", s)
    s = re.sub(
        r"\\ln\s+([0-9]*[a-zA-Z](?:\*\*?\(?[+-]?[0-9a-zA-Z]+\)?)?|[0-9]+)",
        r"log(\1)",
        s,
    )
    # Convert \exp(u) -> exp(u)
    s = re.sub(r"\\exp\s*\(", "exp(", s)
    # Convert trig commands
    for fn in ("sin", "cos", "tan", "cot"):
        s = re.sub(rf"\\{fn}\s*\(", f"{fn}(", s)
        s = re.sub(rf"\\{fn}\s+([0-9]*x|[0-9]+)", rf"{fn}(\1)", s)
    s = re.sub(r"\\pi(?![a-zA-Z])", "pi", s)
    return s


def _split_identifier_glues(expr_str: str) -> str:
    """
    Separate common math glues like `xe^x` -> `x*e^x`, `2xe^x` -> `2*x*e^x`,
    `e^x` -> `E**(x)`, while keeping `exp`, `log`, `sqrt`, `sin`, `cos`, `tan`, `cot`, `Abs`, `pi` intact.
    """
    # Protect function names with placeholders
    protected = [
        ("sqrt", "__FN_SQRT__"),
        ("exp", "__FN_EXP__"),
        ("log", "__FN_LOG__"),
        ("Abs", "__FN_ABS__"),
        ("sin", "__FN_SIN__"),
        ("cos", "__FN_COS__"),
        ("tan", "__FN_TAN__"),
        ("cot", "__FN_COT__"),
        ("pi", "__FN_PI__"),
    ]
    s = expr_str
    for word, token in protected:
        s = re.sub(rf"(?<![A-Za-z]){word}(?![A-Za-z])", token, s)

    # Insert explicit `*` between `x` and `e` (e.g. `xe**x` -> `x*e**x`, `ex` -> `e*x`)
    s = re.sub(r"(?<![A-Za-z_])x\s*e(?![A-Za-z_])", "x*e", s)
    s = re.sub(r"(?<![A-Za-z_])e\s*x(?![A-Za-z_])", "e*x", s)
    # Convert standalone `e` -> `E`
    s = re.sub(r"(?<![A-Za-z_])e(?![A-Za-z_])", "E", s)
    # Insert `*` between `)` or number or `x` or `E` and protected function token
    s = re.sub(r"([0-9xE\)])\s*(__FN_)", r"\1*\2", s)

    for word, token in protected:
        s = s.replace(token, word)
    return s


def _validate_ast_safe(expr: sp.Basic, allow_x: bool = True) -> None:
    """Validate an unevaluated SymPy AST against strict complexity & DoS limits."""
    # Bound total AST nodes
    node_count = 0
    for _ in sp.preorder_traversal(expr):
        node_count += 1
        if node_count > _MAX_AST_NODES:
            raise SafeParseError("Expression is too complex.")

    allowed_syms = {X_SYM} if allow_x else set()
    for sym in expr.free_symbols:
        if sym not in allowed_syms:
            raise SafeParseError(f"Unsupported symbol '{sym}' in function expression.")

    for num in expr.atoms(sp.Integer):
        if abs(int(num)) > _MAX_LITERAL_ABS:
            raise SafeParseError("Numeric literal exceeds safe magnitude limit.")

    for p in expr.atoms(sp.Pow):
        base, exp = p.args
        # Allow E**(u(x)) as exponential (but forbid E**(E**(...)) deep towers if nested > 2)
        if base == sp.E:
            if exp.has(sp.exp) or any(
                isinstance(sub, sp.Pow) and sub.base == sp.E for sub in exp.atoms(sp.Pow)
            ):
                raise SafeParseError("Nested exponential power towers are not supported.")
            continue
        # Allow rational negative powers like 1/expr -> expr**(-1)
        if exp == sp.Integer(-1):
            continue
        # Reject nested numeric/algebraic power towers like 9**(9**9)
        if exp.has(sp.Pow):
            raise SafeParseError("Nested power towers are not allowed.")
        if isinstance(base, sp.Pow) and base.args[1] != sp.Integer(-1) and base.args[0] != sp.E:
            raise SafeParseError("Nested power towers are not allowed.")
        # Check constant exponents
        if not exp.free_symbols:
            try:
                exp_val = complex(exp.evalf())
                if abs(exp_val.imag) > 1e-12 or abs(exp_val.real) > _MAX_EXP_ABS:
                    raise SafeParseError("Exponent exceeds safe limit.")
            except SafeParseError:
                raise
            except Exception as exc:
                raise SafeParseError("Invalid exponent.") from exc


def safe_parse_expr(raw_latex: str, *, allow_x: bool = True, strip_fn_lhs: bool = False) -> sp.Expr:
    """
    Safely parse a single-variable LaTeX expression into an exact SymPy `Expr`.
    Never calls raw `eval()` or unsafe `sympify()`.
    """
    if not isinstance(raw_latex, str):
        raise SafeParseError("Expression must be a string.")
    s = raw_latex.strip()
    if not s or len(s) > MAX_LATEX_LENGTH:
        raise SafeParseError("Expression is empty or exceeds maximum length.")
    if _FORBIDDEN_INPUT_RE.search(s):
        raise SafeParseError("Expression contains forbidden tokens.")

    # Reject unknown LaTeX commands before transforming
    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_LATEX_CMDS:
            raise SafeParseError(f"Unsupported LaTeX command '\\{cmd}'.")

    s = _preprocess_latex(s)
    if strip_fn_lhs:
        # Strip leading `f(x) = `, `g(x) = `, `h(x) = `, `y = `, `f'(x) = `, `g'(x) = `, etc.
        s = re.sub(r"^(?:[f-z]\s*'?'\s*\(\s*x\s*\)|[f-z]\s*'?\s*\(\s*x\s*\)|y)\s*=\s*", "", s)

    if "=" in s:
        raise SafeParseError("Unexpected '=' inside expression.")

    # Convert decimals cleanly to exact Rationals (`1.5` -> `Rational('1.5')`)
    # First normalize fractions, sqrt, logs, braces
    s = _replace_fracs(s)
    s = _replace_sqrt(s)
    s = _replace_logs(s)
    s = _replace_exp_latex(s)
    s = _replace_braced_exponents(s)
    s = s.replace("{", "(").replace("}", ")")
    s = _split_identifier_glues(s)

    # Replace decimal literals with exact Rational('...')
    s = re.sub(r"(?<![A-Za-z0-9_])(\d+\.\d+)(?![A-Za-z0-9_])", r"Rational('\1')", s)

    # Final strict character whitelist check
    if not re.fullmatch(r"[A-Za-z0-9_+\-*/^().,'\s]+", s):
        raise SafeParseError("Expression contains disallowed characters.")

    try:
        uneval = parse_expr(
            s,
            local_dict=_SAFE_LOCALS,
            global_dict=dict(_SAFE_GLOBALS),
            transformations=_SAFE_TRANSFORMATIONS,
            evaluate=False,
        )
    except Exception as exc:
        raise SafeParseError(f"Could not parse expression: {raw_latex}") from exc

    _validate_ast_safe(uneval, allow_x=allow_x)

    try:
        evaluated = uneval.doit()
    except Exception as exc:
        raise SafeParseError(f"Could not evaluate parsed expression: {raw_latex}") from exc

    if evaluated.has(sp.zoo, sp.nan, sp.I):
        raise SafeParseError("Expression evaluated to undefined/complex quantity.")

    return evaluated


def safe_parse_number(raw: Any) -> sp.Expr:
    """Safely parse a finite real constant (number or LaTeX like `\\ln 2`, `e`, `-1`)."""
    if isinstance(raw, bool):
        raise SafeParseError("Boolean is not a valid number.")
    if isinstance(raw, int):
        if abs(raw) > _MAX_LITERAL_ABS:
            raise SafeParseError("Numeric value out of bounds.")
        return sp.Integer(raw)
    if isinstance(raw, float):
        if not math.isfinite(raw) or abs(raw) > _MAX_LITERAL_ABS:
            raise SafeParseError("Numeric value must be finite.")
        return sp.Rational(str(raw))
    if isinstance(raw, str):
        expr = safe_parse_expr(raw, allow_x=False, strip_fn_lhs=False)
        if not expr.is_real and not expr.evalf().is_real:
            raise SafeParseError("Constant must be real.")
        return expr
    raise SafeParseError("Invalid numeric parameter.")


def safe_parse_line(line_latex: str) -> tuple[sp.Expr, sp.Expr, str]:
    """
    Parse a line equation like `y = -x`, `(L): y = -x`, `(D): y = x + 2`, `y = 1`,
    implicit `3x + 5y - 1 = 0`, or bare RHS `-x` into `(slope_a, intercept_b, clean_line_latex)`.
    """
    if not isinstance(line_latex, str) or not line_latex.strip():
        raise SafeParseError("Line equation cannot be empty.")
    s = line_latex.strip()
    # Strip optional label prefix like `(L):` or `(D):` or `(\Delta):`
    s = re.sub(r"^\([^)]{1,12}\)\s*:\s*", "", s)

    # Handle implicit linear equations `ax + by + c = rhs` (when `y` is not isolated as `y = ...`)
    if "=" in s and not re.match(r"^y\s*=", s):
        parts = s.split("=")
        if len(parts) != 2:
            raise SafeParseError("Line equation must contain at most one '='.")
        lhs_s, rhs_s = parts[0].strip(), parts[1].strip()
        y_sym = sp.Symbol("y", real=True)
        local_xy = dict(_SAFE_LOCALS)
        local_xy["y"] = y_sym
        try:
            def _parse_xy(raw_side: str) -> sp.Expr:
                if not raw_side or len(raw_side) > MAX_LATEX_LENGTH:
                    raise SafeParseError("Invalid line side.")
                if _FORBIDDEN_INPUT_RE.search(raw_side):
                    raise SafeParseError("Forbidden token in line equation.")
                for cmd in re.findall(r"\\([a-zA-Z]+)", raw_side):
                    if cmd not in _ALLOWED_LATEX_CMDS:
                        raise SafeParseError(f"Unsupported LaTeX command '\\{cmd}'.")
                t = _preprocess_latex(raw_side)
                t = _replace_fracs(t)
                t = _replace_sqrt(t)
                t = _replace_logs(t)
                t = _replace_exp_latex(t)
                t = _replace_braced_exponents(t)
                t = t.replace("{", "(").replace("}", ")")
                t = _split_identifier_glues(t)
                t = re.sub(r"(?<![A-Za-z0-9_])(\d+\.\d+)(?![A-Za-z0-9_])", r"Rational('\1')", t)
                if not re.fullmatch(r"[A-Za-z0-9_+\-*/^().,'\s]+", t):
                    raise SafeParseError("Disallowed characters in line equation.")
                u = parse_expr(
                    t,
                    local_dict=local_xy,
                    global_dict=dict(_SAFE_GLOBALS),
                    transformations=_SAFE_TRANSFORMATIONS,
                    evaluate=False,
                )
                for sym in u.free_symbols:
                    if sym not in (X_SYM, y_sym):
                        raise SafeParseError(f"Unsupported symbol '{sym}' in line equation.")
                return u.doit()

            diff_xy = sp.expand(_parse_xy(lhs_s) - _parse_xy(rhs_s))
            poly_xy = sp.Poly(diff_xy, X_SYM, y_sym)
            if poly_xy.total_degree() > 1:
                raise SafeParseError("Line must be linear in x and y (degree <= 1).")
            cy = sp.simplify(poly_xy.coeff_monomial(y_sym))
            if cy == 0:
                raise SafeParseError("Vertical line has no finite slope.")
            cx = sp.simplify(poly_xy.coeff_monomial(X_SYM))
            c0 = sp.simplify(poly_xy.coeff_monomial(1))
            a = sp.simplify(-cx / cy)
            b = sp.simplify(-c0 / cy)
            line_tex = f"y = {fs_latex(sp.simplify(a * X_SYM + b))}"
            return a, b, line_tex
        except SafeParseError:
            raise
        except Exception as exc:
            raise SafeParseError("Line must be linear in x and y.") from exc

    s = re.sub(r"^y\s*=\s*", "", s)
    rhs = safe_parse_expr(s, allow_x=True, strip_fn_lhs=False)
    poly_rhs = sp.expand(rhs)
    try:
        p = sp.Poly(poly_rhs, X_SYM)
        if p.total_degree() > 1:
            raise SafeParseError("Line must be linear in x (degree <= 1).")
        a = sp.simplify(p.coeff_monomial(X_SYM))
        b = sp.simplify(p.coeff_monomial(1))
    except SafeParseError:
        raise
    except Exception as exc:
        raise SafeParseError("Line must be linear in x.") from exc
    line_tex = f"y = {fs_latex(sp.simplify(a * X_SYM + b))}"
    return a, b, line_tex


def safe_parse_aux_expr_with_fn(
    raw_latex: str,
    fn_map: dict[str, sp.Expr],
) -> tuple[sp.Expr, str, dict[sp.Symbol, tuple[str, sp.Expr]]]:
    """
    Safely parse an auxiliary function expression that may reference known functions
    such as `h(x) = x g(x)` or `x^2 f(x) + 1`.

    Returns `(symbolic_template_expr, aux_fn_name, placeholder_map)` where
    `placeholder_map` maps each placeholder Symbol to `(fn_name, fn_expr)`.
    Never calls raw `eval()` or unsafe `sympify()`.
    """
    if not isinstance(raw_latex, str):
        raise SafeParseError("Auxiliary expression must be a string.")
    s = raw_latex.strip()
    if not s or len(s) > MAX_LATEX_LENGTH:
        raise SafeParseError("Auxiliary expression is empty or too long.")
    if _FORBIDDEN_INPUT_RE.search(s):
        raise SafeParseError("Auxiliary expression contains forbidden tokens.")

    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_LATEX_CMDS:
            raise SafeParseError(f"Unsupported LaTeX command '\\{cmd}'.")

    s = _preprocess_latex(s)
    aux_name = "h"
    m_lhs = re.match(r"^([f-z])\s*\(\s*x\s*\)\s*=\s*", s)
    if m_lhs:
        aux_name = m_lhs.group(1)
        s = s[m_lhs.end() :].strip()
    else:
        s = re.sub(r"^y\s*=\s*", "", s).strip()

    if not s or "=" in s:
        raise SafeParseError("Auxiliary expression has invalid '=' syntax.")

    s = _replace_fracs(s)
    s = _replace_sqrt(s)
    s = _replace_logs(s)
    s = _replace_exp_latex(s)
    s = _replace_braced_exponents(s)
    s = s.replace("{", "(").replace("}", ")")

    placeholder_map: dict[sp.Symbol, tuple[str, sp.Expr]] = {}
    local_dict = dict(_SAFE_LOCALS)
    allowed_syms: set[sp.Symbol] = {X_SYM}

    # Replace references like `g(x)`, `f(x)` with safe whitelisted placeholder symbols
    for idx, (fname, fexpr) in enumerate(fn_map.items()):
        pat = rf"(?<![A-Za-z_]){re.escape(fname)}\s*\(\s*x\s*\)"
        if re.search(pat, s):
            tok = f"FNREF{idx}"
            sym = sp.Symbol(tok, real=True)
            placeholder_map[sym] = (fname, fexpr)
            local_dict[tok] = sym
            allowed_syms.add(sym)
            s = re.sub(pat, f"({tok})", s)

    s = _split_identifier_glues(s)
    s = re.sub(r"([0-9xE\)])\s*\(FNREF(\d+)\)", r"\1*(FNREF\2)", s)
    s = re.sub(r"\(FNREF(\d+)\)\s*([0-9xE\(])", r"(FNREF\1)*\2", s)
    s = re.sub(r"(?<![A-Za-z0-9_])(\d+\.\d+)(?![A-Za-z0-9_])", r"Rational('\1')", s)

    if not re.fullmatch(r"[A-Za-z0-9_+\-*/^().,'\s]+", s):
        raise SafeParseError("Auxiliary expression contains disallowed characters.")

    try:
        uneval = parse_expr(
            s,
            local_dict=local_dict,
            global_dict=dict(_SAFE_GLOBALS),
            transformations=_SAFE_TRANSFORMATIONS,
            evaluate=False,
        )
    except Exception as exc:
        raise SafeParseError(f"Could not parse auxiliary expression: {raw_latex}") from exc

    # AST safety check allowing X_SYM + function reference placeholders
    node_count = 0
    for _ in sp.preorder_traversal(uneval):
        node_count += 1
        if node_count > _MAX_AST_NODES:
            raise SafeParseError("Auxiliary expression is too complex.")
    for sym in uneval.free_symbols:
        if sym not in allowed_syms:
            raise SafeParseError(f"Unsupported symbol '{sym}' in auxiliary expression.")
    for num in uneval.atoms(sp.Integer):
        if abs(int(num)) > _MAX_LITERAL_ABS:
            raise SafeParseError("Numeric literal exceeds safe limit.")

    try:
        template_expr = uneval.doit()
    except Exception as exc:
        raise SafeParseError("Could not evaluate auxiliary expression.") from exc

    if template_expr.has(sp.zoo, sp.nan, sp.I):
        raise SafeParseError("Auxiliary expression evaluated to undefined/complex value.")

    return template_expr, aux_name, placeholder_map


# ---------------------------------------------------------------------------
# Symbolic Equivalence (Handles Log/Exp/Rational Rewrites Rigorously)
# ---------------------------------------------------------------------------

def expressions_equivalent(
    expr_a: sp.Expr,
    expr_b: sp.Expr,
    *,
    excluded_points: Optional[list[sp.Expr]] = None,
    sample_points: Optional[list[float]] = None,
) -> bool:
    """
    Check symbolic equivalence `expr_a == expr_b` on ℝ, including MoEYS log/exp
    rewrites like `-x + ln(1 + x*e^x) == ln(1/e^x + x)` and rational-exp rewrites.
    Uses a numeric domain spot-check guard whenever `force=True` log-combining succeeds.
    """
    diff = expr_a - expr_b
    try:
        if sp.simplify(diff) == 0:
            return True
    except Exception:
        pass
    try:
        if sp.simplify(sp.together(diff)) == 0:
            return True
    except Exception:
        pass
    try:
        if sp.simplify(sp.cancel(sp.expand(diff))) == 0:
            return True
    except Exception:
        pass

    # Handle log identities such as -x + ln(1 + x e^x) vs ln(e^(-x) + x)
    # Rewrite bare linear terms `-c*x` as `log(exp(-c*x))` when logs are present
    log_matched = False
    if diff.has(sp.log):
        try:
            # 1. Direct logcombine + together
            comb = sp.logcombine(diff, force=True)
            if sp.simplify(comb) == 0:
                log_matched = True
            if not log_matched:
                # 2. Rewrite non-log additive terms `t` as `log(exp(t))` so logcombine merges them
                rebuilt_terms = []
                for term in sp.Add.make_args(sp.expand(diff)):
                    if term.has(sp.log):
                        rebuilt_terms.append(term)
                    else:
                        rebuilt_terms.append(sp.log(sp.exp(term)))
                merged = sp.logcombine(sp.Add(*rebuilt_terms), force=True)
                # Simplify the argument inside log(...)
                if isinstance(merged, sp.log):
                    arg_simp = sp.simplify(sp.together(merged.args[0]))
                    if sp.simplify(arg_simp - 1) == 0:
                        log_matched = True
                elif sp.simplify(merged) == 0:
                    log_matched = True
        except Exception:
            log_matched = False

    if not log_matched:
        return False

    # Guard against `force=True` false positives by checking real numeric agreement
    excl_floats = []
    for pt in excluded_points or []:
        try:
            excl_floats.append(float(pt.evalf()))
        except Exception:
            pass

    test_xs = sample_points or [-1.5, -0.5, 0.3, 1.0, 2.2]
    checked = 0
    for xv in test_xs:
        if any(abs(xv - ex) < 1e-4 for ex in excl_floats):
            continue
        try:
            va = complex(expr_a.subs(X_SYM, xv).evalf(20))
            vb = complex(expr_b.subs(X_SYM, xv).evalf(20))
            if abs(va.imag) > 1e-9 or abs(vb.imag) > 1e-9:
                continue
            if not (math.isfinite(va.real) and math.isfinite(vb.real)):
                continue
            if abs(va.real - vb.real) > 1e-8 * (1.0 + abs(va.real)):
                return False
            checked += 1
        except Exception:
            continue
    return checked >= 2


# ---------------------------------------------------------------------------
# Root Finding & Global Sign Proofs
# ---------------------------------------------------------------------------

def _safe_float(expr: sp.Expr) -> Optional[float]:
    try:
        val = complex(expr.evalf(25))
        if abs(val.imag) > 1e-9:
            return None
        if math.isfinite(val.real):
            return float(val.real)
    except Exception:
        return None
    return None


def _is_obviously_positive(expr: sp.Expr, positive_exprs: list[sp.Expr]) -> bool:
    """Return True if `expr` is trivially > 0 for all real x or matches a given hint."""
    simp = sp.simplify(expr)
    if simp.is_number:
        val = _safe_float(simp)
        return val is not None and val > 0
    if isinstance(simp, sp.exp):
        return True
    if isinstance(simp, sp.Pow):
        base, exp = simp.args
        if base == sp.E:
            return True
        if base.is_number:
            bv = _safe_float(base)
            if bv is not None and bv > 0:
                return True
    for pos_hint in positive_exprs:
        if expressions_equivalent(simp, pos_hint):
            return True
        # Also match positive scalar multiples like `c * pos_hint` (c > 0)
        try:
            ratio = sp.simplify(simp / pos_hint)
            if ratio.is_number:
                rv = _safe_float(ratio)
                if rv is not None and rv > 0:
                    return True
        except Exception:
            pass
    return False


def _dedup_sorted_reals(roots: list[sp.Expr]) -> list[sp.Expr]:
    unique: list[tuple[float, sp.Expr]] = []
    for r in roots:
        rv = _safe_float(r)
        if rv is None:
            continue
        if any(abs(rv - existing_v) < 1e-9 for existing_v, _ in unique):
            continue
        unique.append((rv, sp.simplify(r)))
    unique.sort(key=lambda pair: pair[0])
    return [expr for _, expr in unique]


def find_real_roots(
    expr: sp.Expr,
    *,
    positive_exprs: Optional[list[sp.Expr]] = None,
    depth: int = 0,
) -> tuple[list[sp.Expr], bool]:
    """
    Find exact real roots of `expr == 0`.
    Returns `(sorted_roots, complete)` where `complete=True` means we proved
    all real roots were found (no unknown transcendental roots left behind).
    """
    pos_list = positive_exprs or []
    simp = sp.simplify(sp.together(expr))
    if simp == 0:
        return [], False
    if simp.is_number:
        return [], True

    # Pull out numerator when rational
    num, _ = sp.fraction(sp.together(simp))
    factored = sp.factor(num)

    # Handle single log equation: c * log(A) + d = 0 -> A = exp(-d/c)
    if isinstance(factored, sp.log):
        return find_real_roots(factored.args[0] - 1, positive_exprs=pos_list, depth=depth)

    factors = list(sp.Mul.make_args(factored))
    all_roots: list[sp.Expr] = []
    complete = True

    for fac in factors:
        if fac.is_number or _is_obviously_positive(fac, pos_list):
            continue
        # Strip positive integer powers: (u)^k = 0 <=> u = 0
        if isinstance(fac, sp.Pow) and fac.args[1].is_integer and int(fac.args[1]) > 0:
            fac = fac.args[0]
        if _is_obviously_positive(fac, pos_list):
            continue

        # Special handling for log(u) = c
        if isinstance(fac, sp.log):
            sub_roots, sub_ok = find_real_roots(fac.args[0] - 1, positive_exprs=pos_list, depth=depth)
            all_roots.extend(sub_roots)
            complete = complete and sub_ok
            continue

        # Special handling for a*log(u) + b = 0 (use a Dummy symbol so SymPy diff never raises on Function)
        if fac.has(sp.log) and len(fac.atoms(sp.log)) == 1:
            log_atom = next(iter(fac.atoms(sp.log)))
            t_dummy = sp.Dummy("t_log")
            fac_sub = fac.subs(log_atom, t_dummy)
            try:
                coeff = sp.simplify(fac_sub.diff(t_dummy))
                const = sp.simplify(fac_sub - coeff * t_dummy)
            except Exception:
                coeff = X_SYM
                const = X_SYM
            if not coeff.has(X_SYM) and not coeff.has(t_dummy) and not const.has(X_SYM) and not const.has(t_dummy):
                if coeff != 0:
                    target = sp.exp(-const / coeff)
                    sub_roots, sub_ok = find_real_roots(
                        log_atom.args[0] - target, positive_exprs=pos_list, depth=depth
                    )
                    all_roots.extend(sub_roots)
                    complete = complete and sub_ok
                    continue

        # Try sp.solveset over S.Reals first
        solved_here = False
        try:
            sol = sp.solveset(fac, X_SYM, domain=sp.S.Reals)
            if sol is sp.S.EmptySet:
                solved_here = True
            elif isinstance(sol, sp.FiniteSet):
                for item in sol:
                    if _safe_float(item) is not None:
                        all_roots.append(sp.simplify(item))
                solved_here = True
            elif isinstance(sol, sp.Union) and all(isinstance(s, sp.FiniteSet) for s in sol.args):
                for s in sol.args:
                    for item in s:
                        if _safe_float(item) is not None:
                            all_roots.append(sp.simplify(item))
                solved_here = True
        except Exception:
            solved_here = False

        if solved_here:
            continue

        # Fallback 1: check global strict sign via 1-level derivative extrema analysis
        if depth < 1:
            proven = prove_global_sign(fac, positive_exprs=pos_list, depth=depth + 1)
            if proven in (1, -1):
                continue

        # Fallback 2: sp.solve filtered strictly to verified real roots
        try:
            raw_sols = sp.solve(fac, X_SYM)
            verified_real = []
            for r in raw_sols:
                if r.has(sp.LambertW):
                    continue
                if _safe_float(r) is not None and sp.simplify(fac.subs(X_SYM, r)) == 0:
                    verified_real.append(sp.simplify(r))
            if verified_real:
                all_roots.extend(verified_real)
            else:
                complete = False
        except Exception:
            complete = False

    return _dedup_sorted_reals(all_roots), complete


def prove_global_sign(
    expr: sp.Expr,
    *,
    positive_exprs: Optional[list[sp.Expr]] = None,
    depth: int = 0,
) -> Optional[Literal[1, -1]]:
    """
    Attempt to prove `expr > 0` (+1) or `expr < 0` (-1) for all real `x` using:
      1. Direct positivity rules & `positive_expr` hints
      2. 1-level calculus extrema check (find roots of `expr'(x) = 0`, check all
         stationary values and `±∞` limits have the same strict sign).
    Returns `+1`, `-1`, or `None` if sign is not provably constant.
    """
    pos_list = positive_exprs or []
    simp = sp.simplify(expr)
    if _is_obviously_positive(simp, pos_list):
        return 1
    if _is_obviously_positive(-simp, pos_list):
        return -1

    # Check if denominator is positive / squared and check numerator
    num, den = sp.fraction(sp.together(simp))
    if den != 1:
        # Handle (expr)**2 > 0 when numerator has known sign
        if isinstance(den, sp.Pow) and den.args[1].is_integer and int(den.args[1]) % 2 == 0:
            return prove_global_sign(num, positive_exprs=pos_list, depth=depth)
        if _is_obviously_positive(den, pos_list):
            return prove_global_sign(num, positive_exprs=pos_list, depth=depth)
        return None

    # Only use derivative extrema proof for smooth expressions defined on all ℝ
    if simp.has(sp.log, sp.tan, sp.cot) or depth > 1:
        return None

    try:
        d_expr = sp.simplify(sp.diff(simp, X_SYM))
        crit_pts, complete = find_real_roots(d_expr, positive_exprs=pos_list, depth=depth + 1)
        if not complete or not crit_pts:
            return None

        vals = [_safe_float(sp.simplify(simp.subs(X_SYM, c))) for c in crit_pts]
        if any(v is None for v in vals):
            return None

        lim_neg = sp.limit(simp, X_SYM, -sp.oo)
        lim_pos = sp.limit(simp, X_SYM, sp.oo)

        def _is_ge_zero(v: sp.Expr) -> bool:
            if v is sp.oo:
                return True
            if v == -sp.oo:
                return False
            fv = _safe_float(v)
            return fv is not None and fv > 0

        def _is_le_zero(v: sp.Expr) -> bool:
            if v == -sp.oo:
                return True
            if v is sp.oo:
                return False
            fv = _safe_float(v)
            return fv is not None and fv < 0

        if all(v > 0 for v in vals if v is not None) and _is_ge_zero(lim_neg) and _is_ge_zero(lim_pos):
            return 1
        if all(v < 0 for v in vals if v is not None) and _is_le_zero(lim_neg) and _is_le_zero(lim_pos):
            return -1
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# Domain Extraction
# ---------------------------------------------------------------------------

@dataclass
class DomainInfo:
    """Real domain representation for a Grade 12 function."""

    excluded_points: list[sp.Expr] = field(default_factory=list)
    lower_bound: sp.Expr = -sp.oo
    upper_bound: sp.Expr = sp.oo
    lower_open: bool = True
    upper_open: bool = True
    conditions_latex: list[str] = field(default_factory=list)
    domain_latex: str = r"\mathbb{R} = (-\infty, +\infty)"
    intervals: list[tuple[sp.Expr, sp.Expr, bool, bool]] = field(default_factory=list)


def format_interval_latex(a: sp.Expr, b: sp.Expr, a_open: bool = True, b_open: bool = True) -> str:
    left_br = "(" if a_open else "["
    right_br = ")" if b_open else "]"
    a_tex = r"-\infty" if a == -sp.oo else (r"+\infty" if a is sp.oo else fs_latex(sp.simplify(a)))
    b_tex = r"-\infty" if b == -sp.oo else (r"+\infty" if b is sp.oo else fs_latex(sp.simplify(b)))
    return f"{left_br}{a_tex}, {b_tex}{right_br}"


def _build_domain_intervals(
    lower: sp.Expr,
    upper: sp.Expr,
    lower_open: bool,
    upper_open: bool,
    excluded: list[sp.Expr],
) -> tuple[list[tuple[sp.Expr, sp.Expr, bool, bool]], str]:
    """Build ordered open/half-open intervals and clean MoEYS domain LaTeX."""
    lo_f = -math.inf if lower == -sp.oo else _bound_float(lower, -math.inf)
    hi_f = math.inf if upper is sp.oo else _bound_float(upper, math.inf)

    in_range_excl: list[sp.Expr] = []
    for ex in _dedup_sorted_reals(excluded):
        ef = _safe_float(ex)
        if ef is not None and lo_f < ef < hi_f:
            in_range_excl.append(ex)

    if not in_range_excl:
        interval = (lower, upper, lower_open, upper_open)
        if lower == -sp.oo and upper is sp.oo:
            return [interval], r"\mathbb{R} = (-\infty, +\infty)"
        return [interval], format_interval_latex(lower, upper, lower_open, upper_open)

    pts: list[tuple[sp.Expr, bool]] = [(lower, lower_open)]
    for ex in in_range_excl:
        pts.append((ex, True))
    pts.append((upper, upper_open))

    intervals: list[tuple[sp.Expr, sp.Expr, bool, bool]] = []
    for idx in range(len(pts) - 1):
        a, a_op = pts[idx]
        b, b_op = pts[idx + 1]
        intervals.append((a, b, a_op, b_op))

    union_tex = r" \cup ".join(
        format_interval_latex(a, b, ao, bo) for a, b, ao, bo in intervals
    )
    if lower == -sp.oo and upper is sp.oo:
        excl_tex = ", ".join(fs_latex(p) for p in in_range_excl)
        dom_tex = rf"\mathbb{{R}} \setminus \{{{excl_tex}\}} = {union_tex}"
    else:
        dom_tex = union_tex
    return intervals, dom_tex


def extract_domain(
    expr: sp.Expr,
    *,
    positive_exprs: Optional[list[sp.Expr]] = None,
    domain_override: Optional[str] = None,
) -> DomainInfo:
    """Extract the real domain of `expr` using denominators, logs, and even roots."""
    pos_list = positive_exprs or []
    excluded: list[sp.Expr] = []
    conditions: list[str] = []
    lower: sp.Expr = -sp.oo
    upper: sp.Expr = sp.oo
    lower_open = True
    upper_open = True

    # 1. Inspect denominators anywhere in the expression
    _, overall_den = sp.fraction(sp.together(expr))
    den_candidates: list[sp.Expr] = []
    if overall_den != 1 and overall_den.has(X_SYM):
        den_candidates.append(overall_den)
    for p in expr.atoms(sp.Pow):
        base, exp = p.args
        if exp.is_number and _bound_float(exp, 0.0) < 0 and base.has(X_SYM):
            den_candidates.append(base)

    seen_conds: set[str] = set()
    for den in den_candidates:
        roots, _ = find_real_roots(den, positive_exprs=pos_list)
        if roots:
            c_tex = rf"{fs_latex(sp.simplify(den))} \neq 0"
            if c_tex not in seen_conds:
                seen_conds.add(c_tex)
                conditions.append(c_tex)
            excluded.extend(roots)

    # 2. Inspect logarithms: arg > 0
    for log_atom in expr.atoms(sp.log):
        arg = sp.simplify(log_atom.args[0])
        if not arg.has(X_SYM):
            continue
        c_tex = rf"{fs_latex(arg)} > 0"
        if c_tex not in seen_conds:
            seen_conds.add(c_tex)
            conditions.append(c_tex)

        sign_global = prove_global_sign(arg, positive_exprs=pos_list)
        if sign_global == 1:
            # Always > 0 on ℝ
            continue
        # Simple linear/monotonic inequality arg > 0
        try:
            sol = sp.solveset(arg > 0, X_SYM, domain=sp.S.Reals)
            if isinstance(sol, sp.Interval):
                lo_f = -math.inf if lower == -sp.oo else _bound_float(lower, -math.inf)
                sol_lo_f = -math.inf if sol.start == -sp.oo else _bound_float(sol.start, -math.inf)
                if sol_lo_f > lo_f:
                    lower = sol.start
                    lower_open = bool(sol.left_open)
                hi_f = math.inf if upper is sp.oo else _bound_float(upper, math.inf)
                sol_hi_f = math.inf if sol.end is sp.oo else _bound_float(sol.end, math.inf)
                if sol_hi_f < hi_f:
                    upper = sol.end
                    upper_open = bool(sol.right_open)
        except Exception:
            pass

    # 3. Inspect square roots: arg >= 0
    for p in expr.atoms(sp.Pow):
        base, exp = p.args
        if exp == sp.Rational(1, 2) and base.has(X_SYM):
            arg = sp.simplify(base)
            c_tex = rf"{fs_latex(arg)} \ge 0"
            if c_tex not in seen_conds:
                seen_conds.add(c_tex)
                conditions.append(c_tex)
            if prove_global_sign(arg, positive_exprs=pos_list) == 1:
                continue
            try:
                sol = sp.solveset(arg >= 0, X_SYM, domain=sp.S.Reals)
                if isinstance(sol, sp.Interval):
                    lo_f = -math.inf if lower == -sp.oo else (_safe_float(lower) or -math.inf)
                    sol_lo_f = -math.inf if sol.start == -sp.oo else (_safe_float(sol.start) or -math.inf)
                    if sol_lo_f > lo_f:
                        lower = sol.start
                        lower_open = bool(sol.left_open)
                    hi_f = math.inf if upper is sp.oo else (_safe_float(upper) or math.inf)
                    sol_hi_f = math.inf if sol.end is sp.oo else (_safe_float(sol.end) or math.inf)
                    if sol_hi_f < hi_f:
                        upper = sol.end
                        upper_open = bool(sol.right_open)
            except Exception:
                pass

    # 4. Respect optional domain_override (e.g. `R \setminus {0}`, `ℝ \ {0}`, `(0, +∞)`, `[-2, 2]`, `(-∞, 0) ∪ (0, +∞)`)
    if domain_override and domain_override.strip():
        ov = domain_override.strip()
        # Normalize Unicode symbols from the Quick Domain strip cleanly
        ov = (
            ov.replace("ℝ", "R")
            .replace("\u2212", "-")
            .replace("−", "-")
            .replace("-∞", "-oo")
            .replace("+∞", "+oo")
            .replace("∞", "+oo")
            .replace("∪", r"\cup")
        )
        # Normalize standalone backslash `\` (not followed by letters) to `\setminus`
        ov_norm = re.sub(r"\\(?![A-Za-z])", r"\\setminus ", ov)
        m_excl = re.search(r"(?:\\mathbb\{R\}|R)\s*(?:\\setminus|-)\s*\\?\{([^}]+)\\?\}", ov_norm)
        if m_excl:
            for tok in m_excl.group(1).split(","):
                tok = tok.strip()
                if tok:
                    try:
                        excluded.append(safe_parse_number(tok))
                    except SafeParseError:
                        pass
        else:
            # Handle union of intervals like `(-oo, 0) \cup (0, +oo)`
            parts = [p.strip() for p in re.split(r"\\cup", ov_norm) if p.strip()]
            parsed_intervals: list[tuple[sp.Expr, sp.Expr, bool, bool]] = []
            for part in parts:
                m_int = re.match(r"^([(\[])\s*([^,]+)\s*,\s*([^)\]]+)\s*([)\]])$", part)
                if not m_int:
                    parsed_intervals = []
                    break
                l_br, lo_s, hi_s, r_br = m_int.groups()
                lo_s = lo_s.strip()
                hi_s = hi_s.strip()
                try:
                    if lo_s in ("-oo", r"-\infty", "-inf"):
                        lo_v: sp.Expr = -sp.oo
                        lo_op = True
                    else:
                        lo_v = safe_parse_number(lo_s)
                        lo_op = l_br == "("
                    if hi_s in ("+oo", "oo", r"+\infty", r"\infty", "+inf", "inf"):
                        hi_v: sp.Expr = sp.oo
                        hi_op = True
                    else:
                        hi_v = safe_parse_number(hi_s)
                        hi_op = r_br == ")"
                    parsed_intervals.append((lo_v, hi_v, lo_op, hi_op))
                except SafeParseError:
                    parsed_intervals = []
                    break

            if len(parsed_intervals) == 1:
                lower, upper, lower_open, upper_open = parsed_intervals[0]
            elif len(parsed_intervals) >= 2:
                lower = parsed_intervals[0][0]
                lower_open = parsed_intervals[0][2]
                upper = parsed_intervals[-1][1]
                upper_open = parsed_intervals[-1][3]
                for idx_p in range(len(parsed_intervals) - 1):
                    left_end = parsed_intervals[idx_p][1]
                    right_start = parsed_intervals[idx_p + 1][0]
                    if sp.simplify(left_end - right_start) == 0:
                        excluded.append(left_end)

    excluded = _dedup_sorted_reals(excluded)
    intervals, domain_latex = _build_domain_intervals(
        lower, upper, lower_open, upper_open, excluded
    )
    return DomainInfo(
        excluded_points=excluded,
        lower_bound=lower,
        upper_bound=upper,
        lower_open=lower_open,
        upper_open=upper_open,
        conditions_latex=conditions,
        domain_latex=domain_latex,
        intervals=intervals,
    )


# ---------------------------------------------------------------------------
# Sign Interval Analysis on Domain
# ---------------------------------------------------------------------------

@dataclass
class SignInterval:
    """A single open sub-interval with a verified constant sign (+1, -1, or 0)."""

    left: sp.Expr
    right: sp.Expr
    sign: Literal[1, -1, 0]
    interval_latex: str


def _bound_float(expr: sp.Expr, default: float) -> float:
    """Convert a domain endpoint to float cleanly without treating `0.0` as falsy."""
    val = _safe_float(expr)
    return default if val is None else val


def _pick_midpoint(a: sp.Expr, b: sp.Expr) -> float:
    """Pick a safe finite interior test point inside open interval `(a, b)`."""
    if a == -sp.oo and b is sp.oo:
        return 0.37
    if a == -sp.oo:
        bf = _bound_float(b, 0.0)
        return bf - 1.5
    if b is sp.oo:
        af = _bound_float(a, 0.0)
        return af + 1.5
    af = _bound_float(a, 0.0)
    bf = _bound_float(b, 0.0)
    return 0.5 * (af + bf)


def _limit_sign_at(expr: sp.Expr, pt: sp.Expr, direction: str) -> Optional[int]:
    """Return +1, -1, 0, or None for the sign of `lim_{x -> pt^dir} expr`."""
    try:
        if pt is sp.oo:
            val = sp.limit(expr, X_SYM, sp.oo)
        elif pt == -sp.oo:
            val = sp.limit(expr, X_SYM, -sp.oo)
        else:
            val = sp.limit(expr, X_SYM, pt, dir=direction)
        val = sp.simplify(val)
    except Exception:
        return None
    if val is sp.oo:
        return 1
    if val == -sp.oo:
        return -1
    if val == 0:
        return 0
    fv = _safe_float(val)
    if fv is None:
        return None
    if abs(fv) < 1e-12:
        return 0
    return 1 if fv > 0 else -1


def _find_roots_via_monotonicity(
    expr: sp.Expr,
    domain: DomainInfo,
    *,
    positive_exprs: list[sp.Expr],
    existing_roots: list[sp.Expr],
    depth: int,
) -> tuple[list[sp.Expr], bool]:
    """
    Rigorous 1-level calculus fallback for transcendental equations such as
    `x - ln(1 + x) - x^2/2 = 0`:
      1. Analyze sign intervals of `expr'(x)` on `domain`.
      2. Collect exact verified roots among `existing_roots`, `d_roots`, and
         standard clean BacII points (`0, ±1, ±2, ±1/2, e, e-1, 1/e, ±ln 2`).
      3. On every open strictly-monotonic sub-interval between domain bounds,
         excluded points, and verified roots, confirm endpoints do NOT have
         strictly opposite signs — proving no unfound roots remain!
    """
    if depth >= 1:
        return existing_roots, False

    try:
        d_expr = sp.simplify(sp.together(sp.diff(expr, X_SYM)))
    except Exception:
        return existing_roots, False

    d_roots, d_intervals, d_complete = analyze_sign_on_domain(
        d_expr,
        domain,
        positive_exprs=positive_exprs,
        depth=depth + 1,
    )
    if not d_complete or not d_intervals:
        return existing_roots, False

    excl_floats = [ef for p in domain.excluded_points if (ef := _safe_float(p)) is not None]
    lo_f = -math.inf if domain.lower_bound == -sp.oo else _bound_float(domain.lower_bound, -math.inf)
    hi_f = math.inf if domain.upper_bound is sp.oo else _bound_float(domain.upper_bound, math.inf)

    # Check exact candidate roots inside the domain
    candidates: list[sp.Expr] = [
        *existing_roots,
        *d_roots,
        sp.Integer(0),
        sp.Integer(1),
        sp.Integer(-1),
        sp.Integer(2),
        sp.Integer(-2),
        sp.Rational(1, 2),
        sp.Rational(-1, 2),
        sp.E,
        sp.E - 1,
        1 / sp.E,
        sp.log(2),
        -sp.log(2),
    ]
    verified_roots: list[sp.Expr] = []
    for cand in candidates:
        cf = _safe_float(cand)
        if cf is None or not (lo_f < cf < hi_f):
            continue
        if any(abs(cf - ex) < 1e-8 for ex in excl_floats):
            continue
        try:
            sub_val = sp.simplify(expr.subs(X_SYM, cand))
            if sub_val == 0:
                verified_roots.append(sp.simplify(cand))
        except Exception:
            continue

    verified_roots = _dedup_sorted_reals(verified_roots)

    # Verify every strictly monotonic sub-interval has no unfound roots
    for iv in d_intervals:
        if iv.sign == 0:
            return verified_roots, False
        iv_lo = -math.inf if iv.left == -sp.oo else _bound_float(iv.left, -math.inf)
        iv_hi = math.inf if iv.right is sp.oo else _bound_float(iv.right, math.inf)
        inner_roots = [
            r for r in verified_roots if (rf := _safe_float(r)) is not None and iv_lo < rf < iv_hi
        ]
        cuts = [iv.left, *inner_roots, iv.right]
        for idx in range(len(cuts) - 1):
            c_a, c_b = cuts[idx], cuts[idx + 1]
            s_a = _limit_sign_at(expr, c_a, "+")
            s_b = _limit_sign_at(expr, c_b, "-")
            if s_a is None or s_b is None:
                return verified_roots, False
            # Opposite strict signs on a continuous monotonic interval means an unfound root exists
            if s_a * s_b < 0:
                return verified_roots, False

    return verified_roots, True


def analyze_sign_on_domain(
    expr: sp.Expr,
    domain: DomainInfo,
    *,
    positive_exprs: Optional[list[sp.Expr]] = None,
    known_global_sign: Optional[Literal[1, -1]] = None,
    depth: int = 0,
) -> tuple[list[sp.Expr], list[SignInterval], bool]:
    """
    Partition `domain` by all real roots of `expr = 0` and excluded points,
    returning `(in_domain_roots, sign_intervals, complete)`.
    """
    pos_list = positive_exprs or []
    excl_floats = [_safe_float(p) for p in domain.excluded_points]
    excl_floats = [v for v in excl_floats if v is not None]

    lo_f = -math.inf if domain.lower_bound == -sp.oo else _bound_float(domain.lower_bound, -math.inf)
    hi_f = math.inf if domain.upper_bound is sp.oo else _bound_float(domain.upper_bound, math.inf)

    if known_global_sign in (1, -1):
        roots: list[sp.Expr] = []
        complete = True
    else:
        raw_roots, complete = find_real_roots(expr, positive_exprs=pos_list)
        roots = []
        for r in raw_roots:
            rf = _safe_float(r)
            if rf is None:
                continue
            if not (lo_f < rf < hi_f):
                continue
            if any(abs(rf - ex) < 1e-8 for ex in excl_floats):
                continue
            roots.append(r)

        if not complete and depth < 1:
            mono_roots, mono_complete = _find_roots_via_monotonicity(
                expr,
                domain,
                positive_exprs=pos_list,
                existing_roots=roots,
                depth=depth,
            )
            if mono_complete:
                roots = mono_roots
                complete = True

    # Build cut points across each domain interval
    intervals_out: list[SignInterval] = []
    for a, b, _, _ in domain.intervals:
        af = -math.inf if a == -sp.oo else _bound_float(a, -math.inf)
        bf = math.inf if b is sp.oo else _bound_float(b, math.inf)
        local_roots = [r for r in roots if (rf := _safe_float(r)) is not None and af < rf < bf]
        pts: list[sp.Expr] = [a, *local_roots, b]

        for idx in range(len(pts) - 1):
            sub_a, sub_b = pts[idx], pts[idx + 1]
            if known_global_sign in (1, -1):
                sgn: Literal[1, -1, 0] = known_global_sign
            else:
                mid = _pick_midpoint(sub_a, sub_b)
                val = _safe_float(expr.subs(X_SYM, mid))
                if val is None:
                    # Try nudged point
                    val = _safe_float(expr.subs(X_SYM, mid + 0.13))
                if val is None:
                    return roots, intervals_out, False
                if abs(val) < 1e-12:
                    sgn = 0
                else:
                    sgn = 1 if val > 0 else -1

            intervals_out.append(
                SignInterval(
                    left=sub_a,
                    right=sub_b,
                    sign=sgn,
                    interval_latex=format_interval_latex(sub_a, sub_b, True, True),
                )
            )

    return roots, intervals_out, complete


# ---------------------------------------------------------------------------
# Shared Study Context (Carries State Across `g` -> `f` & Hints -> Plotter)
# ---------------------------------------------------------------------------

@dataclass
class FunctionRecord:
    """Parsed function state stored inside `StudyContext`."""

    name: str
    raw_latex: str
    expr: sp.Expr
    domain: DomainInfo
    derivative_expr: Optional[sp.Expr] = None
    proven_sign: Optional[Literal[1, -1]] = None
    deriv_linked_fn: Optional[str] = None
    detected_asymptotes: list[tuple[sp.Expr, str, str]] = field(default_factory=list)


@dataclass
class ApproxHint:
    """Numeric approximation hint from exam (e.g., `ln(e+1) = 1.3`, `e = 2.7`, `e^2 = 7.4`)."""

    expr: sp.Expr
    expr_latex: str
    value: float


@dataclass
class LimitHint:
    """Exam-provided limit hint (e.g., `lim_{x -> -oo} x e^x = 0`)."""

    expr: sp.Expr
    target: str
    value: sp.Expr


class StudyContext:
    """Shared stateful context passed sequentially across all Function Study tasks."""

    def __init__(
        self,
        primary: FunctionDef,
        auxiliary: Optional[FunctionDef],
        hints: list[StudyHint],
        function_name: Optional[str] = None,
    ) -> None:
        self.raw_hints: list[StudyHint] = hints
        self.positive_exprs: list[sp.Expr] = []
        self.approx_hints: list[ApproxHint] = []
        self.limit_hints: list[LimitHint] = []
        self.functions: dict[str, FunctionRecord] = {}

        # Resolve display letter for the primary function (`f`, `g`, `h`, ...)
        self.primary_name: str = (
            function_name.strip().lower()
            if isinstance(function_name, str) and function_name.strip()
            else (primary.name or "f")
        )
        self.auxiliary_name: Optional[str] = (
            (auxiliary.name or "g") if auxiliary is not None else None
        )

        # Verified plot artifacts collected by tasks for `plotter.py`
        self.plot_asymptotes: list[PlotLine] = []
        self.plot_tangents: list[PlotLine] = []
        self.plot_markers: list[PlotMarker] = []
        self._seen_asymptote_keys: set[str] = set()
        self._seen_marker_keys: set[str] = set()

        # 1. Parse hints first so domain extraction can leverage `positive_expr`
        for h in hints:
            if h.kind == "positive_expr" and h.expr_latex:
                try:
                    # Strip trailing `> 0` if included
                    cleaned = re.sub(r"\s*(?:>|\\gt)\s*0\s*$", "", h.expr_latex.strip())
                    self.positive_exprs.append(safe_parse_expr(cleaned, allow_x=True))
                except SafeParseError:
                    pass
            elif h.kind == "approx_value" and h.expr_latex and h.value is not None and math.isfinite(h.value):
                try:
                    expr_const = safe_parse_expr(h.expr_latex, allow_x=False)
                    self.approx_hints.append(
                        ApproxHint(expr=sp.simplify(expr_const), expr_latex=h.expr_latex, value=float(h.value))
                    )
                except SafeParseError:
                    pass
            elif h.kind == "limit_given" and h.expr_latex and h.target_latex is not None:
                try:
                    expr_l = safe_parse_expr(h.expr_latex, allow_x=True)
                    val_l = (
                        sp.Integer(0)
                        if h.value == 0
                        else (safe_parse_number(h.value) if h.value is not None else sp.Integer(0))
                    )
                    self.limit_hints.append(
                        LimitHint(expr=expr_l, target=h.target_latex.strip(), value=val_l)
                    )
                except SafeParseError:
                    pass

        # 2. Parse primary and optional auxiliary functions
        f_expr = safe_parse_expr(primary.latex, allow_x=True, strip_fn_lhs=True)
        f_dom = extract_domain(
            f_expr,
            positive_exprs=self.positive_exprs,
            domain_override=primary.domain_override,
        )
        primary_rec = FunctionRecord(
            name=self.primary_name,
            raw_latex=primary.latex,
            expr=f_expr,
            domain=f_dom,
        )
        # Register under canonical "f" slot AND its display name (`g`, `h`, ...)
        self.functions["f"] = primary_rec
        self.functions[self.primary_name] = primary_rec

        if auxiliary is not None:
            aux_nm = auxiliary.name or ("h" if self.primary_name == "g" else "g")
            self.auxiliary_name = aux_nm
            g_expr = safe_parse_expr(auxiliary.latex, allow_x=True, strip_fn_lhs=True)
            g_dom = extract_domain(
                g_expr,
                positive_exprs=self.positive_exprs,
                domain_override=auxiliary.domain_override,
            )
            aux_rec = FunctionRecord(
                name=aux_nm,
                raw_latex=auxiliary.latex,
                expr=g_expr,
                domain=g_dom,
            )
            self.functions[aux_nm] = aux_rec
            if aux_nm != self.primary_name and "g" not in self.functions:
                self.functions["g"] = aux_rec

    def get_fn(self, name: str) -> Optional[FunctionRecord]:
        return self.functions.get(name)

    def get_derivative(self, name: str) -> sp.Expr:
        rec = self.functions[name]
        if rec.derivative_expr is None:
            rec.derivative_expr = sp.simplify(sp.together(sp.diff(rec.expr, X_SYM)))
        return rec.derivative_expr

    def record_proven_sign(self, name: str, sign: Literal[1, -1]) -> None:
        rec = self.functions.get(name)
        if rec is None:
            return
        rec.proven_sign = sign
        pos_expr = rec.expr if sign == 1 else -rec.expr
        self.positive_exprs.append(pos_expr)

    def link_derivative_to_fn(self, target: str, ref_fn: str) -> None:
        rec = self.functions.get(target)
        if rec is not None:
            rec.deriv_linked_fn = ref_fn

    def evaluate_approx(self, expr: sp.Expr) -> tuple[Optional[float], bool]:
        """
        Compute a clean numeric approximation for `expr`.
        First tries substituting any matching `approx_value` exam hints (e.g.,
        `ln(e+1) -> 1.3`, `e^2 -> 7.4`, `e -> 2.7`), then falls back to exact `evalf`.
        Returns `(approx_float, used_hint)`.
        """
        simp = sp.simplify(expr)
        used_hint = False
        if self.approx_hints:
            subbed = simp
            # Apply larger/more specific expressions first (e.g., ln(e+1), e^2 before e)
            ordered_hints = sorted(
                self.approx_hints,
                key=lambda h: len(sp.srepr(h.expr)),
                reverse=True,
            )
            for h in ordered_hints:
                try:
                    val_rat = sp.Rational(str(h.value))
                    new_sub = subbed.xreplace({h.expr: val_rat})
                    if new_sub != subbed:
                        subbed = new_sub
                        used_hint = True
                    else:
                        # Also match inside log(...) if argument matches symbolically
                        if isinstance(h.expr, sp.log):
                            arg_h = sp.simplify(h.expr.args[0])
                            for log_atom in list(subbed.atoms(sp.log)):
                                if sp.simplify(log_atom.args[0] - arg_h) == 0:
                                    subbed = subbed.xreplace({log_atom: val_rat})
                                    used_hint = True
                except Exception:
                    continue
            if used_hint:
                fv = _safe_float(subbed)
                if fv is not None:
                    return round(fv, 4), True

        fv = _safe_float(simp)
        if fv is None:
            return None, False
        return round(fv, 4), False

    def add_asymptote(self, line: PlotLine) -> None:
        key = f"{line.kind}:{line.latex}"
        if key not in self._seen_asymptote_keys:
            self._seen_asymptote_keys.add(key)
            self.plot_asymptotes.append(line)

    def add_tangent(self, line: PlotLine) -> None:
        self.plot_tangents.append(line)

    def add_marker(self, marker: PlotMarker) -> None:
        key = f"{marker.kind}:{round(marker.x, 3)}:{round(marker.y, 3)}"
        if key not in self._seen_marker_keys:
            self._seen_marker_keys.add(key)
            self.plot_markers.append(marker)
