"""
Limits Classifier — KhmerMath

Implements `BaseSolver` for Topic #17 (MoEYS Grade 11–12 Limits, `domain = "limits"`):
Routes automatically in order of specificity across all 8 MoEYS limit solvers:
  1. Direct Substitution (`DirectSubSolver`)
  2. 0/0 Polynomial Factoring (`PolyFactorSolver`)
  3. 0/0 Radical Conjugates — Square & Cube Roots (`RadicalConjSolver`)
  4. ∞/∞ Rational Limits at Infinity (`InfinityRatSolver`)
  5. ∞ - ∞ and ∞/∞ Radical Limits at Infinity (`InfinityRadSolver`)
  6. One-Sided Infinite Limits c/0± (`OneSidedSolver`)
  7. Trigonometric Limits at 0 and a ≠ 0 (`TrigLimitsSolver`)
  8. Grade 12 Exponential & Logarithmic Limits (`ExpLogLimitsSolver`)

Every draft is independently verified by `verify_limit_solution()` (SymPy oracle).
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep, SolveResponse
from app.core.parser import ParsedLimit, is_limit_latex, parse_limit_latex
from app.core.verifier import verify_limit_solution
from app.solvers.base import BaseSolver, DraftStep, SolverDraft
from app.solvers.limits.advanced_limits import (
    EulerLimitsSolver,
    ExpLogFactorSolver,
    TwoSidedCZeroSolver,
    ZeroTimesInfTrigSolver,
)
from app.solvers.limits.direct_sub import DirectSubSolver
from app.solvers.limits.exp_log_limits import ExpLogLimitsSolver
from app.solvers.limits.infinity_rad import InfinityRadSolver
from app.solvers.limits.infinity_rat import InfinityRatSolver
from app.solvers.limits.one_sided import OneSidedSolver
from app.solvers.limits.poly_factor import PolyFactorSolver
from app.solvers.limits.radical_conj import RadicalConjSolver
from app.solvers.limits.trig_limits import TrigLimitsSolver
from app.templates import khmer_phrases as kp


class LimitsClassifier(BaseSolver):
    """Domain plugin for MoEYS Grade 11–12 Limits (Topic #17)."""

    domain = "limits"

    def __init__(self) -> None:
        self._sub_solvers = [
            DirectSubSolver(),
            PolyFactorSolver(),
            RadicalConjSolver(),
            InfinityRatSolver(),
            InfinityRadSolver(),
            OneSidedSolver(),
            TrigLimitsSolver(),
            ExpLogLimitsSolver(),
            EulerLimitsSolver(),
            ExpLogFactorSolver(),
            TwoSidedCZeroSolver(),
            ZeroTimesInfTrigSolver(),
        ]

    def can_solve(self, latex: str) -> bool:
        return is_limit_latex(latex)

    def solve(self, latex: str) -> SolveResponse:
        parsed = parse_limit_latex(latex)
        if parsed is None:
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
            )

        for sub_solver in self._sub_solvers:
            draft = sub_solver.try_solve(parsed)
            if draft is None:
                continue

            # Mandatory SymPy oracle verification before returning any solution
            if verify_limit_solution(parsed, draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=[item.step for item in draft.steps],
                    final_answer_latex=draft.final_answer_latex,
                )

            # Never return an unverified draft
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        # Fallback MoEYS composition: log combining (`ln A - ln B = ln(A/B)`) & finite sum splitting
        sum_draft = self._try_log_combine_and_finite_sum(parsed)
        if sum_draft is not None:
            if verify_limit_solution(parsed, sum_draft):
                return SolveResponse(
                    status="solved",
                    domain=self.domain,
                    problem_latex=latex,
                    steps=[item.step for item in sum_draft.steps],
                    final_answer_latex=sum_draft.final_answer_latex,
                )
            return SolveResponse(
                status="unsupported",
                domain=self.domain,
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_VERIFICATION_FAILED_KM,
                unsupported_reason_en=kp.UNSUPPORTED_VERIFICATION_FAILED_EN,
            )

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_LIMIT_FORM_KM,
            unsupported_reason_en=kp.UNSUPPORTED_LIMIT_FORM_EN,
        )

    def _combine_log_sum_terms(self, expr: sp.Expr) -> tuple[sp.Expr, bool]:
        """
        Combine matching logarithmic differences/sums inside an `sp.Add` expression:
        `c*ln(A) - c*ln(B) -> c*ln(A/B)` and `c*ln(A) + c*ln(B) -> c*ln(A*B)`.
        Returns `(combined_expr, did_combine)`.
        """
        if not isinstance(expr, sp.Add):
            return expr, False

        pos_logs: list[tuple[sp.Expr, sp.Expr]] = []  # (coeff, arg)
        neg_logs: list[tuple[sp.Expr, sp.Expr]] = []  # (positive_mag, arg)
        other_terms: list[sp.Expr] = []

        for term in expr.args:
            c, rest = term.as_coeff_Mul()
            if isinstance(rest, sp.log) and c.is_real and c != 0:
                if c.could_extract_minus_sign():
                    neg_logs.append((sp.simplify(-c), rest.args[0]))
                else:
                    pos_logs.append((sp.simplify(c), rest.args[0]))
            else:
                other_terms.append(term)

        if not pos_logs or (len(pos_logs) + len(neg_logs) < 2):
            return expr, False

        combined_terms: list[sp.Expr] = []
        used_neg: set[int] = set()
        did_combine = False

        for pc, parg in pos_logs:
            matched_idx: Optional[int] = None
            for j, (nc, narg) in enumerate(neg_logs):
                if j not in used_neg and sp.simplify(pc - nc) == 0:
                    matched_idx = j
                    break
            if matched_idx is not None:
                used_neg.add(matched_idx)
                _, narg = neg_logs[matched_idx]
                combined_terms.append(pc * sp.log(parg / narg))
                did_combine = True
            else:
                combined_terms.append(pc * sp.log(parg))

        for j, (nc, narg) in enumerate(neg_logs):
            if j not in used_neg:
                combined_terms.append(-nc * sp.log(narg))

        if not did_combine:
            return expr, False

        return sp.Add(*combined_terms, *other_terms), True

    def _try_solve_single_term(self, parsed_term: ParsedLimit) -> Optional[SolverDraft]:
        """Solve a single term using existing sub-solvers OR `c * ln(R(x))` continuity."""
        for sub_solver in self._sub_solvers:
            draft = sub_solver.try_solve(parsed_term)
            if draft is not None and not draft.is_dne:
                return draft

        # Simple rational `P(x) / Q(x) -> 0` at `x -> ±∞` when `deg(P) < deg(Q)` (e.g. `1/(2x - 1) -> 0`)
        if parsed_term.point in (sp.oo, -sp.oo):
            x = parsed_term.var
            num, den = sp.fraction(sp.together(parsed_term.expr))
            if den != 1 and den.has(x):
                try:
                    p_den = sp.Poly(sp.expand(den), x)
                    p_num = sp.Poly(sp.expand(num), x) if num.has(x) else None
                    deg_num = p_num.degree() if p_num is not None else 0
                    if p_den.degree() > deg_num and p_den.degree() >= 1:
                        var_tex = sp.latex(x)
                        pt_tex = r"+\infty" if parsed_term.point is sp.oo else r"-\infty"
                        orig_tex = sp.latex(parsed_term.expr)
                        zero = sp.Integer(0)
                        steps = [
                            DraftStep(
                                step=SolutionStep(
                                    step_number=1,
                                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                                    formal_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} = 0",
                                    explanation_km="ដោយដឺក្រេភាគយកតូចជាងដឺក្រេភាគបែង នោះលីមីតត្រង់ ±∞ ស្មើ 0។",
                                    explanation_en="Since numerator degree is less than denominator degree, the limit at ±∞ is 0.",
                                ),
                                sympy_expr=zero,
                                check_kind="evaluated",
                            )
                        ]
                        return SolverDraft(
                            steps=steps,
                            final_sympy_expr=zero,
                            final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} = 0",
                            allow_infinity=False,
                        )
                except (sp.PolynomialError, sp.GeneratorsNeeded):
                    pass

        # Continuity of logarithm: `c * ln(R(x)) -> c * ln(L)` when `lim R(x) = L > 0`
        c, rest = parsed_term.expr.as_independent(parsed_term.var, as_Add=False)
        if c != 0 and c.is_real and isinstance(rest, sp.log):
            inner_expr = rest.args[0]
            inner_parsed = ParsedLimit(
                var=parsed_term.var,
                point=parsed_term.point,
                expr=inner_expr,
                direction=parsed_term.direction,
                raw_latex=parsed_term.raw_latex,
                expr_latex=sp.latex(inner_expr),
            )
            inner_draft = self._try_solve_single_term(inner_parsed)
            if inner_draft is not None and inner_draft.final_sympy_expr.is_finite is True:
                inner_val = sp.simplify(inner_draft.final_sympy_expr)
                if inner_val.is_real and bool(inner_val > 0):
                    ans = sp.simplify(c * sp.log(inner_val))
                    var_tex = sp.latex(parsed_term.var)
                    pt_tex = (
                        r"+\infty"
                        if parsed_term.point is sp.oo
                        else (r"-\infty" if parsed_term.point == -sp.oo else sp.latex(parsed_term.point))
                    )
                    ans_tex = sp.latex(ans, ln_notation=True)
                    orig_tex = sp.latex(parsed_term.expr, ln_notation=True)
                    steps = [
                        DraftStep(
                            step=SolutionStep(
                                step_number=1,
                                formal_khmer_prefix=kp.FORMAL_WE_GET,
                                formal_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex}",
                                explanation_km="ប្រើភាពជាប់នៃអនុគមន៍លោការីត lim ln(u(x)) = ln(lim u(x))។",
                                explanation_en="Use continuity of logarithm: lim ln(u(x)) = ln(lim u(x)).",
                            ),
                            sympy_expr=parsed_term.expr,
                            check_kind="symbolic",
                        ),
                        DraftStep(
                            step=SolutionStep(
                                step_number=2,
                                formal_khmer_prefix="",
                                is_continuation=True,
                                formal_latex=f"= {ans_tex}",
                                explanation_km=f"ដោយសារលីមីតខាងក្នុងស្មើ {sp.latex(inner_val)} > 0 នោះលទ្ធផលស្មើ {ans_tex}។",
                                explanation_en=f"Since the inner limit is {sp.latex(inner_val)} > 0, the result is {ans_tex}.",
                            ),
                            sympy_expr=ans,
                            check_kind="evaluated",
                        ),
                    ]
                    return SolverDraft(
                        steps=steps,
                        final_sympy_expr=ans,
                        final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} {orig_tex} = {ans_tex}",
                        allow_infinity=False,
                    )
        return None

    def _try_log_combine_and_finite_sum(self, parsed: ParsedLimit) -> Optional[SolverDraft]:
        """
        Combine `ln(A) - ln(B) = ln(A/B)` and split finite additive limits:
        `lim (T_1 + T_2 + ...) = lim T_1 + lim T_2 + ...` when every term has a finite limit.
        """
        combined_expr, did_combine = self._combine_log_sum_terms(parsed.expr)
        var_tex = sp.latex(parsed.var)
        pt_tex = (
            r"+\infty"
            if parsed.point is sp.oo
            else (r"-\infty" if parsed.point == -sp.oo else sp.latex(parsed.point))
        )
        orig_tex = sp.latex(parsed.expr, ln_notation=True)

        # Case 1: Combined into a single term (e.g. pure `ln(A) - ln(B)`)
        if not isinstance(combined_expr, sp.Add):
            if not did_combine:
                # Could still be a standalone `c * ln(R(x))`
                if not parsed.expr.atoms(sp.log):
                    return None
                return self._try_solve_single_term(parsed)
            sub_parsed = ParsedLimit(
                var=parsed.var,
                point=parsed.point,
                expr=combined_expr,
                direction=parsed.direction,
                raw_latex=parsed.raw_latex,
                expr_latex=sp.latex(combined_expr, ln_notation=True),
            )
            single_draft = self._try_solve_single_term(sub_parsed)
            if single_draft is None or single_draft.final_sympy_expr.is_finite is not True:
                return None
            ans = sp.simplify(single_draft.final_sympy_expr)
            ans_tex = sp.latex(ans, ln_notation=True)
            steps = [
                DraftStep(
                    step=SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} \\left({orig_tex}\\right)",
                        explanation_km="សរសេរលីមីតដើម រួចផ្តុំលោការីតតាមរូបមន្ត ln A - ln B = ln(A/B)។",
                        explanation_en="State the limit and combine logarithms via ln A − ln B = ln(A/B).",
                    ),
                    sympy_expr=parsed.expr,
                    check_kind="symbolic",
                ),
                DraftStep(
                    step=SolutionStep(
                        step_number=2,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=f"= \\lim_{{{var_tex} \\to {pt_tex}}} {sp.latex(combined_expr, ln_notation=True)}",
                        explanation_km="អនុវត្តលក្ខណៈលោការីត ln A - ln B = ln(A/B) ដើម្បីបំបាត់រាងមិនកំណត់ ∞ - ∞។",
                        explanation_en="Apply ln A − ln B = ln(A/B) to eliminate the ∞ − ∞ indeterminate form.",
                    ),
                    sympy_expr=combined_expr,
                    check_kind="symbolic",
                ),
                DraftStep(
                    step=SolutionStep(
                        step_number=3,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=f"= {ans_tex}",
                        explanation_km=f"គណនាលីមីតខាងក្នុង រួចទាញបានចម្លើយ {ans_tex}។",
                        explanation_en=f"Evaluate the inner limit to obtain {ans_tex}.",
                    ),
                    sympy_expr=ans,
                    check_kind="evaluated",
                ),
            ]
            return SolverDraft(
                steps=steps,
                final_sympy_expr=ans,
                final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} \\left({orig_tex}\\right) = {ans_tex}",
                allow_infinity=False,
            )

        # Case 2: Sum of 2+ terms where every term independently has a finite limit
        terms = list(combined_expr.args)
        if len(terms) < 2 or len(terms) > 5:
            return None

        term_vals: list[sp.Expr] = []
        term_limit_latexes: list[str] = []
        for idx, t_expr in enumerate(terms):
            t_parsed = ParsedLimit(
                var=parsed.var,
                point=parsed.point,
                expr=t_expr,
                direction=parsed.direction,
                raw_latex=parsed.raw_latex,
                expr_latex=sp.latex(t_expr, ln_notation=True),
            )
            t_draft = self._try_solve_single_term(t_parsed)
            if t_draft is None or t_draft.final_sympy_expr.is_finite is not True:
                return None
            val = sp.simplify(t_draft.final_sympy_expr)
            if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
                return None
            term_vals.append(val)
            t_tex = sp.latex(t_expr, ln_notation=True)
            prefix = " + " if idx > 0 else ""
            term_limit_latexes.append(f"{prefix}\\lim_{{{var_tex} \\to {pt_tex}}} {t_tex}")

        total_ans = sp.simplify(sp.Add(*term_vals))
        ans_tex = sp.latex(total_ans, ln_notation=True)
        eval_parts = " + ".join(sp.latex(v, ln_notation=True) for v in term_vals)

        steps: list[DraftStep] = [
            DraftStep(
                step=SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_WE_GET,
                    formal_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} \\left({orig_tex}\\right)",
                    explanation_km="សរសេរលីមីតដើម រួចផ្តុំលោការីត និងបំបែកជាផលបូកលីមីតកំណត់នីមួយៗ។",
                    explanation_en="State the limit, combine any log differences, and split into finite term limits.",
                ),
                sympy_expr=parsed.expr,
                check_kind="symbolic",
            )
        ]
        step_num = 2
        if did_combine:
            steps.append(
                DraftStep(
                    step=SolutionStep(
                        step_number=step_num,
                        formal_khmer_prefix="",
                        is_continuation=True,
                        formal_latex=f"= \\lim_{{{var_tex} \\to {pt_tex}}} \\left({sp.latex(combined_expr, ln_notation=True)}\\right)",
                        explanation_km="ប្រើរូបមន្ត ln A - ln B = ln(A/B) ដើម្បីបំបាត់រាងមិនកំណត់ ∞ - ∞។",
                        explanation_en="Apply ln A − ln B = ln(A/B) to remove the ∞ − ∞ indeterminate form.",
                    ),
                    sympy_expr=combined_expr,
                    check_kind="symbolic",
                )
            )
            step_num += 1

        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=f"= {''.join(term_limit_latexes)}",
                    explanation_km="បំបែកជាផលបូកលីមីត ព្រោះលីមីតនៃតួនីមួយៗសុទ្ធតែកំណត់។",
                    explanation_en="Split the limit of the sum since each term has a finite limit.",
                ),
                sympy_expr=combined_expr,
                check_kind="symbolic",
            )
        )
        step_num += 1

        final_eval_tex = f"= {eval_parts} = {ans_tex}" if eval_parts != ans_tex else f"= {ans_tex}"
        steps.append(
            DraftStep(
                step=SolutionStep(
                    step_number=step_num,
                    formal_khmer_prefix="",
                    is_continuation=True,
                    formal_latex=final_eval_tex,
                    explanation_km=f"គណនាលីមីតតួនីមួយៗ រួចបូកបញ្ចូលគ្នាបាន {ans_tex}។",
                    explanation_en=f"Evaluate each term limit and sum them to get {ans_tex}.",
                ),
                sympy_expr=total_ans,
                check_kind="evaluated",
            )
        )
        return SolverDraft(
            steps=steps,
            final_sympy_expr=total_ans,
            final_answer_latex=f"\\lim_{{{var_tex} \\to {pt_tex}}} \\left({orig_tex}\\right) = {ans_tex}",
            allow_infinity=False,
        )
