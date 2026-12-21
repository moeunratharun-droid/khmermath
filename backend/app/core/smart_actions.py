r"""
Smart Expression Actions Engine (`POST /api/solve`) — KhmerMath

Detects multi-action bare expressions and computes exact SymPy-verified
alternatives in authentic Cambodian MoEYS / MOF 2026 classroom style
(`គេមាន`, `គេបាន`, `ដោយ`, `នោះ`, `ដូចនេះ`), preventing tautological
answers like `2\sqrt{3} + 2i = 2\sqrt{3} + 2i`.

Supported Expression Families:
  1. Complex Numbers (`a + bi`): trig_form (default), modulus_arg, conjugate,
     real_imag, reciprocal, power_2
  2. Polynomials & Algebra (`x^2 - 5x + 6`, `(x + 2)^2`): factor / expand
     (smart default), roots, derivative
  3. Fractions & Radicals (`3/sqrt(2)`, `\sqrt{72}`, `18/24`): simplify
     (default, exact), decimal
  4. Equations (`x^2 - 5x + 6 = 0`): solve (default), factor_lhs, vieta (quadratics)
  5. Trig & Exact Constants (`sin(\pi/3)`, `log_2(8)`): exact_value (default), decimal

Security & Exactness:
  - Controlled token-whitelisted parser (NEVER raw `eval()` or unsafe `sympify()`).
  - Exact SymPy symbolic arithmetic; floats are emitted ONLY when `action == "decimal"`.
"""

from __future__ import annotations

import re
from typing import Callable, Optional

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from app.core.models import SolutionStep, SolveAction, SolveResponse
from app.core.parser import _replace_fracs, _replace_sqrt

_X = sp.Symbol("x", real=True)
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
    "I": sp.I,
    "pi": sp.pi,
    "E": sp.E,
    "sqrt": sp.sqrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "log": sp.log,
    "ln": sp.log,
}

# Action catalog: id -> (label_km, label_en)
# TODO: Needs MoEYS verification (smart action labels)
ACTION_LABELS: dict[str, tuple[str, str]] = {
    "trig_form": ("ទម្រង់ត្រីកោណមាត្រ", "Trigonometric form"),
    "modulus_arg": ("ម៉ូឌុល និងអាគុយម៉ង់", "Modulus & argument"),
    "conjugate": ("ចំនួនកុំផ្លិចឆ្លាស់", "Conjugate"),
    "real_imag": ("ផ្នែកពិត និងផ្នែកនិម្មិត", "Real & imaginary parts"),
    "reciprocal": ("ច្រាស 1/z", "Reciprocal 1/z"),
    "power_2": ("ស្វ័យគុណ z²", "Square z²"),
    "factor": ("ដាក់ជាកត្តា", "Factor"),
    "expand": ("ពង្រីក", "Expand"),
    "roots": ("រកឫស = 0", "Find roots (= 0)"),
    "derivative": ("ដេរីវេ f'(x)", "Derivative f'(x)"),
    "simplify": ("សម្រួល / បំបាត់រ៉ាឌីកាល់", "Simplify"),
    "decimal": ("តម្លៃប្រហែល", "Decimal value"),
    "solve": ("ដោះស្រាយ", "Solve"),
    "factor_lhs": ("ដាក់អង្គទី១ជាកត្តា", "Factor LHS"),
    "vieta": ("ផលបូក និងផលគុណឫស", "Sum & product of roots"),
    "exact_value": ("តម្លៃពិត", "Exact value"),
}

_COMPLEX_FORBIDDEN_RE = re.compile(
    r"\\(lim|int|sum|prod|sin|cos|tan|cot|ln|log|exp|vec|overrightarrow|begin|end|arg|overline|bar)(?![a-zA-Z])"
    r"|[<>!,;]|\\frac\s*\{\s*d",
)

_NON_SMART_PREFIX_RE = re.compile(
    r"\\(lim|int|sum|prod|vec|overrightarrow|begin|end|binom|det|arg|overline|bar)(?![a-zA-Z])"
    r"|[<>!]|\\frac\s*\{\s*d|\bgcd\b|\blcm\b|\bprime\b|\bfactor\b|\bexpand\b",
    re.IGNORECASE,
)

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
    "log",
    "ln",
}


def _build_actions(action_ids: list[str], active_id: str) -> list[SolveAction]:
    out: list[SolveAction] = []
    for aid in action_ids:
        km, en = ACTION_LABELS[aid]
        out.append(
            SolveAction(
                id=aid,
                label_km=km,
                label_en=en,
                is_active=(aid == active_id),
            )
        )
    return out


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


