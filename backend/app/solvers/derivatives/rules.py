"""
MoEYS Grade 11–12 Differentiation Rules Engine — KhmerMath

Generates explicit, Cambodian exam-style step-by-step derivatives for:
  - Constant & Power / Sum-Difference rules: (c)' = 0, (x^n)' = n·x^(n-1), (u ± v)' = u' ± v'
  - Quotient rule: (u/v)' = (u'v - uv') / v² (explicitly showing u, v, u', v')
  - Product rule: (u·v)' = u'v + uv' (explicitly showing u, v, u', v')
  - Chain power & Square-root rules: (u^n)' = n·u^(n-1)·u', (√u)' = u' / (2√u)
  - Grade 12 Transcendental rules: sin u, cos u, tan u, e^u, a^u, ln u

Every draft is independently verified against `sympy.diff()` by `verifier.py`.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedDerivative
from app.solvers.base import DerivativeDraft, DerivativeDraftStep
from app.templates import khmer_phrases as kp


def _tex(expr: sp.Expr) -> str:
    """Format SymPy expression in clean MoEYS LaTeX (using \\ln for natural logs)."""
    return sp.latex(expr, ln_notation=True)


def _wrap(expr: sp.Expr) -> str:
    """Wrap additive or negative expressions in parentheses when used as a factor."""
    t = _tex(expr)
    if isinstance(expr, sp.Add) or expr.could_extract_minus_sign():
        return f"\\left({t}\\right)"
    return t


def _moeys_diff(expr: sp.Expr, x: sp.Symbol) -> sp.Expr:
    """
    Compute derivative using MoEYS conventions:
      - (tan u)' = u' / cos^2(u)
      - (cot u)' = -u' / sin^2(u)
      - (ln |u|)' = u' / u
    """
    clean_expr = expr.replace(
        lambda e: isinstance(e, sp.log) and isinstance(e.args[0], sp.Abs),
        lambda e: sp.log(e.args[0].args[0]),
    )
    raw = sp.diff(clean_expr, x)
    if clean_expr.has(sp.tan):
        raw = raw.replace(
            lambda e: isinstance(e, sp.Add)
            and len(e.args) == 2
            and sp.Integer(1) in e.args
            and any(
                isinstance(a, sp.Pow) and isinstance(a.base, sp.tan) and a.exp == 2
                for a in e.args
            ),
            lambda e: 1
            / sp.cos(
                next(
                    a.base.args[0]
                    for a in e.args
                    if isinstance(a, sp.Pow) and isinstance(a.base, sp.tan)
                )
            )
            ** 2,
        )
    if clean_expr.has(sp.cot):
        raw = raw.replace(
            lambda e: isinstance(e, sp.Add)
            and len(e.args) == 2
            and sp.Integer(-1) in e.args
            and any(
                isinstance(a, sp.Mul)
                and sp.Integer(-1) in a.args
                and any(
                    isinstance(p, sp.Pow) and isinstance(p.base, sp.cot) and p.exp == 2
                    for p in a.args
                )
                for a in e.args
            ),
            lambda e: -1
            / sp.sin(
                next(
                    p.base.args[0]
                    for a in e.args
                    if isinstance(a, sp.Mul)
                    for p in a.args
                    if isinstance(p, sp.Pow) and isinstance(p.base, sp.cot)
                )
            )
            ** 2,
        )
    return raw


def _simplify_for_sign_table(expr: sp.Expr, x: sp.Symbol) -> sp.Expr:
    """
    Simplify a derivative cleanly for Grade 12 sign-table readiness:
      - Preserve 1/cos^2(u) and -1/sin^2(u) MoEYS forms.
      - Rational expressions: combine via `together` and factor numerator.
      - Exponential sums: factor common `e^u` & polynomial.
      - Pure polynomials: keep clean expanded polynomial form.
    """
    if any(
        isinstance(p, sp.Pow)
        and isinstance(p.base, (sp.cos, sp.sin))
        and p.exp == -2
        for p in sp.preorder_traversal(expr)
    ):
        return sp.together(expr)

    # Pure polynomial in x -> clean expanded polynomial
    try:
        sp.Poly(expr, x)
        return sp.expand(expr)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        pass

    # Rational / exponential / radical -> combine and factor numerator cleanly
    combined = sp.together(expr)
    num, den = sp.fraction(combined)
    if den != 1:
        try:
            factored_num = sp.factor(num)
            return factored_num / den
        except Exception:
            return combined

    if expr.has(sp.exp):
        if isinstance(expr, sp.Add):
            try:
                return sp.factor(expr)
            except Exception:
                return sp.simplify(expr)
        return expr

    return sp.simplify(expr)


class DerivativeRulesSolver:
    """Builds explicit MoEYS step-by-step derivative solutions."""

    def try_solve(self, parsed: ParsedDerivative) -> Optional[DerivativeDraft]:
        x = parsed.var
        expr = parsed.expr

        # Handle 2nd derivatives (ដេរីវេលំដាប់ទី ២): compute f'(x) then f''(x)
        if parsed.order == 2:
            return self._solve_second_derivative(parsed)

        # Reject unsupported symbolic forms (e.g. non-elementary or unevaluated)
        try:
            truth = _moeys_diff(expr, x)
        except Exception:
            return None
        if truth.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(truth, sp.Derivative):
            return None

        # 1. Constant rule: f(x) = c
        if not expr.has(x):
            return self._solve_constant(parsed)

        # 2. Sum / Difference of multiple terms: f(x) = u ± v ± ...
        if isinstance(expr, sp.Add):
            return self._solve_sum_difference(parsed, truth)

        # 2b. Base-a logarithm: SymPy stores log_a(u) as log(u) / log(a)
        num, den = sp.fraction(expr)
        if (
            isinstance(num, sp.log)
            and isinstance(den, sp.log)
            and not den.has(x)
            and num.has(x)
        ):
            return self._solve_log_base_a(parsed, sp.Integer(1), den.args[0], num.args[0], truth)

        # 3. Quotient rule: f(x) = u / v where v depends on x
        if den != 1 and den.has(x):
            return self._solve_quotient(parsed, num, den, truth)

        # Separate leading constant coefficient `c * core`
        coeff, core = expr.as_coeff_Mul()

        # 4. Product rule: core is a product of 2+ factors depending on x
        if isinstance(core, sp.Mul):
            x_factors = [f for f in core.args if f.has(x)]
            if len(x_factors) >= 2:
                u = coeff * x_factors[0]
                v = sp.Mul(*x_factors[1:])
                return self._solve_product(parsed, u, v, truth)

        # 5. Square root rule: c * sqrt(u), or general n-th root: c * u^(1/n)
        if isinstance(core, sp.Pow) and core.exp == sp.Rational(1, 2):
            return self._solve_sqrt(parsed, coeff, core.base, truth)
        if (
            isinstance(core, sp.Pow)
            and isinstance(core.exp, sp.Rational)
            and core.exp.p == 1
            and core.exp.q >= 3
            and core.base.has(x)
        ):
            return self._solve_nth_root(parsed, coeff, core.base, int(core.exp.q), truth)

        # 6. Power / Chain Power rule: c * u^n (or c * a^u when base is constant!)
        if isinstance(core, sp.Pow):
            base, exponent = core.base, core.exp
            if not base.has(x) and exponent.has(x):
                # Exponential a^u
                return self._solve_exp_base_a(parsed, coeff, base, exponent, truth)
            if base.has(x) and not exponent.has(x):
                return self._solve_power_or_chain(parsed, coeff, base, exponent, truth)

        # 7. Transcendental functions: sin(u), cos(u), tan(u), cot(u), e^u, ln(u), ln|u|
        if isinstance(core, sp.sin):
            return self._solve_transcendental(
                parsed,
                coeff,
                core.args[0],
                truth,
                rule_latex=f"({_tex(core)})' = ({_tex(core.args[0])})' \\cos\\left({_tex(core.args[0])}\\right)",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (sin u)' = u'·cos u។",
                formula_en="Apply the sine derivative rule (sin u)' = u'·cos(u).",
            )
        if isinstance(core, sp.cos):
            return self._solve_transcendental(
                parsed,
                coeff,
                core.args[0],
                truth,
                rule_latex=f"({_tex(core)})' = -({_tex(core.args[0])})' \\sin\\left({_tex(core.args[0])}\\right)",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (cos u)' = -u'·sin u។",
                formula_en="Apply the cosine derivative rule (cos u)' = −u'·sin(u).",
            )
        if isinstance(core, sp.tan):
            return self._solve_transcendental(
                parsed,
                coeff,
                core.args[0],
                truth,
                rule_latex=f"({_tex(core)})' = \\frac{{({_tex(core.args[0])})'}}{{\\cos^2\\left({_tex(core.args[0])}\\right)}}",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (tan u)' = u' / cos²(u)។",
                formula_en="Apply the tangent derivative rule (tan u)' = u' / cos²(u).",
            )
        if isinstance(core, sp.cot):
            return self._solve_transcendental(
                parsed,
                coeff,
                core.args[0],
                truth,
                rule_latex=f"({_tex(core)})' = -\\frac{{({_tex(core.args[0])})'}}{{\\sin^2\\left({_tex(core.args[0])}\\right)}}",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (cot u)' = -u' / sin²(u)។",
                formula_en="Apply the cotangent derivative rule (cot u)' = −u' / sin²(u).",
            )
        if isinstance(core, sp.exp):
            return self._solve_transcendental(
                parsed,
                coeff,
                core.args[0],
                truth,
                rule_latex=f"(e^{{{_tex(core.args[0])}}})' = ({_tex(core.args[0])})' e^{{{_tex(core.args[0])}}}",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (eᵘ)' = u'·eᵘ។",
                formula_en="Apply the exponential derivative rule (eᵘ)' = u'·eᵘ.",
            )
        if isinstance(core, sp.log):
            arg = core.args[0]
            if isinstance(arg, sp.Abs):
                inner_u = arg.args[0]
                return self._solve_transcendental(
                    parsed,
                    coeff,
                    inner_u,
                    truth,
                    rule_latex=f"(\\ln|{_tex(inner_u)}|)' = \\frac{{({_tex(inner_u)})'}}{{{_tex(inner_u)}}}",
                    formula_km="អនុវត្តរូបមន្តដេរីវេ (ln|u|)' = u' / u។",
                    formula_en="Apply the absolute-value logarithm rule (ln|u|)' = u' / u.",
                )
            return self._solve_transcendental(
                parsed,
                coeff,
                arg,
                truth,
                rule_latex=f"(\\ln\\left({_tex(arg)}\\right))' = \\frac{{({_tex(arg)})'}}{{{_tex(arg)}}}",
                formula_km="អនុវត្តរូបមន្តដេរីវេ (ln u)' = u' / u។",
                formula_en="Apply the natural logarithm derivative rule (ln u)' = u' / u.",
            )

        # 8. Simple linear monomial c * x
        if core == x:
            return self._solve_power_or_chain(parsed, coeff, x, sp.Integer(1), truth)

        return None

    # ------------------------------------------------------------------
    # Rule Builders
    # ------------------------------------------------------------------

    def _state_step(self, parsed: ParsedDerivative) -> DerivativeDraftStep:
        var_tex = _tex(parsed.var)
        km, en = kp.derivative_state_func_explanation(var_tex)
        return DerivativeDraftStep(
            step=SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_LET,
                formal_latex=f"f({var_tex}) = {_tex(parsed.expr)}",
                explanation_km=km,
                explanation_en=en,
            ),
            sympy_expr=parsed.expr,
            check_kind="original",
        )

    def _solve_constant(self, parsed: ParsedDerivative) -> DerivativeDraft:
        var_tex = _tex(parsed.var)
        zero = sp.Integer(0)
        km, en = kp.derivative_constant_explanation()
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = 0",
                    explanation_km=km,
                    explanation_en=en,
                ),
                sympy_expr=zero,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=zero,
            final_answer_latex=f"f'({var_tex}) = 0",
        )

    def _solve_sum_difference(
        self, parsed: ParsedDerivative, truth: sp.Expr
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        # Order terms by descending degree if polynomial, else preserve Add order
        terms = list(parsed.expr.as_ordered_terms())

        # Step 2: Explicit term-by-term prime notation `(t1)' + (t2)' ...`
        prime_parts: list[str] = []
        deriv_parts: list[str] = []
        for idx, term in enumerate(terms):
            is_neg = term.could_extract_minus_sign()
            pos_term = -term if is_neg else term
            sign_str = " - " if is_neg else (" + " if idx > 0 else "")
            prime_parts.append(f"{sign_str}\\left({_tex(pos_term)}\\right)'")

            d_term = _moeys_diff(pos_term, x)
            if d_term == 0:
                deriv_parts.append(f"{sign_str}0")
            else:
                deriv_parts.append(f"{sign_str}{_tex(d_term)}")

        final_expr = _simplify_for_sign_table(truth, x)
        final_tex = _tex(final_expr)

        km_ps, en_ps = kp.derivative_power_sum_explanation()
        km_simp, en_simp = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {''.join(prime_parts)}",
                    explanation_km=km_ps,
                    explanation_en=en_ps,
                ),
                sympy_expr=truth,
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {''.join(deriv_parts)}",
                    explanation_km=km_ps,
                    explanation_en=en_ps,
                ),
                sympy_expr=truth,
                check_kind="derivative",
            ),
        ]

        if "".join(deriv_parts).strip() != final_tex.strip():
            steps.append(
                DerivativeDraftStep(
                    step=SolutionStep(
                        step_number=4,
                        formal_khmer_prefix="",
                        formal_latex=f"= {final_tex}",
                        explanation_km=km_simp,
                        explanation_en=en_simp,
                    ),
                    sympy_expr=final_expr,
                    check_kind="derivative",
                )
            )

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_quotient(
        self,
        parsed: ParsedDerivative,
        u: sp.Expr,
        v: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        dv = _moeys_diff(v, x)
        final_expr = _simplify_for_sign_table(truth, x)
        final_tex = _tex(final_expr)

        km_uv, en_uv = kp.derivative_uv_setup_explanation("ផលចែក", "quotient rule")
        km_q, en_q = kp.derivative_quotient_rule_explanation()
        km_s, en_s = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WITH,
                    formal_latex=(
                        f"u = {_tex(u)},\\; v = {_tex(v)} \\Rightarrow "
                        f"u' = {_tex(du)},\\; v' = {_tex(dv)}"
                    ),
                    explanation_km=km_uv,
                    explanation_en=en_uv,
                ),
                sympy_expr=parsed.expr,
                check_kind="original",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = \\frac{{u'v - uv'}}{{v^2}} = "
                        f"\\frac{{{_wrap(du)}{_wrap(v)} - {_wrap(u)}{_wrap(dv)}}}{{{_wrap(v)}^2}}"
                    ),
                    explanation_km=km_q,
                    explanation_en=en_q,
                ),
                sympy_expr=(du * v - u * dv) / v**2,
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_product(
        self,
        parsed: ParsedDerivative,
        u: sp.Expr,
        v: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        dv = _moeys_diff(v, x)
        final_expr = _simplify_for_sign_table(truth, x)
        final_tex = _tex(final_expr)

        km_uv, en_uv = kp.derivative_uv_setup_explanation("ផលគុណ", "product rule")
        km_p, en_p = kp.derivative_product_rule_explanation()
        km_s, en_s = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_WITH,
                    formal_latex=(
                        f"u = {_tex(u)},\\; v = {_tex(v)} \\Rightarrow "
                        f"u' = {_tex(du)},\\; v' = {_tex(dv)}"
                    ),
                    explanation_km=km_uv,
                    explanation_en=en_uv,
                ),
                sympy_expr=parsed.expr,
                check_kind="original",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = u'v + uv' = "
                        f"{_wrap(du)}{_wrap(v)} + {_wrap(u)}{_wrap(dv)}"
                    ),
                    explanation_km=km_p,
                    explanation_en=en_p,
                ),
                sympy_expr=du * v + u * dv,
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_sqrt(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = _simplify_for_sign_table(truth, x)
        final_tex = _tex(final_expr)

        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        km_sq, en_sq = kp.derivative_sqrt_rule_explanation()
        km_s, en_s = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}{{2\\sqrt{{{_tex(u)}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{2\\sqrt{{{_tex(u)}}}}}"
                    ),
                    explanation_km=km_sq,
                    explanation_en=en_sq,
                ),
                sympy_expr=coeff * du / (2 * sp.sqrt(u)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_power_or_chain(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        is_chain = u != x
        final_expr = (
            sp.simplify(coeff * n * du) * u ** (n - 1)
            if is_chain
            else _simplify_for_sign_table(truth, x)
        )
        final_tex = _tex(final_expr)

        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")

        if is_chain:
            km_r, en_r = kp.derivative_chain_power_explanation()
            step2_latex = (
                f"f'({var_tex}) = {coeff_prefix}{_tex(n)}{_wrap(u)}^{{{_tex(n - 1)}}} \\cdot ({_tex(u)})' = "
                f"{coeff_prefix}{_tex(n)}{_wrap(u)}^{{{_tex(n - 1)}}} \\cdot {_wrap(du)}"
            )
        else:
            km_r, en_r = kp.derivative_power_sum_explanation()
            step2_latex = f"f'({var_tex}) = {coeff_prefix}{_tex(n)}{var_tex}^{{{_tex(n - 1)}}}" if n != 1 else f"f'({var_tex}) = {_tex(coeff)}"

        km_s, en_s = kp.derivative_simplify_explanation()
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=step2_latex,
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * n * u ** (n - 1) * du,
                check_kind="derivative",
            ),
        ]

        if step2_latex != f"f'({var_tex}) = {final_tex}":
            steps.append(
                DerivativeDraftStep(
                    step=SolutionStep(
                        step_number=3,
                        formal_khmer_prefix="",
                        formal_latex=f"= {final_tex}",
                        explanation_km=km_s,
                        explanation_en=en_s,
                    ),
                    sympy_expr=final_expr,
                    check_kind="derivative",
                )
            )

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_exp_base_a(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        base: sp.Expr,
        u: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du) * base**u * sp.log(base)
        final_tex = _tex(final_expr)

        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        km_r, en_r = kp.derivative_transcendental_explanation(
            "អនុវត្តរូបមន្តដេរីវេ (aᵘ)' = u'·aᵘ·ln(a)។",
            "Apply the general exponential derivative rule (aᵘ)' = u'·aᵘ·ln(a).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}({_tex(u)})' \\cdot {_tex(base)}^{{{_tex(u)}}} \\ln({_tex(base)}) = "
                        f"{coeff_prefix}{_wrap(du)} \\cdot {_tex(base)}^{{{_tex(u)}}} \\ln({_tex(base)})"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du * base**u * sp.log(base),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )

    def _solve_transcendental(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        truth: sp.Expr,
        rule_latex: str,
        formula_km: str,
        formula_en: str,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        final_expr = _simplify_for_sign_table(truth, x)
        final_tex = _tex(final_expr)

        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        km_r, en_r = kp.derivative_transcendental_explanation(formula_km, formula_en)
        km_s, en_s = kp.derivative_simplify_explanation()

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {coeff_prefix}{rule_latex.split(' = ', 1)[1]}",
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=truth,
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]

        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_log_base_a(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        base: sp.Expr,
        u: sp.Expr,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (u * sp.log(base)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            "អនុវត្តរូបមន្តដេរីវេ (logₐ u)' = u' / (u·ln a)។",
            "Apply the base-a logarithm derivative rule (logₐ u)' = u' / (u·ln a).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = \\frac{{({_tex(u)})'}}{{{_wrap(u)} \\ln({_tex(base)})}} = "
                        f"\\frac{{{_tex(du)}}}{{{_wrap(u)} \\ln({_tex(base)})}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (u * sp.log(base)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_nth_root(
        self,
        parsed: ParsedDerivative,
        coeff: sp.Expr,
        u: sp.Expr,
        n: int,
        truth: sp.Expr,
    ) -> DerivativeDraft:
        x = parsed.var
        var_tex = _tex(x)
        du = _moeys_diff(u, x)
        final_expr = sp.simplify(coeff * du / (n * u ** sp.Rational(n - 1, n)))
        final_tex = _tex(final_expr)
        km_r, en_r = kp.derivative_transcendental_explanation(
            f"អនុវត្តរូបមន្តដេរីវេឫសទី {n} (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹))។",
            f"Apply the {n}-th root derivative rule (ⁿ√u)' = u' / (n · ⁿ√(uⁿ⁻¹)).",
        )
        km_s, en_s = kp.derivative_simplify_explanation()
        coeff_prefix = "" if coeff == 1 else ("-" if coeff == -1 else f"{_tex(coeff)} \\cdot ")
        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=(
                        f"f'({var_tex}) = {coeff_prefix}\\frac{{({_tex(u)})'}}"
                        f"{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}} = "
                        f"{coeff_prefix}\\frac{{{_tex(du)}}}{{{n} \\sqrt[{n}]{{{_wrap(u)}^{{{n - 1}}}}}}}"
                    ),
                    explanation_km=km_r,
                    explanation_en=en_r,
                ),
                sympy_expr=coeff * du / (n * u ** sp.Rational(n - 1, n)),
                check_kind="derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"= {final_tex}",
                    explanation_km=km_s,
                    explanation_en=en_s,
                ),
                sympy_expr=final_expr,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=final_expr,
            final_answer_latex=f"f'({var_tex}) = {final_tex}",
        )

    def _solve_second_derivative(
        self, parsed: ParsedDerivative
    ) -> Optional[DerivativeDraft]:
        x = parsed.var
        var_tex = _tex(x)
        try:
            d1_raw = _moeys_diff(parsed.expr, x)
            d1 = _simplify_for_sign_table(d1_raw, x)
            d2_raw = _moeys_diff(d1, x)
            d2 = _simplify_for_sign_table(d2_raw, x)
        except Exception:
            return None

        if d2.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(d2, sp.Derivative):
            return None

        d1_tex = _tex(d1)
        d2_tex = _tex(d2)
        km1, en1 = kp.derivative_second_order_step1_explanation(var_tex)
        km2, en2 = kp.derivative_second_order_step2_explanation(var_tex)

        steps = [
            self._state_step(parsed),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"f'({var_tex}) = {d1_tex}",
                    explanation_km=km1,
                    explanation_en=en1,
                ),
                sympy_expr=d1,
                check_kind="first_derivative",
            ),
            DerivativeDraftStep(
                step=SolutionStep(
                    step_number=3,
                    formal_khmer_prefix="",
                    formal_latex=f"f''({var_tex}) = \\left(f'({var_tex})\\right)' = {d2_tex}",
                    explanation_km=km2,
                    explanation_en=en2,
                ),
                sympy_expr=d2,
                check_kind="derivative",
            ),
        ]
        return DerivativeDraft(
            steps=steps,
            final_sympy_expr=d2,
            final_answer_latex=f"f''({var_tex}) = {d2_tex}",
        )
