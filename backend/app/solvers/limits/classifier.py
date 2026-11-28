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

from app.core.models import SolveResponse
from app.core.parser import is_limit_latex, parse_limit_latex
from app.core.verifier import verify_limit_solution
from app.solvers.base import BaseSolver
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

        return SolveResponse(
            status="unsupported",
            domain=self.domain,
            problem_latex=latex,
            unsupported_reason_km=kp.UNSUPPORTED_LIMIT_FORM_KM,
            unsupported_reason_en=kp.UNSUPPORTED_LIMIT_FORM_EN,
        )
