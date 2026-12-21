"""
Auto-Router — KhmerMath

Detects the math domain of an incoming LaTeX problem and dispatches it to the
matching `BaseSolver` plugin. Any unrecognized or unsupported topic returns
`status="unsupported"` cleanly without crashing.

Priority order (zero routing collisions):
  Limits -> Integrals -> DiffEq -> Derivatives -> Complex Numbers
  -> Probability -> Matrices -> Combinatorics -> Sequences & Sums
  -> Exponentials -> Logarithms -> Trigonometric Equations
  -> Algebraic Inequalities -> 3D Vectors -> Systems of Equations
  -> Conics -> Single Equations -> Number Theory -> Polynomials -> Arithmetic
"""

from typing import Optional

from app.core.models import SolveResponse
from app.core.smart_actions import (
    enrich_response_with_actions,
    try_handle_smart_action,
)
from app.solvers.arithmetic.evaluator import ArithmeticSolver
from app.solvers.base import BaseSolver
from app.solvers.combinatorics.classifier import CombinatoricsClassifier
from app.solvers.complex_nums.classifier import ComplexNumbersClassifier
from app.solvers.conics.classifier import ConicsClassifier
from app.solvers.derivatives.classifier import DerivativesClassifier
from app.solvers.diff_eq.classifier import DiffEqClassifier
from app.solvers.equations.classifier import EquationsClassifier
from app.solvers.equations.systems import SystemsClassifier
from app.solvers.exponentials.classifier import ExponentialsClassifier
from app.solvers.inequalities.classifier import InequalitiesClassifier
from app.solvers.integrals.classifier import IntegralsClassifier
from app.solvers.limits.classifier import LimitsClassifier
from app.solvers.logarithms.classifier import LogarithmsClassifier
from app.solvers.matrices.classifier import MatricesClassifier
from app.solvers.number_theory.classifier import NumberTheoryClassifier
from app.solvers.polynomials.classifier import PolynomialsClassifier
from app.solvers.probability.classifier import ProbabilityClassifier
from app.solvers.sequences.classifier import SequencesClassifier
from app.solvers.trig_eq.classifier import TrigEqClassifier
from app.solvers.vectors_3d.classifier import Vectors3DClassifier
from app.templates import khmer_phrases as kp


class MathRouter:
    """Extensible registry of MoEYS domain solvers."""

    def __init__(self, solvers: list[BaseSolver] | None = None) -> None:
        self._solvers: list[BaseSolver] = (
            solvers
            if solvers is not None
            else [
                LimitsClassifier(),
                IntegralsClassifier(),
                DiffEqClassifier(),          # Must precede Derivatives/Equations for y'/y'' ODEs
                DerivativesClassifier(),
                ComplexNumbersClassifier(),  # Standalone `i` or complex `z`-equations
                ProbabilityClassifier(),     # Formula probability (combinatorial ratios, events, Bayes, X ~ B(n, p))
                MatricesClassifier(),        # Matrix algebra (1x1 to 3x3: arithmetic, det, inverse, AX = B)
                CombinatoricsClassifier(),   # Factorials, A_n^k, C_n^k, comb equations in n
                SequencesClassifier(),       # Finite sigma sums & arith/geom sequences
                ExponentialsClassifier(),    # Exp eq/ineq before algebraic eq/ineq
                LogarithmsClassifier(),      # Log eval/eq/ineq before algebraic eq/ineq
                TrigEqClassifier(),          # Trig equations before algebraic equations
                InequalitiesClassifier(),
                Vectors3DClassifier(),       # Must precede SystemsClassifier for comma-separated 3D geometry
                SystemsClassifier(),         # Must precede EquationsClassifier for 2x2 systems
                ConicsClassifier(),          # Axis-aligned 2-var degree-2 conics before single-var equations
                EquationsClassifier(),
                NumberTheoryClassifier(),    # Must precede Polynomials for gcd/lcm/factor/prime
                PolynomialsClassifier(),     # Must precede Arithmetic for algebraic x expressions
                ArithmeticSolver(),
            ]
        )

    def register(self, solver: BaseSolver) -> None:
        """Register an additional domain solver plugin."""
        self._solvers.append(solver)

    def _solve_standard(self, cleaned: str) -> SolveResponse:
        for solver in self._solvers:
            try:
                if solver.can_solve(cleaned):
                    return solver.solve(cleaned)
            except Exception:
                # Never crash on malformed or unexpected input
                return SolveResponse(
                    status="unsupported",
                    domain=solver.domain,
                    problem_latex=cleaned,
                    unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                    unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
                )

        return SolveResponse(
            status="unsupported",
            domain="unknown",
            problem_latex=cleaned,
            unsupported_reason_km=kp.UNSUPPORTED_NON_LIMIT_KM,
            unsupported_reason_en=kp.UNSUPPORTED_NON_LIMIT_EN,
        )

    def solve(self, latex: str, action: Optional[str] = None) -> SolveResponse:
        """Route `latex` to the first matching solver (with optional smart `action`)."""
        cleaned = latex.strip()
        if not cleaned:
            return SolveResponse(
                status="unsupported",
                domain="unknown",
                problem_latex=latex,
                unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
            )

        # Strip a single trailing `=` with nothing after it (e.g. `5 + 3 =`, `12 \div 4 =`)
        # so calculator-style arithmetic routes cleanly to ArithmeticSolver.
        if cleaned.count("=") == 1 and cleaned.endswith("="):
            cleaned = cleaned[:-1].strip()
            if not cleaned:
                return SolveResponse(
                    status="unsupported",
                    domain="unknown",
                    problem_latex=latex,
                    unsupported_reason_km=kp.UNSUPPORTED_PARSE_ERROR_KM,
                    unsupported_reason_en=kp.UNSUPPORTED_PARSE_ERROR_EN,
                )

        try:
            smart_res = try_handle_smart_action(
                cleaned, action, self._solve_standard
            )
            if smart_res is not None:
                return smart_res
        except Exception:
            # Never crash on malformed or unexpected input; fall back cleanly
            pass

        response = self._solve_standard(cleaned)
        try:
            return enrich_response_with_actions(cleaned, response)
        except Exception:
            return response


# Default singleton router used by the FastAPI endpoint
default_router = MathRouter()


def route_and_solve(latex: str, action: Optional[str] = None) -> SolveResponse:
    """Convenience entry point for solving a LaTeX expression."""
    return default_router.solve(latex, action=action)
