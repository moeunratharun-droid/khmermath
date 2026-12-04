"""
Combinatorics Solver — KhmerMath (Batch 4 — MoEYS Grade 11–12 & BacII)

Solves:
  1. Factorials & factorial ratios (`n!`, `0!`, `\\frac{8!}{6!}`, `5! + 3!`)
  2. Arrangements / Permutations (`A_n^k`, `P(n, k)`)
  3. Combinations (`C_n^k`, `\\binom{n}{k}`)
  4. Combinatorial equations in `n` (`C_n^2 = 15`, `A_n^2 = 20`, `\\frac{n!}{(n-2)!} = 30`)

Every result is returned as an unverified `CombinatoricsDraft` and independently
checked by `verify_combinatorics_solution()` before reaching the student.
"""

from typing import Optional

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedCombinatorics
from app.solvers.base import CombinatoricsDraft
from app.templates import khmer_phrases as kp


def _factor_chain_latex(high: int, low_exclusive: int) -> str:
    """Format descending product `high \\cdot (high-1) \\cdots (low_exclusive+1)`."""
    count = high - low_exclusive
    if count <= 0:
        return "1"
    if count <= 6:
        return r" \cdot ".join(str(x) for x in range(high, low_exclusive, -1))
    return rf"{high} \cdot {high - 1} \cdots {low_exclusive + 1}"


