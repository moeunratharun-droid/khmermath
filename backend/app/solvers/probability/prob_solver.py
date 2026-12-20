"""
Formula Probability Solver — KhmerMath (Batch 5B — MoEYS Grade 11–12 & BacII)

Covers official MoEYS Grade 11–12 formula-based probability (`ប្រូបាប៊ីលីតេ`):
  1. Combinatorial / Hypergeometric ratios: P(A) = n(A) / n(Ω) with C_n^k, A_n^k, n!
  2. Complement & Union / Intersection rules: P(Ā), P(A ∪ B), P(A ∩ B)
  3. Conditional, Product Rule, Total Probability & Bayes' Theorem:
       P(A|B), P(A ∩ B) = P(B)P(A|B), P(B) = P(A)P(B|A) + P(Ā)P(B|Ā), Bayes
  4. Binomial Distribution: X ~ B(n, p) with P(X = k), P(X ≤ k), P(X < k),
       P(X ≥ k), P(X > k), and MoEYS complement shortcut for P(X ≥ 1) / P(X > 0)

Security & Exactness:
  - Controlled token-whitelisted parser (never raw `eval()` or unsafe `sympify()`).
  - Exact SymPy rational arithmetic (`sp.Rational`, `sp.binomial`, `sp.ff`, `sp.factorial`).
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
from app.solvers.base import ProbabilityDraft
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


def _uneval_binomial(n: int, k: int) -> sp.Expr:
    return sp.binomial(n, k, evaluate=False)


def _uneval_ff(n: int, k: int) -> sp.Expr:
    return sp.FallingFactorial(n, k, evaluate=False)


def _uneval_factorial(m: int) -> sp.Expr:
    return sp.factorial(m, evaluate=False)


_SAFE_COMB_GLOBALS = {
    "Integer": sp.Integer,
    "Rational": sp.Rational,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
    "_uneval_binomial": _uneval_binomial,
    "_uneval_ff": _uneval_ff,
    "_uneval_factorial": _uneval_factorial,
}

_MAX_SAFE_EXP = 30
_MAX_SAFE_BASE = sp.Integer(10**9)

_ALLOWED_PROB_SCALAR_COMMANDS = {"frac", "cdot", "times", "div"}

# Explicit exclusions: calculus, matrices, 3D vectors, systems of equations
_FORBIDDEN_PROB_RE = re.compile(
    r"\\(lim|int|sum|prod|det|vec|overrightarrow)(?![a-zA-Z])"
    r"|\\begin\s*\{\s*(?:p|b|v)?matrix\s*\}"
    r"|\\begin\s*\{\s*cases\s*\}"
    r"|\\frac\s*\{\s*d(?:\s*\^\s*2)?\s*\}\s*\{\s*d",
)

# Event atom regexes (strictly single uppercase event letter A-Z)
_COMP_EVENT_RE_STR = (
    r"(?:\\(?:bar|overline)\s*\{\s*[A-Z]\s*\}"
    r"|\\(?:bar|overline)\s+[A-Z]"
    r"|[A-Z]\s*(?:\^\s*\{\s*c\s*\}|\^\s*c|\^\s*\{\s*'\s*\}|'))"
)
_ANY_EVENT_RE_STR = rf"(?:{_COMP_EVENT_RE_STR}|[A-Z])"

_BINOMIAL_DIST_DETECT_RE = re.compile(
    r"(?<![a-zA-Z\\])[A-Z]\s*(?:\\sim|~)\s*(?:\\mathcal\s*\{\s*B\s*\}|\\operatorname\s*\{\s*B\s*\}|B)\s*\("
)
_RV_PROB_DETECT_RE = re.compile(
    r"(?<![a-zA-Z\\])P\s*\(\s*[A-Z]\s*(?:=|\\le|\\leq|\\ge|\\geq|<|>)\s*[^,()]+\)"
)
_COMP_PROB_DETECT_RE = re.compile(
    rf"(?<![a-zA-Z\\])P\s*\(\s*{_COMP_EVENT_RE_STR}\s*\)"
)
_BINARY_EVENT_PROB_DETECT_RE = re.compile(
    rf"(?<![a-zA-Z\\])P\s*\(\s*{_ANY_EVENT_RE_STR}\s*(?:\\cup|\\cap|\||\\mid)\s*{_ANY_EVENT_RE_STR}\s*\)"
)
_SINGLE_EVENT_ASSIGN_RE = re.compile(
    r"(?<![a-zA-Z\\])P\s*\(\s*([A-Z])\s*\)\s*="
)


@dataclass(frozen=True)
class EventAtom:
    """Single event letter with optional complement flag."""

    name: str  # single uppercase letter A-Z
    is_complement: bool = False

    def complement(self) -> "EventAtom":
        return EventAtom(self.name, not self.is_complement)

    def to_latex(self) -> str:
        if self.is_complement:
            return rf"\bar{{{self.name}}}"
        return self.name

    @property
    def plain_label(self) -> str:
        return f"{self.name}\u0304" if self.is_complement else self.name


@dataclass(frozen=True)
class ProbTerm:
    """Structured representation of P(A), P(Ā), P(A∪B), P(A∩B), or P(A|B)."""

    kind: Literal["single", "union", "inter", "cond"]
    first: EventAtom
    second: Optional[EventAtom] = None

    def canonical_key(self) -> tuple:
        if self.kind == "single":
            return ("single", self.first)
        if self.kind in ("union", "inter"):
            assert self.second is not None
            pair = tuple(
                sorted(
                    [(self.first.name, self.first.is_complement), (self.second.name, self.second.is_complement)]
                )
            )
            return (self.kind, pair)
        assert self.second is not None
        return ("cond", self.first, self.second)

    def to_latex(self) -> str:
        if self.kind == "single":
            return f"P({self.first.to_latex()})"
        assert self.second is not None
        if self.kind == "union":
            return rf"P({self.first.to_latex()} \cup {self.second.to_latex()})"
        if self.kind == "inter":
            return rf"P({self.first.to_latex()} \cap {self.second.to_latex()})"
        return rf"P({self.first.to_latex()} \mid {self.second.to_latex()})"


@dataclass(frozen=True)
class ProbabilityRejection:
    """Domain or mathematical validation rejection with bilingual Khmer/EN message."""

    reason_km: str
    reason_en: str


@dataclass(frozen=True)
class ParsedCombinatorialProb:
    """Parsed P(E) = num / den combinatorial probability problem."""

    event_name: str
    num_latex: str
    den_latex: str
    raw_latex: str


@dataclass(frozen=True)
class ParsedEventProb:
    """Parsed set/conditional/Bayes probability problem."""

    givens: list[tuple[ProbTerm, sp.Rational]]
    query: ProbTerm
    raw_latex: str


@dataclass(frozen=True)
class ParsedBinomialProb:
    """Parsed X ~ B(n, p), P(X op k) problem."""

    rv_name: str
    n_val: sp.Rational
    p_val: sp.Rational
    op: Literal["=", "<=", "<", ">=", ">"]
    k_val: sp.Rational
    raw_latex: str


ParsedProbability = ParsedCombinatorialProb | ParsedEventProb | ParsedBinomialProb


# ---------------------------------------------------------------------------
# Preprocessing & Safe Token-Whitelisted Parsing
# ---------------------------------------------------------------------------

def _preprocess_prob_latex(raw: str) -> str:
    """Normalize MathLive/KaTeX wrappers while preserving probability operators."""
    s = raw.strip()
    s = re.sub(r"\\placeholder(?:\[[^\]]*\])?\{[^}]*\}", "", s)
    s = s.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
    s = s.replace(r"\dbinom", r"\binom").replace(r"\tbinom", r"\binom")
    s = re.sub(
        r"\\(displaystyle|textstyle|scriptstyle|scriptscriptstyle|"
        r"mleft|mright|left|right|bigl|bigr|Bigl|Bigr|big|Big|bigg|Bigg)(?![a-zA-Z])",
        "",
        s,
    )
    for spacer in (r"\qquad", r"\quad", r"\,", r"\;", r"\:", r"\!", r"\ "):
        s = s.replace(spacer, " ")
    s = s.replace("−", "-").replace("–", "-")
    s = s.replace("·", r"\cdot ").replace("×", r"\times ")
    s = s.replace("≤", r"\le ").replace("≥", r"\ge ")
    s = s.replace("<=", r"\le ").replace(">=", r"\ge ")
    s = s.replace(r"\leq", r"\le").replace(r"\geq", r"\ge")
    s = s.replace("∪", r"\cup ").replace("∩", r"\cap ")
    s = s.replace("~", r"\sim ")
    s = s.replace(r"\mid", "|").replace(r"\vert", "|")
    s = re.sub(r"\s+", " ", s)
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
    """Convert decimal literals like `0.3` to exact `Rational('0.3')` (never floats)."""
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

    # Inspect powers bottom-up (smallest subtrees first) so inner bases are validated before outer ones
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


def _safe_parse_prob_rational(fragment: str) -> Optional[sp.Rational]:
    """
    Safely parse a pure numeric rational expression (integers, decimals, fractions)
    into an exact `sp.Rational` without `eval()` or unsafe `sympify()`.
    """
    s = fragment.strip()
    if not s or "__" in s or len(s) > 100:
        return None

    # Handle optional percentage like `30\%` or `30%`
    is_percent = False
    if s.endswith(r"\%"):
        s = s[:-2].strip()
        is_percent = True
    elif s.endswith("%"):
        s = s[:-1].strip()
        is_percent = True
    if not s:
        return None

    for cmd in re.findall(r"\\([a-zA-Z]+)", s):
        if cmd not in _ALLOWED_PROB_SCALAR_COMMANDS:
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

    if is_percent:
        val = val / sp.Integer(100)
    return sp.Rational(val)


def _extract_braced_group(s: str, start_idx: int) -> Optional[tuple[str, int]]:
    """Extract content inside `{...}` starting at `start_idx` (after skipping spaces)."""
    i = start_idx
    n = len(s)
    while i < n and s[i].isspace():
        i += 1
    if i >= n or s[i] != "{":
        return None
    depth = 0
    content_start = i + 1
    for j in range(i, n):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[content_start:j], j + 1
    return None


def _extract_sub_or_sup_arg(s: str, start_idx: int) -> Optional[tuple[str, int]]:
    """Extract either `{...}` or a single alphanumeric token after `_` or `^`."""
    i = start_idx
    n = len(s)
    while i < n and s[i].isspace():
        i += 1
    if i >= n:
        return None
    if s[i] == "{":
        return _extract_braced_group(s, i)
    m = re.match(r"([0-9]+)", s[i:])
    if m:
        return m.group(1), i + len(m.group(1))
    return None


def _parse_event_atom(text: str) -> Optional[EventAtom]:
    """Parse a single uppercase event atom (`A`, `\\bar{A}`, `\\overline{A}`, `A'`, `A^c`)."""
    s = text.strip()
    m = re.fullmatch(r"([A-Z])", s)
    if m:
        return EventAtom(m.group(1), False)

    m = re.fullmatch(r"\\(?:bar|overline)\s*\{\s*([A-Z])\s*\}", s)
    if m:
        return EventAtom(m.group(1), True)

    m = re.fullmatch(r"\\(?:bar|overline)\s+([A-Z])", s)
    if m:
        return EventAtom(m.group(1), True)

    m = re.fullmatch(r"([A-Z])\s*(?:\^\s*\{\s*c\s*\}|\^\s*c|\^\s*\{\s*'\s*\}|')", s)
    if m:
        return EventAtom(m.group(1), True)

    return None


def _parse_prob_term(text: str) -> Optional[ProbTerm]:
    """Parse `P(A)`, `P(\\bar{A})`, `P(A \\cup B)`, `P(A \\cap B)`, or `P(A | B)`."""
    s = text.strip()
    m = re.fullmatch(r"P\s*\((.+)\)", s)
    if not m:
        return None
    inner = m.group(1).strip()
    if not inner or "," in inner:
        return None

    # Conditional: P(A | B)
    if "|" in inner:
        parts = inner.split("|")
        if len(parts) != 2:
            return None
        e1 = _parse_event_atom(parts[0])
        e2 = _parse_event_atom(parts[1])
        if e1 and e2:
            return ProbTerm("cond", e1, e2)
        return None

    # Union: P(A \cup B)
    if r"\cup" in inner:
        parts = re.split(r"\\cup(?![a-zA-Z])", inner)
        if len(parts) != 2:
            return None
        e1 = _parse_event_atom(parts[0])
        e2 = _parse_event_atom(parts[1])
        if e1 and e2:
            return ProbTerm("union", e1, e2)
        return None

    # Intersection: P(A \cap B)
    if r"\cap" in inner:
        parts = re.split(r"\\cap(?![a-zA-Z])", inner)
        if len(parts) != 2:
            return None
        e1 = _parse_event_atom(parts[0])
        e2 = _parse_event_atom(parts[1])
        if e1 and e2:
            return ProbTerm("inter", e1, e2)
        return None

    # Single event or complement
    e1 = _parse_event_atom(inner)
    if e1:
        return ProbTerm("single", e1)
    return None


def _split_top_level_fraction(rhs: str) -> Optional[tuple[str, str]]:
    """
    If `rhs` is a single top-level `\\frac{num}{den}` or `(num)/(den)` or `num / den`,
    return `(num, den)`.
    """
    s = rhs.strip()
    if s.startswith(r"\frac"):
        g1 = _extract_braced_group(s, 5)
        if g1 is not None:
            num, next_idx = g1
            g2 = _extract_braced_group(s, next_idx)
            if g2 is not None:
                den, end_idx = g2
                if not s[end_idx:].strip():
                    return num.strip(), den.strip()

    # Check single top-level `/`
    depth_p = depth_b = 0
    slash_positions: list[int] = []
    for idx, ch in enumerate(s):
        if ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p = max(0, depth_p - 1)
        elif ch == "{":
            depth_b += 1
        elif ch == "}":
            depth_b = max(0, depth_b - 1)
        elif ch == "/" and depth_p == 0 and depth_b == 0:
            slash_positions.append(idx)

    if len(slash_positions) == 1:
        pos = slash_positions[0]
        num = s[:pos].strip()
        den = s[pos + 1 :].strip()
        if num and den:
            return num, den
    return None


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------

def is_probability_latex(latex: str) -> bool:
    """
    Strictly detect MoEYS Formula Probability expressions with ZERO collisions
    against polynomials (`P(x) = ...`), 2-arg permutations (`P(5, 2)`),
    calculus, matrices, or 3D vectors.
    """
    if not latex or not latex.strip():
        return False
    s = _preprocess_prob_latex(latex)
    if _FORBIDDEN_PROB_RE.search(s):
        return False

    # 1. Binomial distribution `X ~ B(n, p)` or `X ~ \mathcal{B}(n, p)`
    if _BINOMIAL_DIST_DETECT_RE.search(s):
        return True

    # 2. Random variable probability query `P(X = k)`, `P(X \le k)`, etc.
    if _RV_PROB_DETECT_RE.search(s):
        return True

    # 3. Event complement or binary event operations inside P(...)
    if _COMP_PROB_DETECT_RE.search(s) or _BINARY_EVENT_PROB_DETECT_RE.search(s):
        return True

    # 4. Single-event assignment `P(A) = ...` (uppercase A-Z only, never P(x) or P(5, 2))
    m_assign = _SINGLE_EVENT_ASSIGN_RE.search(s)
    if m_assign:
        clauses = _split_top_level(s)
        if len(clauses) > 1:
            # Multi-clause probability statement (e.g. P(A)=..., P(B)=..., ...)
            return any(
                _parse_prob_term(c.split("=", 1)[0].strip()) is not None for c in clauses
            )
        # Single clause: must be combinatorial or purely numeric (never polynomial P(X) = X^2 - 1)
        if s.count("=") == 1:
            lhs, rhs = s.split("=", 1)
            if _parse_prob_term(lhs.strip()) is None:
                return False
            # Strip known combinatorial/LaTeX commands and check no bare letters remain
            # Require BOTH subscript and superscript on C/A so polynomials like `P(A) = A^2 - 1` are excluded
            rhs_clean = re.sub(r"\\(?:frac|binom|cdot|times|div)(?![a-zA-Z])", "", rhs)
            rhs_clean = re.sub(
                r"(?<![a-zA-Z])[CA]\s*(?:_\s*(?:\{[^}]*\}|\d+)\s*\^\s*(?:\{[^}]*\}|\d+)|\^\s*(?:\{[^}]*\}|\d+)\s*_\s*(?:\{[^}]*\}|\d+))",
                "",
                rhs_clean,
            )
            if re.search(r"[a-zA-Z]", rhs_clean):
                return False
            return True

    return False


# ---------------------------------------------------------------------------
# Full Parser
# ---------------------------------------------------------------------------

def parse_probability_latex(latex: str) -> Optional[ParsedProbability | ProbabilityRejection]:
    """Parse a preprocessed probability expression into a typed problem or rejection."""
    s = _preprocess_prob_latex(latex)
    if _FORBIDDEN_PROB_RE.search(s):
        return None

    clauses = _split_top_level(s)
    if not clauses:
        return None

    # 1. Binomial distribution: `X \sim B(n, p), P(X op k)`
    if _BINOMIAL_DIST_DETECT_RE.search(s):
        return _parse_binomial_clauses(clauses, latex)

    # 2. Single-clause combinatorial ratio: `P(A) = \frac{...}{...}`
    if len(clauses) == 1:
        clause = clauses[0]
        # Strip optional trailing `= ?`
        clause = re.sub(r"=\s*\?\s*$", "", clause).strip()
        if clause.count("=") == 1:
            lhs, rhs = clause.split("=", 1)
            term = _parse_prob_term(lhs.strip())
            if term is not None and term.kind == "single" and not term.first.is_complement:
                frac = _split_top_level_fraction(rhs.strip())
                if frac is not None:
                    return ParsedCombinatorialProb(
                        event_name=term.first.name,
                        num_latex=frac[0],
                        den_latex=frac[1],
                        raw_latex=latex,
                    )
        return None

    # 3. Multi-clause event probability (complement, union/intersection, conditional, product, total, Bayes)
    givens: list[tuple[ProbTerm, sp.Rational]] = []
    queries: list[ProbTerm] = []

    for raw_clause in clauses:
        clause = raw_clause.strip()
        if not clause:
            continue
        # Check if query with `= ?`
        if re.search(r"=\s*\?\s*$", clause):
            lhs = re.sub(r"=\s*\?\s*$", "", clause).strip()
            term = _parse_prob_term(lhs)
            if term is None:
                return None
            queries.append(term)
            continue

        if "=" in clause:
            if clause.count("=") != 1:
                return None
            lhs, rhs = clause.split("=", 1)
            term = _parse_prob_term(lhs.strip())
            if term is None:
                return None
            val = _safe_parse_prob_rational(rhs.strip())
            if val is None:
                return None
            if val < 0 or val > 1:
                return ProbabilityRejection(
                    kp.UNSUPPORTED_PROB_RANGE_KM, kp.UNSUPPORTED_PROB_RANGE_EN
                )
            givens.append((term, val))
        else:
            term = _parse_prob_term(clause)
            if term is None:
                return None
            queries.append(term)

    if len(queries) != 1 or not givens:
        return None

    return ParsedEventProb(givens=givens, query=queries[0], raw_latex=latex)


def _parse_binomial_clauses(
    clauses: list[str], raw_latex: str
) -> Optional[ParsedBinomialProb | ProbabilityRejection]:
    """Parse `X \\sim B(n, p), P(X op k)` (clauses may appear in either order)."""
    if len(clauses) != 2:
        return None

    dist_match: Optional[tuple[str, str, str]] = None
    query_match: Optional[tuple[str, Literal["=", "<=", "<", ">=", ">"], str]] = None

    dist_re = re.compile(
        r"^([A-Z])\s*\\sim\s*(?:\\mathcal\s*\{\s*B\s*\}|\\operatorname\s*\{\s*B\s*\}|B)\s*\((.+)\)$"
    )
    query_re = re.compile(
        r"^P\s*\(\s*([A-Z])\s*(=|\\le|\\ge|<|>)\s*(.+?)\s*\)(?:\s*=\s*\?)?$"
    )
    op_map: dict[str, Literal["=", "<=", "<", ">=", ">"]] = {
        "=": "=",
        r"\le": "<=",
        r"\ge": ">=",
        "<": "<",
        ">": ">",
    }

    for clause in clauses:
        c = clause.strip()
        md = dist_re.fullmatch(c)
        if md and dist_match is None:
            inner_args = _split_top_level(md.group(2), (",", ";"))
            if len(inner_args) != 2:
                return None
            dist_match = (md.group(1), inner_args[0], inner_args[1])
            continue
        mq = query_re.fullmatch(c)
        if mq and query_match is None:
            query_match = (mq.group(1), op_map[mq.group(2)], mq.group(3))
            continue
        return None

    if dist_match is None or query_match is None:
        return None

    rv_d, n_str, p_str = dist_match
    rv_q, op, k_str = query_match
    if rv_d != rv_q:
        return None

    n_val = _safe_parse_prob_rational(n_str)
    p_val = _safe_parse_prob_rational(p_str)
    k_val = _safe_parse_prob_rational(k_str)
    if n_val is None or p_val is None or k_val is None:
        return ProbabilityRejection(
            kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_KM, kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_EN
        )

    return ParsedBinomialProb(
        rv_name=rv_d,
        n_val=n_val,
        p_val=p_val,
        op=op,
        k_val=k_val,
        raw_latex=raw_latex,
    )


# ---------------------------------------------------------------------------
# Combinatorial Expression Evaluator (Token-Whitelisted)
# ---------------------------------------------------------------------------

def _eval_combinatorial_side(
    latex_side: str,
) -> Optional[tuple[sp.Expr, sp.Expr, str, str] | ProbabilityRejection]:
    """
    Safely parse and evaluate a combinatorial expression containing `C_n^k`,
    `\\binom{n}{k}`, `A_n^k`, `n!`, integers, `+`, `-`, `*`, `\\cdot`, `\\times`,
    parentheses, and small integer powers.

    Returns `(exact_sympy_val, unevaluated_sympy_expr, pretty_comb_latex, substituted_values_latex)`
    or `ProbabilityRejection` on invalid domain (`k > n`, negative, etc.).
    """
    s = latex_side.strip()
    if not s or "__" in s or len(s) > 160:
        return None

    # 1. Tokenize \binom{n}{k}, C_n^k / C^k_n, A_n^k / A^k_n, and m!
    atoms: dict[str, tuple[sp.Expr, str, str, str]] = {}
    atom_counter = 0

    def _next_token(sympy_val: sp.Expr, uneval_call: str, pretty_tex: str, val_tex: str) -> str:
        nonlocal atom_counter
        tok = f"__ATOM{atom_counter}__"
        atom_counter += 1
        atoms[tok] = (sympy_val, uneval_call, pretty_tex, val_tex)
        return tok

    out: list[str] = []
    i = 0
    n_len = len(s)
    while i < n_len:
        # \binom{n}{k}
        if s.startswith(r"\binom", i) and (i + 6 >= n_len or not s[i + 6].isalpha()):
            g1 = _extract_braced_group(s, i + 6)
            if g1 is None:
                return None
            n_str, next_i = g1
            g2 = _extract_braced_group(s, next_i)
            if g2 is None:
                return None
            k_str, end_i = g2
            n_r = _safe_parse_prob_rational(n_str)
            k_r = _safe_parse_prob_rational(k_str)
            if n_r is None or k_r is None or not n_r.is_integer or not k_r.is_integer:
                return ProbabilityRejection(
                    kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
                )
            ni, ki = int(n_r), int(k_r)
            if ni < 0 or ki < 0 or ki > ni or ni > 100:
                return ProbabilityRejection(
                    kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
                )
            val = sp.binomial(ni, ki)
            out.append(
                _next_token(val, f"_uneval_binomial({ni}, {ki})", f"C_{{{ni}}}^{{{ki}}}", sp.latex(val))
            )
            i = end_i
            continue

        # C_n^k or C^k_n or A_n^k or A^k_n
        if s[i] in ("C", "A") and (i == 0 or not s[i - 1].isalpha()):
            kind_ch = s[i]
            j = i + 1
            while j < n_len and s[j].isspace():
                j += 1
            if j < n_len and s[j] in ("_", "^"):
                first_mark = s[j]
                arg1 = _extract_sub_or_sup_arg(s, j + 1)
                if arg1 is None:
                    return None
                val1_s, j2 = arg1
                while j2 < n_len and s[j2].isspace():
                    j2 += 1
                expected_second = "^" if first_mark == "_" else "_"
                if j2 >= n_len or s[j2] != expected_second:
                    return None
                arg2 = _extract_sub_or_sup_arg(s, j2 + 1)
                if arg2 is None:
                    return None
                val2_s, end_i = arg2
                n_str, k_str = (val1_s, val2_s) if first_mark == "_" else (val2_s, val1_s)
                n_r = _safe_parse_prob_rational(n_str)
                k_r = _safe_parse_prob_rational(k_str)
                if n_r is None or k_r is None or not n_r.is_integer or not k_r.is_integer:
                    return ProbabilityRejection(
                        kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
                    )
                ni, ki = int(n_r), int(k_r)
                if ni < 0 or ki < 0 or ki > ni or ni > 100:
                    return ProbabilityRejection(
                        kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
                    )
                val = sp.binomial(ni, ki) if kind_ch == "C" else sp.ff(ni, ki)
                uneval_call = (
                    f"_uneval_binomial({ni}, {ki})"
                    if kind_ch == "C"
                    else f"_uneval_ff({ni}, {ki})"
                )
                out.append(
                    _next_token(val, uneval_call, f"{kind_ch}_{{{ni}}}^{{{ki}}}", sp.latex(val))
                )
                i = end_i
                continue

        # Integer factorial: e.g. `5!`
        m_fact = re.match(r"(\d+)\s*!", s[i:])
        if m_fact and (i == 0 or not s[i - 1].isdigit()):
            mi = int(m_fact.group(1))
            if mi < 0 or mi > 50:
                return ProbabilityRejection(
                    kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
                )
            val = sp.factorial(mi)
            out.append(_next_token(val, f"_uneval_factorial({mi})", f"{mi}!", sp.latex(val)))
            i += len(m_fact.group(0))
            continue

        out.append(s[i])
        i += 1

    tokenized = "".join(out)

    # Check allowed LaTeX commands in remaining expression
    for cmd in re.findall(r"\\([a-zA-Z]+)", tokenized):
        if cmd not in {"cdot", "times"}:
            return None

    # Build pretty & substituted LaTeX strings (lookahead handles 3+ adjacent factors cleanly)
    pretty_tex = tokenized
    sub_tex = tokenized
    pretty_tex = re.sub(r"(__ATOM\d+__|\d)\s*(?=__ATOM\d+__)", r"\1 \\cdot ", pretty_tex)
    sub_tex = re.sub(r"(__ATOM\d+__|\d)\s*(?=__ATOM\d+__)", r"\1 \\cdot ", sub_tex)
    pretty_tex = pretty_tex.replace("*", r" \cdot ").replace(r"\times", r"\cdot")
    sub_tex = sub_tex.replace("*", r" \cdot ").replace(r"\times", r"\cdot")

    for tok, (_sym, _ucall, p_tex, v_tex) in atoms.items():
        pretty_tex = pretty_tex.replace(tok, p_tex)
        sub_tex = sub_tex.replace(tok, v_tex)

    # Build safe SymPy expression string
    py = tokenized.replace(r"\cdot", "*").replace(r"\times", "*")
    py = py.replace("{", "(").replace("}", ")")
    # Insert `*` between adjacent atoms or number/paren + atom (lookahead supports 3+ adjacent)
    py = re.sub(r"(__ATOM\d+__|\)|\d)\s*(?=__ATOM\d+__|\()", r"\1*", py)
    py = re.sub(r"(__ATOM\d+__)\s*(?=\d)", r"\1*", py)

    # Strict character whitelist check before parsing
    check_str = re.sub(r"__ATOM\d+__", "1", py)
    if not re.fullmatch(r"[0-9+\-*/^().\s]+", check_str):
        return None

    # Build genuinely unevaluated SymPy expression tree for independent verification
    py_uneval = py
    for tok, (_sym_val, uneval_call, _p_tex, _v_tex) in atoms.items():
        py_uneval = py_uneval.replace(tok, uneval_call)

    try:
        uneval_expr = parse_expr(
            py_uneval,
            local_dict={},
            global_dict=_SAFE_COMB_GLOBALS,
            transformations=_SAFE_PARSE_TRANSFORMATIONS,
            evaluate=False,
        )
    except Exception:
        return None

    if not isinstance(uneval_expr, sp.Expr) or not _validate_safe_pow_ast(uneval_expr):
        return None

    try:
        evaluated = sp.simplify(uneval_expr.doit())
    except Exception:
        return None

    if not isinstance(evaluated, sp.Rational):
        return None

    pretty_tex = re.sub(r"\s+", " ", pretty_tex).strip()
    sub_tex = re.sub(r"\s+", " ", sub_tex).strip()
    return evaluated, uneval_expr, pretty_tex, sub_tex


# ---------------------------------------------------------------------------
# Formatting Helpers
# ---------------------------------------------------------------------------

def _fmt_rat(val: sp.Expr) -> str:
    """Format exact SymPy rational as crisp LaTeX."""
    return sp.latex(sp.simplify(val))


def _fmt_pow_base(val: sp.Rational) -> str:
    """Wrap fractions or negative rationals in \\left(...\\right) when raised to a power."""
    tex = _fmt_rat(val)
    if val.q != 1 or val < 0:
        return rf"\left({tex}\right)"
    return tex


def _fmt_mul_factor(val: sp.Rational) -> str:
    """Wrap negative rationals in parentheses inside products."""
    tex = _fmt_rat(val)
    if val < 0:
        return rf"\left({tex}\right)"
    return tex


# ---------------------------------------------------------------------------
# Solver Class
# ---------------------------------------------------------------------------

class ProbabilitySolver:
    """Generates MoEYS Grade 11–12 exam-style probability drafts."""

    def try_solve(
        self, parsed: ParsedProbability
    ) -> Optional[ProbabilityDraft | ProbabilityRejection]:
        if isinstance(parsed, ParsedCombinatorialProb):
            return self._solve_combinatorial(parsed)
        if isinstance(parsed, ParsedEventProb):
            return self._solve_event_prob(parsed)
        if isinstance(parsed, ParsedBinomialProb):
            return self._solve_binomial(parsed)
        return None

    # ---- Sub-type 1: Combinatorial / Hypergeometric Ratios ----

    def _solve_combinatorial(
        self, parsed: ParsedCombinatorialProb
    ) -> Optional[ProbabilityDraft | ProbabilityRejection]:
        num_res = _eval_combinatorial_side(parsed.num_latex)
        if isinstance(num_res, ProbabilityRejection):
            return num_res
        if num_res is None:
            return None

        den_res = _eval_combinatorial_side(parsed.den_latex)
        if isinstance(den_res, ProbabilityRejection):
            return den_res
        if den_res is None:
            return None

        num_val, num_uneval, num_pretty, num_sub = num_res
        den_val, den_uneval, den_pretty, den_sub = den_res

        if den_val <= 0:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_COMB_DOMAIN_KM, kp.UNSUPPORTED_PROB_COMB_DOMAIN_EN
            )
        if num_val < 0 or num_val > den_val:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_RANGE_KM, kp.UNSUPPORTED_PROB_RANGE_EN
            )

        prob_val = sp.Rational(num_val, den_val)
        ev = parsed.event_name
        steps: list[SolutionStep] = []

        km_given, en_given = kp.prob_given_explanation()
        steps.append(
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=rf"P({ev}) = \frac{{{num_pretty}}}{{{den_pretty}}}",
                explanation_km=km_given,
                explanation_en=en_given,
            )
        )

        # Evaluate n(A)
        num_val_tex = _fmt_rat(num_val)
        if num_pretty == num_val_tex:
            na_line = rf"n({ev}) = {num_val_tex}"
        elif num_sub == num_val_tex or num_sub == num_pretty:
            na_line = rf"n({ev}) = {num_pretty} = {num_val_tex}"
        else:
            na_line = rf"n({ev}) = {num_pretty} = {num_sub} = {num_val_tex}"

        km_na, en_na = kp.prob_combinatorial_count_explanation(is_sample_space=False)
        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=na_line,
                explanation_km=km_na,
                explanation_en=en_na,
            )
        )

        # Evaluate n(\Omega)
        den_val_tex = _fmt_rat(den_val)
        if den_pretty == den_val_tex:
            no_line = rf"n(\Omega) = {den_val_tex}"
        elif den_sub == den_val_tex or den_sub == den_pretty:
            no_line = rf"n(\Omega) = {den_pretty} = {den_val_tex}"
        else:
            no_line = rf"n(\Omega) = {den_pretty} = {den_sub} = {den_val_tex}"

        km_no, en_no = kp.prob_combinatorial_count_explanation(is_sample_space=True)
        steps.append(
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_AND_ALT,
                formal_latex=no_line,
                explanation_km=km_no,
                explanation_en=en_no,
            )
        )

        # Classical formula
        km_f, en_f = kp.prob_classical_formula_explanation()
        steps.append(
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({ev}) = \frac{{n({ev})}}{{n(\Omega)}}",
                explanation_km=km_f,
                explanation_en=en_f,
            )
        )

        # Substitute & reduce
        raw_frac_tex = rf"\frac{{{num_val_tex}}}{{{den_val_tex}}}"
        final_tex = _fmt_rat(prob_val)
        km_simp, en_simp = kp.prob_simplify_fraction_explanation()
        steps.append(
            SolutionStep(
                step_number=5,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({ev}) = {raw_frac_tex}",
                explanation_km=km_simp,
                explanation_en=en_simp,
            )
        )
        if raw_frac_tex != final_tex:
            steps.append(
                SolutionStep(
                    step_number=6,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {final_tex}",
                    explanation_km=km_simp,
                    explanation_en=en_simp,
                )
            )

        return ProbabilityDraft(
            steps=steps,
            kind="combinatorial",
            result_prob=prob_val,
            final_answer_latex=rf"P({ev}) = {final_tex}",
            combinatorial_num_expr=num_uneval,
            combinatorial_den_expr=den_uneval,
        )

    # ---- Sub-types 2 & 3: Complement, Union, Intersection, Conditional, Product, Total, Bayes ----

    def _solve_event_prob(
        self, parsed: ParsedEventProb
    ) -> Optional[ProbabilityDraft | ProbabilityRejection]:
        given_map: dict[tuple, tuple[ProbTerm, sp.Rational]] = {}
        for term, val in parsed.givens:
            key = term.canonical_key()
            if key in given_map and given_map[key][1] != val:
                return ProbabilityRejection(
                    kp.UNSUPPORTED_PROB_INCONSISTENT_KM, kp.UNSUPPORTED_PROB_INCONSISTENT_EN
                )
            given_map[key] = (term, val)

        # Enforce complement consistency: if both P(E) and P(\bar{E}) are given, their sum must equal 1
        for key, (_term, val) in given_map.items():
            if key[0] == "single":
                atom = key[1]
                comp_key = ("single", atom.complement())
                if comp_key in given_map and val + given_map[comp_key][1] != 1:
                    return ProbabilityRejection(
                        kp.UNSUPPORTED_PROB_INCONSISTENT_KM, kp.UNSUPPORTED_PROB_INCONSISTENT_EN
                    )

        q = parsed.query

        # 2a. Complement: P(\bar{A}) from P(A) (or P(A) from P(\bar{A}))
        if q.kind == "single":
            comp_key = ProbTerm("single", q.first.complement()).canonical_key()
            if comp_key in given_map and len(given_map) == 1:
                g_term, p_val = given_map[comp_key]
                return self._build_complement(g_term, p_val, q)

        # 2b. Union: P(A \cup B) from P(A), P(B), P(A \cap B)
        if q.kind == "union" and q.second is not None:
            ka = ProbTerm("single", q.first).canonical_key()
            kb = ProbTerm("single", q.second).canonical_key()
            kinter = ProbTerm("inter", q.first, q.second).canonical_key()
            if ka in given_map and kb in given_map and kinter in given_map:
                return self._build_union(
                    q.first,
                    q.second,
                    given_map[ka][1],
                    given_map[kb][1],
                    given_map[kinter][1],
                )

        # 2c. Intersection from Union OR Product Rule
        if q.kind == "inter" and q.second is not None:
            e1, e2 = q.first, q.second
            ka = ProbTerm("single", e1).canonical_key()
            kb = ProbTerm("single", e2).canonical_key()
            kunion = ProbTerm("union", e1, e2).canonical_key()
            if ka in given_map and kb in given_map and kunion in given_map:
                return self._build_intersection_from_union(
                    e1, e2, given_map[ka][1], given_map[kb][1], given_map[kunion][1]
                )

            # Product rule: P(A \cap B) = P(B) * P(A|B) or P(A) * P(B|A)
            k_a_given_b = ProbTerm("cond", e1, e2).canonical_key()
            if kb in given_map and k_a_given_b in given_map:
                return self._build_product_rule(
                    e1, e2, given_map[kb][1], given_map[k_a_given_b][1], cond_is_second=True
                )
            k_b_given_a = ProbTerm("cond", e2, e1).canonical_key()
            if ka in given_map and k_b_given_a in given_map:
                return self._build_product_rule(
                    e1, e2, given_map[ka][1], given_map[k_b_given_a][1], cond_is_second=False
                )

        # 3a. Conditional: P(A | B) from P(A \cap B) and P(B)
        if q.kind == "cond" and q.second is not None:
            e1, e2 = q.first, q.second
            kinter = ProbTerm("inter", e1, e2).canonical_key()
            kcond = ProbTerm("single", e2).canonical_key()
            if kinter in given_map and kcond in given_map:
                return self._build_conditional(
                    e1, e2, given_map[kinter][1], given_map[kcond][1]
                )

            # 3d. Bayes' Theorem: P(A | B) or P(\bar{A} | B) from P(A), P(B|A), P(B|\bar{A})
            base_a = EventAtom(e1.name, False)
            comp_a = EventAtom(e1.name, True)
            k_base = ProbTerm("single", base_a).canonical_key()
            k_comp = ProbTerm("single", comp_a).canonical_key()
            k_b_given_a = ProbTerm("cond", e2, base_a).canonical_key()
            k_b_given_comp = ProbTerm("cond", e2, comp_a).canonical_key()
            if (k_base in given_map or k_comp in given_map) and (
                k_b_given_a in given_map and k_b_given_comp in given_map
            ):
                p_a = (
                    given_map[k_base][1]
                    if k_base in given_map
                    else sp.Integer(1) - given_map[k_comp][1]
                )
                return self._build_bayes(
                    base_a=base_a,
                    event_b=e2,
                    p_a=p_a,
                    p_b_given_a=given_map[k_b_given_a][1],
                    p_b_given_not_a=given_map[k_b_given_comp][1],
                    target_is_complement=e1.is_complement,
                )

        # 3c. Total Probability: P(B) from P(A), P(B|A), P(B|\bar{A})
        if q.kind == "single":
            event_b = q.first
            # Search candidate partition events A among conditional givens P(B|A)
            candidate_names: list[str] = []
            for term, _val in parsed.givens:
                if term.kind == "cond" and term.first == event_b and term.second is not None:
                    if term.second.name not in candidate_names:
                        candidate_names.append(term.second.name)

            for cand_name in candidate_names:
                base_a = EventAtom(cand_name, False)
                comp_a = EventAtom(cand_name, True)
                k_base = ProbTerm("single", base_a).canonical_key()
                k_comp = ProbTerm("single", comp_a).canonical_key()
                k_b_given_a = ProbTerm("cond", event_b, base_a).canonical_key()
                k_b_given_comp = ProbTerm("cond", event_b, comp_a).canonical_key()
                if (k_base in given_map or k_comp in given_map) and (
                    k_b_given_a in given_map and k_b_given_comp in given_map
                ):
                    p_a = (
                        given_map[k_base][1]
                        if k_base in given_map
                        else sp.Integer(1) - given_map[k_comp][1]
                    )
                    return self._build_total_probability(
                        base_a=base_a,
                        event_b=event_b,
                        p_a=p_a,
                        p_b_given_a=given_map[k_b_given_a][1],
                        p_b_given_not_a=given_map[k_b_given_comp][1],
                    )

        return None

    def _build_complement(
        self, g_term: ProbTerm, p_val: sp.Rational, q_term: ProbTerm
    ) -> ProbabilityDraft:
        res = sp.Rational(1) - p_val
        km_g, en_g = kp.prob_given_explanation()
        km_f, en_f = kp.prob_complement_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=rf"{g_term.to_latex()} = {_fmt_rat(p_val)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"{q_term.to_latex()} = 1 - {g_term.to_latex()}",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{q_term.to_latex()} = 1 - {_fmt_rat(p_val)} = {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="complement",
            result_prob=res,
            final_answer_latex=rf"{q_term.to_latex()} = {_fmt_rat(res)}",
            given_probs={"P(A)": p_val},
        )

    def _build_union(
        self,
        e1: EventAtom,
        e2: EventAtom,
        p_a: sp.Rational,
        p_b: sp.Rational,
        p_inter: sp.Rational,
    ) -> ProbabilityDraft | ProbabilityRejection:
        if p_inter > p_a or p_inter > p_b:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_INCONSISTENT_KM, kp.UNSUPPORTED_PROB_INCONSISTENT_EN
            )
        res = p_a + p_b - p_inter
        if res < 0 or res > 1:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_RANGE_KM, kp.UNSUPPORTED_PROB_RANGE_EN
            )

        a_tex, b_tex = e1.to_latex(), e2.to_latex()
        km_g, en_g = kp.prob_given_explanation()
        km_f, en_f = kp.prob_union_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=(
                    rf"P({a_tex}) = {_fmt_rat(p_a)}, \; "
                    rf"P({b_tex}) = {_fmt_rat(p_b)}, \; "
                    rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(p_inter)}"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({a_tex} \cup {b_tex}) = P({a_tex}) + P({b_tex}) - P({a_tex} \cap {b_tex})",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({a_tex} \cup {b_tex}) = {_fmt_rat(p_a)} + {_fmt_rat(p_b)} - {_fmt_rat(p_inter)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="union",
            result_prob=res,
            final_answer_latex=rf"P({a_tex} \cup {b_tex}) = {_fmt_rat(res)}",
            given_probs={"P(A)": p_a, "P(B)": p_b, "P(A∩B)": p_inter},
        )

    def _build_intersection_from_union(
        self,
        e1: EventAtom,
        e2: EventAtom,
        p_a: sp.Rational,
        p_b: sp.Rational,
        p_union: sp.Rational,
    ) -> ProbabilityDraft | ProbabilityRejection:
        if p_union < p_a or p_union < p_b or p_union > 1:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_INCONSISTENT_KM, kp.UNSUPPORTED_PROB_INCONSISTENT_EN
            )
        res = p_a + p_b - p_union
        if res < 0 or res > 1:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_RANGE_KM, kp.UNSUPPORTED_PROB_RANGE_EN
            )

        a_tex, b_tex = e1.to_latex(), e2.to_latex()
        km_g, en_g = kp.prob_given_explanation()
        km_f, en_f = kp.prob_intersection_from_union_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=(
                    rf"P({a_tex}) = {_fmt_rat(p_a)}, \; "
                    rf"P({b_tex}) = {_fmt_rat(p_b)}, \; "
                    rf"P({a_tex} \cup {b_tex}) = {_fmt_rat(p_union)}"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({a_tex} \cup {b_tex}) = P({a_tex}) + P({b_tex}) - P({a_tex} \cap {b_tex})",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_THEREFORE_STEP,
                formal_latex=rf"P({a_tex} \cap {b_tex}) = P({a_tex}) + P({b_tex}) - P({a_tex} \cup {b_tex})",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(p_a)} + {_fmt_rat(p_b)} - {_fmt_rat(p_union)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=5,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="intersection",
            result_prob=res,
            final_answer_latex=rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(res)}",
            given_probs={"P(A)": p_a, "P(B)": p_b, "P(A∪B)": p_union},
        )

    def _build_conditional(
        self,
        e1: EventAtom,
        e2: EventAtom,
        p_inter: sp.Rational,
        p_cond: sp.Rational,
    ) -> ProbabilityDraft | ProbabilityRejection:
        if p_cond == 0:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_ZERO_DENOM_KM, kp.UNSUPPORTED_PROB_ZERO_DENOM_EN
            )
        if p_inter > p_cond:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_INCONSISTENT_KM, kp.UNSUPPORTED_PROB_INCONSISTENT_EN
            )

        res = sp.Rational(p_inter, p_cond)
        a_tex, b_tex = e1.to_latex(), e2.to_latex()
        km_g, en_g = kp.prob_given_explanation()
        km_c, en_c = kp.prob_conditional_condition_explanation(e2.plain_label)
        km_f, en_f = kp.prob_conditional_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(p_inter)}, \; P({b_tex}) = {_fmt_rat(p_cond)}",
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"P({b_tex}) = {_fmt_rat(p_cond)} > 0",
                explanation_km=km_c,
                explanation_en=en_c,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({a_tex} \mid {b_tex}) = \frac{{P({a_tex} \cap {b_tex})}}{{P({b_tex})}}",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({a_tex} \mid {b_tex}) = \frac{{{_fmt_rat(p_inter)}}}{{{_fmt_rat(p_cond)}}}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=5,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="conditional",
            result_prob=res,
            final_answer_latex=rf"P({a_tex} \mid {b_tex}) = {_fmt_rat(res)}",
            given_probs={"P(A∩B)": p_inter, "P(B)": p_cond},
        )

    def _build_product_rule(
        self,
        e1: EventAtom,
        e2: EventAtom,
        p_base: sp.Rational,
        p_cond: sp.Rational,
        cond_is_second: bool,
    ) -> ProbabilityDraft:
        res = p_base * p_cond
        a_tex, b_tex = e1.to_latex(), e2.to_latex()
        base_tex = b_tex if cond_is_second else a_tex
        target_tex = a_tex if cond_is_second else b_tex

        km_g, en_g = kp.prob_given_explanation()
        km_f, en_f = kp.prob_product_rule_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=(
                    rf"P({base_tex}) = {_fmt_rat(p_base)}, \; "
                    rf"P({target_tex} \mid {base_tex}) = {_fmt_rat(p_cond)}"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({a_tex} \cap {b_tex}) = P({base_tex}) \cdot P({target_tex} \mid {base_tex})",
                explanation_km=km_f,
                explanation_en=en_f,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(p_base)} \cdot {_fmt_rat(p_cond)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="product",
            result_prob=res,
            final_answer_latex=rf"P({a_tex} \cap {b_tex}) = {_fmt_rat(res)}",
            given_probs={"P(B)": p_base, "P(A|B)": p_cond},
        )

    def _build_total_probability(
        self,
        base_a: EventAtom,
        event_b: EventAtom,
        p_a: sp.Rational,
        p_b_given_a: sp.Rational,
        p_b_given_not_a: sp.Rational,
    ) -> ProbabilityDraft:
        p_not_a = sp.Rational(1) - p_a
        t1 = p_a * p_b_given_a
        t2 = p_not_a * p_b_given_not_a
        p_b = t1 + t2

        a_tex = base_a.to_latex()
        na_tex = base_a.complement().to_latex()
        b_tex = event_b.to_latex()

        km_g, en_g = kp.prob_given_explanation()
        km_comp, en_comp = kp.prob_complement_formula_explanation()
        km_tot, en_tot = kp.prob_total_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=(
                    rf"P({a_tex}) = {_fmt_rat(p_a)}, \; "
                    rf"P({b_tex} \mid {a_tex}) = {_fmt_rat(p_b_given_a)}, \; "
                    rf"P({b_tex} \mid {na_tex}) = {_fmt_rat(p_b_given_not_a)}"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({na_tex}) = 1 - P({a_tex}) = 1 - {_fmt_rat(p_a)} = {_fmt_rat(p_not_a)}",
                explanation_km=km_comp,
                explanation_en=en_comp,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({b_tex}) = P({a_tex}) \cdot P({b_tex} \mid {a_tex}) + P({na_tex}) \cdot P({b_tex} \mid {na_tex})",
                explanation_km=km_tot,
                explanation_en=en_tot,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    rf"P({b_tex}) = {_fmt_rat(p_a)} \cdot {_fmt_rat(p_b_given_a)} "
                    rf"+ {_fmt_rat(p_not_a)} \cdot {_fmt_rat(p_b_given_not_a)}"
                ),
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=5,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(t1)} + {_fmt_rat(t2)} = {_fmt_rat(p_b)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="total_probability",
            result_prob=p_b,
            final_answer_latex=rf"P({b_tex}) = {_fmt_rat(p_b)}",
            given_probs={"P(A)": p_a, "P(B|A)": p_b_given_a, "P(B|Ā)": p_b_given_not_a},
        )

    def _build_bayes(
        self,
        base_a: EventAtom,
        event_b: EventAtom,
        p_a: sp.Rational,
        p_b_given_a: sp.Rational,
        p_b_given_not_a: sp.Rational,
        target_is_complement: bool,
    ) -> ProbabilityDraft | ProbabilityRejection:
        p_not_a = sp.Rational(1) - p_a
        t1 = p_a * p_b_given_a
        t2 = p_not_a * p_b_given_not_a
        p_b = t1 + t2
        if p_b == 0:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_ZERO_DENOM_KM, kp.UNSUPPORTED_PROB_ZERO_DENOM_EN
            )

        num = t2 if target_is_complement else t1
        res = sp.Rational(num, p_b)

        a_tex = base_a.to_latex()
        na_tex = base_a.complement().to_latex()
        b_tex = event_b.to_latex()
        target_tex = na_tex if target_is_complement else a_tex
        p_target = p_not_a if target_is_complement else p_a
        p_b_given_target = p_b_given_not_a if target_is_complement else p_b_given_a

        km_g, en_g = kp.prob_given_explanation()
        km_comp, en_comp = kp.prob_complement_formula_explanation()
        km_tot, en_tot = kp.prob_total_formula_explanation()
        km_c, en_c = kp.prob_conditional_condition_explanation(event_b.plain_label)
        km_bayes, en_bayes = kp.prob_bayes_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=(
                    rf"P({a_tex}) = {_fmt_rat(p_a)}, \; "
                    rf"P({b_tex} \mid {a_tex}) = {_fmt_rat(p_b_given_a)}, \; "
                    rf"P({b_tex} \mid {na_tex}) = {_fmt_rat(p_b_given_not_a)}"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({na_tex}) = 1 - P({a_tex}) = 1 - {_fmt_rat(p_a)} = {_fmt_rat(p_not_a)}",
                explanation_km=km_comp,
                explanation_en=en_comp,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=(
                    rf"P({b_tex}) = P({a_tex}) \cdot P({b_tex} \mid {a_tex}) "
                    rf"+ P({na_tex}) \cdot P({b_tex} \mid {na_tex})"
                ),
                explanation_km=km_tot,
                explanation_en=en_tot,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=(
                    rf"= {_fmt_rat(p_a)} \cdot {_fmt_rat(p_b_given_a)} "
                    rf"+ {_fmt_rat(p_not_a)} \cdot {_fmt_rat(p_b_given_not_a)} "
                    rf"= {_fmt_rat(p_b)}"
                ),
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=5,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"P({b_tex}) = {_fmt_rat(p_b)} > 0",
                explanation_km=km_c,
                explanation_en=en_c,
            ),
            SolutionStep(
                step_number=6,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({target_tex} \mid {b_tex}) = \frac{{P({target_tex}) \cdot P({b_tex} \mid {target_tex})}}{{P({b_tex})}}",
                explanation_km=km_bayes,
                explanation_en=en_bayes,
            ),
            SolutionStep(
                step_number=7,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"P({target_tex} \mid {b_tex}) = \frac{{{_fmt_rat(p_target)} \cdot {_fmt_rat(p_b_given_target)}}}{{{_fmt_rat(p_b)}}}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
            SolutionStep(
                step_number=8,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=rf"= {_fmt_rat(res)}",
                explanation_km=km_s,
                explanation_en=en_s,
            ),
        ]
        return ProbabilityDraft(
            steps=steps,
            kind="bayes",
            result_prob=res,
            final_answer_latex=rf"P({target_tex} \mid {b_tex}) = {_fmt_rat(res)}",
            given_probs={"P(A)": p_a, "P(B|A)": p_b_given_a, "P(B|Ā)": p_b_given_not_a},
            bayes_complement_target=target_is_complement,
        )

    # ---- Sub-type 4: Binomial Distribution X ~ B(n, p) ----

    def _solve_binomial(
        self, parsed: ParsedBinomialProb
    ) -> ProbabilityDraft | ProbabilityRejection:
        if not parsed.n_val.is_integer or not parsed.k_val.is_integer:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_KM,
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_EN,
            )
        n = int(parsed.n_val)
        k = int(parsed.k_val)
        p = parsed.p_val
        if n < 1 or n > 30 or p < 0 or p > 1 or k < 0 or k > n:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_KM,
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_EN,
            )

        q = sp.Rational(1) - p
        rv = parsed.rv_name
        op = parsed.op
        op_tex_map = {"=": "=", "<=": r"\le", "<": "<", ">=": r"\ge", ">": ">"}
        query_tex = rf"P({rv} {op_tex_map[op]} {k})"

        km_params, en_params = kp.prob_binomial_params_explanation()
        km_form, en_form = kp.prob_binomial_formula_explanation()
        km_s, en_s = kp.prob_simplify_fraction_explanation()

        step1 = SolutionStep(
            step_number=1,
            formal_khmer_prefix=kp.FORMAL_GIVEN,
            formal_latex=(
                rf"{rv} \sim B\left({n}, {_fmt_rat(p)}\right) "
                rf"\Rightarrow n = {n}, \; p = {_fmt_rat(p)}, \; q = 1 - p = {_fmt_rat(q)}"
            ),
            explanation_km=km_params,
            explanation_en=en_params,
        )

        # Case 4a: Exact point P(X = k)
        if op == "=":
            c_val = sp.binomial(n, k)
            p_pow = p**k
            q_pow = q ** (n - k)
            res = sp.Rational(c_val) * p_pow * q_pow
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"P({rv} = k) = C_n^k p^k (1 - p)^{{n - k}}",
                    explanation_km=km_form,
                    explanation_en=en_form,
                ),
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=(
                        rf"P({rv} = {k}) = C_{{{n}}}^{{{k}}} "
                        rf"{_fmt_pow_base(p)}^{{{k}}} {_fmt_pow_base(q)}^{{{n - k}}}"
                    ),
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=(
                        rf"= {_fmt_rat(c_val)} \cdot {_fmt_rat(p_pow)} \cdot {_fmt_rat(q_pow)} "
                        rf"= {_fmt_rat(res)}"
                    ),
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = {_fmt_rat(res)}",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        # Case 4b: At-least-one MoEYS complement shortcut P(X >= 1) or P(X > 0)
        if (op == ">=" and k == 1) or (op == ">" and k == 0):
            q_pow = q**n
            res = sp.Rational(1) - q_pow
            km_alo, en_alo = kp.prob_binomial_at_least_one_explanation()
            formula_tex = (
                rf"P({rv} \ge 1) = 1 - P({rv} = 0) = 1 - (1 - p)^n"
                if op == ">="
                else rf"P({rv} > 0) = P({rv} \ge 1) = 1 - P({rv} = 0) = 1 - (1 - p)^n"
            )
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=formula_tex,
                    explanation_km=km_alo,
                    explanation_en=en_alo,
                ),
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"{query_tex} = 1 - {_fmt_pow_base(q)}^{{{n}}}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= 1 - {_fmt_rat(q_pow)} = {_fmt_rat(res)}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = {_fmt_rat(res)}",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        # Trivial boundary cases: P(X < 0) = 0, P(X > n) = 0, P(X >= 0) = 1
        if op == "<" and k == 0:
            res = sp.Rational(0)
            km_cum, en_cum = kp.prob_binomial_cumulative_explanation()
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"{rv} \in \{{0, 1, \dots, {n}\}} \Rightarrow P({rv} < 0) = 0",
                    explanation_km=km_cum,
                    explanation_en=en_cum,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = 0",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        if op == ">" and k == n:
            res = sp.Rational(0)
            km_cum, en_cum = kp.prob_binomial_cumulative_explanation()
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"{rv} \in \{{0, 1, \dots, {n}\}} \Rightarrow P({rv} > {n}) = 0",
                    explanation_km=km_cum,
                    explanation_en=en_cum,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = 0",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        if op == ">=" and k == 0:
            res = sp.Rational(1)
            km_cum, en_cum = kp.prob_binomial_cumulative_explanation()
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"{rv} \in \{{0, 1, \dots, {n}\}} \Rightarrow P({rv} \ge 0) = 1",
                    explanation_km=km_cum,
                    explanation_en=en_cum,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = 1",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        if op == "<=" and k == n:
            res = sp.Rational(1)
            km_cum, en_cum = kp.prob_binomial_cumulative_explanation()
            steps = [
                step1,
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_SINCE,
                    formal_latex=rf"{rv} \in \{{0, 1, \dots, {n}\}} \Rightarrow P({rv} \le {n}) = 1",
                    explanation_km=km_cum,
                    explanation_en=en_cum,
                ),
            ]
            return ProbabilityDraft(
                steps=steps,
                kind="binomial",
                result_prob=res,
                final_answer_latex=rf"{query_tex} = 1",
                binomial_n=n,
                binomial_p=p,
                binomial_op=op,
                binomial_k=k,
            )

        # Case 4c: Small cumulative sums (lower tail <= / <, upper tail >= / >)
        if op == "<=":
            j_list = list(range(0, k + 1))
            rewrite_prefix = ""
        elif op == "<":
            j_list = list(range(0, k))
            rewrite_prefix = rf"P({rv} \le {k - 1}) = "
        elif op == ">=":
            j_list = list(range(k, n + 1))
            rewrite_prefix = ""
        else:  # op == ">"
            j_list = list(range(k + 1, n + 1))
            rewrite_prefix = rf"P({rv} \ge {k + 1}) = "

        if len(j_list) > 10:
            return ProbabilityRejection(
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_KM,
                kp.UNSUPPORTED_PROB_BINOMIAL_DOMAIN_EN,
            )

        term_sym_parts = [rf"P({rv} = {j})" for j in j_list]
        term_vals = [
            sp.Rational(sp.binomial(n, j)) * (p**j) * (q ** (n - j)) for j in j_list
        ]
        total = sp.Rational(sum(term_vals, sp.Integer(0)))

        km_cum, en_cum = kp.prob_binomial_cumulative_explanation()
        steps = [
            step1,
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"P({rv} = j) = C_n^j p^j (1 - p)^{{n - j}}",
                explanation_km=km_form,
                explanation_en=en_form,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{query_tex} = {rewrite_prefix}" + " + ".join(term_sym_parts),
                explanation_km=km_cum,
                explanation_en=en_cum,
            ),
        ]

        # If small enough (<= 4 terms), show explicit C_n^j p^j q^(n-j) expansion
        if len(j_list) <= 4:
            expanded_parts = [
                rf"C_{{{n}}}^{{{j}}}{_fmt_pow_base(p)}^{{{j}}}{_fmt_pow_base(q)}^{{{n - j}}}"
                for j in j_list
            ]
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex="= " + " + ".join(expanded_parts),
                    explanation_km=km_s,
                    explanation_en=en_s,
                )
            )

        val_sum_tex = " + ".join(_fmt_rat(v) for v in term_vals)
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                is_continuation=True,
                formal_latex=(
                    rf"= {val_sum_tex} = {_fmt_rat(total)}"
                    if len(term_vals) > 1
                    else rf"= {_fmt_rat(total)}"
                ),
                explanation_km=km_s,
                explanation_en=en_s,
            )
        )

        return ProbabilityDraft(
            steps=steps,
            kind="binomial",
            result_prob=total,
            final_answer_latex=rf"{query_tex} = {_fmt_rat(total)}",
            binomial_n=n,
            binomial_p=p,
            binomial_op=op,
            binomial_k=k,
        )
