"""
Matrices Algebra Solver — KhmerMath (Batch 5B — MoEYS Grade 11–12 / Foundation)

Covers exact rational Matrix Algebra (1×1 up to 3×3) with MoEYS `អត្រាកំណែ` formatting:
  1. Matrix Addition & Subtraction (`A + B`, `A - B`) with explicit dimension check
  2. Scalar Multiplication (`kA`)
  3. Matrix Multiplication (`A · B`) with explicit `cols(A) == rows(B)` check
  4. Transpose (`A^T`)
  5. Determinant (`det(A)` / `|A|`) for 2×2 (`ad - bc`) and 3×3 (first-row cofactor expansion)
  6. Matrix Inverse (`A^{-1}`) for 2×2 and 3×3 (explicit `det(A) ≠ 0` check; verified singular conclusion when `det(A) = 0`)
  7. Matrix Equation (`AX = B`) via `X = A^{-1}B` (verified conclusion when `det(A) = 0`)

Security & Exactness:
  - Controlled token-whitelisted rational entry parser (never raw `eval()` or unsafe `sympify()`).
  - Exact `sympy.Rational` and `sympy.Matrix` arithmetic (zero floating-point rounding).
"""

from __future__ import annotations

from dataclasses import dataclass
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
from app.core.parser import _replace_fracs
from app.solvers.base import MatrixDraft
from app.templates import khmer_phrases as kp


_SAFE_PARSE_TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_SAFE_RATIONAL_GLOBALS = {
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
}

_MAX_SAFE_EXP = 30
_MAX_SAFE_BASE = sp.Integer(10**9)

_ALLOWED_ENTRY_COMMANDS = {"frac", "cdot", "times", "div"}

_MATRIX_ENV_RE = re.compile(
    r"\\begin\s*\{\s*((?:p|b|v)?matrix)\s*\}(.*?)\\end\s*\{\s*\1\s*\}",
    re.DOTALL,
)

_FORBIDDEN_MATRIX_RE = re.compile(
    r"\\(lim|int|sum|prod|vec|overrightarrow)(?![a-zA-Z])"
    r"|\\begin\s*\{\s*cases\s*\}"
    r"|\\frac\s*\{\s*d(?:\s*\^\s*2)?\s*\}\s*\{\s*d"
    r"|S_\{?\s*ABC\s*\}?"
    r"|d\s*\(\s*M",
)


@dataclass(frozen=True)
class MatrixRejection:
    """Dimension or format rejection carrying bilingual Khmer/EN message."""

    reason_km: str
    reason_en: str


@dataclass(frozen=True)
class ParsedMatrixProblem:
    """Structured representation of a parsed matrix operation."""

    kind: Literal[
        "add",
        "sub",
        "scalar_mul",
        "mul",
        "transpose",
        "det",
        "inverse",
        "linear_system",
    ]
    matrix_a: sp.Matrix
    name_a: str
    is_inline_a: bool
    matrix_b: Optional[sp.Matrix] = None
    name_b: str = "B"
    is_inline_b: bool = True
    unknown_name: str = "X"
    scalar_k: Optional[sp.Rational] = None
    raw_latex: str = ""


# ---------------------------------------------------------------------------
# Preprocessing & Safe Token-Whitelisted Parsing
# ---------------------------------------------------------------------------

def _preprocess_matrix_latex(raw: str) -> str:
    """
    Normalize MathLive/KaTeX wrappers while PRESERVING `\\begin{...matrix}`,
    `\\end{...matrix}`, `&`, and double-backslash `\\\\` row separators.
    """
    s = raw.strip()
    s = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{[^}]*\}", "", s)
    s = s.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
    s = re.sub(r"\\(?:operatorname|mathrm|text)\s*\{\s*det\s*\}", r"\\det", s)
    s = re.sub(
        r"\\(displaystyle|textstyle|scriptstyle|scriptscriptstyle|"
        r"mleft|mright|left|right|bigl|bigr|Bigl|Bigr|big|Big|bigg|Bigg)(?![a-zA-Z])",
        "",
        s,
    )
    for spacer in (r"\qquad", r"\quad", r"\,", r"\;", r"\:", r"\!"):
        s = s.replace(spacer, " ")
    # Replace single backslash-space `\ ` without breaking `\\ ` (matrix row break)
    s = re.sub(r"(?<!\\)\\ ", " ", s)
    s = s.replace("−", "-").replace("–", "-")
    s = s.replace("·", r"\cdot ").replace("×", r"\times ")
    return s.strip()


def _split_top_level(text: str, delimiters: tuple[str, ...] = (",", ";")) -> list[str]:
    """Split `text` by top-level delimiters while respecting (), {}, []."""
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


def _validate_safe_pow_ast(expr: sp.Expr) -> bool:
    """
    Validate an unevaluated SymPy AST before calling `.doit()` / `sp.simplify()`
    to prevent unbounded exponentiation DoS (power towers, huge exponents, huge bases).
    """
    for lit in expr.atoms(sp.Integer):
        if abs(int(lit)) > 10**12:
            return False

    pows = sorted(
        expr.atoms(sp.Pow),
        key=lambda node: len(list(sp.preorder_traversal(node))),
    )
    for p in pows:
        if p.exp.has(sp.Pow):
            return False
        # Reject nested power towers like (2^3)^4, while allowing reciprocal division 1/(2^3) and (1/2)^3
        if isinstance(p.base, sp.Pow) and p.exp != -1 and p.base.exp != -1:
            return False
        try:
            exp_val = sp.simplify(p.exp.doit())
        except Exception:
            return False
        if not isinstance(exp_val, sp.Integer) or abs(int(exp_val)) > _MAX_SAFE_EXP:
            return False
        try:
            base_val = sp.simplify(p.base.doit())
        except Exception:
            return False
        if not isinstance(base_val, sp.Rational):
            return False
        if abs(base_val) > _MAX_SAFE_BASE:
            return False
        if int(exp_val) < 0 and base_val == 0:
            return False
    return True