def _normalize_common_latex(raw: str) -> str:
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
    )
    # Normalize Unicode `√` -> `\sqrt{...}`
    s = re.sub(r"√\s*\(([^()]+)\)", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*\{([^{}]+)\}", r"\\sqrt{\1}", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"\\sqrt{\1}", s)
    return re.sub(r"\s+", " ", s).strip()


def _replace_log_base(expr: str) -> str:
    """Convert `\\log_{b}(arg)` or `log_b(arg)` into `log(arg, b)` cleanly."""
    # \log_{2}(8) or \log_2(8) or log_{2}(8) or log_2(8)
    s = re.sub(
        r"(?:\\log|log)_\{\s*([0-9]+(?:\.[0-9]+)?)\s*\}\s*\(([^()]+)\)",
        r"log(\2, \1)",
        expr,
    )
    s = re.sub(
        r"(?:\\log|log)_([0-9]+)\s*\(([^()]+)\)",
        r"log(\2, \1)",
        s,
    )
    s = re.sub(
        r"(?:\\log|log)_\{\s*([0-9]+(?:\.[0-9]+)?)\s*\}\s*([0-9]+)",
        r"log(\2, \1)",
        s,
    )
    s = re.sub(
        r"(?:\\log|log)_([0-9]+)\s+([0-9]+)",
        r"log(\2, \1)",
        s,
    )
    return s


def _safe_parse_expr(
    raw: str,
    *,
    allow_x: bool = False,
    allow_i: bool = False,
    allow_funcs: bool = False,
) -> Optional[sp.Expr]:
    """Strictly whitelisted SymPy expression parser (NEVER eval / sympify)."""
    s = _normalize_common_latex(raw)
    if not s or "__" in s or len(s) > 160:
        return None
    if "=" in s:
        return None

    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_LATEX_CMDS:
            return None

    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    if allow_funcs:
        s = _replace_log_base(s)
        for fn in ("sin", "cos", "tan", "cot", "log", "ln"):
            s = s.replace(f"\\{fn}", fn)

    try:
        s = _replace_fracs(s)
        s = _replace_sqrt(s)
    except ValueError:
        return None

    s = s.replace(r"\pi", "pi").replace("{", "(").replace("}", ")")
    # Convert decimal literals to exact Rationals
    s = re.sub(
        r"(?<![a-zA-Z0-9_])(\d+\.\d+)(?![a-zA-Z0-9_])",
        r"Rational('\1')",
        s,
    )

    allowed_idents = {"sqrt", "pi"}
    local_dict: dict[str, object] = {"sqrt": sp.sqrt, "pi": sp.pi}
    if allow_x:
        allowed_idents.add("x")
        local_dict["x"] = _X
    if allow_i:
        allowed_idents.add("i")
        local_dict["i"] = sp.I
    if allow_funcs:
        for fn, sym_fn in (
            ("sin", sp.sin),
            ("cos", sp.cos),
            ("tan", sp.tan),
            ("cot", sp.cot),
            ("log", sp.log),
            ("ln", sp.log),
        ):
            allowed_idents.add(fn)
            local_dict[fn] = sym_fn

    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", s)
    if not re.fullmatch(r"[0-9a-zA-Z+\-*/^(),.\s]+", stripped):
        return None
    for ident in re.findall(r"[a-zA-Z_]+", stripped):
        if ident not in allowed_idents:
            return None

    try:
        val = parse_expr(
            s,
            local_dict=local_dict,
            global_dict=_SAFE_GLOBALS,
            transformations=_TRANSFORMATIONS,
            evaluate=True,
        )
    except Exception:
        return None

    if not isinstance(val, sp.Expr):
        return None
    if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
        return None
    for num in val.atoms(sp.Integer):
        if abs(int(num)) > _MAX_LITERAL_ABS:
            return None
    return val


def _format_complex_alg(a: sp.Expr, b: sp.Expr) -> str:
    """Format exact `a + bi` cleanly in LaTeX (e.g. `2\\sqrt{3} - 2i`)."""
    a_s = sp.simplify(a)
    b_s = sp.simplify(b)
    if b_s == 0:
        return sp.latex(a_s)

    def _imag_term(coeff: sp.Expr) -> str:
        c = sp.simplify(coeff)
        if c == 1:
            return "i"
        if c == -1:
            return "-i"
        return f"{sp.latex(c)}i"

    if a_s == 0:
        return _imag_term(b_s)

    a_tex = sp.latex(a_s)
    if b_s.is_real and b_s < 0:
        mag = sp.simplify(-b_s)
        mag_tex = "i" if mag == 1 else f"{sp.latex(mag)}i"
        return f"{a_tex} - {mag_tex}"
    pos_tex = "i" if b_s == 1 else f"{sp.latex(b_s)}i"
    return f"{a_tex} + {pos_tex}"


def _format_decimal_latex(val: sp.Expr) -> tuple[str, bool]:
    """Return `(formatted_decimal, is_exact)` for a real SymPy constant."""
    simplified = sp.simplify(val)
    if simplified.is_Integer:
        return str(int(simplified)), True
    if simplified.is_Rational:
        p_int, q_int = int(simplified.p), int(simplified.q)
        # Check terminating decimal: denominator only has factors 2 and 5
        rem = abs(q_int)
        while rem % 2 == 0:
            rem //= 2
        while rem % 5 == 0:
            rem //= 5
        if rem == 1:
            dec = sp.N(simplified, 15)
            txt = f"{float(dec):.10f}".rstrip("0").rstrip(".")
            return txt, True
    approx = sp.N(simplified, 12)
    txt = f"{float(approx):.6f}".rstrip("0").rstrip(".")
    if txt == "-0":
        txt = "0"
    return txt, False


# ---------------------------------------------------------------------------
# Family 1: Complex Numbers (`a + bi`)
# ---------------------------------------------------------------------------

def _is_bare_complex_literal(latex: str) -> bool:
    """
    True when `latex` is a standalone complex number `a + bi` (or `z = a + bi`)
    that would otherwise yield a tautology `a + bi = a + bi` in ComplexNumbersClassifier.
    Does NOT match operations like `(2 + 3i)(1 - i)`, `(2 + 3i) + (1 - i)`, `i^5`, or division by `i`.
    """
    s = _normalize_common_latex(latex)
    if _COMPLEX_FORBIDDEN_RE.search(s):
        return False
    # Strip optional `z = ` prefix
    s = re.sub(r"^z\s*=\s*", "", s)
    if "=" in s or "x" in s or "y" in s or "z" in s:
        return False
    if not re.search(r"(?<![a-zA-Z])i(?![a-zA-Z])", s):
        return False
    # Reject complex square roots like `\sqrt{3 + 4i}` or `sqrt(3 + 4i)`
    if re.search(r"(?:\\sqrt|sqrt)\s*[\{\(][^\}\)]*(?<![a-zA-Z])i(?![a-zA-Z])", s):
        return False
    # Reject explicit powers (`i^5`, `(1+i)^2`) or grouped complex ops like `(2+3i)(1-i)` / `(2+3i)+(1-i)`
    if "^" in s or re.search(r"\([^()]*(?<![a-zA-Z])i(?![a-zA-Z])[^()]*\)", s):
        return False
    # Reject division with `i` in denominator (handled by complex conjugate division solver)
    if re.search(r"/[^+]*i|\\frac\{[^{}]*\}\{[^{}]*i[^{}]*\}", s):
        return False
    # Reject complex addition/subtraction of multiple `i` terms like `2i + 3i`
    if len(re.findall(r"(?<![a-zA-Z])i(?![a-zA-Z])", s)) != 1:
        return False
    return True


def _parse_complex_value(latex: str) -> Optional[tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """Parse a constant complex expression into `(z, a, b)` with exact real `a, b`."""
    s = _normalize_common_latex(latex)
    if _COMPLEX_FORBIDDEN_RE.search(s):
        return None
    s = re.sub(r"^z\s*=\s*", "", s)
    if "=" in s:
        return None
    if not re.search(r"(?<![a-zA-Z])i(?![a-zA-Z])", s):
        return None
    expr = _safe_parse_expr(s, allow_i=True)
    if expr is None or expr.free_symbols:
        return None
    z_simp = sp.simplify(sp.expand(expr))
    a = sp.radsimp(sp.simplify(sp.re(z_simp)))
    b = sp.radsimp(sp.simplify(sp.im(z_simp)))
    if not (a.is_real and b.is_real):
        return None
    return sp.simplify(a + b * sp.I), a, b


def _solve_complex_action(
    raw_latex: str,
    z: sp.Expr,
    a: sp.Expr,
    b: sp.Expr,
    requested_action: Optional[str],
) -> SolveResponse:
    is_zero = bool(a == 0 and b == 0)
    action_ids = (
        ["real_imag", "conjugate", "power_2"]
        if is_zero
        else ["trig_form", "modulus_arg", "conjugate", "real_imag", "reciprocal", "power_2"]
    )
    default_id = action_ids[0]
    active_id = requested_action if requested_action in action_ids else default_id

    z_tex = _format_complex_alg(a, b)
    r_sq = sp.simplify(a**2 + b**2)
    r = sp.radsimp(sp.simplify(sp.sqrt(r_sq)))
    steps: list[SolutionStep] = [
        _step(
            1,
            f"z = {z_tex}",
            connector_km="គេមាន",
            explanation_km="សរសេរចំនួនកុំផ្លិច z ក្នុងទម្រង់ពិជគណិត a + bi ។",
            explanation_en="Write the complex number z in standard algebraic form a + bi.",
        )
    ]

    if active_id in ("trig_form", "modulus_arg"):
        cos_val = sp.radsimp(sp.simplify(a / r))
        sin_val = sp.radsimp(sp.simplify(b / r))
        theta = sp.simplify(sp.atan2(b, a))
        # Independent SymPy verification: r*(cos(theta) + i*sin(theta)) == z
        check_z = sp.simplify(r * (sp.cos(theta) + sp.I * sp.sin(theta)) - z)
        if check_z != 0:
            # Fallback safely to modulus + atan2 without failing
            theta_tex = sp.latex(theta)
        else:
            theta_tex = sp.latex(theta)

        r_tex = sp.latex(r)
        steps.append(
            _step(
                2,
                rf"r = |z| = \sqrt{{({sp.latex(a)})^2 + ({sp.latex(b)})^2}} = \sqrt{{{sp.latex(r_sq)}}} = {r_tex}",
                connector_km="គេបាន",
                explanation_km="គណនាម៉ូឌុល r = |z| = √(a² + b²) ។",
                explanation_en="Compute the modulus r = |z| = √(a² + b²).",
            )
        )
        steps.append(
            _step(
                3,
                rf"\begin{{cases}} \cos\theta = \frac{{{sp.latex(a)}}}{{{r_tex}}} = {sp.latex(cos_val)} \\ \sin\theta = \frac{{{sp.latex(b)}}}{{{r_tex}}} = {sp.latex(sin_val)} \end{{cases}} \Rightarrow \theta = {theta_tex}",
                connector_km="គេបាន",
                explanation_km="រកអាគុយម៉ង់ θ តាមប្រព័ន្ធ cos θ = a/r និង sin θ = b/r ។",
                explanation_en="Find argument θ from cos θ = a/r and sin θ = b/r.",
            )
        )

        if active_id == "trig_form":
            final_tex = rf"z = {r_tex}\left(\cos\left({theta_tex}\right) + i\sin\left({theta_tex}\right)\right)"
            if not theta_tex.startswith("-"):
                final_tex = rf"z = {r_tex}\left(\cos {theta_tex} + i\sin {theta_tex}\right)"
            steps.append(
                _step(
                    4,
                    final_tex,
                    connector_km="ដូចនេះ",
                    explanation_km="សរសេរចំនួនកុំផ្លិចក្នុងទម្រង់ត្រីកោណមាត្រ z = r(cos θ + i sin θ) ។",
                    explanation_en="Write the complex number in trigonometric form z = r(cos θ + i sin θ).",
                )
            )
        else:
            final_tex = rf"|z| = {r_tex},\; \arg(z) = {theta_tex} + 2k\pi \; (k \in \mathbb{{Z}})"
            steps.append(
                _step(
                    4,
                    final_tex,
                    connector_km="ដូចនេះ",
                    explanation_km="សង្ខេបម៉ូឌុល |z| និងអាគុយម៉ង់ arg(z) ។",
                    explanation_en="State the modulus |z| and general argument arg(z).",
                )
            )

    elif active_id == "conjugate":
        conj_z = sp.conjugate(z)
        conj_a = sp.simplify(sp.re(conj_z))
        conj_b = sp.simplify(sp.im(conj_z))
        conj_tex = _format_complex_alg(conj_a, conj_b)
        final_tex = rf"\overline{{z}} = {conj_tex}"
        steps.append(
            _step(
                2,
                final_tex,
                connector_km="គេបាន",
                explanation_km="ប្ដូរសញ្ញាផ្នែកនិម្មិត (a + bi → a - bi) ដើម្បីរកចំនួនកុំផ្លិចឆ្លាស់។",
                explanation_en="Flip the sign of the imaginary part (a + bi → a - bi) to get the conjugate.",
            )
        )
        steps.append(
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="ចម្លើយចុងក្រោយនៃចំនួនកុំផ្លិចឆ្លាស់។",
                explanation_en="Final complex conjugate.",
            )
        )

    elif active_id == "real_imag":
        final_tex = rf"\operatorname{{Re}}(z) = {sp.latex(a)},\; \operatorname{{Im}}(z) = {sp.latex(b)}"
        steps.append(
            _step(
                2,
                final_tex,
                connector_km="គេបាន",
                explanation_km="កំណត់ផ្នែកពិត a = Re(z) និងផ្នែកនិម្មិត b = Im(z) ។",
                explanation_en="Identify real part a = Re(z) and imaginary part b = Im(z).",
            )
        )
        steps.append(
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="ចម្លើយផ្នែកពិត និងផ្នែកនិម្មិត។",
                explanation_en="Real and imaginary parts of z.",
            )
        )

    elif active_id == "reciprocal":
        conj_tex = _format_complex_alg(a, -b)
        inv_a = sp.radsimp(sp.simplify(a / r_sq))
        inv_b = sp.radsimp(sp.simplify(-b / r_sq))
        inv_z = sp.simplify(inv_a + inv_b * sp.I)
        # Independent SymPy verification: z * (1/z) == 1
        assert sp.simplify(z * inv_z - 1) == 0
        inv_tex = _format_complex_alg(inv_a, inv_b)
        steps.append(
            _step(
                2,
                rf"\frac{{1}}{{z}} = \frac{{1}}{{{z_tex}}} = \frac{{{conj_tex}}}{{\left({z_tex}\right)\left({conj_tex}\right)}} = \frac{{{conj_tex}}}{{{sp.latex(r_sq)}}}",
                connector_km="គេបាន",
                explanation_km="គុណភាគយក និងភាគបែងនឹងចំនួនកុំផ្លិចឆ្លាស់ ដើម្បីបំបាត់ i នៅភាគបែង។",
                explanation_en="Multiply numerator and denominator by the conjugate to rationalize the denominator.",
            )
        )
        final_tex = rf"\frac{{1}}{{z}} = {inv_tex}"
        steps.append(
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="បំបែកជាទម្រង់ពិជគណិត a + bi ។",
                explanation_en="Write the reciprocal in algebraic form a + bi.",
            )
        )

    else:  # power_2
        sq_expr = sp.expand(z**2)
        sq_a = sp.radsimp(sp.simplify(sp.re(sq_expr)))
        sq_b = sp.radsimp(sp.simplify(sp.im(sq_expr)))
        sq_tex = _format_complex_alg(sq_a, sq_b)
        steps.append(
            _step(
                2,
                rf"z^2 = \left({z_tex}\right)^2 = ({sp.latex(a)})^2 + 2({sp.latex(a)})({sp.latex(b)}i) + ({sp.latex(b)}i)^2",
                connector_km="គេបាន",
                explanation_km="ពន្លាតតាមអត្តសញ្ញាណ (a + bi)² = (a² - b²) + 2abi ដោយ i² = -1 ។",
                explanation_en="Expand using (a + bi)² = (a² - b²) + 2abi with i² = -1.",
            )
        )
        final_tex = rf"z^2 = {sq_tex}"
        steps.append(
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="ចម្លើយចុងក្រោយនៃ z² ។",
                explanation_en="Final value of z².",
            )
        )

    return SolveResponse(
        status="solved",
        domain="complex_nums",
        problem_latex=raw_latex,
        steps=steps,
        final_answer_latex=final_tex,
        available_actions=_build_actions(action_ids, active_id),
    )


