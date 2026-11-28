"""
MoEYS Grades 8–12 Inequalities Solver (Topic #6) — KhmerMath

Supports:
  1. Linear Inequalities: `ax + b ≶ c` (explicitly noting sign flip when dividing by a < 0).
  2. Quadratic Inequalities: `ax^2 + bx + c ≶ 0` (move to LHS, roots via Δ,
     MoEYS sign rule: `ក្រៅឫសសញ្ញាដូច a, ក្នុងឫសសញ្ញាផ្ទុយ a`, handles Δ = 0 & Δ < 0).
  3. Rational Inequalities: `P(x)/Q(x) ≶ 0` (states `Q(x) ≠ 0`, finds numerator &
     denominator critical points, builds exact sign intervals excluding poles).

Always outputs standard interval notation (`x ∈ (-∞, -2) ∪ (1, +∞)`, `x ∈ [2, 3]`,
`x ∈ ℝ`, `x ∈ ∅`) verified against `sympy.solveset(..., S.Reals)`.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedInequality
from app.solvers.base import InequalityDraft
from app.templates import khmer_phrases as kp


_OP_LATEX = {
    "<": "<",
    "<=": r"\le",
    ">": ">",
    ">=": r"\ge",
}

_OP_FLIP = {
    "<": ">",
    "<=": ">=",
    ">": "<",
    ">=": "<=",
}


def _bound_tex(val: sp.Expr) -> str:
    if val is sp.oo:
        return r"+\infty"
    if val == -sp.oo:
        return r"-\infty"
    return sp.latex(val)


def _interval_to_latex(iv: sp.Interval) -> str:
    lb = "(" if iv.left_open else "["
    rb = ")" if iv.right_open else "]"
    return f"{lb}{_bound_tex(iv.start)},\\; {_bound_tex(iv.end)}{rb}"


def set_to_interval_latex(sol_set: sp.Set, var_tex: str) -> str:
    """Render any SymPy real `Set` cleanly in MoEYS interval notation."""
    if sol_set is sp.S.Reals:
        return f"{var_tex} \\in \\mathbb{{R}}"
    if sol_set is sp.S.EmptySet:
        return f"{var_tex} \\in \\emptyset"
    if isinstance(sol_set, sp.Interval):
        return f"{var_tex} \\in {_interval_to_latex(sol_set)}"
    if isinstance(sol_set, sp.FiniteSet):
        elems = ",\\; ".join(sp.latex(e) for e in sorted(sol_set, key=lambda v: float(v.evalf())))
        return f"{var_tex} \\in \\left\\{{{elems}\\right\\}}"
    if isinstance(sol_set, sp.Union):
        parts: list[tuple[float, str]] = []
        for arg in sol_set.args:
            if isinstance(arg, sp.Interval):
                key = float("-inf") if arg.start == -sp.oo else float(arg.start.evalf())
                parts.append((key, _interval_to_latex(arg)))
            elif isinstance(arg, sp.FiniteSet):
                for elem in arg:
                    parts.append((float(elem.evalf()), f"\\left\\{{{sp.latex(elem)}\\right\\}}"))
        parts.sort(key=lambda item: item[0])
        joined = r" \cup ".join(p[1] for p in parts)
        return f"{var_tex} \\in {joined}"
    return f"{var_tex} \\in {sp.latex(sol_set)}"


def _satisfies_op(val: sp.Expr, op: str) -> bool:
    if op == "<":
        return bool(val < 0)
    if op == "<=":
        return bool(val <= 0)
    if op == ">":
        return bool(val > 0)
    if op == ">=":
        return bool(val >= 0)
    return False


class InequalitySolver:
    """Solves linear, quadratic, and rational polynomial inequalities."""

    def try_solve(self, parsed: ParsedInequality) -> Optional[InequalityDraft]:
        x = parsed.var
        diff_expr = sp.together(parsed.lhs - parsed.rhs)
        num, den = sp.fraction(diff_expr)

        # Ensure numerator and denominator are polynomials in x
        try:
            num_poly = sp.Poly(sp.expand(num), x)
            den_poly = sp.Poly(sp.expand(den), x)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        # Check all coefficients are real finite numbers
        for coeff in num_poly.all_coeffs() + den_poly.all_coeffs():
            if coeff.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or coeff.is_finite is not True:
                return None

        if den_poly.degree() >= 1:
            return self._solve_rational(parsed, num_poly, den_poly)

        deg = num_poly.degree()
        if deg <= 1:
            return self._solve_linear(parsed, num_poly)
        if deg == 2:
            return self._solve_quadratic(parsed, num_poly)
        return None

    # ------------------------------------------------------------------
    # 1. Linear Inequalities: ax + b ≶ 0
    # ------------------------------------------------------------------

    def _solve_linear(
        self, parsed: ParsedInequality, poly: sp.Poly
    ) -> InequalityDraft:
        x = parsed.var
        var_tex = sp.latex(x)
        op_tex = _OP_LATEX[parsed.op]

        coeffs = poly.all_coeffs()
        if poly.degree() == 0:
            a, b = sp.Integer(0), sp.simplify(coeffs[0])
        else:
            a, b = sp.simplify(coeffs[0]), sp.simplify(coeffs[1])

        rhs_const = sp.simplify(-b)
        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="",
                formal_latex=f"{sp.latex(parsed.lhs)} {op_tex} {sp.latex(parsed.rhs)}",
                explanation_km="សរសេរវិសមីការដឺក្រេទី ១ ដែលគេឱ្យ។",
                explanation_en="Write the given linear inequality.",
            )
        ]

        if a == 0:
            sol_set = sp.S.Reals if _satisfies_op(b, parsed.op) else sp.S.EmptySet
            ans_tex = set_to_interval_latex(sol_set, var_tex)
            km_i, en_i = kp.ineq_interval_answer_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {sp.latex(b)} {op_tex} 0 \\Rightarrow {ans_tex}",
                    explanation_km=km_i,
                    explanation_en=en_i,
                )
            )
            return InequalityDraft(steps=steps, solution_set=sol_set, final_answer_latex=ans_tex)

        flipped = bool(a < 0)
        final_op = _OP_FLIP[parsed.op] if flipped else parsed.op
        final_op_tex = _OP_LATEX[final_op]
        bound = sp.simplify(rhs_const / a)

        km_iso, en_iso = kp.ineq_linear_isolate_explanation(flipped=flipped)
        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=f"\\Leftrightarrow {sp.latex(a * x)} {op_tex} {sp.latex(rhs_const)}",
                explanation_km=km_iso,
                explanation_en=en_iso,
            )
        )
        steps.append(
            SolutionStep(
                step_number=3,
                formal_khmer_prefix="",
                formal_latex=f"\\Leftrightarrow {var_tex} {final_op_tex} {sp.latex(bound)}",
                explanation_km=km_iso,
                explanation_en=en_iso,
            )
        )

        if final_op == "<":
            sol_set = sp.Interval.open(-sp.oo, bound)
        elif final_op == "<=":
            sol_set = sp.Interval.Lopen(-sp.oo, bound)
        elif final_op == ">":
            sol_set = sp.Interval.open(bound, sp.oo)
        else:
            sol_set = sp.Interval.Ropen(bound, sp.oo)

        ans_tex = set_to_interval_latex(sol_set, var_tex)
        km_iv, en_iv = kp.ineq_interval_answer_explanation()
        steps.append(
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=km_iv,
                explanation_en=en_iv,
            )
        )
        return InequalityDraft(steps=steps, solution_set=sol_set, final_answer_latex=ans_tex)

    # ------------------------------------------------------------------
    # 2. Quadratic Inequalities: ax² + bx + c ≶ 0
    # ------------------------------------------------------------------

    def _solve_quadratic(
        self, parsed: ParsedInequality, poly: sp.Poly
    ) -> InequalityDraft:
        x = parsed.var
        var_tex = sp.latex(x)
        op = parsed.op
        op_tex = _OP_LATEX[op]

        a, b, c = [sp.simplify(k) for k in poly.all_coeffs()]
        std_expr = sp.expand(a * x**2 + b * x + c)
        delta = sp.simplify(b**2 - 4 * a * c)
        strict = op in ("<", ">")
        want_positive = op in (">", ">=")
        same_as_a = (want_positive and bool(a > 0)) or ((not want_positive) and bool(a < 0))

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="",
                formal_latex=f"{sp.latex(parsed.lhs)} {op_tex} {sp.latex(parsed.rhs)}",
                explanation_km="សរសេរវិសមីការដឺក្រេទី ២ ដែលគេឱ្យ។",
                explanation_en="Write the given quadratic inequality.",
            )
        ]

        if sp.simplify(parsed.rhs) != 0:
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {sp.latex(std_expr)} {op_tex} 0",
                    explanation_km="ប្ដូរអង្គទាំងអស់ទៅខាងឆ្វេង ដើម្បីឱ្យមានរាង ax² + bx + c ≶ 0។",
                    explanation_en="Move all terms to the LHS to get standard form ax² + bx + c ≶ 0.",
                )
            )

        km_d, en_d = kp.quadratic_delta_explanation(sp.latex(delta))
        km_rule, en_rule = kp.ineq_quadratic_sign_rule_explanation()
        km_iv, en_iv = kp.ineq_interval_answer_explanation()

        if delta > 0:
            sq = sp.simplify(sp.sqrt(delta))
            r1 = sp.simplify((-b - sq) / (2 * a))
            r2 = sp.simplify((-b + sq) / (2 * a))
            if bool(r1 > r2):
                r1, r2 = r2, r1

            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = {sp.latex(delta)} > 0 \\Rightarrow {var_tex}_1 = {sp.latex(r1)},\\; {var_tex}_2 = {sp.latex(r2)}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )

            if same_as_a:
                if strict:
                    sol_set: sp.Set = sp.Union(
                        sp.Interval.open(-sp.oo, r1), sp.Interval.open(r2, sp.oo)
                    )
                else:
                    sol_set = sp.Union(
                        sp.Interval.Lopen(-sp.oo, r1), sp.Interval.Ropen(r2, sp.oo)
                    )
            else:
                sol_set = sp.Interval.open(r1, r2) if strict else sp.Interval(r1, r2)

            ans_tex = set_to_interval_latex(sol_set, var_tex)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=km_rule,
                    explanation_en=en_rule,
                )
            )
            return InequalityDraft(steps=steps, solution_set=sol_set, final_answer_latex=ans_tex)

        if delta == 0:
            r0 = sp.simplify(-b / (2 * a))
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = 0 \\Rightarrow {var_tex}_0 = {sp.latex(r0)}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )
            if same_as_a:
                sol_set = (
                    sp.Union(sp.Interval.open(-sp.oo, r0), sp.Interval.open(r0, sp.oo))
                    if strict
                    else sp.S.Reals
                )
            else:
                sol_set = sp.S.EmptySet if strict else sp.FiniteSet(r0)

            ans_tex = set_to_interval_latex(sol_set, var_tex)
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=km_rule,
                    explanation_en=en_rule,
                )
            )
            return InequalityDraft(steps=steps, solution_set=sol_set, final_answer_latex=ans_tex)

        # delta < 0: expression always has the same sign as a
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                formal_latex=f"\\Delta = {sp.latex(delta)} < 0",
                explanation_km=km_d,
                explanation_en=en_d,
            )
        )
        sol_set = sp.S.Reals if same_as_a else sp.S.EmptySet
        ans_tex = set_to_interval_latex(sol_set, var_tex)
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=km_iv,
                explanation_en=en_iv,
            )
        )
        return InequalityDraft(steps=steps, solution_set=sol_set, final_answer_latex=ans_tex)

    # ------------------------------------------------------------------
    # 3. Rational Inequalities: P(x) / Q(x) ≶ 0
    # ------------------------------------------------------------------

    def _solve_rational(
        self, parsed: ParsedInequality, num_poly: sp.Poly, den_poly: sp.Poly
    ) -> Optional[InequalityDraft]:
        if num_poly.degree() > 3 or den_poly.degree() > 3:
            return None

        x = parsed.var
        var_tex = sp.latex(x)
        op = parsed.op
        op_tex = _OP_LATEX[op]
        inclusive = op in ("<=", ">=")

        num_expr = num_poly.as_expr()
        den_expr = den_poly.as_expr()
        frac_expr = num_expr / den_expr

        # Find real zeros of numerator and denominator (poles)
        try:
            num_roots_set = sp.solveset(sp.Eq(num_expr, 0), x, domain=sp.S.Reals)
            den_roots_set = sp.solveset(sp.Eq(den_expr, 0), x, domain=sp.S.Reals)
        except Exception:
            return None

        if not (
            isinstance(num_roots_set, (sp.FiniteSet, sp.EmptySet.__class__))
            and isinstance(den_roots_set, (sp.FiniteSet, sp.EmptySet.__class__))
        ):
            return None

        num_zeros = [sp.simplify(r) for r in num_roots_set] if isinstance(num_roots_set, sp.FiniteSet) else []
        poles = [sp.simplify(r) for r in den_roots_set] if isinstance(den_roots_set, sp.FiniteSet) else []

        # Collect and sort all unique real critical points
        all_pts: list[sp.Expr] = []
        for pt in num_zeros + poles:
            if not any(sp.simplify(pt - existing) == 0 for existing in all_pts):
                all_pts.append(pt)
        try:
            all_pts.sort(key=lambda v: float(v.evalf()))
        except Exception:
            return None

        pole_set = set()
        for p in poles:
            pole_set.add(p)

        def _is_pole(pt: sp.Expr) -> bool:
            return any(sp.simplify(pt - p) == 0 for p in poles)

        def _is_num_zero(pt: sp.Expr) -> bool:
            return any(sp.simplify(pt - z) == 0 for z in num_zeros)

        # Build test sample points on each open sub-interval
        pieces: list[sp.Set] = []
        bounds: list[sp.Expr] = [-sp.oo] + all_pts + [sp.oo]
        for idx in range(len(bounds) - 1):
            lo, hi = bounds[idx], bounds[idx + 1]
            if lo == -sp.oo and hi == sp.oo:
                sample = sp.Integer(0)
            elif lo == -sp.oo:
                sample = sp.simplify(hi - 1)
            elif hi == sp.oo:
                sample = sp.simplify(lo + 1)
            else:
                sample = sp.simplify((lo + hi) / 2)

            val = sp.simplify(frac_expr.subs(x, sample))
            if _satisfies_op(val, op):
                pieces.append(sp.Interval.open(lo, hi))

        # Include numerator zeros (never poles!) when operator is <= or >=
        if inclusive:
            for pt in all_pts:
                if _is_num_zero(pt) and not _is_pole(pt):
                    pieces.append(sp.FiniteSet(pt))

        sol_set = sp.Union(*pieces) if pieces else sp.S.EmptySet
        ans_tex = set_to_interval_latex(sol_set, var_tex)

        km_cond, en_cond = kp.ineq_rational_condition_explanation()
        km_iv, en_iv = kp.ineq_interval_answer_explanation()

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="",
                formal_latex=f"{sp.latex(parsed.lhs)} {op_tex} {sp.latex(parsed.rhs)}",
                explanation_km="សរសេរវិសមីការប្រភាគដែលគេឱ្យ។",
                explanation_en="Write the given rational inequality.",
            )
        ]

        if sp.simplify(parsed.rhs) != 0:
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow \\frac{{{sp.latex(num_expr)}}}{{{sp.latex(den_expr)}}} {op_tex} 0",
                    explanation_km="ប្ដូរអង្គ និងតម្រូវភាគបែងរួម ដើម្បីបានរាង P(x)/Q(x) ≶ 0។",
                    explanation_en="Move all terms to the LHS and combine into a single fraction P(x)/Q(x) ≶ 0.",
                )
            )

        poles_tex = ",\\; ".join(f"{var_tex} \\neq {sp.latex(p)}" for p in sorted(poles, key=lambda v: float(v.evalf())))
        cond_latex = f"{sp.latex(den_expr)} \\neq 0 \\Leftrightarrow {poles_tex}" if poles_tex else f"{sp.latex(den_expr)} \\neq 0"
        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=cond_latex,
                explanation_km=km_cond,
                explanation_en=en_cond,
            )
        )

        if num_zeros:
            nz_tex = ",\\; ".join(sp.latex(z) for z in sorted(num_zeros, key=lambda v: float(v.evalf())))
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"{sp.latex(num_expr)} = 0 \\Leftrightarrow {var_tex} \\in \\left\\{{{nz_tex}\\right\\}}",
                    explanation_km=km_cond,
                    explanation_en=en_cond,
                )
            )

        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=km_iv,
                explanation_en=en_iv,
            )
        )

        return InequalityDraft(
            steps=steps,
            solution_set=sol_set,
            final_answer_latex=ans_tex,
        )