def _safe_parse_matrix_entry(fragment: str) -> Optional[sp.Rational]:
    """
    Safely parse a single rational matrix entry or scalar multiplier
    without raw `eval()` or unsafe `sympify()`.
    """
    s = fragment.strip()
    if not s or "__" in s or len(s) > 80:
        return None

    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_ENTRY_COMMANDS:
            return None

    s = s.replace(r"\cdot", "*").replace(r"\times", "*").replace(r"\div", "/")
    try:
        py = _replace_fracs(s)
    except ValueError:
        return None

    py = py.replace("{", "(").replace("}", ")")
    py = _convert_decimals_to_rationals(py)
    stripped = re.sub(r"Rational\('\d+\.\d+'\)", "1", py)
    if not re.fullmatch(r"[0-9+\-*/^().\s]+", stripped):
        return None

    try:
        uneval = parse_expr(
            py,
            local_dict={},
            global_dict=_SAFE_RATIONAL_GLOBALS,
            transformations=_SAFE_PARSE_TRANSFORMATIONS,
            evaluate=False,
        )
    except Exception:
        return None

    if not isinstance(uneval, sp.Expr) or not _validate_safe_pow_ast(uneval):
        return None

    try:
        val = sp.simplify(uneval.doit())
    except Exception:
        return None

    if not isinstance(val, sp.Rational):
        return None
    return sp.Rational(val)


def _parse_matrix_body(body: str) -> Optional[sp.Matrix]:
    """Parse the inside of `\\begin{...matrix} ... \\end{...matrix}` into an exact `sp.Matrix`."""
    raw_rows = re.split(r"\\\\(?:\s*\[[^\]]*\])?|\\cr(?![a-zA-Z])", body.strip())
    # Strip trailing empty row caused by a final `\\`
    while raw_rows and not raw_rows[-1].strip():
        raw_rows.pop()
    if not raw_rows or len(raw_rows) > 3:
        return None

    parsed_rows: list[list[sp.Rational]] = []
    expected_cols: Optional[int] = None
    for row_str in raw_rows:
        cells = row_str.split("&")
        if not cells or len(cells) > 3:
            return None
        if expected_cols is None:
            expected_cols = len(cells)
        elif len(cells) != expected_cols:
            return None
        parsed_cells: list[sp.Rational] = []
        for cell in cells:
            val = _safe_parse_matrix_entry(cell)
            if val is None:
                return None
            parsed_cells.append(val)
        parsed_rows.append(parsed_cells)

    return sp.Matrix(parsed_rows)


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------

def is_matrices_latex(latex: str) -> bool:
    """
    Strictly detect Matrix Algebra expressions (`pmatrix`, `bmatrix`, `vmatrix`,
    `matrix`) with zero collisions against calculus, 3D vectors, or systems.
    """
    if not latex or not latex.strip():
        return False
    s = _preprocess_matrix_latex(latex)
    if _FORBIDDEN_MATRIX_RE.search(s):
        return False
    return bool(_MATRIX_ENV_RE.search(s))


# ---------------------------------------------------------------------------
# Full Parser
# ---------------------------------------------------------------------------

def _unwrap_ref(token: str) -> str:
    """Strip a single pair of enclosing parentheses around a matrix reference token."""
    t = token.strip()
    if t.startswith("(") and t.endswith(")"):
        inner = t[1:-1].strip()
        if re.fullmatch(r"(?:__MAT_\d+__|[A-Z])", inner):
            return inner
    return t