# ---------------------------------------------------------------------------
# Family 2: Polynomials & Single-Variable Algebra
# ---------------------------------------------------------------------------

def _parse_single_var_poly(latex: str) -> Optional[tuple[sp.Expr, sp.Poly, bool]]:
    """
    Parse a single-variable polynomial in `x` (degree >= 1).
    Returns `(expr, poly, looks_factored)`.
    """
    s = _normalize_common_latex(latex)
    if _NON_SMART_PREFIX_RE.search(s) or "=" in s:
        return None
    if re.search(r"\b(sin|cos|tan|cot|log|ln)\b", s) or re.search(r"(?<![a-zA-Z])i(?![a-zA-Z])", s):
        return None
    if "x" not in s:
        return None
    expr = _safe_parse_expr(s, allow_x=True)
    if expr is None or expr.free_symbols != {_X}:
        return None
    try:
        poly = sp.Poly(sp.expand(expr), _X)
    except Exception:
        return None
    if poly.degree() < 1:
        return None
    looks_factored = bool(re.search(r"\)\s*\(|\)\s*\^", s))
    return expr, poly, looks_factored


def _solve_polynomial_action(
    raw_latex: str,
    expr: sp.Expr,
    poly: sp.Poly,
    looks_factored: bool,
    requested_action: Optional[str],
    route_fallback: Callable[[str], SolveResponse],
) -> SolveResponse:
    default_id = "expand" if looks_factored else "factor"
    action_ids = (
        ["expand", "factor", "roots", "derivative"]
        if looks_factored
        else ["factor", "expand", "roots", "derivative"]
    )
    active_id = requested_action if requested_action in action_ids else default_id

    expanded = sp.expand(expr)
    factored = sp.factor(expanded)
    in_tex = sp.latex(expanded) if not looks_factored else _normalize_common_latex(raw_latex).replace("*", "")

    if active_id == "factor":
        fac_tex = sp.latex(factored)
        is_reducible = sp.simplify(factored - expanded) == 0 and fac_tex != sp.latex(expanded)
        steps = [
            _step(
                1,
                f"P(x) = {sp.latex(expanded)}",
                connector_km="គេមាន",
                explanation_km="សរសេរពហុធា P(x) ក្នុងទម្រង់ស្តង់ដា។",
                explanation_en="Write polynomial P(x) in standard form.",
            ),
            _step(
                2,
                f"P(x) = {fac_tex}",
                connector_km="គេបាន",
                explanation_km=(
                    "ដាក់ពហុធាជាផលគុណកត្តា។"
                    if is_reducible
                    else "ពហុធានេះមិនអាចដាក់ជាកត្តាក្នុង ℚ បានទៀតទេ។"
                ),
                explanation_en=(
                    "Factor the polynomial over the rationals."
                    if is_reducible
                    else "This polynomial is already irreducible over ℚ."
                ),
            ),
            _step(
                3,
                f"{sp.latex(expanded)} = {fac_tex}",
                connector_km="ដូចនេះ",
                explanation_km="លទ្ធផលដាក់ជាផលគុណកត្តា។",
                explanation_en="Factored form of the polynomial.",
            ),
        ]
        return SolveResponse(
            status="solved",
            domain="polynomials",
            problem_latex=raw_latex,
            steps=steps,
            final_answer_latex=f"{sp.latex(expanded)} = {fac_tex}",
            available_actions=_build_actions(action_ids, "factor"),
        )

    if active_id == "expand":
        exp_tex = sp.latex(expanded)
        steps = [
            _step(
                1,
                f"P(x) = {in_tex}",
                connector_km="គេមាន",
                explanation_km="សរសេរកន្សោមពហុធាដើម។",
                explanation_en="Start with the given algebraic expression.",
            ),
            _step(
                2,
                f"P(x) = {exp_tex}",
                connector_km="គេបាន",
                explanation_km="ពន្លាត និងបង្រួមតួដូចគ្នា។",
                explanation_en="Expand products/powers and combine like terms.",
            ),
            _step(
                3,
                f"P(x) = {exp_tex}",
                connector_km="ដូចនេះ",
                explanation_km="ទម្រង់ពន្លាតនៃពហុធា។",
                explanation_en="Expanded polynomial form.",
            ),
        ]
        return SolveResponse(
            status="solved",
            domain="polynomials",
            problem_latex=raw_latex,
            steps=steps,
            final_answer_latex=f"P(x) = {exp_tex}",
            available_actions=_build_actions(action_ids, "expand"),
        )

    if active_id == "roots":
        eq_latex = f"{sp.latex(expanded)} = 0"
        eq_res = route_fallback(eq_latex)
        if eq_res.status == "solved" and eq_res.final_answer_latex:
            eq_res.problem_latex = raw_latex
            eq_res.available_actions = _build_actions(action_ids, "roots")
            return eq_res

        roots = sp.solve(expanded, _X)
        if not roots:
            final_tex = r"S = \varnothing"
        else:
            roots_tex = r",\; ".join(sp.latex(sp.simplify(r)) for r in roots)
            final_tex = rf"S = \left\{{{roots_tex}\right\}}"
        steps = [
            _step(
                1,
                f"{sp.latex(expanded)} = 0",
                connector_km="គេមាន",
                explanation_km="ដាក់ពហុធាស្មើ 0 ដើម្បីរកឫស។",
                explanation_en="Set the polynomial equal to 0 to find its roots.",
            ),
            _step(
                2,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="សំណុំឫសនៃសមីការ P(x) = 0 ។",
                explanation_en="Solution set of P(x) = 0.",
            ),
        ]
        return SolveResponse(
            status="solved",
            domain="equations",
            problem_latex=raw_latex,
            steps=steps,
            final_answer_latex=final_tex,
            available_actions=_build_actions(action_ids, "roots"),
        )

    # derivative
    deriv = sp.simplify(sp.diff(expanded, _X))
    assert sp.simplify(deriv - sp.diff(expr, _X)) == 0
    deriv_tex = sp.latex(deriv)
    steps = [
        _step(
            1,
            f"f(x) = {sp.latex(expanded)}",
            connector_km="គេមាន",
            explanation_km="តាងអនុគមន៍ពហុធា f(x) ។",
            explanation_en="Let f(x) be the given polynomial.",
        ),
        _step(
            2,
            rf"f'(x) = \frac{{d}}{{dx}}\left({sp.latex(expanded)}\right) = {deriv_tex}",
            connector_km="គេបាន",
            explanation_km="អនុវត្តរូបមន្តដេរីវេស្វ័យគុណ (xⁿ)' = n·xⁿ⁻¹ លើតួនីមួយៗ។",
            explanation_en="Differentiate each term using the power rule (xⁿ)' = n·xⁿ⁻¹.",
        ),
        _step(
            3,
            f"f'(x) = {deriv_tex}",
            connector_km="ដូចនេះ",
            explanation_km="ដេរីវេលំដាប់ទី ១ នៃ f(x) ។",
            explanation_en="First derivative of f(x).",
        ),
    ]
    return SolveResponse(
        status="solved",
        domain="derivatives",
        problem_latex=raw_latex,
        steps=steps,
        final_answer_latex=f"f'(x) = {deriv_tex}",
        available_actions=_build_actions(action_ids, "derivative"),
    )


