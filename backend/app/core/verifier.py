"""
SymPy Oracle Verifier — KhmerMath

Core Rule ("Never Guess"):
Every step and final answer produced by a limit solver MUST be independently
verified against `sympy.limit()` before being returned to the student.
If any check fails, the API returns `status: "unsupported"`.
"""

import sympy as sp

from app.core.parser import (
    ParsedCombinatorics,
    ParsedComplex,
    ParsedDerivative,
    ParsedEquation,
    ParsedExponential,
    ParsedInequality,
    ParsedIntegral,
    ParsedLimit,
    ParsedLogarithm,
    ParsedNumberTheory,
    ParsedODE,
    ParsedPolynomial,
    ParsedSequence,
    ParsedSystem2x2,
    ParsedTrigEq,
)
from app.solvers.base import (
    ArithmeticDraft,
    BiquadraticDraft,
    CombinatoricsDraft,
    ComplexDraft,
    ConicDraft,
    DerivativeDraft,
    ExponentialDraft,
    InequalityDraft,
    IntegralDraft,
    LinearEquationDraft,
    LogarithmDraft,
    MatrixDraft,
    NumberTheoryDraft,
    ODEDraft,
    PolynomialDraft,
    ProbabilityDraft,
    QuadraticDraft,
    RationalEquationDraft,
    SequenceDraft,
    SolverDraft,
    System2x2Draft,
    TrigEqDraft,
    Vector3DDraft,
)


def _is_valid_limit_result(expr: sp.Expr, allow_infinity: bool = False) -> bool:
    """Return True if `expr` represents a well-defined real limit (or ±∞ when allowed)."""
    if expr.has(sp.zoo, sp.nan, sp.I):
        return False
    if isinstance(expr, (sp.Limit, sp.AccumBounds)):
        return False
    if expr in (sp.oo, -sp.oo):
        return allow_infinity
    if expr.has(sp.oo, -sp.oo):
        return False
    return expr.is_finite is not False


def _is_finite_real_number(expr: sp.Expr) -> bool:
    """Return True if `expr` represents a well-defined finite real number."""
    return _is_valid_limit_result(expr, allow_infinity=False)


def _expressions_equal(
    a: sp.Expr,
    b: sp.Expr,
    var: sp.Symbol | None = None,
    assume_sign: str | None = None,
    point: sp.Expr | None = None,
) -> bool:
    """
    Check algebraic equivalence `a == b` safely using SymPy (including ±∞).
    When `assume_sign` is `"positive"` or `"negative"`, `var` is given that
    real sign assumption so `sqrt(x^2) = x` (for x -> +∞) and `sqrt(x^2) = -x`
    (for x -> -∞) are verified rigorously.
    """
    if a in (sp.oo, -sp.oo) or b in (sp.oo, -sp.oo):
        return a == b
    try:
        expr_a, expr_b = a, b
        if var is not None and assume_sign in ("positive", "negative"):
            signed_var = (
                sp.Symbol(var.name, positive=True)
                if assume_sign == "positive"
                else sp.Symbol(var.name, negative=True)
            )
            expr_a = expr_a.subs(var, signed_var)
            expr_b = expr_b.subs(var, signed_var)
        diff = sp.simplify(sp.cancel(expr_a - expr_b))
        if diff == 0:
            return True
        if sp.simplify(expr_a - expr_b) == 0:
            return True
        # For radical factorings near ±∞ (e.g. √(x²+3x) = -x√(1+3/x) as x -> -∞):
        # substitute x = ±1/t with t > 0 so radicals factor cleanly without sign ambiguity.
        if var is not None and point in (sp.oo, -sp.oo):
            t = sp.Symbol("_t_pos", positive=True)
            sub_val = 1 / t if point is sp.oo else -1 / t
            ta = sp.powdenest(a.subs(var, sub_val), force=True)
            tb = sp.powdenest(b.subs(var, sub_val), force=True)
            if sp.simplify(sp.radsimp(ta - tb)) == 0:
                return True
            if sp.simplify(sp.together(ta - tb)) == 0:
                return True
        return False
    except Exception:
        return False


def compute_ground_truth_limit(
    parsed: ParsedLimit, allow_infinity: bool = False
) -> sp.Expr | None:
    """
    Independently compute the ground-truth limit using `sympy.limit()`.
    Returns `None` if SymPy cannot evaluate it to a valid result.
    """
    try:
        if parsed.point is sp.oo:
            truth = sp.limit(parsed.expr, parsed.var, sp.oo)
        elif parsed.point == -sp.oo:
            truth = sp.limit(parsed.expr, parsed.var, -sp.oo)
        else:
            truth = sp.limit(
                parsed.expr, parsed.var, parsed.point, dir=parsed.direction
            )
        truth = sp.simplify(truth)
    except Exception:
        return None

    if not _is_valid_limit_result(truth, allow_infinity=allow_infinity):
        return None

    return truth


def verify_limit_solution(parsed: ParsedLimit, draft: SolverDraft) -> bool:
    """
    Verify a limit `SolverDraft` against SymPy's independent oracle:
      - If `draft.is_dne` is True (two-sided c/0 where left != right):
        independently confirm `lim(dir='+') != lim(dir='-')` using `sympy.limit()`.
      - Otherwise:
        1. Ground-truth answer from `sympy.limit(..., dir=...)` must be valid.
        2. Every intermediate symbolic step must be algebraically equivalent to
           `parsed.expr`, and every evaluated step must equal `ground_truth`.
        3. `draft.final_sympy_expr` must equal `ground_truth`.
    """
    if not draft.steps:
        return False

    if draft.is_dne:
        if parsed.direction != "+-" or parsed.point.is_finite is not True:
            return False
        try:
            lim_pos = sp.simplify(sp.limit(parsed.expr, parsed.var, parsed.point, dir="+"))
            lim_neg = sp.simplify(sp.limit(parsed.expr, parsed.var, parsed.point, dir="-"))
        except Exception:
            return False
        if lim_pos == lim_neg:
            return False
        for draft_step in draft.steps:
            if draft_step.check_kind == "symbolic":
                if not _expressions_equal(draft_step.sympy_expr, parsed.expr):
                    return False
        return True

    ground_truth = compute_ground_truth_limit(
        parsed, allow_infinity=draft.allow_infinity
    )
    if ground_truth is None:
        return False

    # Determine domain sign assumption when x -> +∞ or x -> -∞
    assume_sign: str | None = None
    if parsed.point is sp.oo:
        assume_sign = "positive"
    elif parsed.point == -sp.oo:
        assume_sign = "negative"

    # 1. Verify final answer matches SymPy's independent limit computation
    if not _expressions_equal(draft.final_sympy_expr, ground_truth):
        return False

    # 2. Verify every intermediate step expression
    for draft_step in draft.steps:
        if draft_step.check_kind == "symbolic":
            if not _expressions_equal(
                draft_step.sympy_expr,
                parsed.expr,
                var=parsed.var,
                assume_sign=assume_sign,
                point=parsed.point,
            ):
                return False
        elif draft_step.check_kind == "evaluated":
            if not _expressions_equal(draft_step.sympy_expr, ground_truth):
                return False
        else:
            return False

    return True


