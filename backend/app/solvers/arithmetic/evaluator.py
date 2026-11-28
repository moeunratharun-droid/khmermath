"""
Arithmetic & Numeric Expression Solver (Topic #3 — PEMDAS) — KhmerMath

Handles basic operations (+, -, ×, ÷), decimals (exact Rational arithmetic),
negative numbers, parentheses, exponents, square roots, and fractions, showing
explicit PEMDAS order-of-operations steps verified by SymPy:
  1. Parentheses
  2. Powers & Roots
  3. Multiply & Divide
  4. Add & Subtract (including common denominators for fractions)

Division by zero returns a clean Khmer/English math message without crashing.
"""

from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Optional
import sympy as sp

from app.core.models import SolutionStep, SolveResponse
from app.core.parser import _extract_braced_group, _preprocess_latex
from app.core.verifier import verify_arithmetic_solution
from app.solvers.base import ArithmeticDraft, ArithmeticDraftStep, BaseSolver
from app.templates import khmer_phrases as kp


# ---------------------------------------------------------------------------
# Lightweight Expression AST for Explicit PEMDAS Stepping
# ---------------------------------------------------------------------------

class _Node:
    def to_sympy(self) -> sp.Expr:
        raise NotImplementedError

    def to_latex(self) -> str:
        raise NotImplementedError


@dataclass
class _Val(_Node):
    value: sp.Expr
    raw_latex: Optional[str] = None

    def to_sympy(self) -> sp.Expr:
        return self.value

    def to_latex(self) -> str:
        return self.raw_latex if self.raw_latex is not None else sp.latex(self.value)


@dataclass
class _Paren(_Node):
    inner: _Node

    def to_sympy(self) -> sp.Expr:
        return self.inner.to_sympy()

    def to_latex(self) -> str:
        return f"\\left({self.inner.to_latex()}\\right)"


@dataclass
class _UnaryNeg(_Node):
    operand: _Node

    def to_sympy(self) -> sp.Expr:
        return -self.operand.to_sympy()

    def to_latex(self) -> str:
        inner_tex = self.operand.to_latex()
        if isinstance(self.operand, _BinOp) and self.operand.op in ("+", "-"):
            return f"-\\left({inner_tex}\\right)"
        return f"-{inner_tex}"


@dataclass
class _Sqrt(_Node):
    radicand: _Node

    def to_sympy(self) -> sp.Expr:
        return sp.sqrt(self.radicand.to_sympy())

    def to_latex(self) -> str:
        return f"\\sqrt{{{self.radicand.to_latex()}}}"


@dataclass
class _Frac(_Node):
    num: _Node
    den: _Node

    def to_sympy(self) -> sp.Expr:
        den_val = sp.simplify(self.den.to_sympy())
        if den_val == 0:
            raise ZeroDivisionError("Division by zero")
        return self.num.to_sympy() / den_val

    def to_latex(self) -> str:
        return f"\\frac{{{self.num.to_latex()}}}{{{self.den.to_latex()}}}"


@dataclass
class _BinOp(_Node):
    op: str  # "+", "-", "*", "/", "^"
    left: _Node
    right: _Node

    def to_sympy(self) -> sp.Expr:
        lv = self.left.to_sympy()
        rv = self.right.to_sympy()
        if self.op == "+":
            return lv + rv
        if self.op == "-":
            return lv - rv
        if self.op == "*":
            return lv * rv
        if self.op == "/":
            if sp.simplify(rv) == 0:
                raise ZeroDivisionError("Division by zero")
            return lv / rv
        if self.op == "^":
            return lv**rv
        raise ValueError(f"Unknown op {self.op}")

    def to_latex(self) -> str:
        lt = self.left.to_latex()
        rt = self.right.to_latex()
        if self.op == "+":
            return f"{lt} + {rt}"
        if self.op == "-":
            return f"{lt} - {rt}"
        if self.op == "*":
            return f"{lt} \\times {rt}"
        if self.op == "/":
            return f"{lt} \\div {rt}"
        if self.op == "^":
            if isinstance(self.left, (_BinOp, _UnaryNeg, _Frac)):
                lt = f"\\left({lt}\\right)"
            return f"{lt}^{{{rt}}}"
        raise ValueError(f"Unknown op {self.op}")