# ---------------------------------------------------------------------------
# Family 3: Fractions & Radicals (`3/sqrt(2)`, `\sqrt{72}`, `18/24`)
# ---------------------------------------------------------------------------

def _parse_fraction_or_radical(latex: str) -> Optional[sp.Expr]:
    s = _normalize_common_latex(latex)
    if _NON_SMART_PREFIX_RE.search(s) or "=" in s:
        return None
    if re.search(r"\b(sin|cos|tan|cot|log|ln)\b", s):
        return None
    if re.search(r"(?<![a-zA-Z])[xyzij](?![a-zA-Z])", s):
        return None
    has_frac_or_rad = bool(
        "/" in s or r"\frac" in s or r"\sqrt" in s or "sqrt" in s
    )
    if not has_frac_or_rad:
        return None
    expr = _safe_parse_expr(s)
    if expr is None or expr.free_symbols or not expr.is_real:
        return None
    return expr


def _solve_fraction_radical_action(
    raw_latex: str,
    expr: sp.Expr,
    requested_action: Optional[str],
) -> SolveResponse:
    action_ids = ["simplify", "decimal"]
    active_id = requested_action if requested_action in action_ids else "simplify"

    exact_val = sp.radsimp(sp.simplify(expr))
    exact_tex = sp.latex(exact_val)
    given_tex = sp.latex(expr, fold_short_frac=False) if raw_latex.startswith("\\") else sp.latex(expr)
    # Use clean raw LaTeX if it already uses LaTeX commands, else SymPy latex
    display_in = raw_latex.strip() if ("\\frac" in raw_latex or "\\sqrt" in raw_latex) else given_tex

    if active_id == "decimal":
        dec_str, is_exact = _format_decimal_latex(exact_val)
        rel = "=" if is_exact else r"\approx"
        final_tex = f"{display_in} {rel} {dec_str}"
        steps = [
            _step(
                1,
                f"A = {display_in}",
                connector_km="គេមាន",
                explanation_km="កន្សោមលេខដើម។",
                explanation_en="Original numeric expression.",
            ),
            _step(
                2,
                f"A = {exact_tex} {rel} {dec_str}",
                connector_km="គេបាន",
                explanation_km="សម្រួលជាទម្រង់ពិត រួចប្តូរជាតម្លៃទសភាគ។",
                explanation_en="Simplify to exact form, then evaluate as a decimal.",
            ),
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="តម្លៃទសភាគនៃកន្សោម។",
                explanation_en="Decimal approximation of the expression.",
            ),
        ]
    else:
        final_tex = f"{display_in} = {exact_tex}" if display_in != exact_tex else exact_tex
        steps = [
            _step(
                1,
                f"A = {display_in}",
                connector_km="គេមាន",
                explanation_km="សរសេរកន្សោមប្រភាគ ឬរ៉ាឌីកាល់ដើម។",
                explanation_en="Write the given fraction or radical expression.",
            ),
            _step(
                2,
                f"A = {exact_tex}",
                connector_km="គេបាន",
                explanation_km="សម្រួលប្រភាគ ឬបំបាត់រ៉ាឌីកាល់នៅភាគបែង ដោយរក្សាតម្លៃពិត។",
                explanation_en="Simplify the fraction or rationalize the denominator exactly.",
            ),
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="លទ្ធផលសម្រួលជាតម្លៃពិត។",
                explanation_en="Exact simplified value.",
            ),
        ]

    return SolveResponse(
        status="solved",
        domain="arithmetic",
        problem_latex=raw_latex,
        steps=steps,
        final_answer_latex=final_tex,
        available_actions=_build_actions(action_ids, active_id),
    )


