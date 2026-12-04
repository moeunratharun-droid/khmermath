"""
Sequences & Finite Sums Solver — KhmerMath (Batch 4 — MoEYS Grade 11–12)

Solves:
  1. Finite Sigma Sums (`\\sum_{k=a}^{b} f(k)`) using closed-form MoEYS formulas
     (constant, arithmetic/linear, sum of squares, geometric) or term-by-term
     expansion for small general sums (`b - a <= 10`).
  2. Arithmetic Sequences (`ស្វ៊ីតនព្វន្ត`): `u_n = u_1 + (n-1)d`, `S_n = (n/2)(u_1 + u_n)`.
  3. Geometric Sequences (`ស្វ៊ីតធរណីមាត្រ`): `u_n = u_1 * q^(n-1)`,
     `S_n = u_1 * (1 - q^n)/(1 - q)` (and special case `q = 1 => S_n = n * u_1`).

Every result is returned as an unverified `SequenceDraft` and independently
checked by `verify_sequence_solution()` against SymPy.
"""

from typing import Optional

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedSequence
from app.solvers.base import SequenceDraft
from app.templates import khmer_phrases as kp


def _detect_geometric_summand(expr: sp.Expr, k: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """
    If `expr` is geometric in `k` (constant non-zero ratio `q = f(k+1)/f(k)` free of `k`),
    return `(f_at_0, q)` else `None`.
    """
    try:
        ratio = sp.simplify(sp.powsimp(expr.subs(k, k + 1) / expr, combine="all"))
        if ratio.has(k) or ratio.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or ratio == 0:
            return None
        f0 = sp.simplify(expr.subs(k, 0))
        if f0.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            return None
        return f0, ratio
    except Exception:
        return None


class SequenceSolver:
    """MoEYS Grade 11–12 Sequences & Finite Sigma Sums solver."""

    def try_solve(self, parsed: ParsedSequence) -> Optional[SequenceDraft]:
        if parsed.kind == "sigma":
            return self._solve_sigma(parsed)
        if parsed.kind == "arith":
            return self._solve_arithmetic(parsed)
        if parsed.kind == "geom":
            return self._solve_geometric(parsed)
        return None

    def _solve_sigma(self, parsed: ParsedSequence) -> Optional[SequenceDraft]:
        if parsed.var is None or parsed.expr is None or parsed.lower is None or parsed.upper is None:
            return None

        k = parsed.var
        expr = parsed.expr
        a = parsed.lower
        b = parsed.upper
        count = b - a + 1
        sum_header = rf"\sum_{{{k.name}={a}}}^{{{b}}} \left({sp.latex(expr)}\right)"

        # 1. Constant summand
        if not expr.has(k):
            val = sp.simplify(count * expr)
            km, en = kp.seq_sigma_formula_explanation("ផលបូកចំនួនថេរ", "constant sum")
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"{sum_header} = {count} \cdot \left({sp.latex(expr)}\right)",
                    explanation_km=km,
                    explanation_en=en,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {sp.latex(val)}",
                    explanation_km="គុណចំនួនតួនឹងតម្លៃថេរដើម្បីទទួលបានផលបូកចុងក្រោយ។",
                    explanation_en="Multiply the number of terms by the constant to get the exact sum.",
                ),
            ]
            return SequenceDraft(
                steps=steps,
                kind="sigma",
                sigma_value=val,
                un_value=None,
                sn_value=None,
                final_answer_latex=sp.latex(val),
            )

        # 2. Polynomial summand in k (Linear / Sum of Squares)
        poly_obj: Optional[sp.Poly] = None
        try:
            poly_obj = sp.Poly(sp.expand(expr), k)
        except Exception:
            poly_obj = None

        if poly_obj is not None and poly_obj.degree() == 1:
            A = sp.simplify(poly_obj.nth(1))
            B = sp.simplify(poly_obj.nth(0))
            if a == 1:
                sum_k = sp.Rational(b * (b + 1), 2)
                val = sp.simplify(A * sum_k + B * b)
                km, en = kp.seq_sigma_formula_explanation("ផលបូកនព្វន្ត ∑k = n(n+1)/2", "arithmetic sum ∑k = n(n+1)/2")
                if B == 0 and A == 1:
                    formula_tex = rf"{sum_header} = \frac{{{b}({b}+1)}}{{2}} = {sp.latex(val)}"
                elif B == 0:
                    formula_tex = rf"{sum_header} = {sp.latex(A)} \cdot \frac{{{b}({b}+1)}}{{2}} = {sp.latex(val)}"
                else:
                    formula_tex = (
                        rf"{sum_header} = {sp.latex(A)} \cdot \frac{{{b}({b}+1)}}{{2}} "
                        rf"+ ({sp.latex(B)}) \cdot {b} = {sp.latex(val)}"
                    )
                steps = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix="តាមរូបមន្ត",
                        formal_latex=rf"\sum_{{k=1}}^{{n}} k = \frac{{n(n+1)}}{{2}} \implies {formula_tex}",
                        explanation_km=km,
                        explanation_en=en,
                    ),
                ]
            else:
                fa = sp.simplify(expr.subs(k, a))
                fb = sp.simplify(expr.subs(k, b))
                val = sp.simplify(sp.Rational(count, 2) * (fa + fb))
                km, en = kp.seq_sigma_formula_explanation("ផលបូកស្វ៊ីតនព្វន្ត", "arithmetic series formula")
                steps = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_GIVEN,
                        formal_latex=rf"u_1 = {sp.latex(fa)}, \; u_{{{count}}} = {sp.latex(fb)}, \; N = {b} - {a} + 1 = {count}",
                        explanation_km=km,
                        explanation_en=en,
                    ),
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=rf"{sum_header} = \frac{{{count}}}{{2}}\left({sp.latex(fa)} + {sp.latex(fb)}\right) = {sp.latex(val)}",
                        explanation_km="ជំនួសចូលរូបមន្តផលបូកស្វ៊ីតនព្វន្ត S = (N/2)(u₁ + u_N)។",
                        explanation_en="Substitute into the arithmetic series sum S = (N/2)(u₁ + u_N).",
                    ),
                ]
            return SequenceDraft(
                steps=steps,
                kind="sigma",
                sigma_value=val,
                un_value=None,
                sn_value=None,
                final_answer_latex=sp.latex(val),
            )

        if poly_obj is not None and poly_obj.degree() == 2 and a >= 1:
            A = sp.simplify(poly_obj.nth(2))
            B = sp.simplify(poly_obj.nth(1))
            C = sp.simplify(poly_obj.nth(0))

            def _quad_prefix_sum(n_hi: int) -> sp.Expr:
                s2 = sp.Rational(n_hi * (n_hi + 1) * (2 * n_hi + 1), 6)
                s1 = sp.Rational(n_hi * (n_hi + 1), 2)
                return sp.simplify(A * s2 + B * s1 + C * n_hi)

            val_b = _quad_prefix_sum(b)
            val_prev = _quad_prefix_sum(a - 1) if a > 1 else sp.Integer(0)
            val = sp.simplify(val_b - val_prev)
            km, en = kp.seq_sigma_formula_explanation(
                "ផលបូកការ៉េ ∑k² = n(n+1)(2n+1)/6",
                "sum of squares ∑k² = n(n+1)(2n+1)/6",
            )
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix="តាមរូបមន្ត",
                    formal_latex=r"\sum_{k=1}^{n} k^2 = \frac{n(n+1)(2n+1)}{6}, \quad \sum_{k=1}^{n} k = \frac{n(n+1)}{2}",
                    explanation_km=km,
                    explanation_en=en,
                )
            ]
            if a == 1 and B == 0 and C == 0 and A == 1:
                steps.append(
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="ដូចនេះ",
                        formal_latex=rf"{sum_header} = \frac{{{b}({b}+1)(2\cdot{b}+1)}}{{6}} = {sp.latex(val)}",
                        explanation_km="ជំនួស n ដោយគោលលើ រួចគណនាតម្លៃចុងក្រោយ។",
                        explanation_en="Substitute n with the upper bound and evaluate.",
                    )
                )
            elif a == 1:
                s2_b = sp.Rational(b * (b + 1) * (2 * b + 1), 6)
                s1_b = sp.Rational(b * (b + 1), 2)
                steps.append(
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="ដូចនេះ",
                        formal_latex=(
                            rf"{sum_header} = {sp.latex(A)}\cdot{sp.latex(s2_b)} "
                            rf"+ ({sp.latex(B)})\cdot{sp.latex(s1_b)} + ({sp.latex(C)})\cdot{b} = {sp.latex(val)}"
                        ),
                        explanation_km="បំបែកផលបូកតាមលីនេអ៊ែរ រួចជំនួសតម្លៃផលបូកនីមួយៗ។",
                        explanation_en="Split by linearity and substitute each closed-form sum.",
                    )
                )
            else:
                steps.append(
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="ដូចនេះ",
                        formal_latex=(
                            rf"{sum_header} = \sum_{{{k.name}=1}}^{{{b}}} - \sum_{{{k.name}=1}}^{{{a - 1}}} "
                            rf"= {sp.latex(val_b)} - {sp.latex(val_prev)} = {sp.latex(val)}"
                        ),
                        explanation_km="គណនាផលបូកពី 1 ដល់គោលលើ ដកផលបូកពី 1 ដល់ (គោលក្រោម - 1)។",
                        explanation_en="Compute the prefix sum up to b minus the prefix sum up to a − 1.",
                    )
                )
            return SequenceDraft(
                steps=steps,
                kind="sigma",
                sigma_value=val,
                un_value=None,
                sn_value=None,
                final_answer_latex=sp.latex(val),
            )

        # 3. Geometric summand (e.g. \sum_{k=0}^{n} r^k, \sum_{k=1}^{n} 3 * 2^k)
        geom_info = _detect_geometric_summand(expr, k)
        if geom_info is not None:
            _, q = geom_info
            u1 = sp.simplify(expr.subs(k, a))
            km, en = kp.seq_sigma_formula_explanation("ផលបូកស្វ៊ីតធរណីមាត្រ", "geometric sum formula")
            if sp.simplify(q - 1) == 0:
                val = sp.simplify(count * u1)
                steps = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix="ដូចនេះ",
                        formal_latex=rf"{sum_header} = {count} \cdot {sp.latex(u1)} = {sp.latex(val)}",
                        explanation_km=km,
                        explanation_en=en,
                    )
                ]
            else:
                val = sp.simplify(u1 * (1 - q**count) / (1 - q))
                if a == 0 and u1 == 1:
                    formula_tex = rf"{sum_header} = \frac{{1 - \left({sp.latex(q)}\right)^{{{count}}}}}{{1 - {sp.latex(q)}}} = {sp.latex(val)}"
                else:
                    formula_tex = (
                        rf"{sum_header} = {sp.latex(u1)} \cdot "
                        rf"\frac{{1 - \left({sp.latex(q)}\right)^{{{count}}}}}{{1 - {sp.latex(q)}}} = {sp.latex(val)}"
                    )
                steps = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_GIVEN,
                        formal_latex=rf"u_1 = {sp.latex(u1)}, \; q = {sp.latex(q)}, \; N = {count}",
                        explanation_km=km,
                        explanation_en=en,
                    ),
                    SolutionStep(
                        step_number=2,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=formula_tex,
                        explanation_km="ជំនួសចូលរូបមន្តផលបូកធរណីមាត្រ S = u₁(1 - q^N)/(1 - q)។",
                        explanation_en="Substitute into the geometric sum formula S = u₁(1 − q^N)/(1 − q).",
                    ),
                ]
            return SequenceDraft(
                steps=steps,
                kind="sigma",
                sigma_value=val,
                un_value=None,
                sn_value=None,
                final_answer_latex=sp.latex(val),
            )

        # 4. Small general finite sum (b - a <= 10): term-by-term expansion
        if b - a <= 10:
            terms: list[sp.Expr] = []
            for idx in range(a, b + 1):
                tv = sp.simplify(expr.subs(k, idx))
                if tv.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                    return None
                terms.append(tv)
            val = sp.simplify(sum(terms, sp.Integer(0)))
            km_ex, en_ex = kp.seq_sigma_expand_explanation()
            expanded_tex = " + ".join(
                f"({sp.latex(t)})" if (t.is_number and t < 0) else sp.latex(t)
                for t in terms
            )
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"{sum_header} = {expanded_tex}",
                    explanation_km=km_ex,
                    explanation_en=en_ex,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {sp.latex(val)}",
                    explanation_km="បូកបញ្ចូលតួទាំងអស់ដើម្បីទទួលបានផលបូកចុងក្រោយ។",
                    explanation_en="Add all expanded terms to get the exact finite sum.",
                ),
            ]
            return SequenceDraft(
                steps=steps,
                kind="sigma",
                sigma_value=val,
                un_value=None,
                sn_value=None,
                final_answer_latex=sp.latex(val),
            )

        # 5. Larger general closed-form sum via SymPy summation
        val = sp.simplify(sp.summation(expr, (k, a, b)).doit())
        if val.has(sp.Sum, sp.zoo, sp.nan, sp.oo, -sp.oo):
            return None
        km, en = kp.seq_sigma_formula_explanation("រូបមន្តផលបូកកំណត់", "closed-form finite sum")
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="ដូចនេះ",
                formal_latex=rf"{sum_header} = {sp.latex(val)}",
                explanation_km=km,
                explanation_en=en,
            )
        ]
        return SequenceDraft(
            steps=steps,
            kind="sigma",
            sigma_value=val,
            un_value=None,
            sn_value=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_arithmetic(self, parsed: ParsedSequence) -> Optional[SequenceDraft]:
        if parsed.u1 is None or parsed.step_param is None or parsed.n is None:
            return None
        u1 = parsed.u1
        d = parsed.step_param
        n = parsed.n

        un = sp.simplify(u1 + (n - 1) * d)
        sn = sp.simplify(sp.Rational(n, 2) * (u1 + un))

        km_un, en_un = kp.seq_arith_un_explanation()
        km_sn, en_sn = kp.seq_arith_sn_explanation()
        d_tex = f"({sp.latex(d)})" if (d.is_number and d < 0) else sp.latex(d)

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"u_{{{n}}} = u_1 + ({n}-1)d = {sp.latex(u1)} + {n - 1} \cdot {d_tex} = {sp.latex(un)}",
                explanation_km=km_un,
                explanation_en=en_un,
            )
        ]

        if parsed.target == "un":
            return SequenceDraft(
                steps=steps,
                kind="arith",
                sigma_value=None,
                un_value=un,
                sn_value=None,
                final_answer_latex=rf"u_{{{n}}} = {sp.latex(un)}",
            )

        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"S_{{{n}}} = \frac{{{n}}}{{2}}(u_1 + u_{{{n}}}) = \frac{{{n}}}{{2}}\left({sp.latex(u1)} + {sp.latex(un)}\right) = {sp.latex(sn)}",
                explanation_km=km_sn,
                explanation_en=en_sn,
            )
        )

        final_tex = (
            rf"S_{{{n}}} = {sp.latex(sn)}"
            if parsed.target == "sn"
            else rf"u_{{{n}}} = {sp.latex(un)}, \quad S_{{{n}}} = {sp.latex(sn)}"
        )
        return SequenceDraft(
            steps=steps,
            kind="arith",
            sigma_value=None,
            un_value=un,
            sn_value=sn,
            final_answer_latex=final_tex,
        )

    def _solve_geometric(self, parsed: ParsedSequence) -> Optional[SequenceDraft]:
        if parsed.u1 is None or parsed.step_param is None or parsed.n is None:
            return None
        u1 = parsed.u1
        q = parsed.step_param
        n = parsed.n

        un = sp.simplify(u1 * (q ** (n - 1)))
        is_q_one = sp.simplify(q - 1) == 0
        sn = sp.simplify(n * u1 if is_q_one else u1 * (1 - q**n) / (1 - q))

        km_un, en_un = kp.seq_geom_un_explanation()
        km_sn, en_sn = kp.seq_geom_sn_explanation(is_q_one)
        q_tex = f"({sp.latex(q)})" if (q.is_number and q < 0) or q.is_Rational and not q.is_Integer else sp.latex(q)

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"u_{{{n}}} = u_1 \cdot q^{{{n}-1}} = {sp.latex(u1)} \cdot {q_tex}^{{{n - 1}}} = {sp.latex(un)}",
                explanation_km=km_un,
                explanation_en=en_un,
            )
        ]

        if parsed.target == "un":
            return SequenceDraft(
                steps=steps,
                kind="geom",
                sigma_value=None,
                un_value=un,
                sn_value=None,
                final_answer_latex=rf"u_{{{n}}} = {sp.latex(un)}",
            )

        if is_q_one:
            sn_tex = rf"S_{{{n}}} = {n} \cdot u_1 = {n} \cdot {sp.latex(u1)} = {sp.latex(sn)}"
        else:
            sn_tex = (
                rf"S_{{{n}}} = u_1 \cdot \frac{{1 - q^{{{n}}}}}{{1 - q}} "
                rf"= {sp.latex(u1)} \cdot \frac{{1 - {q_tex}^{{{n}}}}}{{1 - {sp.latex(q)}}} = {sp.latex(sn)}"
            )

        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=sn_tex,
                explanation_km=km_sn,
                explanation_en=en_sn,
            )
        )

        final_tex = (
            rf"S_{{{n}}} = {sp.latex(sn)}"
            if parsed.target == "sn"
            else rf"u_{{{n}}} = {sp.latex(un)}, \quad S_{{{n}}} = {sp.latex(sn)}"
        )
        return SequenceDraft(
            steps=steps,
            kind="geom",
            sigma_value=None,
            un_value=un,
            sn_value=sn,
            final_answer_latex=final_tex,
        )