# ---------------------------------------------------------------------------
# Recursive-Descent Parser for Numeric LaTeX Expressions
# ---------------------------------------------------------------------------

class _ArithParser:
    """Parses normalized numeric LaTeX into a `_Node` tree with exact `sp.Rational`."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def _skip_ws(self) -> None:
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1

    def parse(self) -> _Node:
        node = self._parse_add_sub()
        self._skip_ws()
        if self.pos != len(self.text):
            raise ValueError(f"Unexpected trailing token at {self.pos}")
        return node

    def _parse_add_sub(self) -> _Node:
        node = self._parse_mul_div()
        while True:
            self._skip_ws()
            if self.pos < len(self.text) and self.text[self.pos] in ("+", "-"):
                op = self.text[self.pos]
                self.pos += 1
                right = self._parse_mul_div()
                node = _BinOp(op, node, right)
            else:
                break
        return node

    def _parse_mul_div(self) -> _Node:
        node = self._parse_unary()
        while True:
            self._skip_ws()
            if self.pos < len(self.text) and self.text[self.pos] in ("*", "/"):
                op = self.text[self.pos]
                self.pos += 1
                right = self._parse_unary()
                node = _BinOp(op, node, right)
            elif self.pos < len(self.text) and (
                self.text[self.pos] == "(" or self.text.startswith(r"\sqrt", self.pos)
            ):
                # Implicit multiplication like `2(3 + 4)` or `2\sqrt{9}`
                right = self._parse_unary()
                node = _BinOp("*", node, right)
            else:
                break
        return node

    def _parse_unary(self) -> _Node:
        self._skip_ws()
        if self.pos < len(self.text) and self.text[self.pos] == "-":
            self.pos += 1
            return _UnaryNeg(self._parse_unary())
        if self.pos < len(self.text) and self.text[self.pos] == "+":
            self.pos += 1
            return self._parse_unary()
        return self._parse_power()

    def _parse_power(self) -> _Node:
        base = self._parse_atom()
        self._skip_ws()
        if self.pos < len(self.text) and self.text[self.pos] == "^":
            self.pos += 1
            self._skip_ws()
            if self.pos < len(self.text) and self.text[self.pos] == "{":
                inner, next_pos = _extract_braced_group(self.text, self.pos)
                self.pos = next_pos
                exp_node = _ArithParser(inner).parse()
            else:
                exp_node = self._parse_unary()
            return _BinOp("^", base, exp_node)
        return base

    def _parse_atom(self) -> _Node:
        self._skip_ws()
        if self.pos >= len(self.text):
            raise ValueError("Unexpected end of expression")

        # Parentheses (...)
        if self.text[self.pos] == "(":
            self.pos += 1
            inner = self._parse_add_sub()
            self._skip_ws()
            if self.pos >= len(self.text) or self.text[self.pos] != ")":
                raise ValueError("Unmatched '('")
            self.pos += 1
            return _Paren(inner)

        # Braced group {...}
        if self.text[self.pos] == "{":
            inner, next_pos = _extract_braced_group(self.text, self.pos)
            self.pos = next_pos
            return _ArithParser(inner).parse()

        # Fraction \frac{num}{den}
        if self.text.startswith(r"\frac", self.pos):
            self.pos += len(r"\frac")
            self._skip_ws()
            if self.pos >= len(self.text) or self.text[self.pos] != "{":
                raise ValueError("Malformed \\frac numerator")
            num_str, self.pos = _extract_braced_group(self.text, self.pos)
            self._skip_ws()
            if self.pos >= len(self.text) or self.text[self.pos] != "{":
                raise ValueError("Malformed \\frac denominator")
            den_str, self.pos = _extract_braced_group(self.text, self.pos)
            return _Frac(_ArithParser(num_str).parse(), _ArithParser(den_str).parse())

        # Square root \sqrt{inner}
        if self.text.startswith(r"\sqrt", self.pos):
            self.pos += len(r"\sqrt")
            self._skip_ws()
            if self.pos >= len(self.text) or self.text[self.pos] != "{":
                raise ValueError("Malformed \\sqrt")
            inner_str, self.pos = _extract_braced_group(self.text, self.pos)
            return _Sqrt(_ArithParser(inner_str).parse())

        # Numeric literal (integer or decimal -> exact Rational)
        num_match = re.match(r"\d+(?:\.\d+)?", self.text[self.pos :])
        if num_match:
            raw_num = num_match.group(0)
            self.pos += len(raw_num)
            if "." in raw_num:
                val = sp.Rational(raw_num)
            else:
                val = sp.Integer(int(raw_num))
            return _Val(val, raw_latex=raw_num)

        raise ValueError(f"Unsupported token at: {self.text[self.pos:]}")


# ---------------------------------------------------------------------------
# PEMDAS Transformation Passes
# ---------------------------------------------------------------------------

def _eval_parentheses(node: _Node) -> tuple[_Node, bool]:
    """Evaluate every `_Paren` sub-expression that contains an operation."""
    if isinstance(node, _Paren):
        if isinstance(node.inner, _Val):
            return node.inner, False
        val = sp.simplify(node.inner.to_sympy())
        return _Val(val), True
    if isinstance(node, _UnaryNeg):
        inner, ch = _eval_parentheses(node.operand)
        return _UnaryNeg(inner), ch
    if isinstance(node, _Sqrt):
        inner, ch = _eval_parentheses(node.radicand)
        return _Sqrt(inner), ch
    if isinstance(node, _Frac):
        n, cn = _eval_parentheses(node.num)
        d, cd = _eval_parentheses(node.den)
        return _Frac(n, d), (cn or cd)
    if isinstance(node, _BinOp):
        l, cl = _eval_parentheses(node.left)
        r, cr = _eval_parentheses(node.right)
        return _BinOp(node.op, l, r), (cl or cr)
    return node, False


def _eval_powers_roots(node: _Node) -> tuple[_Node, bool]:
    """Evaluate all powers (`^`) and square roots (`\\sqrt`)."""
    if isinstance(node, _Sqrt):
        val = sp.simplify(node.to_sympy())
        return _Val(val), True
    if isinstance(node, _BinOp) and node.op == "^":
        val = sp.simplify(node.to_sympy())
        return _Val(val), True
    if isinstance(node, _UnaryNeg):
        inner, ch = _eval_powers_roots(node.operand)
        return _UnaryNeg(inner), ch
    if isinstance(node, _Frac):
        n, cn = _eval_powers_roots(node.num)
        d, cd = _eval_powers_roots(node.den)
        return _Frac(n, d), (cn or cd)
    if isinstance(node, _BinOp):
        l, cl = _eval_powers_roots(node.left)
        r, cr = _eval_powers_roots(node.right)
        return _BinOp(node.op, l, r), (cl or cr)
    return node, False


def _eval_mul_div(node: _Node) -> tuple[_Node, bool]:
    """Evaluate `*` and `/` operations before `+` and `-`."""
    if isinstance(node, _BinOp) and node.op in ("*", "/"):
        val = sp.simplify(node.to_sympy())
        return _Val(val), True
    if isinstance(node, _UnaryNeg):
        inner, ch = _eval_mul_div(node.operand)
        return _UnaryNeg(inner), ch
    if isinstance(node, _Frac):
        # Simplify numerator/denominator if they contain operations
        if isinstance(node.num, _Val) and isinstance(node.den, _Val):
            return node, False
        val = sp.simplify(node.to_sympy())
        return _Val(val), True
    if isinstance(node, _BinOp):
        l, cl = _eval_mul_div(node.left)
        r, cr = _eval_mul_div(node.right)
        return _BinOp(node.op, l, r), (cl or cr)
    return node, False


def _is_terminating_decimal(r: sp.Rational) -> bool:
    """Return True if rational `p/q` (in lowest terms) has a terminating decimal."""
    q = abs(int(r.q))
    while q % 2 == 0:
        q //= 2
    while q % 5 == 0:
        q //= 5
    return q == 1


def _format_final_numeric(val: sp.Expr) -> str:
    """
    Format exact numeric result cleanly:
      - Integer -> `48`
      - Terminating non-integer Rational -> `\\frac{7}{2} = 3.5`
      - Repeating Rational -> `\\frac{5}{6} \\approx 0.8333`
      - Irrational -> `5 \\sqrt{2} \\approx 7.0711`
    """
    exact_tex = sp.latex(val)
    if val.is_Integer:
        return exact_tex

    if isinstance(val, sp.Rational):
        if _is_terminating_decimal(val):
            dec_str = f"{Decimal(int(val.p)) / Decimal(int(val.q)):f}".rstrip("0").rstrip(".")
            return f"{exact_tex} = {dec_str}"
        approx = f"{float(val.evalf()):.4f}".rstrip("0").rstrip(".")
        return f"{exact_tex} \\approx {approx}"

    try:
        approx = f"{float(val.evalf()):.4f}".rstrip("0").rstrip(".")
        return f"{exact_tex} \\approx {approx}"
    except Exception:
        return exact_tex


def _is_simple_fraction_add_sub(node: _Node) -> Optional[tuple[sp.Rational, str, sp.Rational]]:
    """Detect `frac1 ± frac2` so we can show an explicit common-denominator step."""
    if not (isinstance(node, _BinOp) and node.op in ("+", "-")):
        return None
    if not (isinstance(node.left, _Frac) or isinstance(node.right, _Frac)):
        return None
    try:
        lv = sp.simplify(node.left.to_sympy())
        rv = sp.simplify(node.right.to_sympy())
    except Exception:
        return None
    if isinstance(lv, sp.Rational) and isinstance(rv, sp.Rational) and (lv.q != 1 or rv.q != 1):
        return lv, node.op, rv
    return None


# ---------------------------------------------------------------------------
# ArithmeticSolver (BaseSolver Plugin)
# ---------------------------------------------------------------------------

class ArithmeticSolver(BaseSolver):
    """Domain plugin for Topic #3: Arithmetic & Numeric Expressions (PEMDAS)."""

    domain = "arithmetic"

    def can_solve(self, latex: str) -> bool:
        cleaned = _preprocess_latex(latex)
        if not cleaned:
            return False
        # Exclude calculus, equations, inequalities, and alphabetic variables
        if re.search(r"\\(lim|int|sum|prod|sin|cos|tan|cot|ln|log)(?![a-zA-Z])", cleaned):
            return False
        if any(ch in cleaned for ch in ("=", "'", "<", ">")):
            return False
        # Strip valid LaTeX commands (\frac, \sqrt) before checking for variables
        stripped = cleaned.replace(r"\frac", "").replace(r"\sqrt", "")
        if re.search(r"[a-zA-Z]", stripped):
            return False
        try:
            _ArithParser(cleaned).parse()
            return True
        except Exception:
            return False

    def solve(self, latex: str) -> SolveResponse:
        cleaned = _preprocess_latex(latex)
        try:
            ast_root = _ArithParser(cleaned).parse()
        except Exception:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
            )

        # Evaluate exact SymPy value, catching division by zero cleanly
        try:
            orig_sympy = ast_root.to_sympy()
            exact_val = sp.simplify(orig_sympy)
            if exact_val.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                raise ZeroDivisionError("Division by zero")
        except ZeroDivisionError:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.ARITHMETIC_DIV_BY_ZERO_KM,
                unsupported_reason_en=kp.ARITHMETIC_DIV_BY_ZERO_EN,
            )
        except Exception:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
            )

        if exact_val.has(sp.I) or exact_val.is_finite is not True:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
            )

        draft = self._build_pemdas_draft(ast_root, orig_sympy, exact_val)
        if verify_arithmetic_solution(draft):
            return SolveResponse(
                status="solved",
                domain=self.domain,
                problem_latex=latex,
                steps=[item.step for item in draft.steps],
                final_answer_latex=draft.final_answer_latex,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
            unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
        )

    def _build_pemdas_draft(
        self, ast_root: _Node, orig_sympy: sp.Expr, exact_val: sp.Expr
    ) -> ArithmeticDraft:
        orig_tex = ast_root.to_latex()
        final_tex = _format_final_numeric(exact_val)
        steps: list[ArithmeticDraftStep] = []
        step_num = 1

        # Step 1: State expression
        km1, en1 = kp.arithmetic_state_expr_explanation()
        steps.append(
            ArithmeticDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=orig_tex,
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=orig_sympy,
            )
        )
        step_num += 1

        current = ast_root
        last_latex = orig_tex

        def _push_if_changed(next_node: _Node, km: str, en: str) -> None:
            nonlocal current, step_num, last_latex
            next_tex = next_node.to_latex()
            if next_tex != last_latex and next_tex != sp.latex(exact_val):
                steps.append(
                    ArithmeticDraftStep(
                        step=SolutionStep(
                            step_number=step_num,
                            formal_khmer_prefix="",
                            formal_latex=f"= {next_tex}",
                            explanation_km=km,
                            explanation_en=en,
                        ),
                        sympy_expr=next_node.to_sympy(),
                    )
                )
                step_num += 1
                last_latex = next_tex
            current = next_node

        # Pass 1: Parentheses
        after_paren, changed_p = _eval_parentheses(current)
        if changed_p:
            km, en = kp.arithmetic_parentheses_explanation()
            _push_if_changed(after_paren, km, en)

        # Pass 2: Powers & Square Roots
        after_pow, changed_pow = _eval_powers_roots(current)
        if changed_pow:
            km, en = kp.arithmetic_powers_roots_explanation()
            _push_if_changed(after_pow, km, en)

        # Pass 3: Multiply & Divide (only show intermediate step if outer op is +/-)
        if isinstance(current, _BinOp) and current.op in ("+", "-"):
            after_md, changed_md = _eval_mul_div(current)
            if changed_md:
                km, en = kp.arithmetic_mul_div_explanation()
                _push_if_changed(after_md, km, en)

        # Pass 4: Fraction common denominator step (e.g. 1/2 + 1/3 -> (3 + 2)/6)
        frac_pair = _is_simple_fraction_add_sub(current)
        if frac_pair is not None:
            lv, op, rv = frac_pair
            lcm_den = int(sp.ilcm(int(lv.q), int(rv.q)))
            n1 = int(lv.p) * (lcm_den // int(lv.q))
            n2 = int(rv.p) * (lcm_den // int(rv.q))
            km_f, en_f = kp.arithmetic_fraction_common_den_explanation()
            steps.append(
                ArithmeticDraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        formal_latex=f"= \\frac{{{n1} {op} {n2}}}{{{lcm_den}}}",
                        explanation_km=km_f,
                        explanation_en=en_f,
                    ),
                    sympy_expr=exact_val,
                )
            )
            step_num += 1

        # Final Step: Exact (and decimal if non-integer)
        km_fin, en_fin = (
            kp.arithmetic_direct_eval_explanation()
            if len(steps) == 1
            else kp.arithmetic_add_sub_explanation()
        )
        steps.append(
            ArithmeticDraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_fin,
                    explanation_en=en_fin,
                ),
                sympy_expr=exact_val,
            )
        )

        return ArithmeticDraft(
            steps=steps,
            original_sympy_expr=orig_sympy,
            final_sympy_expr=exact_val,
            final_answer_latex=f"{orig_tex} = {final_tex}",
        )