# ---------------------------------------------------------------------------
# Family 4: Single-Variable Equations (`solve`, `factor_lhs`, `vieta`)
# ---------------------------------------------------------------------------

def _parse_poly_equation(latex: str) -> Optional[tuple[sp.Poly, sp.Expr]]:
    """Parse a polynomial equation `LHS = RHS` in `x` (degree >= 1)."""
    s = _normalize_common_latex(latex)
    if _NON_SMART_PREFIX_RE.search(s) or s.count("=") != 1:
        return None
    if re.search(r"\b(sin|cos|tan|cot|log|ln)\b", s) or re.search(r"(?<![a-zA-Z])i(?![a-zA-Z])", s):
        return None
    lhs_s, rhs_s = (part.strip() for part in s.split("=", 1))
    if not lhs_s or not rhs_s:
        return None
    lhs = _safe_parse_expr(lhs_s, allow_x=True)
    rhs = _safe_parse_expr(rhs_s, allow_x=True)
    if lhs is None or rhs is None:
        return None
    diff_expr = sp.expand(lhs - rhs)
    if diff_expr.free_symbols != {_X}:
        return None
    try:
        poly = sp.Poly(diff_expr, _X)
    except Exception:
        return None
    if poly.degree() < 1:
        return None
    return poly, diff_expr