def parse_matrices_latex(latex: str) -> Optional[ParsedMatrixProblem | MatrixRejection]:
    """Parse inline or named matrix LaTeX expressions into `ParsedMatrixProblem`."""
    s = _preprocess_matrix_latex(latex)
    if _FORBIDDEN_MATRIX_RE.search(s):
        return None

    raw_mats: dict[str, tuple[str, sp.Matrix]] = {}
    parse_failed = False

    def _replace_block(match: re.Match) -> str:
        nonlocal parse_failed
        env_name = match.group(1)
        body = match.group(2)
        mat = _parse_matrix_body(body)
        if mat is None:
            parse_failed = True
            return "__INVALID__"
        key = f"__MAT_{len(raw_mats)}__"
        raw_mats[key] = (env_name, mat)
        return f" {key} "

    tokenized = _MATRIX_ENV_RE.sub(_replace_block, s)
    if parse_failed or not raw_mats:
        return None

    tokenized = re.sub(r"\s+", " ", tokenized).strip()
    clauses = _split_top_level(tokenized)
    if not clauses:
        return None

    bindings: dict[str, sp.Matrix] = {}
    queries: list[str] = []

    for clause in clauses:
        c = clause.strip()
        m_bind = re.fullmatch(r"([A-Z])\s*=\s*(__MAT_\d+__)", c)
        if m_bind:
            bindings[m_bind.group(1)] = raw_mats[m_bind.group(2)][1]
        else:
            queries.append(c)

    if len(queries) != 1:
        return None

    q = re.sub(r"=\s*\?\s*$", "", queries[0]).strip()
    if not q:
        return None

    def _resolve(ref_str: str, fallback_name: str) -> Optional[tuple[str, sp.Matrix, bool]]:
        tok = _unwrap_ref(ref_str)
        if tok in raw_mats:
            return fallback_name, raw_mats[tok][1], True
        if tok in bindings:
            return tok, bindings[tok], False
        return None

    ref_pat = r"(?:__MAT_\d+__|[A-Z])"
    wrapped_ref = rf"(?:\(\s*{ref_pat}\s*\)|{ref_pat})"

    # 1. Bare vmatrix: `\begin{vmatrix} ... \end{vmatrix}` -> Determinant
    m_bare = re.fullmatch(r"(__MAT_\d+__)", q)
    if m_bare and raw_mats[m_bare.group(1)][0] == "vmatrix":
        return ParsedMatrixProblem(
            kind="det",
            matrix_a=raw_mats[m_bare.group(1)][1],
            name_a="A",
            is_inline_a=True,
            raw_latex=latex,
        )

    # 2. Matrix equation `AX = B`
    m_sys = re.fullmatch(
        rf"({wrapped_ref})\s*(?:\\cdot|\\times|\*)?\s*([A-Z])\s*=\s*({wrapped_ref})",
        q,
    )
    if m_sys:
        left_res = _resolve(m_sys.group(1), "A")
        unk = m_sys.group(2)
        right_res = _resolve(m_sys.group(3), "B")
        if left_res is not None and right_res is not None and unk not in bindings:
            return ParsedMatrixProblem(
                kind="linear_system",
                matrix_a=left_res[1],
                name_a=left_res[0],
                is_inline_a=left_res[2],
                matrix_b=right_res[1],
                name_b=right_res[0],
                is_inline_b=right_res[2],
                unknown_name=unk,
                raw_latex=latex,
            )

    # 3. Determinant: `\det(A)`, `\det A`, `\det{A}`, or `|A|`
    m_det = re.fullmatch(
        rf"\\det\s*(?:\(\s*({ref_pat})\s*\)|\{{\s*({ref_pat})\s*\}}|({ref_pat}))",
        q,
    )
    if m_det:
        tok = m_det.group(1) or m_det.group(2) or m_det.group(3)
        res = _resolve(tok, "A")
        if res is not None:
            return ParsedMatrixProblem(
                kind="det",
                matrix_a=res[1],
                name_a=res[0],
                is_inline_a=res[2],
                raw_latex=latex,
            )

    m_bars = re.fullmatch(r"\|\s*([A-Z])\s*\|", q)
    if m_bars and m_bars.group(1) in bindings:
        name = m_bars.group(1)
        return ParsedMatrixProblem(
            kind="det",
            matrix_a=bindings[name],
            name_a=name,
            is_inline_a=False,
            raw_latex=latex,
        )

    # 4. Inverse: `A^{-1}`, `(A)^{-1}`, `A^-1`
    m_inv = re.fullmatch(
        rf"({wrapped_ref})\s*\^\s*(?:\{{\s*-\s*1\s*\}}|-\s*1)",
        q,
    )
    if m_inv:
        res = _resolve(m_inv.group(1), "A")
        if res is not None:
            return ParsedMatrixProblem(
                kind="inverse",
                matrix_a=res[1],
                name_a=res[0],
                is_inline_a=res[2],
                raw_latex=latex,
            )

    # 5. Transpose: `A^T`, `A^{T}`, `A^\top`, `A^{\top}`
    m_tr = re.fullmatch(
        rf"({wrapped_ref})\s*\^\s*(?:\{{\s*(?:T|t|\\top)\s*\}}|T|t|\\top)",
        q,
    )
    if m_tr:
        res = _resolve(m_tr.group(1), "A")
        if res is not None:
            return ParsedMatrixProblem(
                kind="transpose",
                matrix_a=res[1],
                name_a=res[0],
                is_inline_a=res[2],
                raw_latex=latex,
            )

    # 6. Addition / Subtraction: `A + B`, `A - B`
    m_addsub = re.fullmatch(rf"({wrapped_ref})\s*([+\-])\s*({wrapped_ref})", q)
    if m_addsub:
        res_a = _resolve(m_addsub.group(1), "A")
        op_ch = m_addsub.group(2)
        res_b = _resolve(m_addsub.group(3), "B")
        if res_a is not None and res_b is not None:
            return ParsedMatrixProblem(
                kind="add" if op_ch == "+" else "sub",
                matrix_a=res_a[1],
                name_a=res_a[0],
                is_inline_a=res_a[2],
                matrix_b=res_b[1],
                name_b=res_b[0],
                is_inline_b=res_b[2],
                raw_latex=latex,
            )

    # 7. Matrix Multiplication: `A \cdot B`, `A \times B`, `A * B`, or adjacent `A B` / `AB`
    m_mul = re.fullmatch(
        rf"({wrapped_ref})\s*(?:\\cdot|\\times|\*)?\s*({wrapped_ref})",
        q,
    )
    if m_mul:
        res_a = _resolve(m_mul.group(1), "A")
        res_b = _resolve(m_mul.group(2), "B")
        if res_a is not None and res_b is not None:
            return ParsedMatrixProblem(
                kind="mul",
                matrix_a=res_a[1],
                name_a=res_a[0],
                is_inline_a=res_a[2],
                matrix_b=res_b[1],
                name_b=res_b[0],
                is_inline_b=res_b[2],
                raw_latex=latex,
            )

    # 8. Scalar Multiplication: `k A`, `k \cdot A`, `-A`
    m_scalar = re.fullmatch(
        rf"(.+?)\s*(?:\\cdot|\\times|\*)?\s*({wrapped_ref})",
        q,
    )
    if m_scalar:
        scalar_str = m_scalar.group(1).strip()
        res_a = _resolve(m_scalar.group(2), "A")
        if res_a is not None:
            if scalar_str == "-":
                k_val: Optional[sp.Rational] = sp.Rational(-1)
            elif scalar_str == "+":
                k_val = sp.Rational(1)
            else:
                k_val = _safe_parse_matrix_entry(scalar_str)
            if k_val is not None:
                return ParsedMatrixProblem(
                    kind="scalar_mul",
                    matrix_a=res_a[1],
                    name_a=res_a[0],
                    is_inline_a=res_a[2],
                    scalar_k=k_val,
                    raw_latex=latex,
                )

    return None


