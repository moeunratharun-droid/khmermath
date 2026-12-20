"""
Abstract BaseSolver Interface — KhmerMath

Every MoEYS math domain (Limits, Equations, Trig, Derivatives, Integrals,
Complex Numbers) implements `BaseSolver` so it plugs into `MathRouter` cleanly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

import sympy as sp

from app.core.models import SolutionStep, SolveResponse


@dataclass
class DraftStep:
    """
    Internal solver step carrying both the rendered `SolutionStep` and the
    SymPy expression that `verifier.py` must check before returning to the user.

    - `check_kind == "symbolic"`: `sympy_expr` must be algebraically equivalent
      to the original problem expression.
    - `check_kind == "evaluated"`: `sympy_expr` must equal SymPy's ground-truth
      limit answer.
    """

    step: SolutionStep
    sympy_expr: sp.Expr
    check_kind: Literal["symbolic", "evaluated"]


@dataclass
class SolverDraft:
    """Unverified solution draft returned by a limit sub-solver for SymPy verification."""

    steps: list[DraftStep]
    final_sympy_expr: sp.Expr
    final_answer_latex: str
    allow_infinity: bool = False
    is_dne: bool = False


@dataclass
class EquationDraftStep:
    """
    Internal step for an algebraic equation solver.
    - `check_kind == "equation"`: `sympy_expr` is `lhs - rhs`, must equal original `lhs - rhs`.
    - `check_kind == "discriminant"`: `sympy_expr` must equal `b^2 - 4ac`.
    - `check_kind == "root"`: `sympy_expr` must be a verified real root of the equation.
    """

    step: SolutionStep
    sympy_expr: sp.Expr
    check_kind: Literal["equation", "discriminant", "root"]


@dataclass
class QuadraticDraft:
    """Unverified quadratic equation draft returned for independent SymPy verification."""

    steps: list[EquationDraftStep]
    standard_poly: sp.Expr
    a: sp.Expr
    b: sp.Expr
    c: sp.Expr
    discriminant: sp.Expr
    roots: list[sp.Expr]
    final_answer_latex: str
    complex_roots: list[sp.Expr] | None = None


@dataclass
class BiquadraticDraft:
    """Unverified biquadratic equation draft `ax^4 + bx^2 + c = 0` for SymPy verification."""

    steps: list[EquationDraftStep]
    standard_poly: sp.Expr
    a: sp.Expr
    b: sp.Expr
    c: sp.Expr
    roots: list[sp.Expr]
    final_answer_latex: str


@dataclass
class DerivativeDraftStep:
    """
    Internal step for a derivative solver.
    - `check_kind == "original"`: `sympy_expr` must equal the original function `f(x)`.
    - `check_kind == "first_derivative"`: `sympy_expr` must equal `sympy.diff(f(x), x)`.
    - `check_kind == "derivative"`: `sympy_expr` must equal `sympy.diff(f(x), x, order)`.
    """

    step: SolutionStep
    sympy_expr: sp.Expr
    check_kind: Literal["original", "first_derivative", "derivative"]


@dataclass
class DerivativeDraft:
    """Unverified derivative draft returned for independent SymPy `diff()` verification."""

    steps: list[DerivativeDraftStep]
    final_sympy_expr: sp.Expr
    final_answer_latex: str


@dataclass
class ArithmeticDraftStep:
    """Internal step for an arithmetic calculation, verified against exact SymPy value."""

    step: SolutionStep
    sympy_expr: sp.Expr


@dataclass
class ArithmeticDraft:
    """Unverified arithmetic draft returned for independent SymPy verification."""

    steps: list[ArithmeticDraftStep]
    original_sympy_expr: sp.Expr
    final_sympy_expr: sp.Expr
    final_answer_latex: str


@dataclass
class IntegralDraft:
    """Unverified indefinite or definite integral draft for SymPy verification."""

    steps: list[SolutionStep]
    antiderivative_expr: sp.Expr
    final_sympy_expr: sp.Expr  # antiderivative for indefinite; numeric/symbolic value for definite
    final_answer_latex: str
    is_definite: bool


@dataclass
class ODEDraft:
    """Unverified ODE solution draft (general or IVP) for independent SymPy verification."""

    steps: list[SolutionStep]
    general_solution_expr: sp.Expr  # y(x) in terms of x and C (or C_1, C_2), or particular IVP y(x)
    final_answer_latex: str
    constants: list[sp.Symbol]
    is_ivp: bool = False


@dataclass
class InequalityDraft:
    """Unverified inequality solution draft for independent SymPy solveset verification."""

    steps: list[SolutionStep]
    solution_set: sp.Set
    final_answer_latex: str


@dataclass
class LinearEquationDraft:
    """Unverified linear equation draft for independent SymPy solveset verification."""

    steps: list[SolutionStep]
    kind: Literal["unique", "infinite", "none"]
    root: sp.Expr | None
    final_answer_latex: str


@dataclass
class RationalEquationDraft:
    """Unverified fractional/rational equation draft for SymPy verification."""

    steps: list[SolutionStep]
    excluded_poles: list[sp.Expr]
    valid_roots: list[sp.Expr]
    kind: Literal["finite", "infinite", "none"]
    final_answer_latex: str


@dataclass
class System2x2Draft:
    """Unverified 2x2 linear system draft for SymPy `linsolve` verification."""

    steps: list[SolutionStep]
    kind: Literal["unique", "infinite", "none"]
    solution_pair: tuple[sp.Expr, sp.Expr] | None
    final_answer_latex: str


@dataclass
class PolynomialDraftStep:
    """Internal step for polynomial expand/factor/simplify verified against original expr."""

    step: SolutionStep
    sympy_expr: sp.Expr


@dataclass
class PolynomialDraft:
    """Unverified polynomial transformation draft for SymPy algebraic equivalence verification."""

    steps: list[PolynomialDraftStep]
    original_expr: sp.Expr
    final_expr: sp.Expr
    final_answer_latex: str


@dataclass
class NumberTheoryDraft:
    """Unverified GCD / LCM / Prime Factorization draft for SymPy verification."""

    steps: list[SolutionStep]
    op: Literal["prime_factor", "gcd", "lcm"]
    args: tuple[int, ...]
    result_value: int | None
    prime_factors: dict[int, int] | None
    final_answer_latex: str


@dataclass
class ExponentialDraft:
    """Unverified exponential equation or inequality draft for SymPy verification."""

    steps: list[SolutionStep]
    is_inequality: bool
    roots: list[sp.Expr] | None
    solution_set: sp.Set | None
    final_answer_latex: str


@dataclass
class LogarithmDraft:
    """Unverified logarithm evaluation, equation, or inequality draft for SymPy verification."""

    steps: list[SolutionStep]
    kind: Literal["numeric", "equation", "inequality"]
    numeric_value: sp.Expr | None
    roots: list[sp.Expr] | None
    solution_set: sp.Set | None
    domain_conditions: list[sp.Expr]
    final_answer_latex: str


@dataclass
class ComplexDraft:
    """Unverified complex number draft for independent SymPy complex verification."""

    steps: list[SolutionStep]
    kind: Literal["algebraic", "modulus", "argument", "trig_form", "equation", "sqrt"]
    final_expr: sp.Expr | None
    roots: list[sp.Expr] | None
    r_val: sp.Expr | None
    theta_val: sp.Expr | None
    final_answer_latex: str


@dataclass
class CombinatoricsDraft:
    """Unverified combinatorics draft (factorial, A_n^k, C_n^k, or equation in n)."""

    steps: list[SolutionStep]
    kind: Literal["numeric", "equation"]
    numeric_value: sp.Expr | None
    accepted_roots: list[int] | None
    final_answer_latex: str


@dataclass
class TrigEqDraft:
    """Unverified trigonometric equation draft for independent SymPy verification."""

    steps: list[SolutionStep]
    k_symbol: sp.Symbol
    families: list[sp.Expr]
    no_solution: bool
    final_answer_latex: str


@dataclass
class SequenceDraft:
    """Unverified finite sigma sum or arithmetic/geometric sequence draft."""

    steps: list[SolutionStep]
    kind: Literal["sigma", "arith", "geom"]
    sigma_value: sp.Expr | None
    un_value: sp.Expr | None
    sn_value: sp.Expr | None
    final_answer_latex: str


@dataclass
class ConicDraft:
    """Unverified axis-aligned Conic Section draft for independent SymPy verification."""

    steps: list[SolutionStep]
    conic_type: Literal["parabola", "ellipse", "hyperbola", "circle"]
    orientation: Literal["horizontal", "vertical", "none"]
    original_poly: sp.Expr  # expanded LHS - RHS in (x, y)
    canonical_poly: sp.Expr  # canonical LHS - RHS in (x, y)
    x_symbol: sp.Symbol
    y_symbol: sp.Symbol
    center_or_vertex: tuple[sp.Expr, sp.Expr]
    vertices: list[tuple[sp.Expr, sp.Expr]]
    foci: list[tuple[sp.Expr, sp.Expr]]
    p_val: sp.Expr | None = None
    directrix_axis: Literal["x", "y"] | None = None
    directrix_val: sp.Expr | None = None
    a_val: sp.Expr | None = None
    b_val: sp.Expr | None = None
    c_val: sp.Expr | None = None
    radius_val: sp.Expr | None = None
    eccentricity: sp.Expr | None = None
    asymptote_slope: sp.Expr | None = None
    final_answer_latex: str = ""


@dataclass
class Vector3DDraft:
    """Unverified 3D Vector & Space Geometry draft for independent SymPy verification."""

    steps: list[SolutionStep]
    kind: Literal[
        "dot",
        "cross",
        "magnitude",
        "angle",
        "triangle_area",
        "plane_point_normal",
        "plane_three_points",
        "point_plane_distance",
    ]
    vec_u: tuple[sp.Expr, sp.Expr, sp.Expr] | None = None
    vec_v: tuple[sp.Expr, sp.Expr, sp.Expr] | None = None
    points: list[tuple[sp.Expr, sp.Expr, sp.Expr]] | None = None
    plane_coeffs: tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr] | None = None  # (a, b, c, d) for ax+by+cz+d=0
    scalar_result: sp.Expr | None = None
    vector_result: tuple[sp.Expr, sp.Expr, sp.Expr] | None = None
    angle_cos: sp.Expr | None = None
    angle_rad: sp.Expr | None = None
    final_answer_latex: str = ""


@dataclass
class ProbabilityDraft:
    """Unverified Formula Probability draft for independent SymPy verification."""

    steps: list[SolutionStep]
    kind: Literal[
        "combinatorial",
        "complement",
        "union",
        "intersection",
        "conditional",
        "product",
        "total_probability",
        "bayes",
        "binomial",
    ]
    result_prob: sp.Expr
    final_answer_latex: str
    combinatorial_num_expr: sp.Expr | None = None
    combinatorial_den_expr: sp.Expr | None = None
    given_probs: dict[str, sp.Expr] | None = None
    bayes_complement_target: bool = False
    binomial_n: int | None = None
    binomial_p: sp.Expr | None = None
    binomial_op: Literal["=", "<=", "<", ">=", ">"] | None = None
    binomial_k: int | None = None


@dataclass
class MatrixDraft:
    """Unverified Matrix Algebra draft for independent SymPy Matrix verification."""

    steps: list[SolutionStep]
    kind: Literal[
        "add",
        "sub",
        "scalar_mul",
        "mul",
        "transpose",
        "det",
        "inverse",
        "linear_system",
    ]
    matrix_a: sp.Matrix
    matrix_b: sp.Matrix | None = None
    scalar_k: sp.Expr | None = None
    result_matrix: sp.Matrix | None = None
    result_scalar: sp.Expr | None = None
    is_singular: bool = False
    final_answer_latex: str = ""


class BaseSolver(ABC):
    """Abstract base class for all MoEYS domain solvers."""

    domain: str = "unknown"

    @abstractmethod
    def can_solve(self, latex: str) -> bool:
        """Return True if this solver recognizes and handles the given LaTeX domain."""

    @abstractmethod
    def solve(self, latex: str) -> SolveResponse:
        """Solve and verify the problem, or return `status='unsupported'` cleanly."""