class CombinatoricsSolver:
    """MoEYS Grade 11–12 Combinatorics solver producing SymPy-verified drafts."""

    def try_solve(self, parsed: ParsedCombinatorics) -> Optional[CombinatoricsDraft]:
        if parsed.kind == "factorial" and parsed.n_val is not None:
            return self._solve_factorial(parsed.n_val)
        if parsed.kind == "ratio" and parsed.ratio_pair is not None:
            return self._solve_ratio(*parsed.ratio_pair)
        if parsed.kind == "arrangement" and parsed.n_val is not None and parsed.k_val is not None:
            return self._solve_arrangement(parsed.n_val, parsed.k_val)
        if parsed.kind == "combination" and parsed.n_val is not None and parsed.k_val is not None:
            return self._solve_combination(parsed.n_val, parsed.k_val)
        if parsed.kind == "expr" and parsed.expr is not None:
            return self._solve_compound_expr(parsed)
        if parsed.kind == "equation":
            return self._solve_equation(parsed)
        return None

    def _solve_factorial(self, n: int) -> CombinatoricsDraft:
        val = sp.factorial(n)
        km, en = kp.comb_factorial_def_explanation(n)
        steps: list[SolutionStep] = []
        if n in (0, 1):
            steps.append(
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"{n}! = 1",
                    explanation_km=km,
                    explanation_en=en,
                )
            )
        else:
            chain = _factor_chain_latex(n, 0)
            steps.append(
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"{n}! = {chain}",
                    explanation_km=km,
                    explanation_en=en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {sp.latex(val)}",
                    explanation_km="គណនាផលគុណទាំងអស់ដើម្បីទទួលបានតម្លៃចុងក្រោយ។",
                    explanation_en="Multiply the integer factors to obtain the exact factorial value.",
                )
            )
        return CombinatoricsDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            accepted_roots=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_ratio(self, a: int, b: int) -> CombinatoricsDraft:
        val = sp.simplify(sp.factorial(a) / sp.factorial(b))
        steps: list[SolutionStep] = []
        if a == b:
            steps.append(
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\frac{{{a}!}}{{{b}!}} = 1",
                    explanation_km="ភាគយក និងភាគបែងស្មើគ្នា ដូច្នេះផលធៀបស្មើ 1។",
                    explanation_en="Numerator and denominator are identical, so the ratio equals 1.",
                )
            )
        elif a > b:
            chain = _factor_chain_latex(a, b)
            km, en = kp.comb_factorial_cancel_explanation(a, b)
            steps.append(
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\frac{{{a}!}}{{{b}!}} = \frac{{{chain} \cdot {b}!}}{{{b}!}} = {chain}",
                    explanation_km=km,
                    explanation_en=en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {sp.latex(val)}",
                    explanation_km="គណនាផលគុណកត្តាដែលនៅសល់។",
                    explanation_en="Multiply the remaining factors after cancellation.",
                )
            )
        else:
            chain = _factor_chain_latex(b, a)
            km, en = kp.comb_factorial_cancel_explanation(b, a)
            steps.append(
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=rf"\frac{{{a}!}}{{{b}!}} = \frac{{{a}!}}{{{chain} \cdot {a}!}} = \frac{{1}}{{{chain}}}",
                    explanation_km=km,
                    explanation_en=en,
                )
            )
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=rf"= {sp.latex(val)}",
                    explanation_km="គណនាភាគបែងដើម្បីទទួលបានប្រភាគសម្រួលចុងក្រោយ។",
                    explanation_en="Compute the denominator to obtain the exact simplified fraction.",
                )
            )

        return CombinatoricsDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            accepted_roots=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_arrangement(self, n: int, k: int) -> CombinatoricsDraft:
        val = sp.ff(n, k)
        diff = n - k
        km_f, en_f = kp.comb_arrangement_formula_explanation(n, k)
        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="តាមរូបមន្ត",
                formal_latex=rf"A_{{{n}}}^{{{k}}} = \frac{{{n}!}}{{({n}-{k})!}} = \frac{{{n}!}}{{{diff}!}}",
                explanation_km=km_f,
                explanation_en=en_f,
            )
        ]

        if k == 0:
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=rf"A_{{{n}}}^{{0}} = \frac{{{n}!}}{{{n}!}} = 1",
                    explanation_km="ចម្លាស់នៃ 0 ធាតុជានិច្ចកាលស្មើ 1។",
                    explanation_en="Arranging 0 elements always equals 1.",
                )
            )
        else:
            chain = _factor_chain_latex(n, diff)
            km_c, en_c = kp.comb_factorial_cancel_explanation(n, diff)
            if diff == 0:
                cancel_tex = rf"= \frac{{{chain}}}{{0!}} = {sp.latex(val)}"
            else:
                cancel_tex = rf"= \frac{{{chain} \cdot {diff}!}}{{{diff}!}} = {chain} = {sp.latex(val)}"
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=cancel_tex,
                    explanation_km=km_c,
                    explanation_en=en_c,
                )
            )

        return CombinatoricsDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            accepted_roots=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_combination(self, n: int, k: int) -> CombinatoricsDraft:
        val = sp.binomial(n, k)
        diff = n - k
        km_f, en_f = kp.comb_combination_formula_explanation(n, k)
        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix="តាមរូបមន្ត",
                formal_latex=rf"C_{{{n}}}^{{{k}}} = \frac{{{n}!}}{{{k}!({n}-{k})!}} = \frac{{{n}!}}{{{k}! \cdot {diff}!}}",
                explanation_km=km_f,
                explanation_en=en_f,
            )
        ]

        if k == 0 or k == n:
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=rf"C_{{{n}}}^{{{k}}} = 1",
                    explanation_km="ដោយ 0! = 1 ភាគយក និងភាគបែងសម្រួលគ្នាអស់ នៅសល់ 1។",
                    explanation_en="Since 0! = 1, the factorials cancel completely leaving 1.",
                )
            )
        else:
            big = max(k, diff)
            small = min(k, diff)
            num_chain = _factor_chain_latex(n, big)
            num_prod = sp.ff(n, small)
            den_val = sp.factorial(small)
            km_c, en_c = kp.comb_factorial_cancel_explanation(n, big)
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=(
                        rf"= \frac{{{num_chain} \cdot {big}!}}{{{small}! \cdot {big}!}} "
                        rf"= \frac{{{sp.latex(num_prod)}}}{{{sp.latex(den_val)}}} = {sp.latex(val)}"
                    ),
                    explanation_km=km_c,
                    explanation_en=en_c,
                )
            )

        return CombinatoricsDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            accepted_roots=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_compound_expr(self, parsed: ParsedCombinatorics) -> Optional[CombinatoricsDraft]:
        assert parsed.expr is not None
        val = sp.simplify(parsed.expr.doit())
        if val.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            return None

        # Evaluate each combinatorial atom individually for a clear intermediate step
        eval_sub = parsed.expr
        atom_notes: list[str] = []
        for atom in sorted(
            parsed.expr.atoms(sp.factorial) | parsed.expr.atoms(sp.ff) | parsed.expr.atoms(sp.binomial),
            key=lambda a: str(a),
        ):
            aval = sp.simplify(atom.doit())
            eval_sub = eval_sub.subs(atom, aval)
            if isinstance(atom, sp.factorial):
                atom_notes.append(rf"{sp.latex(atom.args[0])}! = {sp.latex(aval)}")
            elif isinstance(atom, sp.ff):
                atom_notes.append(rf"A_{{{sp.latex(atom.args[0])}}}^{{{sp.latex(atom.args[1])}}} = {sp.latex(aval)}")
            elif isinstance(atom, sp.binomial):
                atom_notes.append(rf"C_{{{sp.latex(atom.args[0])}}}^{{{sp.latex(atom.args[1])}}} = {sp.latex(aval)}")

        km_e, en_e = kp.comb_expr_eval_explanation()
        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=r", \quad ".join(atom_notes) if atom_notes else sp.latex(parsed.expr),
                explanation_km=km_e,
                explanation_en=en_e,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=rf"{parsed.raw_latex} = {sp.latex(val)}",
                explanation_km="ជំនួសតម្លៃនីមួយៗចូលកន្សោមដើម រួចគណនាលទ្ធផលចុងក្រោយ។",
                explanation_en="Substitute each evaluated term back into the expression to obtain the exact result.",
            ),
        ]
        return CombinatoricsDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            accepted_roots=None,
            final_answer_latex=sp.latex(val),
        )

    def _solve_equation(self, parsed: ParsedCombinatorics) -> Optional[CombinatoricsDraft]:
        if parsed.lhs is None or parsed.rhs is None or parsed.var is None:
            return None
        var = parsed.var
        v_name = var.name
        min_n = parsed.min_domain

        # Rewrite combinatorial equation as polynomial in var
        try:
            diff_expr = parsed.lhs - parsed.rhs
            poly_expr = sp.simplify(sp.combsimp(diff_expr.rewrite(sp.factorial)))
            num_poly, den_poly = sp.fraction(sp.together(poly_expr))
            num_expanded = sp.expand(num_poly)
            poly_obj = sp.Poly(num_expanded, var)
        except Exception:
            return None

        if poly_obj.degree() < 1 or poly_obj.degree() > 4:
            return None

        # Normalize leading coefficient positive for clean exam presentation
        if poly_obj.LC() < 0:
            num_expanded = -num_expanded
            poly_obj = sp.Poly(num_expanded, var)

        km_dom, en_dom = kp.comb_eq_domain_explanation(min_n)
        km_exp, en_exp = kp.comb_eq_expand_explanation()
        km_flt, en_flt = kp.comb_eq_filter_roots_explanation(min_n)

        # Build clear step-by-step expanded LHS = RHS
        lhs_poly = sp.expand(sp.combsimp(parsed.lhs.rewrite(sp.factorial)))
        rhs_poly = sp.expand(sp.combsimp(parsed.rhs.rewrite(sp.factorial)))

        steps: list[SolutionStep] = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_DOMAIN,
                formal_latex=rf"{v_name} \in \mathbb{{N}}, \; {v_name} \ge {min_n}",
                explanation_km=km_dom,
                explanation_en=en_dom,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"{sp.latex(lhs_poly)} = {sp.latex(rhs_poly)} \iff {sp.latex(num_expanded)} = 0",
                explanation_km=km_exp,
                explanation_en=en_exp,
            ),
        ]

        # Solve polynomial and classify accepted vs rejected roots
        raw_roots = sp.solve(num_expanded, var)
        accepted: list[int] = []
        root_notes: list[str] = []

        for r in raw_roots:
            r_s = sp.simplify(r)
            if r_s.is_Integer and int(r_s) >= min_n:
                iv = int(r_s)
                if sp.simplify(diff_expr.subs(var, iv).doit()) == 0:
                    if iv not in accepted:
                        accepted.append(iv)
                    root_notes.append(rf"{v_name} = {iv} \; (\text{{យក}})")
                else:
                    root_notes.append(rf"{v_name} = {sp.latex(r_s)} \; (\text{{មិនយក}})")
            else:
                root_notes.append(rf"{v_name} = {sp.latex(r_s)} \; (\text{{មិនយក}})")

        accepted.sort()
        factored = sp.factor(num_expanded)
        solve_latex = (
            rf"{sp.latex(factored)} = 0 \implies " + r", \quad ".join(root_notes)
            if factored != num_expanded and root_notes
            else (r", \quad ".join(root_notes) if root_notes else r"S = \emptyset")
        )
        steps.append(
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_THEREFORE_STEP,
                formal_latex=solve_latex,
                explanation_km=km_flt,
                explanation_en=en_flt,
            )
        )

        if not accepted:
            final_tex = r"S = \emptyset"
            steps.append(
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=r"\text{សមីការគ្មានឫស} \quad (S = \emptyset)",
                    explanation_km="គ្មានឫសណាមួយផ្ទៀងផ្ទាត់លក្ខខណ្ឌចំនួនគត់ធម្មជាតិទេ។",
                    explanation_en="No root satisfies the natural-number domain condition.",
                )
            )
        elif len(accepted) == 1:
            final_tex = rf"{v_name} = {accepted[0]}"
            steps.append(
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=final_tex,
                    explanation_km=f"ឫសតែមួយគត់ដែលផ្ទៀងផ្ទាត់លក្ខខណ្ឌគឺ {v_name} = {accepted[0]}។",
                    explanation_en=f"The unique valid natural-number solution is {v_name} = {accepted[0]}.",
                )
            )
        else:
            final_tex = ", \\; ".join(rf"{v_name}_{{{i}}} = {val}" for i, val in enumerate(accepted, start=1))
            steps.append(
                SolutionStep(
                    step_number=4,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=final_tex,
                    explanation_km="ឫសទាំងអស់ខាងលើផ្ទៀងផ្ទាត់លក្ខខណ្ឌ និងសមីការដើម។",
                    explanation_en="All listed natural-number roots satisfy the domain and original equation.",
                )
            )

        return CombinatoricsDraft(
            steps=steps,
            kind="equation",
            numeric_value=None,
            accepted_roots=accepted,
            final_answer_latex=final_tex,
        )