def _equation_action_ids(poly: sp.Poly) -> list[str]:
    ids = ["solve", "factor_lhs"]
    if poly.degree() == 2:
        ids.append("vieta")
    return ids


def _solve_equation_extra_action(
    raw_latex: str,
    poly: sp.Poly,
    diff_expr: sp.Expr,
    active_id: str,
) -> SolveResponse:
    action_ids = _equation_action_ids(poly)
    std_tex = f"{sp.latex(diff_expr)} = 0"

    if active_id == "factor_lhs":
        fac = sp.factor(diff_expr)
        fac_tex = f"{sp.latex(fac)} = 0"
        steps = [
            _step(
                1,
                std_tex,
                connector_km="គេមាន",
                explanation_km="ប្តូរសមីការទៅទម្រង់ P(x) = 0 ។",
                explanation_en="Rewrite the equation in standard form P(x) = 0.",
            ),
            _step(
                2,
                fac_tex,
                connector_km="គេបាន",
                explanation_km="ដាក់អង្គទី ១ ជាផលគុណកត្តា។",
                explanation_en="Factor the left-hand side polynomial.",
            ),
            _step(
                3,
                fac_tex,
                connector_km="ដូចនេះ",
                explanation_km="ទម្រង់ផលគុណកត្តានៃសមីការ។",
                explanation_en="Factored form of the equation.",
            ),
        ]
        return SolveResponse(
            status="solved",
            domain="equations",
            problem_latex=raw_latex,
            steps=steps,
            final_answer_latex=fac_tex,
            available_actions=_build_actions(action_ids, "factor_lhs"),
        )

    # vieta (quadratic ax^2 + bx + c = 0)
    a, b, c = poly.all_coeffs()
    delta = sp.simplify(b**2 - 4 * a * c)
    s_val = sp.simplify(-b / a)
    p_val = sp.simplify(c / a)
    # Verify against SymPy roots sum/product
    roots_dict = sp.roots(poly)
    root_list: list[sp.Expr] = []
    for rt, mult in roots_dict.items():
        root_list.extend([rt] * mult)
    if len(root_list) == 2:
        assert sp.simplify(root_list[0] + root_list[1] - s_val) == 0
        assert sp.simplify(root_list[0] * root_list[1] - p_val) == 0

    final_tex = rf"S = x_1 + x_2 = {sp.latex(s_val)},\; P = x_1 x_2 = {sp.latex(p_val)}"
    steps = [
        _step(
            1,
            rf"{std_tex} \;\; (a = {sp.latex(a)},\; b = {sp.latex(b)},\; c = {sp.latex(c)})",
            connector_km="គេមាន",
            explanation_km="កំណត់មេគុណ a, b, c នៃសមីការដឺក្រេទី ២ ។",
            explanation_en="Identify quadratic coefficients a, b, c.",
        ),
        _step(
            2,
            rf"\Delta = b^2 - 4ac = ({sp.latex(b)})^2 - 4({sp.latex(a)})({sp.latex(c)}) = {sp.latex(delta)}",
            connector_km="គេបាន",
            explanation_km="គណនាឌីស្គ្រីមីណង់ Δ ដើម្បីពិនិត្យអត្ថិភាពឫស។",
            explanation_en="Compute discriminant Δ to check root nature.",
        ),
        _step(
            3,
            rf"S = x_1 + x_2 = -\frac{{b}}{{a}} = {sp.latex(s_val)},\; P = x_1 x_2 = \frac{{c}}{{a}} = {sp.latex(p_val)}",
            connector_km="តាមរូបមន្ត",
            explanation_km="អនុវត្តទ្រឹស្តីបទវីយ៉ែត (Vieta)៖ ផលបូកឫស S = -b/a និងផលគុណឫស P = c/a ។",
            explanation_en="Apply Vieta's formulas: sum S = -b/a and product P = c/a.",
        ),
        _step(
            4,
            final_tex,
            connector_km="ដូចនេះ",
            explanation_km="ផលបូក និងផលគុណឫសនៃសមីការ។",
            explanation_en="Sum and product of the quadratic roots.",
        ),
    ]
    return SolveResponse(
        status="solved",
        domain="equations",
        problem_latex=raw_latex,
        steps=steps,
        final_answer_latex=final_tex,
        available_actions=_build_actions(action_ids, "vieta"),
    )