# ---------------------------------------------------------------------------
# Formatting Helpers
# ---------------------------------------------------------------------------

def _fmt_rat(val: sp.Expr) -> str:
    return sp.latex(sp.simplify(val))


def _fmt_paren_neg(val: sp.Expr) -> str:
    """Wrap negative values or fractions with minus in parentheses for arithmetic clarity."""
    v = sp.simplify(val)
    tex = sp.latex(v)
    if v.is_real and (v < 0) is sp.S.true:
        return rf"\left({tex}\right)"
    return tex


def _fmt_matrix(mat: sp.Matrix, env: str = "pmatrix") -> str:
    """Render an exact SymPy Matrix into clean KaTeX `\\begin{pmatrix}...\\end{pmatrix}`."""
    row_strs: list[str] = []
    for r in range(mat.rows):
        cells = [_fmt_rat(mat[r, c]) for c in range(mat.cols)]
        row_strs.append(" & ".join(cells))
    return rf"\begin{{{env}}} " + r" \\ ".join(row_strs) + rf" \end{{{env}}}"


def _fmt_symbolic_grid(rows_latex: list[list[str]], env: str = "pmatrix") -> str:
    row_strs = [" & ".join(row) for row in rows_latex]
    return rf"\begin{{{env}}} " + r" \\ ".join(row_strs) + rf" \end{{{env}}}"


def _fmt_scalar_prefix(k: sp.Rational, mat_name: str) -> str:
    if k == 1:
        return mat_name
    if k == -1:
        return f"-{mat_name}"
    if k.q != 1:
        return rf"{_fmt_rat(k)}{mat_name}"
    return rf"{_fmt_rat(k)}{mat_name}"


def _fmt_inv_scale_prefix(det_val: sp.Rational) -> str:
    """Render `\\frac{1}{det(A)}` cleanly (handling negative or fractional determinants)."""
    inv_det = sp.Rational(1) / det_val
    if det_val == 1:
        return ""
    if det_val == -1:
        return "-"
    if det_val.q == 1:
        if det_val < 0:
            return rf"-\frac{{1}}{{{int(-det_val)}}}"
        return rf"\frac{{1}}{{{int(det_val)}}}"
    return _fmt_rat(inv_det)


def _minor_2x2(mat: sp.Matrix, skip_row: int, skip_col: int) -> sp.Matrix:
    rows = [r for r in range(mat.rows) if r != skip_row]
    cols = [c for c in range(mat.cols) if c != skip_col]
    return sp.Matrix([[mat[r, c] for c in cols] for r in rows])


def _det_3x3_steps_data(mat: sp.Matrix) -> tuple[str, str, str, sp.Rational]:
    """
    Build the exact first-row cofactor expansion for a 3×3 matrix:
      Returns `(cofactor_vmatrix_latex, minor_eval_latex, sum_terms_latex, det_val)`.
    """
    a11, a12, a13 = mat[0, 0], mat[0, 1], mat[0, 2]
    m1 = _minor_2x2(mat, 0, 0)
    m2 = _minor_2x2(mat, 0, 1)
    m3 = _minor_2x2(mat, 0, 2)
    d1 = sp.Rational(m1.det())
    d2 = sp.Rational(m2.det())
    d3 = sp.Rational(m3.det())
    t1 = sp.Rational(a11 * d1)
    t2 = sp.Rational(-a12 * d2)
    t3 = sp.Rational(a13 * d3)
    det_val = sp.Rational(t1 + t2 + t3)

    vmat_tex = (
        rf"{_fmt_paren_neg(a11)}{_fmt_matrix(m1, 'vmatrix')} "
        rf"- {_fmt_paren_neg(a12)}{_fmt_matrix(m2, 'vmatrix')} "
        rf"+ {_fmt_paren_neg(a13)}{_fmt_matrix(m3, 'vmatrix')}"
    )
    minor_eval_tex = (
        rf"{_fmt_paren_neg(a11)}\cdot {_fmt_paren_neg(d1)} "
        rf"- {_fmt_paren_neg(a12)}\cdot {_fmt_paren_neg(d2)} "
        rf"+ {_fmt_paren_neg(a13)}\cdot {_fmt_paren_neg(d3)}"
    )
    terms_tex = f"{_fmt_rat(t1)}"
    for t in (t2, t3):
        if t < 0:
            terms_tex += f" - {_fmt_rat(-t)}"
        else:
            terms_tex += f" + {_fmt_rat(t)}"
    return vmat_tex, minor_eval_tex, terms_tex, det_val