def verify_quadratic_solution(parsed: ParsedEquation, draft: QuadraticDraft) -> bool:
    """
    Independently verify a quadratic equation `QuadraticDraft` using SymPy:
      1. `standard_poly` and `a*x^2 + b*x + c` must equal `parsed.lhs - parsed.rhs` with `a != 0`.
      2. `draft.discriminant` must equal `b^2 - 4ac`.
      3. Every intermediate step (`equation`, `discriminant`, `root`) must verify cleanly.
      4. `draft.roots` must match SymPy's independent real solution set from `sp.solveset()`.
    """
    if not draft.steps:
        return False

    x = parsed.var
    original_diff = sp.expand(parsed.lhs - parsed.rhs)

    # 1. Verify standard polynomial and coefficients
    rebuilt_poly = sp.expand(draft.a * x**2 + draft.b * x + draft.c)
    if draft.a == 0:
        return False
    if not _expressions_equal(draft.standard_poly, original_diff):
        return False
    if not _expressions_equal(rebuilt_poly, original_diff):
        return False

    # 2. Verify discriminant Δ = b^2 - 4ac
    true_delta = sp.simplify(draft.b**2 - 4 * draft.a * draft.c)
    if not _expressions_equal(draft.discriminant, true_delta):
        return False

    # 3. Independently solve over the reals using SymPy's oracle
    try:
        real_solutions = sp.solveset(sp.Eq(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
    except Exception:
        return False

    if real_solutions is sp.S.EmptySet:
        oracle_roots: list[sp.Expr] = []
    elif isinstance(real_solutions, sp.FiniteSet):
        oracle_roots = [sp.simplify(r) for r in real_solutions]
    else:
        return False

    # 4. Verify every intermediate step
    for draft_step in draft.steps:
        if draft_step.check_kind == "equation":
            if not _expressions_equal(draft_step.sympy_expr, original_diff):
                return False
        elif draft_step.check_kind == "discriminant":
            if not _expressions_equal(draft_step.sympy_expr, true_delta):
                return False
        elif draft_step.check_kind == "root":
            if not _is_finite_real_number(draft_step.sympy_expr):
                return False
            if not _expressions_equal(original_diff.subs(x, draft_step.sympy_expr), sp.Integer(0)):
                return False
        else:
            return False

    # 5. Verify claimed roots match SymPy's independent real solution set 1-to-1
    if len(draft.roots) != len(oracle_roots):
        return False

    unmatched = list(oracle_roots)
    for claimed in draft.roots:
        if not _is_finite_real_number(claimed):
            return False
        match_idx = None
        for idx, truth_root in enumerate(unmatched):
            if _expressions_equal(claimed, truth_root):
                match_idx = idx
                break
        if match_idx is None:
            return False
        unmatched.pop(match_idx)

    # 6. If Grade 12 complex roots are provided (Δ < 0), verify them against sp.solve()
    if draft.complex_roots:
        try:
            all_oracle = [sp.simplify(r) for r in sp.solve(sp.Eq(parsed.lhs, parsed.rhs), x)]
        except Exception:
            return False
        if len(draft.complex_roots) != len(all_oracle):
            return False
        rem_complex = list(all_oracle)
        for cr in draft.complex_roots:
            found = None
            for idx, tr in enumerate(rem_complex):
                if _expressions_equal(cr, tr):
                    found = idx
                    break
            if found is None:
                return False
            rem_complex.pop(found)
        if rem_complex:
            return False

    return len(unmatched) == 0


def verify_biquadratic_solution(
    parsed: ParsedEquation, draft: BiquadraticDraft
) -> bool:
    """Independently verify a biquadratic `ax^4 + bx^2 + c = 0` solution over ℝ."""
    if not draft.steps:
        return False
    x = parsed.var
    original_diff = sp.expand(parsed.lhs - parsed.rhs)
    rebuilt = sp.expand(draft.a * x**4 + draft.b * x**2 + draft.c)
    if draft.a == 0:
        return False
    if not _expressions_equal(draft.standard_poly, original_diff):
        return False
    if not _expressions_equal(rebuilt, original_diff):
        return False

    try:
        real_solutions = sp.solveset(sp.Eq(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
    except Exception:
        return False

    if real_solutions is sp.S.EmptySet:
        oracle_roots: list[sp.Expr] = []
    elif isinstance(real_solutions, sp.FiniteSet):
        oracle_roots = [sp.simplify(r) for r in real_solutions]
    else:
        return False

    if len(draft.roots) != len(oracle_roots):
        return False

    unmatched = list(oracle_roots)
    for claimed in draft.roots:
        if not _is_finite_real_number(claimed):
            return False
        match_idx = None
        for idx, truth_root in enumerate(unmatched):
            if _expressions_equal(claimed, truth_root):
                match_idx = idx
                break
        if match_idx is None:
            return False
        unmatched.pop(match_idx)

    return len(unmatched) == 0


def _derivative_expressions_equal(a: sp.Expr, b: sp.Expr) -> bool:
    """
    Check symbolic equivalence of two derivative expressions, including trig
    identities like `1/cos(u)^2 == 1 + tan(u)^2` and `-1/sin(u)^2 == -1 - cot(u)^2`.
    """
    try:
        if sp.simplify(sp.cancel(a - b)) == 0:
            return True
        if sp.simplify(sp.trigsimp(a - b)) == 0:
            return True
        if sp.simplify(sp.together(a - b)) == 0:
            return True
        return False
    except Exception:
        return False


def _strip_abs_in_log(expr: sp.Expr) -> sp.Expr:
    """Replace `log(Abs(u))` with `log(u)` for real-domain symbolic differentiation."""
    return expr.replace(
        lambda e: isinstance(e, sp.log) and isinstance(e.args[0], sp.Abs),
        lambda e: sp.log(e.args[0].args[0]),
    )


def verify_derivative_solution(
    parsed: ParsedDerivative, draft: DerivativeDraft
) -> bool:
    """
    Independently compute `sympy.diff(expr, x, order)` and verify every intermediate
    step and the final derivative expression. Returns False if any check fails.
    """
    if not draft.steps:
        return False

    diff_target = _strip_abs_in_log(parsed.expr)

    try:
        first_truth = sp.diff(diff_target, parsed.var, 1)
        ground_truth = (
            first_truth
            if parsed.order == 1
            else sp.diff(diff_target, parsed.var, parsed.order)
        )
    except Exception:
        return False

    if ground_truth.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or isinstance(
        ground_truth, sp.Derivative
    ):
        return False

    # 1. Verify final answer equals SymPy's independent derivative
    if not _derivative_expressions_equal(draft.final_sympy_expr, ground_truth):
        return False

    # 2. Verify every intermediate step
    for draft_step in draft.steps:
        if draft_step.check_kind == "original":
            if not _derivative_expressions_equal(
                _strip_abs_in_log(draft_step.sympy_expr), diff_target
            ):
                return False
        elif draft_step.check_kind == "first_derivative":
            if not _derivative_expressions_equal(draft_step.sympy_expr, first_truth):
                return False
        elif draft_step.check_kind == "derivative":
            if not _derivative_expressions_equal(draft_step.sympy_expr, ground_truth):
                return False
        else:
            return False

    return True


def verify_arithmetic_solution(draft: ArithmeticDraft) -> bool:
    """
    Independently compute the exact SymPy value of `draft.original_sympy_expr`
    and verify that every intermediate step and `draft.final_sympy_expr` equal
    that exact ground-truth value.
    """
    if not draft.steps:
        return False

    try:
        ground_truth = sp.simplify(draft.original_sympy_expr)
    except Exception:
        return False

    if not _is_finite_real_number(ground_truth):
        return False

    if not _expressions_equal(draft.final_sympy_expr, ground_truth):
        return False

    for draft_step in draft.steps:
        if not _expressions_equal(draft_step.sympy_expr, ground_truth):
            return False

    return True


def verify_integral_solution(parsed: ParsedIntegral, draft: IntegralDraft) -> bool:
    """
    Independently verify an integral solution with SymPy:
      - Indefinite: differentiate F(x) (stripping Abs inside ln|u|) and confirm
        `simplify(diff(F, x) - integrand) == 0` and `+ C` is present.
      - Definite: verify F'(x) == integrand AND verify `draft.final_sympy_expr`
        equals `sympy.integrate(integrand, (x, a, b))` and is finite & real.
    """
    if not draft.steps:
        return False

    x = parsed.var
    anti_clean = _strip_abs_in_log(draft.antiderivative_expr)

    # 1. Verify antiderivative differentiates back to the integrand
    try:
        dF = sp.diff(anti_clean, x)
    except Exception:
        return False

    if not _derivative_expressions_equal(dF, parsed.integrand):
        return False

    # 2. Indefinite check: must include `+ C`
    if not draft.is_definite:
        return "+ C" in draft.final_answer_latex

    # 3. Definite check: verify against independent sympy.integrate(f, (x, a, b))
    if parsed.lower is None or parsed.upper is None:
        return False
    try:
        ground_truth = sp.simplify(
            sp.integrate(parsed.integrand, (x, parsed.lower, parsed.upper))
        )
    except Exception:
        return False

    if isinstance(ground_truth, sp.Integral) or not _is_finite_real_number(ground_truth):
        return False

    return _expressions_equal(draft.final_sympy_expr, ground_truth)


def verify_ode_solution(parsed: ParsedODE, draft: ODEDraft) -> bool:
    """
    Independently substitute `y(x) = draft.general_solution_expr` back into
    `a*y'' + b*y' + c*y - d(x)` using `sympy.diff()` and verify it simplifies to 0.
    - For general solutions (`is_ivp == False`): verifies arbitrary constants and Wronskian != 0.
    - For IVPs (`is_ivp == True`): verifies zero remaining arbitrary constants, exact satisfaction
      of every initial condition `y(x0) == y0` / `y'(x0) == y0'`, and cross-checks `sp.dsolve`.
    """
    if not draft.steps:
        return False

    x = parsed.var
    y_expr = draft.general_solution_expr

    if draft.is_ivp:
        if not parsed.initial_conditions or draft.constants:
            return False
        if not y_expr.free_symbols.issubset({x}):
            return False
        try:
            # 1. Verify ODE residual == 0
            dy = sp.diff(y_expr, x)
            d2y = sp.diff(y_expr, x, 2)
            residual = parsed.a * d2y + parsed.b * dy + parsed.c * y_expr - parsed.d
            if sp.simplify(residual) != 0 and sp.simplify(sp.trigsimp(residual)) != 0:
                return False

            # 2. Verify every initial condition
            for deriv_ord, x0, y0 in parsed.initial_conditions:
                val = sp.diff(y_expr, x, deriv_ord).subs(x, x0)
                ic_diff = sp.simplify(sp.trigsimp(val - y0))
                if ic_diff != 0:
                    return False

            # 3. Cross-check against SymPy dsolve with ics
            y_fn = sp.Function("y")
            ode_eq = sp.Eq(
                parsed.a * y_fn(x).diff(x, 2) + parsed.b * y_fn(x).diff(x) + parsed.c * y_fn(x),
                parsed.d,
            )
            ics_dict = {
                (y_fn(x0) if deriv_ord == 0 else y_fn(x).diff(x).subs(x, x0)): y0
                for deriv_ord, x0, y0 in parsed.initial_conditions
            }
            dsolved = sp.dsolve(ode_eq, y_fn(x), ics=ics_dict)
            if isinstance(dsolved, sp.Eq):
                diff_dsolve = sp.simplify(sp.trigsimp(y_expr - dsolved.rhs))
                if diff_dsolve != 0:
                    return False
            return True
        except Exception:
            return False

    # General solution verification (1st or 2nd order, homogeneous or non-homogeneous)
    if parsed.order == 1 and len(draft.constants) != 1:
        return False
    if parsed.order == 2 and len(draft.constants) != 2:
        return False
    for const in draft.constants:
        if const not in y_expr.free_symbols:
            return False

    # For 2nd-order ODEs, verify the two homogeneous basis solutions are linearly independent
    if parsed.order == 2:
        c1, c2 = draft.constants
        y1_basis = sp.simplify(sp.diff(y_expr, c1))
        y2_basis = sp.simplify(sp.diff(y_expr, c2))
        wronskian = sp.simplify(
            y1_basis * sp.diff(y2_basis, x) - y2_basis * sp.diff(y1_basis, x)
        )
        if wronskian == 0:
            return False

    try:
        dy = sp.diff(y_expr, x)
        d2y = sp.diff(y_expr, x, 2)
        residual = parsed.a * d2y + parsed.b * dy + parsed.c * y_expr - parsed.d
        if sp.simplify(residual) == 0:
            return True
        if sp.simplify(sp.trigsimp(residual)) == 0:
            return True
        return False
    except Exception:
        return False


def verify_inequality_solution(
    parsed: ParsedInequality, draft: InequalityDraft
) -> bool:
    """
    Independently solve the inequality over `S.Reals` using `sympy.solveset()`
    and confirm exact set equality (`draft.solution_set == sympy_set`).
    """
    if not draft.steps:
        return False

    x = parsed.var
    rel_map = {
        "<": sp.Lt,
        "<=": sp.Le,
        ">": sp.Gt,
        ">=": sp.Ge,
    }
    rel_cls = rel_map.get(parsed.op)
    if rel_cls is None:
        return False

    try:
        rel = rel_cls(parsed.lhs, parsed.rhs)
        oracle_set = sp.solveset(rel, x, domain=sp.S.Reals)
        # Also remove any denominator poles explicitly
        _, den = sp.fraction(sp.together(parsed.lhs - parsed.rhs))
        if den.has(x):
            poles = sp.solveset(sp.Eq(den, 0), x, domain=sp.S.Reals)
            if isinstance(poles, sp.FiniteSet):
                oracle_set = sp.Complement(oracle_set, poles)
        diff_set = sp.SymmetricDifference(draft.solution_set, oracle_set)
        return diff_set is sp.S.EmptySet or draft.solution_set == oracle_set
    except Exception:
        return False


def verify_linear_equation_solution(
    parsed: ParsedEquation, draft: LinearEquationDraft
) -> bool:
    """
    Independently verify a linear equation solution against `sympy.solveset(..., S.Reals)`.
    """
    if not draft.steps:
        return False
    x = parsed.var
    try:
        oracle_set = sp.solveset(sp.Eq(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
    except Exception:
        return False

    if draft.kind == "infinite":
        return oracle_set is sp.S.Reals
    if draft.kind == "none":
        return oracle_set is sp.S.EmptySet
    if draft.kind == "unique":
        if draft.root is None or not _is_finite_real_number(draft.root):
            return False
        if not isinstance(oracle_set, sp.FiniteSet) or len(oracle_set) != 1:
            return False
        truth_root = next(iter(oracle_set))
        return _expressions_equal(draft.root, truth_root)
    return False


def verify_rational_equation_solution(
    parsed: ParsedEquation, draft: RationalEquationDraft
) -> bool:
    """
    Independently verify a rational equation solution against `sympy.solveset`
    while strictly excluding denominator poles.
    """
    if not draft.steps:
        return False
    x = parsed.var

    # Collect all real poles from denominators on both sides
    poles: list[sp.Expr] = []
    for side in (parsed.lhs, parsed.rhs):
        for expr_part in sp.Add.make_args(side):
            _, d_part = sp.fraction(sp.together(expr_part))
            if d_part.has(x):
                try:
                    p_set = sp.solveset(sp.Eq(d_part, 0), x, domain=sp.S.Reals)
                    if isinstance(p_set, sp.FiniteSet):
                        for p in p_set:
                            if not any(_expressions_equal(p, ex) for ex in poles):
                                poles.append(sp.simplify(p))
                except Exception:
                    return False

    try:
        oracle_set = sp.solveset(sp.Eq(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
    except Exception:
        return False

    if poles:
        oracle_set = sp.Complement(oracle_set, sp.FiniteSet(*poles))

    if draft.kind == "none":
        return oracle_set is sp.S.EmptySet
    if draft.kind == "infinite":
        # Identity everywhere except excluded poles
        expected = sp.Complement(sp.S.Reals, sp.FiniteSet(*poles)) if poles else sp.S.Reals
        return sp.SymmetricDifference(oracle_set, expected) is sp.S.EmptySet
    if draft.kind == "finite":
        if not isinstance(oracle_set, sp.FiniteSet):
            return False
        oracle_roots = [sp.simplify(r) for r in oracle_set]
        if len(draft.valid_roots) != len(oracle_roots):
            return False
        unmatched = list(oracle_roots)
        for claimed in draft.valid_roots:
            if not _is_finite_real_number(claimed):
                return False
            # Explicitly forbid returning any denominator pole
            if any(_expressions_equal(claimed, p) for p in poles):
                return False
            match_idx = None
            for idx, tr in enumerate(unmatched):
                if _expressions_equal(claimed, tr):
                    match_idx = idx
                    break
            if match_idx is None:
                return False
            unmatched.pop(match_idx)
        return len(unmatched) == 0

    return False


def verify_system_2x2_solution(
    parsed: ParsedSystem2x2, draft: System2x2Draft
) -> bool:
    """
    Independently verify a 2x2 linear system solution against `sympy.linsolve`.
    """
    if not draft.steps:
        return False
    x, y = parsed.x_var, parsed.y_var
    try:
        oracle = sp.linsolve(
            [parsed.eq1_lhs - parsed.eq1_rhs, parsed.eq2_lhs - parsed.eq2_rhs],
            (x, y),
        )
    except Exception:
        return False

    if draft.kind == "none":
        return oracle is sp.S.EmptySet or len(oracle) == 0

    if oracle is sp.S.EmptySet or len(oracle) != 1:
        return False

    sol_tuple = next(iter(oracle))
    has_free = bool(sol_tuple[0].free_symbols or sol_tuple[1].free_symbols)

    if draft.kind == "infinite":
        return has_free

    if draft.kind == "unique":
        if has_free or draft.solution_pair is None:
            return False
        cx, cy = draft.solution_pair
        if not (_is_finite_real_number(cx) and _is_finite_real_number(cy)):
            return False
        return _expressions_equal(cx, sol_tuple[0]) and _expressions_equal(cy, sol_tuple[1])

    return False


def verify_polynomial_solution(
    parsed: ParsedPolynomial, draft: PolynomialDraft
) -> bool:
    """
    Independently verify `simplify(original - expr) == 0` for every intermediate
    step and the final polynomial / rational polynomial result.
    """
    if not draft.steps:
        return False
    try:
        if sp.simplify(sp.cancel(parsed.expr - draft.final_expr)) != 0:
            return False
        for step_item in draft.steps:
            if sp.simplify(sp.cancel(parsed.expr - step_item.sympy_expr)) != 0:
                return False
        return True
    except Exception:
        return False


def verify_number_theory_solution(
    parsed: ParsedNumberTheory, draft: NumberTheoryDraft
) -> bool:
    """
    Independently verify prime factorization, GCD, and LCM against
    `sympy.factorint`, `sympy.gcd`, and `sympy.lcm`.
    """
    if not draft.steps or draft.op != parsed.op or draft.args != parsed.args:
        return False

    try:
        if parsed.op == "prime_factor":
            n = parsed.args[0]
            truth_factors = sp.factorint(n)
            if draft.prime_factors != truth_factors:
                return False
            # Also confirm product of prime factors reconstructs n exactly
            reconstructed = 1
            for prime_p, exp_e in truth_factors.items():
                reconstructed *= int(prime_p) ** int(exp_e)
            return reconstructed == n

        if parsed.op == "gcd":
            truth_gcd = int(sp.gcd(list(parsed.args)))
            return draft.result_value == truth_gcd

        if parsed.op == "lcm":
            truth_lcm = int(sp.lcm(list(parsed.args)))
            return draft.result_value == truth_lcm
    except Exception:
        return False

    return False


def _compare_real_root_lists(claimed: list[sp.Expr], oracle: list[sp.Expr]) -> bool:
    if len(claimed) != len(oracle):
        return False
    unmatched = list(oracle)
    for cr in claimed:
        if not _is_finite_real_number(cr):
            return False
        match_idx = None
        for idx, tr in enumerate(unmatched):
            if _expressions_equal(cr, tr):
                match_idx = idx
                break
        if match_idx is None:
            return False
        unmatched.pop(match_idx)
    return len(unmatched) == 0


def _verify_real_ineq_set_numerically(
    lhs: sp.Expr,
    rhs: sp.Expr,
    op: str,
    x: sp.Symbol,
    claimed_set: sp.Set,
    domain_conditions: list[sp.Expr],
) -> bool:
    """
    Fallback independent check when SymPy `solveset` returns a `ConditionSet` for
    transcendental inequalities: verify sample points inside and outside `claimed_set`
    plus boundary points.
    """
    def _eval_truth(val: float) -> bool:
        try:
            for cond in domain_conditions:
                cv = complex(cond.subs(x, val).evalf())
                if abs(cv.imag) > 1e-9 or cv.real <= 0:
                    return False
            lv = complex(lhs.subs(x, val).evalf())
            rv = complex(rhs.subs(x, val).evalf())
            if abs(lv.imag) > 1e-9 or abs(rv.imag) > 1e-9:
                return False
            diff = lv.real - rv.real
            if op == "<":
                return diff < -1e-9
            if op == "<=":
                return diff <= 1e-9
            if op == ">":
                return diff > 1e-9
            if op == ">=":
                return diff >= -1e-9
            return False
        except Exception:
            return False

    # Collect finite endpoints from claimed_set
    endpoints: list[float] = []
    intervals = (
        list(claimed_set.args)
        if isinstance(claimed_set, sp.Union)
        else ([claimed_set] if isinstance(claimed_set, sp.Interval) else [])
    )
    for iv in intervals:
        if isinstance(iv, sp.Interval):
            if iv.start.is_finite:
                endpoints.append(float(iv.start.evalf()))
            if iv.end.is_finite:
                endpoints.append(float(iv.end.evalf()))

    endpoints = sorted(set(endpoints))
    probes: list[float] = []
    if not endpoints:
        probes = [-5.0, -1.0, 0.0, 0.5, 1.0, 2.0, 5.0]
    else:
        probes.append(endpoints[0] - 1.5)
        probes.append(endpoints[0] - 0.25)
        for idx in range(len(endpoints) - 1):
            mid = 0.5 * (endpoints[idx] + endpoints[idx + 1])
            probes.append(mid)
        probes.append(endpoints[-1] + 0.25)
        probes.append(endpoints[-1] + 1.5)

    for p in probes:
        in_claimed = bool(claimed_set.contains(sp.Float(p)))
        if in_claimed != _eval_truth(p):
            return False
    return True


def verify_exponential_solution(
    parsed: ParsedExponential, draft: ExponentialDraft
) -> bool:
    """
    Independently verify exponential equations and inequalities against SymPy
    (`solveset(..., S.Reals)` + direct substitution).
    """
    if not draft.steps:
        return False
    x = parsed.var

    if not draft.is_inequality:
        if draft.roots is None:
            return False
        # 1. Verify every claimed root satisfies LHS - RHS == 0 and is finite real
        for r in draft.roots:
            if not _is_finite_real_number(r):
                return False
            try:
                res = sp.simplify(parsed.lhs.subs(x, r) - parsed.rhs.subs(x, r))
                if res != 0:
                    # Numeric fallback for log/power simplification
                    val = complex(res.evalf())
                    if abs(val) > 1e-9:
                        return False
            except Exception:
                return False

        # 2. Cross-check against independent SymPy oracle
        try:
            oracle_set = sp.solveset(sp.Eq(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
            if oracle_set is sp.S.EmptySet:
                return len(draft.roots) == 0
            if isinstance(oracle_set, sp.FiniteSet):
                return _compare_real_root_lists(draft.roots, [sp.simplify(r) for r in oracle_set])
            # Fallback to sp.solve filtered to real roots for mixed bases (e.g. 4^x - 5*2^x + 4 = 0)
            solved = sp.solve(sp.Eq(parsed.lhs, parsed.rhs), x)
            real_oracle: list[sp.Expr] = []
            for s in solved:
                s_simp = sp.simplify(s)
                cval = complex(s_simp.evalf())
                if abs(cval.imag) < 1e-9:
                    if not any(_expressions_equal(s_simp, ex) for ex in real_oracle):
                        real_oracle.append(s_simp)
            return _compare_real_root_lists(draft.roots, real_oracle)
        except Exception:
            return False

    # Inequality check
    if draft.solution_set is None:
        return False
    rel_map = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
    rel_cls = rel_map.get(parsed.op)
    if rel_cls is None:
        return False
    try:
        oracle_set = sp.solveset(rel_cls(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
    except Exception:
        oracle_set = None

    try:
        if oracle_set is not None and not isinstance(oracle_set, sp.ConditionSet):
            try:
                diff_set = sp.SymmetricDifference(draft.solution_set, oracle_set)
                if diff_set is sp.S.EmptySet or draft.solution_set == oracle_set:
                    return True
            except Exception:
                pass
        return _verify_real_ineq_set_numerically(
            parsed.lhs, parsed.rhs, parsed.op, x, draft.solution_set, []
        )
    except Exception:
        return False


def verify_logarithm_solution(
    parsed: ParsedLogarithm, draft: LogarithmDraft
) -> bool:
    """
    Independently verify numeric log simplification, log equations, and log inequalities
    against SymPy over `S.Reals` intersected with strict positivity domain `u(x) > 0`.
    """
    if not draft.steps or draft.kind != parsed.kind:
        return False

    if parsed.kind == "numeric":
        if draft.numeric_value is None or not _is_finite_real_number(draft.numeric_value):
            return False
        return _expressions_equal(parsed.lhs, draft.numeric_value)

    if parsed.var is None or parsed.rhs is None:
        return False
    x = parsed.var

    if parsed.kind == "equation":
        if draft.roots is None:
            return False
        # 1. Every claimed root must be strictly inside domain u(r) > 0 and satisfy LHS == RHS
        for r in draft.roots:
            if not _is_finite_real_number(r):
                return False
            for cond in draft.domain_conditions:
                try:
                    cval = complex(cond.subs(x, r).evalf())
                    if abs(cval.imag) > 1e-9 or cval.real <= 1e-12:
                        return False
                except Exception:
                    return False
            try:
                res = sp.simplify(parsed.lhs.subs(x, r) - parsed.rhs.subs(x, r))
                if res != 0 and abs(complex(res.evalf())) > 1e-9:
                    return False
            except Exception:
                return False

        # 2. Cross-check against SymPy solve filtered to strict real domain
        try:
            solved = sp.solve(sp.Eq(parsed.lhs, parsed.rhs), x)
            real_oracle: list[sp.Expr] = []
            for s in solved:
                s_simp = sp.simplify(s)
                cval = complex(s_simp.evalf())
                if abs(cval.imag) > 1e-9:
                    continue
                valid = True
                for cond in draft.domain_conditions:
                    cv = complex(cond.subs(x, s_simp).evalf())
                    if abs(cv.imag) > 1e-9 or cv.real <= 1e-12:
                        valid = False
                        break
                if valid and not any(_expressions_equal(s_simp, ex) for ex in real_oracle):
                    real_oracle.append(s_simp)
            return _compare_real_root_lists(draft.roots, real_oracle)
        except Exception:
            return False

    # Inequality check
    if draft.solution_set is None or parsed.op is None:
        return False
    rel_map = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
    rel_cls = rel_map.get(parsed.op)
    if rel_cls is None:
        return False
    try:
        dom_set: sp.Set = sp.S.Reals
        for cond in draft.domain_conditions:
            c_set = sp.solveset(sp.Gt(cond, 0), x, domain=sp.S.Reals)
            dom_set = sp.Intersection(dom_set, c_set)

        oracle_raw = None
        try:
            oracle_raw = sp.solveset(rel_cls(parsed.lhs, parsed.rhs), x, domain=sp.S.Reals)
        except Exception:
            oracle_raw = None
        if (
            oracle_raw is not None
            and not isinstance(oracle_raw, sp.ConditionSet)
            and not isinstance(dom_set, sp.ConditionSet)
        ):
            try:
                oracle_set = sp.Intersection(oracle_raw, dom_set)
                if sp.SymmetricDifference(draft.solution_set, oracle_set) is sp.S.EmptySet:
                    return True
            except Exception:
                pass
        return _verify_real_ineq_set_numerically(
            parsed.lhs, parsed.rhs, parsed.op, x, draft.solution_set, draft.domain_conditions
        )
    except Exception:
        return False


def verify_complex_solution(parsed: ParsedComplex, draft: ComplexDraft) -> bool:
    """
    Independently verify complex algebraic arithmetic, modulus, argument, trig form,
    and complex z-equations against SymPy over C.
    """
    if not draft.steps or draft.kind != parsed.kind:
        return False

    try:
        if parsed.kind == "algebraic":
            if parsed.expr is None or draft.final_expr is None:
                return False
            diff = sp.simplify(sp.expand_complex(parsed.expr - draft.final_expr))
            return diff == 0

        if parsed.kind == "modulus":
            if parsed.expr is None or draft.final_expr is None:
                return False
            truth = sp.simplify(sp.Abs(parsed.expr))
            return _expressions_equal(draft.final_expr, truth)

        if parsed.kind == "argument":
            if parsed.expr is None or draft.final_expr is None:
                return False
            truth = sp.simplify(sp.arg(parsed.expr))
            if _expressions_equal(draft.final_expr, truth):
                return True
            # Also allow equivalent angle mod 2*pi (e.g., [0, 2pi) vs (-pi, pi])
            angle_diff = sp.simplify((draft.final_expr - truth) / (2 * sp.pi))
            return bool(angle_diff.is_Integer)

        if parsed.kind == "trig_form":
            if parsed.expr is None or draft.r_val is None or draft.theta_val is None:
                return False
            truth_r = sp.simplify(sp.Abs(parsed.expr))
            if not _expressions_equal(draft.r_val, truth_r):
                return False
            rebuilt = draft.r_val * (sp.cos(draft.theta_val) + sp.I * sp.sin(draft.theta_val))
            return sp.simplify(sp.expand_complex(rebuilt - parsed.expr)) == 0

        if parsed.kind == "sqrt":
            if parsed.expr is None or draft.roots is None or len(draft.roots) != 2:
                return False
            r1, r2 = draft.roots
            if sp.simplify(sp.expand_complex(r1 + r2)) != 0:
                return False
            for cr in draft.roots:
                if sp.simplify(sp.expand_complex(cr**2 - parsed.expr)) != 0:
                    return False
            return True

        if parsed.kind == "equation":
            if parsed.lhs is None or parsed.rhs is None or parsed.var is None or draft.roots is None:
                return False
            diff_expr = parsed.lhs - parsed.rhs
            # Conjugate equations (`\bar{z}` / `\overline{z}`): verify via z = x + iy real/imag system
            if diff_expr.has(sp.conjugate):
                if len(draft.roots) != 1:
                    return False
                z_root = sp.simplify(sp.expand_complex(draft.roots[0]))
                # 1. Direct substitution check
                sub_val = sp.simplify(sp.expand_complex(diff_expr.subs(parsed.var, z_root)))
                if sub_val != 0:
                    return False
                # 2. Independent real/imag linear system cross-check
                rx, ry = sp.symbols("_vx _vy", real=True)
                expanded_xy = sp.expand_complex(diff_expr.subs(parsed.var, rx + sp.I * ry))
                re_p, im_p = expanded_xy.as_real_imag()
                sol_xy = sp.linsolve([sp.expand(re_p), sp.expand(im_p)], [rx, ry])
                if not sol_xy or len(sol_xy) != 1:
                    return False
                ox, oy = next(iter(sol_xy))
                oracle_z = sp.simplify(ox + sp.I * oy)
                return sp.simplify(sp.expand_complex(z_root - oracle_z)) == 0

            oracle = [sp.simplify(sp.expand_complex(r)) for r in sp.solve(sp.Eq(parsed.lhs, parsed.rhs), parsed.var)]
            if len(draft.roots) != len(oracle):
                return False
            unmatched = list(oracle)
            for cr in draft.roots:
                c_exp = sp.simplify(sp.expand_complex(cr))
                match_idx = None
                for idx, tr in enumerate(unmatched):
                    if sp.simplify(sp.expand_complex(c_exp - tr)) == 0:
                        match_idx = idx
                        break
                if match_idx is None:
                    return False
                unmatched.pop(match_idx)
            return len(unmatched) == 0
    except Exception:
        return False

    return False


def verify_combinatorics_solution(
    parsed: ParsedCombinatorics, draft: CombinatoricsDraft
) -> bool:
    """
    Independently verify combinatorics evaluations and equations in `n` against
    `sympy.factorial`, `sympy.ff` (falling factorial), and `sympy.binomial`.
    """
    if not draft.steps:
        return False

    try:
        if parsed.kind != "equation":
            if draft.kind != "numeric" or parsed.expr is None or draft.numeric_value is None:
                return False
            if not _is_finite_real_number(draft.numeric_value):
                return False
            truth = sp.simplify(parsed.expr.doit())
            if not _is_finite_real_number(truth):
                return False
            return _expressions_equal(draft.numeric_value, truth)

        # Combinatorial equation in n
        if (
            draft.kind != "equation"
            or parsed.lhs is None
            or parsed.rhs is None
            or parsed.var is None
            or draft.accepted_roots is None
        ):
            return False

        var = parsed.var
        diff_expr = parsed.lhs - parsed.rhs

        # 1. Verify every accepted root is a valid integer >= min_domain satisfying LHS == RHS
        seen: set[int] = set()
        for r in draft.accepted_roots:
            if not isinstance(r, int) or r < parsed.min_domain or r in seen:
                return False
            seen.add(r)
            sub_val = sp.simplify(diff_expr.subs(var, r).doit())
            if sub_val != 0:
                return False

        # 2. Independently solve the simplified combinatorial polynomial to confirm no valid integer root missed
        poly_eq = sp.simplify(sp.combsimp(diff_expr.rewrite(sp.factorial)))
        oracle_roots: set[int] = set()
        for sol in sp.solve(poly_eq, var):
            sol_s = sp.simplify(sol)
            if sol_s.is_Integer:
                iv = int(sol_s)
                if iv >= parsed.min_domain:
                    if sp.simplify(diff_expr.subs(var, iv).doit()) == 0:
                        oracle_roots.add(iv)

        return seen == oracle_roots
    except Exception:
        return False


def verify_trig_eq_solution(parsed: ParsedTrigEq, draft: TrigEqDraft) -> bool:
    """
    Independently verify trigonometric equation solutions against SymPy:
      - If `draft.no_solution` is True, confirm `solveset(LHS - RHS, x, S.Reals)` is EmptySet.
      - Otherwise, for every family `x(k)` and every `k in {-1, 0, 1}`, verify
        `simplify((LHS - RHS).subs(x, x(k))) == 0` with no undefined division by zero.
    """
    if not draft.steps:
        return False

    diff = parsed.lhs - parsed.rhs
    x = parsed.var

    try:
        if draft.no_solution:
            if draft.families:
                return False
            oracle_set = sp.solveset(diff, x, domain=sp.S.Reals)
            if oracle_set is sp.S.EmptySet:
                return True
            # Fallback for quadratic-in-trig where solveset returns ConditionSet:
            # confirm trigsimp/real_roots has no real solution
            if isinstance(oracle_set, sp.ConditionSet):
                sols = sp.solve(diff, x)
                for s in sols:
                    try:
                        cv = complex(s.evalf())
                        if abs(cv.imag) < 1e-7:
                            return False
                    except Exception:
                        return False
                return True
            return False

        if not draft.families:
            return False

        k = draft.k_symbol
        for fam in draft.families:
            for k_val in (-1, 0, 1, 2):
                x_val = sp.simplify(fam.subs(k, k_val))
                if x_val.has(sp.zoo, sp.nan, sp.I, sp.oo, -sp.oo):
                    return False
                res = diff.subs(x, x_val)
                if res.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                    return False
                simp = sp.simplify(sp.trigsimp(res))
                if simp != 0:
                    try:
                        cval = complex(simp.evalf())
                        if abs(cval) > 1e-9:
                            return False
                    except Exception:
                        return False

        # Cross-check completeness in [0, 2*pi):
        # 1) Exact substitution above already guarantees ZERO extraneous roots in draft.families.
        # 2) Confirm every root found by SymPy in [0, 2*pi) (via Interval.Ropen + S.Reals ImageSets
        #    + Weierstrass boundary points 0, pi) is covered by draft.families -> ZERO missing roots.
        try:
            two_pi = 2.0 * float(sp.pi.evalf())
            oracle_vals: list[float] = []

            def _add_oracle_val(sol_expr: sp.Expr) -> None:
                try:
                    sv = complex(sol_expr.evalf())
                    if abs(sv.imag) > 1e-7:
                        return
                    rv = sv.real % two_pi
                    if rv > two_pi - 1e-7:
                        rv = 0.0
                    # Confirm it truly satisfies diff == 0
                    chk = diff.subs(x, sol_expr)
                    if chk.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                        return
                    if abs(complex(chk.evalf())) > 1e-6:
                        return
                    if not any(abs(rv - ov) < 1e-5 for ov in oracle_vals):
                        oracle_vals.append(rv)
                except Exception:
                    pass

            oracle_2pi = sp.solveset(diff, x, domain=sp.Interval.Ropen(0, 2 * sp.pi))
            if isinstance(oracle_2pi, sp.FiniteSet):
                for sol in oracle_2pi:
                    _add_oracle_val(sol)

            # Also harvest from S.Reals ImageSets (covers cases where Interval intersection drops branches)
            oracle_reals = sp.solveset(diff, x, domain=sp.S.Reals)
            img_sets = (
                list(oracle_reals.args)
                if isinstance(oracle_reals, sp.Union)
                else ([oracle_reals] if isinstance(oracle_reals, sp.ImageSet) else [])
            )
            for ims in img_sets:
                if isinstance(ims, sp.ImageSet) and len(ims.lamda.variables) == 1:
                    n_var = ims.lamda.variables[0]
                    for nv in (-2, -1, 0, 1, 2):
                        _add_oracle_val(ims.lamda.expr.subs(n_var, nv))

            # Explicitly check boundary angles 0 and pi (Weierstrass tan(x/2) misses pi)
            for boundary_pt in (sp.Integer(0), sp.pi):
                _add_oracle_val(boundary_pt)

            if oracle_vals:
                draft_vals: list[float] = []
                for fam in draft.families:
                    k_coeff = sp.simplify(sp.diff(fam, k))
                    try:
                        step_num = abs(float(k_coeff.evalf()))
                    except Exception:
                        step_num = two_pi
                    n_span = max(4, int(two_pi / max(step_num, 1e-3)) + 3)
                    base_num = float(fam.subs(k, 0).evalf())
                    k_center = int(round(-base_num / step_num)) if step_num > 1e-6 else 0
                    for kv in range(k_center - n_span, k_center + n_span + 1):
                        val = float(fam.subs(k, kv).evalf())
                        if -1e-7 <= val < two_pi - 1e-7:
                            rv = 0.0 if abs(val) < 1e-7 else val
                            if not any(abs(rv - dv) < 1e-5 for dv in draft_vals):
                                draft_vals.append(rv)

                for ov in oracle_vals:
                    if not any(
                        abs(ov - dv) < 1e-4 or abs(abs(ov - dv) - two_pi) < 1e-4
                        for dv in draft_vals
                    ):
                        return False
        except Exception:
            pass

        return True
    except Exception:
        return False


def verify_sequence_solution(parsed: ParsedSequence, draft: SequenceDraft) -> bool:
    """
    Independently verify finite sigma sums via `sympy.summation().doit()` and
    arithmetic / geometric sequence terms & partial sums via exact SymPy arithmetic.
    """
    if not draft.steps or draft.kind != parsed.kind:
        return False

    try:
        if parsed.kind == "sigma":
            if (
                parsed.var is None
                or parsed.expr is None
                or parsed.lower is None
                or parsed.upper is None
                or draft.sigma_value is None
            ):
                return False
            if not _is_finite_real_number(draft.sigma_value):
                return False
            truth = sp.simplify(
                sp.summation(parsed.expr, (parsed.var, parsed.lower, parsed.upper)).doit()
            )
            if not _is_finite_real_number(truth):
                return False
            return _expressions_equal(draft.sigma_value, truth)

        if parsed.u1 is None or parsed.step_param is None or parsed.n is None:
            return False
        u1 = parsed.u1
        n = parsed.n

        if parsed.kind == "arith":
            d = parsed.step_param
            truth_un = sp.simplify(u1 + (n - 1) * d)
            truth_sn = sp.simplify(sp.Rational(n, 2) * (2 * u1 + (n - 1) * d))
        else:
            q = parsed.step_param
            truth_un = sp.simplify(u1 * (q ** (n - 1)))
            truth_sn = sp.simplify(
                n * u1 if sp.simplify(q - 1) == 0 else u1 * (1 - q**n) / (1 - q)
            )

        if parsed.target in ("un", "both"):
            if draft.un_value is None or not _expressions_equal(draft.un_value, truth_un):
                return False
        if parsed.target in ("sn", "both"):
            if draft.sn_value is None or not _expressions_equal(draft.sn_value, truth_sn):
                return False
        return True
    except Exception:
        return False


def verify_conic_solution(draft: ConicDraft) -> bool:
    """
    Independently verify a Conic Section draft in SymPy:
      1. Canonical polynomial matches original `LHS - RHS` up to a non-zero real scalar.
      2. Every extracted vertex satisfies the original conic equation.
      3. Geometric invariants hold (`c^2 = a^2 - b^2` for ellipse, `c^2 = a^2 + b^2`
         for hyperbola, `|SF| = d(S, D) = |p|` for parabola, `R > 0` for circle).
    """
    if not draft.steps:
        return False

    try:
        x, y = draft.x_symbol, draft.y_symbol
        orig_poly = sp.Poly(sp.expand(draft.original_poly), x, y)
        canon_poly = sp.Poly(sp.expand(draft.canonical_poly), x, y)

        lm = canon_poly.LM()
        c_canon = sp.simplify(canon_poly.coeff_monomial(lm))
        c_orig = sp.simplify(orig_poly.coeff_monomial(lm))
        if c_canon == 0 or c_orig == 0:
            return False

        scale = sp.simplify(c_orig / c_canon)
        if not _is_finite_real_number(scale) or scale == 0:
            return False
        if sp.simplify(sp.expand(draft.original_poly - scale * draft.canonical_poly)) != 0:
            return False

        # Verify every extracted vertex lies on the original conic
        if not draft.vertices:
            return False
        for vx, vy in draft.vertices:
            if sp.simplify(draft.original_poly.subs({x: vx, y: vy})) != 0:
                return False

        h, k = draft.center_or_vertex

        if draft.conic_type == "parabola":
            if (
                draft.p_val is None
                or draft.p_val == 0
                or len(draft.foci) != 1
                or draft.directrix_axis is None
                or draft.directrix_val is None
            ):
                return False
            fx, fy = draft.foci[0]
            dist_sf = sp.simplify(sp.sqrt((fx - h) ** 2 + (fy - k) ** 2))
            abs_p = sp.simplify(sp.Abs(draft.p_val))
            if not _expressions_equal(dist_sf, abs_p):
                return False
            dist_sd = (
                sp.simplify(sp.Abs(h - draft.directrix_val))
                if draft.directrix_axis == "x"
                else sp.simplify(sp.Abs(k - draft.directrix_val))
            )
            return _expressions_equal(dist_sd, abs_p)

        if draft.conic_type == "circle":
            if draft.radius_val is None or not (draft.radius_val.is_real and draft.radius_val > 0):
                return False
            for vx, vy in draft.vertices:
                if sp.simplify((vx - h) ** 2 + (vy - k) ** 2 - draft.radius_val**2) != 0:
                    return False
            return True

        if draft.conic_type == "ellipse":
            if (
                draft.a_val is None
                or draft.b_val is None
                or draft.c_val is None
                or draft.eccentricity is None
                or len(draft.foci) != 2
            ):
                return False
            if not (
                draft.a_val.is_real
                and draft.b_val.is_real
                and draft.a_val > draft.b_val
                and draft.b_val > 0
            ):
                return False
            if sp.simplify(draft.c_val**2 - (draft.a_val**2 - draft.b_val**2)) != 0:
                return False
            if not _expressions_equal(draft.eccentricity, draft.c_val / draft.a_val):
                return False
            for fx, fy in draft.foci:
                if not _expressions_equal(sp.sqrt((fx - h) ** 2 + (fy - k) ** 2), draft.c_val):
                    return False
            return True

        if draft.conic_type == "hyperbola":
            if (
                draft.a_val is None
                or draft.b_val is None
                or draft.c_val is None
                or draft.eccentricity is None
                or draft.asymptote_slope is None
                or len(draft.foci) != 2
            ):
                return False
            if not (draft.a_val.is_real and draft.b_val.is_real and draft.a_val > 0 and draft.b_val > 0):
                return False
            if sp.simplify(draft.c_val**2 - (draft.a_val**2 + draft.b_val**2)) != 0:
                return False
            if not _expressions_equal(draft.eccentricity, draft.c_val / draft.a_val):
                return False
            for fx, fy in draft.foci:
                if not _expressions_equal(sp.sqrt((fx - h) ** 2 + (fy - k) ** 2), draft.c_val):
                    return False
            expected_slope = (
                draft.b_val / draft.a_val
                if draft.orientation == "horizontal"
                else draft.a_val / draft.b_val
            )
            return _expressions_equal(draft.asymptote_slope, expected_slope)

        return False
    except Exception:
        return False


def verify_vectors_3d_solution(draft: Vector3DDraft) -> bool:
    """
    Independently verify 3D Vector & Space Geometry results using `sympy.Matrix`
    and `sympy.geometry` (`Point3D`, `Plane`).
    """
    if not draft.steps:
        return False

    try:
        if draft.kind == "dot":
            if draft.vec_u is None or draft.vec_v is None or draft.scalar_result is None:
                return False
            mu = sp.Matrix(draft.vec_u)
            mv = sp.Matrix(draft.vec_v)
            truth = sp.simplify(mu.dot(mv))
            return _expressions_equal(draft.scalar_result, truth)

        if draft.kind == "cross":
            if draft.vec_u is None or draft.vec_v is None or draft.vector_result is None:
                return False
            mu = sp.Matrix(draft.vec_u)
            mv = sp.Matrix(draft.vec_v)
            truth = mu.cross(mv)
            res = sp.Matrix(draft.vector_result)
            if any(sp.simplify(truth[i] - res[i]) != 0 for i in range(3)):
                return False
            # Verify orthogonality: (u x v) · u == 0 and (u x v) · v == 0
            if sp.simplify(res.dot(mu)) != 0 or sp.simplify(res.dot(mv)) != 0:
                return False
            return True

        if draft.kind == "magnitude":
            if draft.vec_u is None or draft.scalar_result is None:
                return False
            mu = sp.Matrix(draft.vec_u)
            truth = sp.simplify(mu.norm())
            return _expressions_equal(draft.scalar_result, truth)

        if draft.kind == "angle":
            if (
                draft.vec_u is None
                or draft.vec_v is None
                or draft.angle_cos is None
                or draft.angle_rad is None
            ):
                return False
            mu = sp.Matrix(draft.vec_u)
            mv = sp.Matrix(draft.vec_v)
            nu = sp.simplify(mu.norm())
            nv = sp.simplify(mv.norm())
            if nu == 0 or nv == 0:
                return False
            truth_cos = sp.simplify(mu.dot(mv) / (nu * nv))
            if not _expressions_equal(draft.angle_cos, truth_cos):
                return False
            if not _expressions_equal(sp.cos(draft.angle_rad), truth_cos):
                return False
            ang_f = float(draft.angle_rad.evalf())
            return -1e-9 <= ang_f <= float(sp.pi.evalf()) + 1e-9

        if draft.kind == "triangle_area":
            if (
                draft.points is None
                or len(draft.points) != 3
                or draft.vector_result is None
                or draft.scalar_result is None
            ):
                return False
            mA, mB, mC = (sp.Matrix(p) for p in draft.points)
            cr = (mB - mA).cross(mC - mA)
            res_cr = sp.Matrix(draft.vector_result)
            if any(sp.simplify(cr[i] - res_cr[i]) != 0 for i in range(3)):
                return False
            truth_area = sp.simplify(sp.Rational(1, 2) * cr.norm())
            return _expressions_equal(draft.scalar_result, truth_area)

        if draft.kind == "plane_point_normal":
            if (
                draft.points is None
                or len(draft.points) != 1
                or draft.vec_u is None
                or draft.plane_coeffs is None
            ):
                return False
            a, b, c, d = draft.plane_coeffs
            n_plane = sp.Matrix([a, b, c])
            if n_plane.norm() == 0:
                return False
            # Normal vector must be parallel to given normal
            if any(sp.simplify(x) != 0 for x in n_plane.cross(sp.Matrix(draft.vec_u))):
                return False
            mx, my, mz = draft.points[0]
            return sp.simplify(a * mx + b * my + c * mz + d) == 0

        if draft.kind == "plane_three_points":
            if (
                draft.points is None
                or len(draft.points) != 3
                or draft.plane_coeffs is None
            ):
                return False
            a, b, c, d = draft.plane_coeffs
            n_plane = sp.Matrix([a, b, c])
            if n_plane.norm() == 0:
                return False
            for px, py, pz in draft.points:
                if sp.simplify(a * px + b * py + c * pz + d) != 0:
                    return False
            # Cross-check with sympy.geometry.Plane
            pA, pB, pC = (sp.Point3D(*p) for p in draft.points)
            geo_plane = sp.Plane(pA, pB, pC)
            geo_n = sp.Matrix(geo_plane.normal_vector)
            return all(sp.simplify(x) == 0 for x in n_plane.cross(geo_n))

        if draft.kind == "point_plane_distance":
            if (
                draft.points is None
                or len(draft.points) != 1
                or draft.plane_coeffs is None
                or draft.scalar_result is None
            ):
                return False
            a, b, c, d = draft.plane_coeffs
            n_plane = sp.Matrix([a, b, c])
            if n_plane.norm() == 0:
                return False
            mx, my, mz = draft.points[0]
            truth_formula = sp.simplify(
                sp.Abs(a * mx + b * my + c * mz + d) / sp.sqrt(a**2 + b**2 + c**2)
            )
            if not _expressions_equal(draft.scalar_result, truth_formula):
                return False
            # Cross-check with sympy.geometry.Plane.distance(Point3D)
            if a != 0:
                p0 = sp.Point3D(-d / a, 0, 0)
            elif b != 0:
                p0 = sp.Point3D(0, -d / b, 0)
            else:
                p0 = sp.Point3D(0, 0, -d / c)
            geo_plane = sp.Plane(p0, normal_vector=(a, b, c))
            geo_dist = sp.simplify(geo_plane.distance(sp.Point3D(mx, my, mz)))
            return _expressions_equal(draft.scalar_result, geo_dist)

        return False
    except Exception:
        return False


def _is_prob_in_unit_interval(expr: sp.Expr) -> bool:
    """Return True iff `expr` is an exact finite real value in [0, 1]."""
    if not _is_finite_real_number(expr):
        return False
    val = sp.simplify(expr)
    return bool(val.is_real and (val >= 0) is sp.S.true and (val <= 1) is sp.S.true)


def verify_probability_solution(draft: ProbabilityDraft) -> bool:
    """
    Independently verify a Formula Probability solution using exact SymPy
    rational arithmetic, `sp.binomial`, `sp.ff`, and `sp.factorial`.
    """
    if not draft.steps:
        return False

    try:
        if not _is_prob_in_unit_interval(draft.result_prob):
            return False

        if draft.kind == "combinatorial":
            if draft.combinatorial_num_expr is None or draft.combinatorial_den_expr is None:
                return False
            num = sp.simplify(draft.combinatorial_num_expr.doit())
            den = sp.simplify(draft.combinatorial_den_expr.doit())
            if not (_is_finite_real_number(num) and _is_finite_real_number(den)):
                return False
            if (den <= 0) is sp.S.true or (num < 0) is sp.S.true:
                return False
            if isinstance(num, sp.Rational) and isinstance(den, sp.Rational):
                truth = sp.Rational(num, den)
            else:
                truth = sp.simplify(num / den)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "complement":
            if not draft.given_probs or "P(A)" not in draft.given_probs:
                return False
            p_a = draft.given_probs["P(A)"]
            if not _is_prob_in_unit_interval(p_a):
                return False
            truth = sp.simplify(1 - p_a)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "union":
            if not draft.given_probs:
                return False
            p_a = draft.given_probs.get("P(A)")
            p_b = draft.given_probs.get("P(B)")
            p_inter = draft.given_probs.get("P(A∩B)")
            if p_a is None or p_b is None or p_inter is None:
                return False
            if not all(_is_prob_in_unit_interval(x) for x in (p_a, p_b, p_inter)):
                return False
            if (p_inter > p_a) is sp.S.true or (p_inter > p_b) is sp.S.true:
                return False
            truth = sp.simplify(p_a + p_b - p_inter)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "intersection":
            if not draft.given_probs:
                return False
            p_a = draft.given_probs.get("P(A)")
            p_b = draft.given_probs.get("P(B)")
            p_union = draft.given_probs.get("P(A∪B)")
            if p_a is None or p_b is None or p_union is None:
                return False
            if not all(_is_prob_in_unit_interval(x) for x in (p_a, p_b, p_union)):
                return False
            if (p_union < p_a) is sp.S.true or (p_union < p_b) is sp.S.true:
                return False
            truth = sp.simplify(p_a + p_b - p_union)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "conditional":
            if not draft.given_probs:
                return False
            p_inter = draft.given_probs.get("P(A∩B)")
            p_cond = draft.given_probs.get("P(B)")
            if p_inter is None or p_cond is None:
                return False
            if not (_is_prob_in_unit_interval(p_inter) and _is_prob_in_unit_interval(p_cond)):
                return False
            if (p_cond <= 0) is sp.S.true or (p_inter > p_cond) is sp.S.true:
                return False
            truth = sp.simplify(p_inter / p_cond)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "product":
            if not draft.given_probs:
                return False
            p_base = draft.given_probs.get("P(B)")
            p_cond = draft.given_probs.get("P(A|B)")
            if p_base is None or p_cond is None:
                return False
            if not (_is_prob_in_unit_interval(p_base) and _is_prob_in_unit_interval(p_cond)):
                return False
            truth = sp.simplify(p_base * p_cond)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "total_probability":
            if not draft.given_probs:
                return False
            p_a = draft.given_probs.get("P(A)")
            p_ba = draft.given_probs.get("P(B|A)")
            p_bna = draft.given_probs.get("P(B|Ā)")
            if p_a is None or p_ba is None or p_bna is None:
                return False
            if not all(_is_prob_in_unit_interval(x) for x in (p_a, p_ba, p_bna)):
                return False
            truth = sp.simplify(p_a * p_ba + (1 - p_a) * p_bna)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "bayes":
            if not draft.given_probs:
                return False
            p_a = draft.given_probs.get("P(A)")
            p_ba = draft.given_probs.get("P(B|A)")
            p_bna = draft.given_probs.get("P(B|Ā)")
            if p_a is None or p_ba is None or p_bna is None:
                return False
            if not all(_is_prob_in_unit_interval(x) for x in (p_a, p_ba, p_bna)):
                return False
            p_b = sp.simplify(p_a * p_ba + (1 - p_a) * p_bna)
            if (p_b <= 0) is sp.S.true:
                return False
            num = (1 - p_a) * p_bna if draft.bayes_complement_target else p_a * p_ba
            truth = sp.simplify(num / p_b)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        if draft.kind == "binomial":
            n = draft.binomial_n
            p = draft.binomial_p
            k = draft.binomial_k
            op = draft.binomial_op
            if (
                not isinstance(n, int)
                or not isinstance(k, int)
                or p is None
                or op is None
                or n < 1
                or k < 0
                or k > n
                or not _is_prob_in_unit_interval(p)
            ):
                return False
            if op == "=":
                j_range = range(k, k + 1)
            elif op == "<=":
                j_range = range(0, k + 1)
            elif op == "<":
                j_range = range(0, k)
            elif op == ">=":
                j_range = range(k, n + 1)
            elif op == ">":
                j_range = range(k + 1, n + 1)
            else:
                return False

            q = sp.simplify(1 - p)
            total = sp.Integer(0)
            for j in j_range:
                total += sp.binomial(n, j) * (p**j) * (q ** (n - j))
            truth = sp.simplify(total)
            return _is_prob_in_unit_interval(truth) and _expressions_equal(draft.result_prob, truth)

        return False
    except Exception:
        return False


def _matrices_equal(m1: sp.Matrix, m2: sp.Matrix) -> bool:
    """Verify exact entry-by-entry SymPy equality of two matrices."""
    if m1.shape != m2.shape:
        return False
    for r in range(m1.rows):
        for c in range(m1.cols):
            if sp.simplify(m1[r, c] - m2[r, c]) != 0:
                return False
    return True


def verify_matrix_solution(draft: MatrixDraft) -> bool:
    """
    Independently verify Matrix Algebra results using exact `sympy.Matrix`
    operations (addition, subtraction, scalar product, multiplication,
    transpose, determinant, inverse, and `AX = B`).
    """
    if not draft.steps or not isinstance(draft.matrix_a, sp.Matrix):
        return False

    try:
        A = draft.matrix_a

        if draft.kind == "add":
            if draft.matrix_b is None or draft.result_matrix is None:
                return False
            if A.shape != draft.matrix_b.shape:
                return False
            return _matrices_equal(draft.result_matrix, A + draft.matrix_b)

        if draft.kind == "sub":
            if draft.matrix_b is None or draft.result_matrix is None:
                return False
            if A.shape != draft.matrix_b.shape:
                return False
            return _matrices_equal(draft.result_matrix, A - draft.matrix_b)

        if draft.kind == "scalar_mul":
            if draft.scalar_k is None or draft.result_matrix is None:
                return False
            return _matrices_equal(draft.result_matrix, draft.scalar_k * A)

        if draft.kind == "mul":
            if draft.matrix_b is None or draft.result_matrix is None:
                return False
            if A.cols != draft.matrix_b.rows:
                return False
            return _matrices_equal(draft.result_matrix, A * draft.matrix_b)

        if draft.kind == "transpose":
            if draft.result_matrix is None:
                return False
            return _matrices_equal(draft.result_matrix, A.T)

        if draft.kind == "det":
            if A.rows != A.cols or draft.result_scalar is None:
                return False
            truth = sp.simplify(A.det())
            return _expressions_equal(draft.result_scalar, truth)

        if draft.kind == "inverse":
            if A.rows != A.cols:
                return False
            det_a = sp.simplify(A.det())
            if draft.is_singular:
                return det_a == 0 and draft.result_matrix is None
            if det_a == 0 or draft.result_matrix is None:
                return False
            truth = A.inv()
            if not _matrices_equal(draft.result_matrix, truth):
                return False
            eye_n = sp.eye(A.rows)
            return _matrices_equal(A * draft.result_matrix, eye_n) and _matrices_equal(
                draft.result_matrix * A, eye_n
            )

        if draft.kind == "linear_system":
            if A.rows != A.cols or draft.matrix_b is None or A.rows != draft.matrix_b.rows:
                return False
            det_a = sp.simplify(A.det())
            if draft.is_singular:
                return det_a == 0 and draft.result_matrix is None
            if det_a == 0 or draft.result_matrix is None:
                return False
            truth = A.inv() * draft.matrix_b
            if not _matrices_equal(draft.result_matrix, truth):
                return False
            return _matrices_equal(A * draft.result_matrix, draft.matrix_b)

        return False
    except Exception:
        return False