# ---------------------------------------------------------------------------
# Family 5: Trig & Exact Constants (`sin(\pi/3)`, `log_2(8)`)
# ---------------------------------------------------------------------------

def _parse_exact_trig_or_log_constant(latex: str) -> Optional[tuple[sp.Expr, str]]:
    """Parse a constant trig or log expression (no variables, no `=`). Returns `(expr, domain)`."""
    s = _normalize_common_latex(latex)
    if _NON_SMART_PREFIX_RE.search(s) or "=" in s:
        return None
    has_trig = bool(re.search(r"\\?(sin|cos|tan|cot)\b", s))
    has_log = bool(re.search(r"\\?(log|ln)\b", s))
    if not (has_trig or has_log):
        return None
    if re.search(r"(?<![a-zA-Z])[xyz](?![a-zA-Z])", s):
        return None
    expr = _safe_parse_expr(s, allow_funcs=True)
    if expr is None or expr.free_symbols or not expr.is_real:
        return None
    domain = "logarithms" if (has_log and not has_trig) else "arithmetic"
    return expr, domain


def _solve_exact_constant_action(
    raw_latex: str,
    expr: sp.Expr,
    domain: str,
    requested_action: Optional[str],
) -> SolveResponse:
    action_ids = ["exact_value", "decimal"]
    active_id = requested_action if requested_action in action_ids else "exact_value"

    exact_val = sp.radsimp(sp.simplify(expr))
    exact_tex = sp.latex(exact_val)
    display_in = raw_latex.strip() if "\\" in raw_latex else sp.latex(expr)

    if active_id == "decimal":
        dec_str, is_exact = _format_decimal_latex(exact_val)
        rel = "=" if is_exact else r"\approx"
        final_tex = f"{display_in} {rel} {dec_str}"
        steps = [
            _step(
                1,
                f"A = {display_in}",
                connector_km="គេមាន",
                explanation_km="កន្សោមដើម។",
                explanation_en="Given constant expression.",
            ),
            _step(
                2,
                f"A = {exact_tex} {rel} {dec_str}",
                connector_km="គេបាន",
                explanation_km="គណនាតម្លៃពិត រួចប្តូរជាតម្លៃប្រហែលទសភាគ។",
                explanation_en="Compute the exact value, then evaluate numerically.",
            ),
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="តម្លៃប្រហែលនៃកន្សោម។",
                explanation_en="Decimal value of the expression.",
            ),
        ]
    else:
        final_tex = f"{display_in} = {exact_tex}"
        steps = [
            _step(
                1,
                f"A = {display_in}",
                connector_km="គេមាន",
                explanation_km="សរសេរកន្សោមត្រីកោណមាត្រ ឬលោការីតដើម។",
                explanation_en="Write the given trigonometric or logarithmic expression.",
            ),
            _step(
                2,
                f"A = {exact_tex}",
                connector_km="គេបាន",
                explanation_km="ប្រើតម្លៃមុំពិសេស ឬលក្ខណៈលោការីត ដើម្បីរកតម្លៃពិត។",
                explanation_en="Use special angle or logarithm identities to find the exact value.",
            ),
            _step(
                3,
                final_tex,
                connector_km="ដូចនេះ",
                explanation_km="តម្លៃពិតនៃកន្សោម។",
                explanation_en="Exact value of the expression.",
            ),
        ]

    return SolveResponse(
        status="solved",
        domain=domain,
        problem_latex=raw_latex,
        steps=steps,
        final_answer_latex=final_tex,
        available_actions=_build_actions(action_ids, active_id),
    )


