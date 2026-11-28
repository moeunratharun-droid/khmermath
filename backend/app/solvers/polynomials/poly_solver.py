"""
MoEYS Grades 7–9 Polynomials Solver (Topic #4) — KhmerMath

Auto-detects and solves step-by-step:
  1. Rational Polynomial Simplification (`P(x)/Q(x)`):
     States `Q(x) ≠ 0`, factors numerator & denominator, cancels common factors.
  2. Expand & Simplify (`ពន្លាត និងបង្រួម`):
     Triggered automatically on unexpanded products/powers like `(x + 3)^2`,
     `(2x - 1)(x + 4)`, `(x + 2)^3`, `2(x - 1) - 3(x + 2)`.
     Explicitly names MoEYS remarkable identities (`រូបមន្តអត្តសញ្ញាណគួរចងចាំ`).
  3. Factor (`ដាក់ជាផលគុណកត្តា`):
     Triggered automatically on expanded polynomials of degree >= 2 like `x^2 - 9`,
     `x^2 - 5x + 6`, `4x^2 + 12x + 9`, `x^3 - 8`, `2x^3 - 8x`.
     Shows GCF extraction, remarkable identities, quadratic factoring, or clearly
     states irreducibility over Q.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedPolynomial
from app.solvers.base import PolynomialDraft, PolynomialDraftStep
from app.templates import khmer_phrases as kp


def _has_unexpanded_structure(expr: sp.Expr, x: sp.Symbol) -> bool:
    """Return True if `expr` contains unexpanded powers `(A+B)^n` or products `A*(B+C)`."""
    for p in expr.atoms(sp.Pow):
        if isinstance(p.base, sp.Add) and p.base.has(x) and p.exp.is_Integer and int(p.exp) >= 2:
            return True
    for m in expr.atoms(sp.Mul):
        if any(isinstance(arg, sp.Add) and arg.has(x) for arg in m.args):
            # Ignore simple unary negation `-1 * (x^2 + ...)` unless there is another non-(-1) factor
            non_neg_factors = [a for a in m.args if a != -1]
            if len(non_neg_factors) >= 2:
                return True
    return False


def _is_rational_square(val: sp.Expr) -> Optional[sp.Expr]:
    """If `val >= 0` is a perfect square of a rational number, return its positive sqrt."""
    if not val.is_rational or val < 0:
        return None
    r = sp.Rational(val)
    p_sq = sp.integer_nthroot(abs(r.p), 2)
    q_sq = sp.integer_nthroot(r.q, 2)
    if p_sq[1] and q_sq[1]:
        return sp.Rational(p_sq[0], q_sq[0])
    return None


def _is_rational_cube(val: sp.Expr) -> Optional[sp.Expr]:
    """If `val` is a perfect cube of a rational number, return its real cube root."""
    if not val.is_rational:
        return None
    r = sp.Rational(val)
    sign = -1 if r.p < 0 else 1
    p_cb = sp.integer_nthroot(abs(r.p), 3)
    q_cb = sp.integer_nthroot(r.q, 3)
    if p_cb[1] and q_cb[1]:
        return sign * sp.Rational(p_cb[0], q_cb[0])
    return None


def _split_binomial(expr: sp.Expr, x: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr, bool]]:
    """
    Split a 2-term sum into `(a, b, is_minus)` where `expr == a - b` if `is_minus`
    else `expr == a + b`, keeping the term containing `x` (highest power) as `a`.
    """
    args = list(sp.Add.make_args(expr))
    if len(args) != 2:
        return None
    t1, t2 = args[0], args[1]
    # Put higher-degree-in-x term first
    try:
        d1 = sp.Poly(t1, x).degree() if t1.has(x) else -1
        d2 = sp.Poly(t2, x).degree() if t2.has(x) else -1
    except sp.PolynomialError:
        return None
    if d2 > d1:
        t1, t2 = t2, t1
    if t2.could_extract_minus_sign():
        return t1, sp.simplify(-t2), True
    return t1, t2, False


def _wrap_atom(expr: sp.Expr) -> str:
    """Wrap compound term in parentheses before raising to a power in LaTeX."""
    tex = sp.latex(expr)
    if isinstance(expr, (sp.Mul, sp.Add, sp.Pow)) or expr.could_extract_minus_sign():
        return f"\\left({tex}\\right)"
    return tex


class PolynomialSolver:
    """Auto-detects Expand, Factor, or Rational Simplification for Grade 7–9 polynomials."""

    def try_solve(self, parsed: ParsedPolynomial) -> Optional[PolynomialDraft]:
        x = parsed.var
        together_expr = sp.together(parsed.expr)
        num, den = sp.fraction(together_expr)
        den_poly = sp.Poly(sp.expand(den), x)

        # Mode 1: Rational polynomial fraction P(x)/Q(x) with deg(Q) >= 1
        if den_poly.degree() >= 1:
            return self._solve_rational_simplify(parsed, num, den)

        # Mode 2: Unexpanded product / power -> Expand & Simplify
        if _has_unexpanded_structure(parsed.expr, x):
            return self._solve_expand(parsed)

        # Mode 3: Expanded polynomial
        expanded = sp.expand(parsed.expr)
        poly = sp.Poly(expanded, x)
        if poly.degree() >= 2:
            return self._solve_factor(parsed, expanded)

        # Mode 4: Linear / constant polynomial simplification (e.g., 3x + 2x - 5)
        return self._solve_linear_simplify(parsed, expanded)

    def _solve_rational_simplify(
        self, parsed: ParsedPolynomial, num: sp.Expr, den: sp.Expr
    ) -> Optional[PolynomialDraft]:
        x = parsed.var
        var_tex = sp.latex(x)

        # Find real poles of Q(x)
        poles: list[sp.Expr] = []
        try:
            p_set = sp.solveset(sp.Eq(den, 0), x, domain=sp.S.Reals)
            if isinstance(p_set, sp.FiniteSet):
                poles = sorted((sp.simplify(p) for p in p_set), key=lambda v: float(v.evalf()))
        except Exception:
            poles = []

        num_factored = sp.factor(sp.expand(num))
        den_factored = sp.factor(sp.expand(den))
        simplified = sp.cancel(parsed.expr)

        km_r, en_r = kp.poly_rational_simplify_explanation()
        steps: list[PolynomialDraftStep] = []

        # Step 1: State original rational fraction + condition Q(x) ≠ 0
        if poles:
            cond_tex = ",\\; ".join(f"{var_tex} \\neq {sp.latex(p)}" for p in poles)
            step1_tex = f"A({var_tex}) = {sp.latex(parsed.expr)},\\quad ({cond_tex})"
        else:
            step1_tex = f"A({var_tex}) = {sp.latex(parsed.expr)},\\quad ({sp.latex(sp.expand(den))} \\neq 0)"

        steps.append(
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_SIMPLIFY_FRAC,
                    formal_latex=step1_tex,
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=parsed.expr,
            )
        )

        # Step 2: Show factored numerator & denominator (if factorization changed either)
        factored_frac_tex = f"\\frac{{{sp.latex(num_factored)}}}{{{sp.latex(den_factored)}}}"
        orig_frac_tex = sp.latex(parsed.expr)
        if factored_frac_tex != orig_frac_tex:
            steps.append(
                PolynomialDraftStep(
                    step=SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        formal_latex=f"= {factored_frac_tex}",
                        explanation_km=km_r,
                        explanation_en=en_r,
                    ),
                    sympy_expr=num_factored / den_factored,
                )
            )

        # Step 3: Cancel common factors -> final simplified result
        simp_tex = sp.latex(simplified)
        if simp_tex != factored_frac_tex or len(steps) == 1:
            steps.append(
                PolynomialDraftStep(
                    step=SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        formal_latex=f"= {simp_tex}",
                        explanation_km=km_r,
                        explanation_en=en_r,
                    ),
                    sympy_expr=simplified,
                )
            )

        cond_suffix = (
            f"\\; ({',\\; '.join(f'{var_tex} \\neq {sp.latex(p)}' for p in poles)})"
            if poles
            else ""
        )
        return PolynomialDraft(
            steps=steps,
            original_expr=parsed.expr,
            final_expr=simplified,
            final_answer_latex=f"{sp.latex(parsed.expr)} = {simp_tex}{cond_suffix}",
        )

    def _solve_expand(self, parsed: ParsedPolynomial) -> PolynomialDraft:
        x = parsed.var
        expr = parsed.expr
        expanded = sp.expand(expr)
        steps: list[PolynomialDraftStep] = []

        # Step 1: State original expression
        km_dist, en_dist = kp.poly_expand_distribute_explanation()
        steps.append(
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_EXPAND,
                    formal_latex=f"A = {sp.latex(expr)}",
                    explanation_km=km_dist,
                    explanation_en=en_dist,
                ),
                sympy_expr=expr,
            )
        )

        # Check remarkable identity patterns on the whole expression
        identity_added = False

        # Pattern 1: (a ± b)^2 or (a ± b)^3
        if isinstance(expr, sp.Pow) and isinstance(expr.base, sp.Add) and expr.exp in (2, 3):
            bino = _split_binomial(expr.base, x)
            if bino is not None:
                a_t, b_t, is_minus = bino
                a_w, b_w = _wrap_atom(a_t), _wrap_atom(b_t)
                if expr.exp == 2:
                    sign = "-" if is_minus else "+"
                    id_tex = f"(a {sign} b)^2 = a^2 {sign} 2ab + b^2"
                    km_id, en_id = kp.poly_identity_explanation(
                        id_tex,
                        "ការ៉េនៃផលដក" if is_minus else "ការ៉េនៃផលបូក",
                        "Square of a difference" if is_minus else "Square of a sum",
                    )
                    inter_tex = f"{a_w}^{{2}} {sign} 2 \\cdot {a_w} \\cdot {b_w} + {b_w}^{{2}}"
                else:
                    if is_minus:
                        id_tex = "(a - b)^3 = a^3 - 3a^2b + 3ab^2 - b^3"
                        km_id, en_id = kp.poly_identity_explanation(
                            id_tex, "គីបនៃផលដក", "Cube of a difference"
                        )
                        inter_tex = (
                            f"{a_w}^{{3}} - 3{a_w}^{{2}}{b_w} + 3{a_w}{b_w}^{{2}} - {b_w}^{{3}}"
                        )
                    else:
                        id_tex = "(a + b)^3 = a^3 + 3a^2b + 3ab^2 + b^3"
                        km_id, en_id = kp.poly_identity_explanation(
                            id_tex, "គីបនៃផលបូក", "Cube of a sum"
                        )
                        inter_tex = (
                            f"{a_w}^{{3}} + 3{a_w}^{{2}}{b_w} + 3{a_w}{b_w}^{{2}} + {b_w}^{{3}}"
                        )

                steps.append(
                    PolynomialDraftStep(
                        step=SolutionStep(
                            step_number=2,
                            formal_khmer_prefix="",
                            formal_latex=f"= {inter_tex}",
                            explanation_km=km_id,
                            explanation_en=en_id,
                        ),
                        sympy_expr=expanded,
                    )
                )
                identity_added = True

        # Pattern 2: (a - b)(a + b) = a^2 - b^2
        if not identity_added and isinstance(expr, sp.Mul) and len(expr.args) == 2:
            f1, f2 = expr.args[0], expr.args[1]
            if isinstance(f1, sp.Add) and isinstance(f2, sp.Add):
                b1 = _split_binomial(f1, x)
                b2 = _split_binomial(f2, x)
                if b1 is not None and b2 is not None:
                    a1, c1, m1 = b1
                    a2, c2, m2 = b2
                    if (
                        sp.simplify(a1 - a2) == 0
                        and sp.simplify(c1 - c2) == 0
                        and m1 != m2
                    ):
                        km_id, en_id = kp.poly_identity_explanation(
                            "(a - b)(a + b) = a^2 - b^2",
                            "ផលគុណផលដកនិងផលបូក",
                            "Difference of squares",
                        )
                        steps.append(
                            PolynomialDraftStep(
                                step=SolutionStep(
                                    step_number=2,
                                    formal_khmer_prefix="",
                                    formal_latex=f"= {_wrap_atom(a1)}^{{2}} - {_wrap_atom(c1)}^{{2}}",
                                    explanation_km=km_id,
                                    explanation_en=en_id,
                                ),
                                sympy_expr=expanded,
                            )
                        )
                        identity_added = True

        # Pattern 3: General distribution — show uncollected distributed terms if helpful
        if not identity_added:
            raw_terms: list[sp.Expr] = []
            for add_term in sp.Add.make_args(expr):
                if isinstance(add_term, sp.Mul):
                    # Distribute pairwise to show uncollected terms
                    acc = [sp.Integer(1)]
                    for fac in add_term.args:
                        if isinstance(fac, sp.Add):
                            acc = [sp.expand(p * q) for p in acc for q in sp.Add.make_args(fac)]
                        else:
                            acc = [sp.expand(p * fac) for p in acc]
                    raw_terms.extend(acc)
                else:
                    raw_terms.append(sp.expand(add_term))

            if len(raw_terms) > len(sp.Add.make_args(expanded)) and len(raw_terms) <= 8:
                raw_tex_parts: list[str] = []
                for idx, rt in enumerate(raw_terms):
                    if rt == 0:
                        continue
                    is_neg = rt.could_extract_minus_sign()
                    mag = sp.simplify(-rt if is_neg else rt)
                    if not raw_tex_parts:
                        prefix = "-" if is_neg else ""
                    else:
                        prefix = " - " if is_neg else " + "
                    raw_tex_parts.append(f"{prefix}{sp.latex(mag)}")
                if raw_tex_parts:
                    steps.append(
                        PolynomialDraftStep(
                            step=SolutionStep(
                                step_number=len(steps) + 1,
                                formal_khmer_prefix="",
                                formal_latex=f"= {''.join(raw_tex_parts)}",
                                explanation_km=km_dist,
                                explanation_en=en_dist,
                            ),
                            sympy_expr=expanded,
                        )
                    )

        # Final combined simplified polynomial step
        km_comb, en_comb = kp.poly_combine_like_terms_explanation()
        steps.append(
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"= {sp.latex(expanded)}",
                    explanation_km=km_comb,
                    explanation_en=en_comb,
                ),
                sympy_expr=expanded,
            )
        )

        return PolynomialDraft(
            steps=steps,
            original_expr=expr,
            final_expr=expanded,
            final_answer_latex=f"{sp.latex(expr)} = {sp.latex(expanded)}",
        )

    def _solve_factor(self, parsed: ParsedPolynomial, expanded: sp.Expr) -> PolynomialDraft:
        x = parsed.var
        factored = sp.factor(expanded)
        steps: list[PolynomialDraftStep] = []

        km_gcf, en_gcf = kp.poly_gcf_explanation()
        steps.append(
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_FACTOR,
                    formal_latex=f"P({sp.latex(x)}) = {sp.latex(expanded)}",
                    explanation_km="សរសេរពហុធាដែលត្រូវដាក់ជាផលគុណកត្តា។",
                    explanation_en="Write the polynomial to be factored.",
                ),
                sympy_expr=expanded,
            )
        )

        # Check GCF extraction (numeric content and/or common power of x)
        poly = sp.Poly(expanded, x)
        content_c, prim_poly = poly.primitive()
        # Check common power of x
        monoms = poly.monoms()
        min_deg = min(m[0] for m in monoms) if monoms else 0
        gcf = sp.simplify(content_c * (x**min_deg))
        if poly.LC() < 0:
            gcf = -gcf

        core = sp.expand(sp.cancel(expanded / gcf))
        if gcf != 1:
            gcf_expr = sp.Mul(gcf, core, evaluate=False)
            steps.append(
                PolynomialDraftStep(
                    step=SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        formal_latex=f"= {sp.latex(gcf)}\\left({sp.latex(core)}\\right)",
                        explanation_km=km_gcf,
                        explanation_en=en_gcf,
                    ),
                    sympy_expr=sp.expand(gcf_expr),
                )
            )

        # Check if core itself factors further over Q
        core_factored = sp.factor(core)
        core_poly = sp.Poly(core, x)
        core_deg = core_poly.degree()

        if sp.expand(core_factored) == core and core_factored == core:
            # Core is irreducible over Q
            if gcf == 1:
                km_irr, en_irr = kp.poly_irreducible_explanation()
                steps.append(
                    PolynomialDraftStep(
                        step=SolutionStep(
                            step_number=len(steps) + 1,
                            formal_khmer_prefix=kp.FORMAL_THEREFORE,
                            formal_latex=(
                                f"{sp.latex(expanded)} \\; "
                                r"\text{(មិនអាចដាក់ជាផលគុណកត្តាក្នុង } \mathbb{Q} \text{ បានទៀតទេ)}"
                            ),
                            explanation_km=km_irr,
                            explanation_en=en_irr,
                        ),
                        sympy_expr=expanded,
                    )
                )
                return PolynomialDraft(
                    steps=steps,
                    original_expr=parsed.expr,
                    final_expr=expanded,
                    final_answer_latex=(
                        f"{sp.latex(expanded)} \\; "
                        r"\text{(មិនអាចដាក់ជាផលគុណកត្តាក្នុង } \mathbb{Q} \text{ បានទៀតទេ)}"
                    ),
                )
            # Only GCF factored out (e.g., 2x^2 + 2 = 2(x^2 + 1))
            return PolynomialDraft(
                steps=steps,
                original_expr=parsed.expr,
                final_expr=factored,
                final_answer_latex=f"{sp.latex(expanded)} = {sp.latex(factored)}",
            )

        # Core factors further — classify which MoEYS identity/method applies
        km_step, en_step = kp.poly_factor_quadratic_explanation()
        extra_identity_tex: Optional[str] = None

        if core_deg == 2:
            a_c = sp.simplify(core_poly.nth(2))
            b_c = sp.simplify(core_poly.nth(1))
            c_c = sp.simplify(core_poly.nth(0))
            disc = sp.simplify(b_c**2 - 4 * a_c * c_c)

            if b_c == 0 and a_c > 0 and c_c < 0:
                sa = _is_rational_square(a_c)
                sc = _is_rational_square(-c_c)
                if sa is not None and sc is not None:
                    km_step, en_step = kp.poly_identity_explanation(
                        "a^2 - b^2 = (a - b)(a + b)",
                        "ផលដកនៃពីរការ៉េ",
                        "Difference of squares",
                    )
                    a_part = _wrap_atom(sa * x)
                    b_part = _wrap_atom(sc)
                    if gcf == 1:
                        extra_identity_tex = f"{a_part}^{{2}} - {b_part}^{{2}}"
                    else:
                        extra_identity_tex = f"{sp.latex(gcf)}\\left({a_part}^{{2}} - {b_part}^{{2}}\\right)"
            elif disc == 0:
                sign = "-" if b_c < 0 else "+"
                km_step, en_step = kp.poly_identity_explanation(
                    f"a^2 {sign} 2ab + b^2 = (a {sign} b)^2",
                    "ត្រីធាការ៉េពេញលេញ",
                    "Perfect square trinomial",
                )
        elif core_deg == 3:
            a_c = sp.simplify(core_poly.nth(3))
            b_c = sp.simplify(core_poly.nth(2))
            c_c = sp.simplify(core_poly.nth(1))
            d_c = sp.simplify(core_poly.nth(0))
            if b_c == 0 and c_c == 0:
                ca = _is_rational_cube(a_c)
                cd = _is_rational_cube(abs(d_c))
                if ca is not None and cd is not None:
                    is_minus = d_c < 0
                    sign = "-" if is_minus else "+"
                    opp = "+" if is_minus else "-"
                    km_step, en_step = kp.poly_identity_explanation(
                        f"a^3 {sign} b^3 = (a {sign} b)(a^2 {opp} ab + b^2)",
                        "ផលដកនៃពីរគីប" if is_minus else "ផលបូកនៃពីរគីប",
                        "Difference of cubes" if is_minus else "Sum of cubes",
                    )
                    a_part = _wrap_atom(ca * x)
                    b_part = _wrap_atom(cd)
                    if gcf == 1:
                        extra_identity_tex = f"{a_part}^{{3}} {sign} {b_part}^{{3}}"
                    else:
                        extra_identity_tex = f"{sp.latex(gcf)}\\left({a_part}^{{3}} {sign} {b_part}^{{3}}\\right)"

        if extra_identity_tex is not None:
            steps.append(
                PolynomialDraftStep(
                    step=SolutionStep(
                        step_number=len(steps) + 1,
                        formal_khmer_prefix="",
                        formal_latex=f"= {extra_identity_tex}",
                        explanation_km=km_step,
                        explanation_en=en_step,
                    ),
                    sympy_expr=expanded,
                )
            )

        steps.append(
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix="",
                    formal_latex=f"= {sp.latex(factored)}",
                    explanation_km=km_step,
                    explanation_en=en_step,
                ),
                sympy_expr=factored,
            )
        )

        return PolynomialDraft(
            steps=steps,
            original_expr=parsed.expr,
            final_expr=factored,
            final_answer_latex=f"{sp.latex(expanded)} = {sp.latex(factored)}",
        )

    def _solve_linear_simplify(
        self, parsed: ParsedPolynomial, expanded: sp.Expr
    ) -> PolynomialDraft:
        km_comb, en_comb = kp.poly_combine_like_terms_explanation()
        factored = sp.factor(expanded)
        final_expr = factored if factored != expanded and sp.latex(factored) != sp.latex(expanded) else expanded
        steps = [
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_EXPAND,
                    formal_latex=f"A = {sp.latex(parsed.expr)}",
                    explanation_km=km_comb,
                    explanation_en=en_comb,
                ),
                sympy_expr=parsed.expr,
            ),
            PolynomialDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"= {sp.latex(final_expr)}",
                    explanation_km=km_comb,
                    explanation_en=en_comb,
                ),
                sympy_expr=final_expr,
            ),
        ]
        return PolynomialDraft(
            steps=steps,
            original_expr=parsed.expr,
            final_expr=final_expr,
            final_answer_latex=f"{sp.latex(parsed.expr)} = {sp.latex(final_expr)}",
        )