def _cofactor_matrix_3x3(mat: sp.Matrix) -> sp.Matrix:
    """Compute the exact 3×3 cofactor matrix `C` where `C_{ij} = (-1)^{i+j} det(M_{ij})`."""
    rows: list[list[sp.Rational]] = []
    for r in range(3):
        row: list[sp.Rational] = []
        for c in range(3):
            sign = 1 if (r + c) % 2 == 0 else -1
            minor_det = sp.Rational(_minor_2x2(mat, r, c).det())
            row.append(sp.Rational(sign) * minor_det)
        rows.append(row)
    return sp.Matrix(rows)


# ---------------------------------------------------------------------------
# Solver Class
# ---------------------------------------------------------------------------

class MatricesSolver:
    """Generates MoEYS `អត្រាកំណែ` step-by-step matrix algebra drafts."""

    def try_solve(
        self, parsed: ParsedMatrixProblem
    ) -> Optional[MatrixDraft | MatrixRejection]:
        if parsed.kind in ("add", "sub"):
            return self._solve_add_sub(parsed)
        if parsed.kind == "scalar_mul":
            return self._solve_scalar_mul(parsed)
        if parsed.kind == "mul":
            return self._solve_mul(parsed)
        if parsed.kind == "transpose":
            return self._solve_transpose(parsed)
        if parsed.kind == "det":
            return self._solve_det(parsed)
        if parsed.kind == "inverse":
            return self._solve_inverse(parsed)
        if parsed.kind == "linear_system":
            return self._solve_linear_system(parsed)
        return None

    # ---- 1. Addition & Subtraction ----

    def _solve_add_sub(
        self, parsed: ParsedMatrixProblem
    ) -> MatrixDraft | MatrixRejection:
        A = parsed.matrix_a
        B = parsed.matrix_b
        assert B is not None

        if A.shape != B.shape:
            km_err, en_err = kp.matrix_dim_mismatch_add_sub(A.rows, A.cols, B.rows, B.cols)
            return MatrixRejection(km_err, en_err)

        is_sub = parsed.kind == "sub"
        op_sym = "-" if is_sub else "+"
        res = A - B if is_sub else A + B
        na, nb = parsed.name_a, parsed.name_b
        lead = kp.FORMAL_LET if (parsed.is_inline_a or parsed.is_inline_b) else kp.FORMAL_GIVEN

        km_g, en_g = kp.matrix_given_explanation()
        km_d, en_d = kp.matrix_dim_condition_add_explanation(A.rows, A.cols)
        km_c, en_c = kp.matrix_add_sub_compute_explanation(is_sub)

        grid: list[list[str]] = []
        for r in range(A.rows):
            row_cells: list[str] = []
            for c in range(A.cols):
                row_cells.append(f"{_fmt_rat(A[r, c])} {op_sym} {_fmt_paren_neg(B[r, c])}")
            grid.append(row_cells)

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}, \; {nb} = {_fmt_matrix(B)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"{na}_{{({A.rows}\times {A.cols})}}, \; {nb}_{{({B.rows}\times {B.cols})}}",
                inline_note_km=kp.MATRIX_INLINE_SAME_DIM_KM,
                inline_note_en=kp.MATRIX_INLINE_SAME_DIM_EN,
                explanation_km=km_d,
                explanation_en=en_d,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{na} {op_sym} {nb} = {_fmt_symbolic_grid(grid)}",
                explanation_km=km_c,
                explanation_en=en_c,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_matrix(res)}",
                explanation_km=km_c,
                explanation_en=en_c,
            ),
        ]

        return MatrixDraft(
            steps=steps,
            kind=parsed.kind,
            matrix_a=A,
            matrix_b=B,
            result_matrix=res,
            final_answer_latex=rf"{na} {op_sym} {nb} = {_fmt_matrix(res)}",
        )

    # ---- 2. Scalar Multiplication ----

    def _solve_scalar_mul(self, parsed: ParsedMatrixProblem) -> MatrixDraft:
        A = parsed.matrix_a
        k = parsed.scalar_k
        assert k is not None

        res = k * A
        na = parsed.name_a
        k_label = _fmt_scalar_prefix(k, na)
        lead = kp.FORMAL_LET if parsed.is_inline_a else kp.FORMAL_GIVEN

        km_g, en_g = kp.matrix_given_explanation()
        km_s, en_s = kp.matrix_scalar_mul_explanation()

        grid: list[list[str]] = []
        for r in range(A.rows):
            row_cells: list[str] = []
            for c in range(A.cols):
                row_cells.append(rf"{_fmt_paren_neg(k)} \cdot {_fmt_paren_neg(A[r, c])}")
            grid.append(row_cells)

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}, \; k = {_fmt_rat(k)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{k_label} = {_fmt_symbolic_grid(grid)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_matrix(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]

        return MatrixDraft(
            steps=steps,
            kind="scalar_mul",
            matrix_a=A,
            scalar_k=k,
            result_matrix=res,
            final_answer_latex=rf"{k_label} = {_fmt_matrix(res)}",
        )

    # ---- 3. Matrix Multiplication ----

    def _solve_mul(
        self, parsed: ParsedMatrixProblem
    ) -> MatrixDraft | MatrixRejection:
        A = parsed.matrix_a
        B = parsed.matrix_b
        assert B is not None

        if A.cols != B.rows:
            km_err, en_err = kp.matrix_dim_mismatch_mul(A.rows, A.cols, B.rows, B.cols)
            return MatrixRejection(km_err, en_err)

        res = A * B
        na, nb = parsed.name_a, parsed.name_b
        lead = kp.FORMAL_LET if (parsed.is_inline_a or parsed.is_inline_b) else kp.FORMAL_GIVEN

        km_g, en_g = kp.matrix_given_explanation()
        km_d, en_d = kp.matrix_dim_condition_mul_explanation(A.rows, A.cols, B.cols)
        km_m, en_m = kp.matrix_mul_compute_explanation()

        dot_grid: list[list[str]] = []
        for r in range(A.rows):
            row_cells: list[str] = []
            for c in range(B.cols):
                terms = [
                    rf"{_fmt_paren_neg(A[r, idx])}\cdot {_fmt_paren_neg(B[idx, c])}"
                    for idx in range(A.cols)
                ]
                row_cells.append(" + ".join(terms))
            dot_grid.append(row_cells)

        note_mul_km, note_mul_en = kp.matrix_inline_mul_dim_note(na, nb, A.cols)
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}, \; {nb} = {_fmt_matrix(B)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"{na}_{{({A.rows}\times {A.cols})}} \cdot {nb}_{{({B.rows}\times {B.cols})}} \Rightarrow ({na}\cdot {nb})_{{({A.rows}\times {B.cols})}}",
                inline_note_km=note_mul_km,
                inline_note_en=note_mul_en,
                explanation_km=km_d,
                explanation_en=en_d,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{na} \cdot {nb} = {_fmt_symbolic_grid(dot_grid)}",
                explanation_km=km_m,
                explanation_en=en_m,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_matrix(res)}",
                explanation_km=km_m,
                explanation_en=en_m,
            ),
        ]

        return MatrixDraft(
            steps=steps,
            kind="mul",
            matrix_a=A,
            matrix_b=B,
            result_matrix=res,
            final_answer_latex=rf"{na} \cdot {nb} = {_fmt_matrix(res)}",
        )

    # ---- 4. Transpose ----

    def _solve_transpose(self, parsed: ParsedMatrixProblem) -> MatrixDraft:
        A = parsed.matrix_a
        res = A.T
        na = parsed.name_a
        lead = kp.FORMAL_LET if parsed.is_inline_a else kp.FORMAL_GIVEN

        km_g, en_g = kp.matrix_given_explanation()
        km_t, en_t = kp.matrix_transpose_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{na}^T = {_fmt_matrix(res)}",
                explanation_km=km_t,
                explanation_en=en_t,
            ),
        ]

        return MatrixDraft(
            steps=steps,
            kind="transpose",
            matrix_a=A,
            result_matrix=res,
            final_answer_latex=rf"{na}^T = {_fmt_matrix(res)}",
        )

    # ---- 5. Determinant ----

    def _solve_det(
        self, parsed: ParsedMatrixProblem
    ) -> MatrixDraft | MatrixRejection:
        A = parsed.matrix_a
        if A.rows != A.cols or A.rows not in (2, 3):
            return MatrixRejection(
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_KM,
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_EN,
            )

        na = parsed.name_a
        lead = kp.FORMAL_LET if parsed.is_inline_a else kp.FORMAL_GIVEN
        km_g, en_g = kp.matrix_given_explanation()

        if A.rows == 2:
            a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
            ad = sp.Rational(a * d)
            bc = sp.Rational(b * c)
            det_val = sp.Rational(ad - bc)
            km_d, en_d = kp.matrix_det_2x2_explanation()

            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=lead,
                    formal_latex=rf"{na} = {_fmt_matrix(A)}",
                    explanation_km=km_g,
                    explanation_en=en_g,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"\det({na}) = {_fmt_matrix(A, 'vmatrix')} = ad - bc",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\det({na}) = {_fmt_paren_neg(a)} \cdot {_fmt_paren_neg(d)} - {_fmt_paren_neg(b)} \cdot {_fmt_paren_neg(c)}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {_fmt_rat(ad)} - {_fmt_paren_neg(bc)} = {_fmt_rat(det_val)}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
            ]
        else:
            vmat_tex, minor_eval_tex, terms_tex, det_val = _det_3x3_steps_data(A)
            km_d, en_d = kp.matrix_det_3x3_explanation()
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=lead,
                    formal_latex=rf"{na} = {_fmt_matrix(A)}",
                    explanation_km=km_g,
                    explanation_en=en_g,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\det({na}) = {vmat_tex}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {minor_eval_tex}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {terms_tex} = {_fmt_rat(det_val)}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                ),
            ]

        return MatrixDraft(
            steps=steps,
            kind="det",
            matrix_a=A,
            result_scalar=det_val,
            final_answer_latex=rf"\det({na}) = {_fmt_rat(det_val)}",
        )

    # ---- 6. Inverse ----

    def _solve_inverse(
        self, parsed: ParsedMatrixProblem
    ) -> MatrixDraft | MatrixRejection:
        A = parsed.matrix_a
        if A.rows != A.cols or A.rows not in (2, 3):
            return MatrixRejection(
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_KM,
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_EN,
            )

        na = parsed.name_a
        lead = kp.FORMAL_LET if parsed.is_inline_a else kp.FORMAL_GIVEN
        km_g, en_g = kp.matrix_given_explanation()
        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}",
                explanation_km=km_g,
                explanation_en=en_g,
            )
        ]

        if A.rows == 2:
            a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
            det_val = sp.Rational(a * d - b * c)
            km_det, en_det = kp.matrix_det_2x2_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        rf"\det({na}) = {_fmt_paren_neg(a)} \cdot {_fmt_paren_neg(d)} "
                        rf"- {_fmt_paren_neg(b)} \cdot {_fmt_paren_neg(c)} = {_fmt_rat(det_val)}"
                    ),
                    explanation_km=km_det,
                    explanation_en=en_det,
                )
            )
        else:
            vmat_tex, _minor_tex, terms_tex, det_val = _det_3x3_steps_data(A)
            km_det, en_det = kp.matrix_det_3x3_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\det({na}) = {vmat_tex}",
                    explanation_km=km_det,
                    explanation_en=en_det,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {terms_tex} = {_fmt_rat(det_val)}",
                    explanation_km=km_det,
                    explanation_en=en_det,
                )
            )

        # Singular case: det(A) == 0 -> verified solved conclusion
        if det_val == 0:
            km_sing, en_sing = kp.matrix_inv_condition_explanation(is_singular=True)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"\det({na}) = 0",
                    explanation_km=km_sing,
                    explanation_en=en_sing,
                )
            )
            return MatrixDraft(
                steps=steps,
                kind="inverse",
                matrix_a=A,
                result_matrix=None,
                is_singular=True,
                final_answer_latex=kp.matrix_no_inverse_latex(na),
            )

        # Non-singular: det(A) != 0
        km_cond, en_cond = kp.matrix_inv_condition_explanation(is_singular=False)
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"\det({na}) = {_fmt_rat(det_val)} \neq 0 \Rightarrow \exists\, {na}^{{-1}}",
                explanation_km=km_cond,
                explanation_en=en_cond,
            )
        )

        inv_mat = A.inv()

        if A.rows == 2:
            a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
            adj_2x2 = sp.Matrix([[d, -b], [-c, a]])
            km_inv, en_inv = kp.matrix_inv_2x2_formula_explanation()
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"{na}^{{-1}} = \frac{{1}}{{\det({na})}} \begin{{pmatrix}} d & -b \\ -c & a \end{{pmatrix}}",
                    explanation_km=km_inv,
                    explanation_en=en_inv,
                )
            )
            scale_tex = _fmt_inv_scale_prefix(det_val)
            raw_scaled = rf"{scale_tex}{_fmt_matrix(adj_2x2)}"
            inv_tex = _fmt_matrix(inv_mat)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"{na}^{{-1}} = {raw_scaled}",
                    explanation_km=km_inv,
                    explanation_en=en_inv,
                )
            )
            if raw_scaled != inv_tex:
                steps.append(
                    SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=rf"= {inv_tex}",
                        explanation_km=km_inv,
                        explanation_en=en_inv,
                    )
                )
        else:
            cof_mat = _cofactor_matrix_3x3(A)
            adj_mat = cof_mat.T
            km_cof, en_cof = kp.matrix_inv_3x3_cofactor_explanation()
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"C = {_fmt_matrix(cof_mat)}",
                    explanation_km=km_cof,
                    explanation_en=en_cof,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE_STEP,
                    formal_latex=rf"C^T = {_fmt_matrix(adj_mat)}",
                    explanation_km=km_cof,
                    explanation_en=en_cof,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"{na}^{{-1}} = \frac{{1}}{{\det({na})}} C^T",
                    explanation_km=km_cof,
                    explanation_en=en_cof,
                )
            )
            scale_tex = _fmt_inv_scale_prefix(det_val)
            raw_scaled = rf"{scale_tex}{_fmt_matrix(adj_mat)}"
            inv_tex = _fmt_matrix(inv_mat)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"{na}^{{-1}} = {raw_scaled}",
                    explanation_km=km_cof,
                    explanation_en=en_cof,
                )
            )
            if raw_scaled != inv_tex:
                steps.append(
                    SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=rf"= {inv_tex}",
                        explanation_km=km_cof,
                        explanation_en=en_cof,
                    )
                )

        return MatrixDraft(
            steps=steps,
            kind="inverse",
            matrix_a=A,
            result_matrix=inv_mat,
            is_singular=False,
            final_answer_latex=rf"{na}^{{-1}} = {_fmt_matrix(inv_mat)}",
        )

    # ---- 7. Matrix Equation AX = B ----

    def _solve_linear_system(
        self, parsed: ParsedMatrixProblem
    ) -> MatrixDraft | MatrixRejection:
        A = parsed.matrix_a
        B = parsed.matrix_b
        assert B is not None

        if A.rows != A.cols or A.rows not in (2, 3):
            return MatrixRejection(
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_KM,
                kp.UNSUPPORTED_MATRIX_NOT_SQUARE_EN,
            )
        if A.rows != B.rows:
            km_err, en_err = kp.matrix_dim_mismatch_linear_system(A.rows, A.cols, B.rows, B.cols)
            return MatrixRejection(km_err, en_err)

        na, nb, nx = parsed.name_a, parsed.name_b, parsed.unknown_name
        lead = kp.FORMAL_LET if (parsed.is_inline_a or parsed.is_inline_b) else kp.FORMAL_GIVEN
        km_g, en_g = kp.matrix_given_explanation()

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=lead,
                formal_latex=rf"{na} = {_fmt_matrix(A)}, \; {nb} = {_fmt_matrix(B)}, \; {na}{nx} = {nb}",
                explanation_km=km_g,
                explanation_en=en_g,
            )
        ]

        # Determinant of A
        if A.rows == 2:
            a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
            det_val = sp.Rational(a * d - b * c)
            km_det, en_det = kp.matrix_det_2x2_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        rf"\det({na}) = {_fmt_paren_neg(a)}\cdot {_fmt_paren_neg(d)} "
                        rf"- {_fmt_paren_neg(b)}\cdot {_fmt_paren_neg(c)} = {_fmt_rat(det_val)}"
                    ),
                    explanation_km=km_det,
                    explanation_en=en_det,
                )
            )
        else:
            vmat_tex, _minor_tex, terms_tex, det_val = _det_3x3_steps_data(A)
            km_det, en_det = kp.matrix_det_3x3_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\det({na}) = {vmat_tex} = {terms_tex} = {_fmt_rat(det_val)}",
                    explanation_km=km_det,
                    explanation_en=en_det,
                )
            )

        if det_val == 0:
            km_sing, en_sing = kp.matrix_linear_system_explanation(is_singular=True)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"\det({na}) = 0",
                    explanation_km=km_sing,
                    explanation_en=en_sing,
                )
            )
            return MatrixDraft(
                steps=steps,
                kind="linear_system",
                matrix_a=A,
                matrix_b=B,
                result_matrix=None,
                is_singular=True,
                final_answer_latex=kp.matrix_no_unique_solution_latex(na),
            )

        km_cond, en_cond = kp.matrix_inv_condition_explanation(is_singular=False)
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"\det({na}) = {_fmt_rat(det_val)} \neq 0 \Rightarrow \exists\, {na}^{{-1}}",
                explanation_km=km_cond,
                explanation_en=en_cond,
            )
        )

        inv_a = A.inv()
        inv_tex = _fmt_matrix(inv_a)
        if A.rows == 2:
            a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
            adj_2x2 = sp.Matrix([[d, -b], [-c, a]])
            km_inv, en_inv = kp.matrix_inv_2x2_formula_explanation()
            scale_tex = _fmt_inv_scale_prefix(det_val)
            raw_scaled = rf"{scale_tex}{_fmt_matrix(adj_2x2)}"
            inv_line = (
                rf"{na}^{{-1}} = {inv_tex}"
                if raw_scaled == inv_tex
                else rf"{na}^{{-1}} = {raw_scaled} = {inv_tex}"
            )
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=inv_line,
                    explanation_km=km_inv,
                    explanation_en=en_inv,
                )
            )
        else:
            adj_3x3 = _cofactor_matrix_3x3(A).T
            km_inv, en_inv = kp.matrix_inv_3x3_cofactor_explanation()
            scale_tex = _fmt_inv_scale_prefix(det_val)
            raw_scaled = rf"{scale_tex}{_fmt_matrix(adj_3x3)}"
            inv_line = (
                rf"{na}^{{-1}} = {inv_tex}"
                if raw_scaled == inv_tex
                else rf"{na}^{{-1}} = {raw_scaled} = {inv_tex}"
            )
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=inv_line,
                    explanation_km=km_inv,
                    explanation_en=en_inv,
                )
            )

        sol_x = inv_a * B
        km_sys, en_sys = kp.matrix_linear_system_explanation(is_singular=False)
        km_mul, en_mul = kp.matrix_mul_compute_explanation()

        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"{na}{nx} = {nb} \Rightarrow {nx} = {na}^{{-1}}{nb}",
                explanation_km=km_sys,
                explanation_en=en_sys,
            )
        )
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{nx} = {_fmt_matrix(inv_a)} \cdot {_fmt_matrix(B)}",
                explanation_km=km_mul,
                explanation_en=en_mul,
            )
        )

        dot_grid: list[list[str]] = []
        for r in range(inv_a.rows):
            row_cells: list[str] = []
            for c in range(B.cols):
                terms = [
                    rf"{_fmt_paren_neg(inv_a[r, idx])}\cdot {_fmt_paren_neg(B[idx, c])}"
                    for idx in range(inv_a.cols)
                ]
                row_cells.append(" + ".join(terms))
            dot_grid.append(row_cells)

        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_symbolic_grid(dot_grid)}",
                explanation_km=km_mul,
                explanation_en=en_mul,
            )
        )
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_matrix(sol_x)}",
                explanation_km=km_mul,
                explanation_en=en_mul,
            )
        )

        return MatrixDraft(
            steps=steps,
            kind="linear_system",
            matrix_a=A,
            matrix_b=B,
            result_matrix=sol_x,
            is_singular=False,
            final_answer_latex=rf"{nx} = {_fmt_matrix(sol_x)}",
        )