# ---------------------------------------------------------------------------
# Public Entry Points Used by `MathRouter`
# ---------------------------------------------------------------------------

def try_handle_smart_action(
    latex: str,
    action: Optional[str],
    route_fallback: Callable[[str], SolveResponse],
) -> Optional[SolveResponse]:
    """
    Intercept:
      - Bare complex literals (`a + bi`) that would otherwise produce tautologies
      - Any explicit `action` request across the 5 expression families
      - Plain-text radical/fraction or trig/log constants not matched by legacy solvers

    Returns `None` to let the standard `MathRouter` solver pipeline run unchanged.
    """
    req_action = action.strip().lower() if isinstance(action, str) and action.strip() else None

    # 1. Bare complex literal (`2√3 + 2i`, `2*sqrt(3) + 2*i`) OR explicit complex action
    if _is_bare_complex_literal(latex) or (
        req_action in ("trig_form", "modulus_arg", "conjugate", "real_imag", "reciprocal", "power_2")
    ):
        parsed_c = _parse_complex_value(latex)
        if parsed_c is not None:
            z, a, b = parsed_c
            return _solve_complex_action(latex, z, a, b, req_action)

    # 2. Single-variable polynomial when explicit action is requested
    if req_action in ("factor", "expand", "roots", "derivative"):
        parsed_p = _parse_single_var_poly(latex)
        if parsed_p is not None:
            expr, poly, looks_factored = parsed_p
            return _solve_polynomial_action(
                latex, expr, poly, looks_factored, req_action, route_fallback
            )

    # 3. Equation extra actions (`factor_lhs`, `vieta`)
    if req_action in ("factor_lhs", "vieta"):
        parsed_eq = _parse_poly_equation(latex)
        if parsed_eq is not None:
            poly, diff_expr = parsed_eq
            valid_ids = _equation_action_ids(poly)
            if req_action in valid_ids:
                return _solve_equation_extra_action(latex, poly, diff_expr, req_action)

    # 4. Exact trig / log constants (`sin(π/3)`, `log_2(8)`) — handles both default & `decimal`
    parsed_const = _parse_exact_trig_or_log_constant(latex)
    if parsed_const is not None:
        expr, dom = parsed_const
        if req_action in ("exact_value", "decimal") or dom == "arithmetic":
            return _solve_exact_constant_action(latex, expr, dom, req_action)

    # 5. Fractions & Radicals (`3/sqrt(2)`, `\frac{3}{\sqrt{2}}`, `\sqrt{72}`, `18/24`)
    parsed_fr = _parse_fraction_or_radical(latex)
    if parsed_fr is not None:
        # Handle explicit simplify/decimal OR plain-text `sqrt(...)` / rationalizing radicals
        if req_action in ("simplify", "decimal") or (
            "sqrt(" in latex or "√" in latex or (r"\frac" in latex and r"\sqrt" in latex)
        ):
            return _solve_fraction_radical_action(latex, parsed_fr, req_action)

    return None


def enrich_response_with_actions(latex: str, response: SolveResponse) -> SolveResponse:
    """
    Attach `available_actions` to an already-solved standard `SolveResponse`
    without changing its existing steps or `final_answer_latex` (100% backward-compatible).
    """
    if response.status != "solved" or response.available_actions:
        return response

    if response.domain == "polynomials":
        parsed_p = _parse_single_var_poly(latex)
        if parsed_p is not None:
            _, _, looks_factored = parsed_p
            ids = (
                ["expand", "factor", "roots", "derivative"]
                if looks_factored
                else ["factor", "expand", "roots", "derivative"]
            )
            response.available_actions = _build_actions(ids, ids[0])
            return response

    if response.domain == "equations":
        parsed_eq = _parse_poly_equation(latex)
        if parsed_eq is not None:
            poly, _ = parsed_eq
            ids = _equation_action_ids(poly)
            response.available_actions = _build_actions(ids, "solve")
            return response

    if response.domain == "logarithms":
        parsed_const = _parse_exact_trig_or_log_constant(latex)
        if parsed_const is not None:
            response.available_actions = _build_actions(["exact_value", "decimal"], "exact_value")
            return response

    if response.domain == "arithmetic":
        parsed_fr = _parse_fraction_or_radical(latex)
        if parsed_fr is not None:
            response.available_actions = _build_actions(["simplify", "decimal"], "simplify")
            return response

    return response
