"""
Trigonometric Equations Solver — KhmerMath (Batch 4 — MoEYS Grade 11–12)

Solves:
  1. Basic equations: `sin(ax + b) = c`, `cos(ax + b) = c`, `tan(ax + b) = c`, `cot(ax + b) = c`
     with domain check (`|c| > 1 => S = empty`), exact special angles, and clean MoEYS
     special-case forms (0, ±1) + standard general solutions (`k in Z`).
  2. Homogeneous `a*sin(u) + b*cos(u) = 0` via division by `cos(u) != 0`.
  3. Quadratic-in-trig (`A*sin^2(u) + B*sin(u) + C = 0`, `cos`, `tan`, `cot`)
     plus Pythagorean identity rewrites (`sin^2(u) = 1 - cos^2(u)` and vice versa).

Every general solution family `x(k)` is returned in `TrigEqDraft` and independently
verified by `verify_trig_eq_solution()` against SymPy for `k in {-1, 0, 1}`.
"""

from typing import Optional

import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedTrigEq
from app.solvers.base import TrigEqDraft
from app.templates import khmer_phrases as kp

K_SYM = sp.Symbol("k", integer=True)

_SIN_SPECIAL: list[tuple[sp.Expr, sp.Expr]] = [
    (sp.Integer(0), sp.Integer(0)),
    (sp.Integer(1), sp.pi / 2),
    (sp.Integer(-1), -sp.pi / 2),
    (sp.Rational(1, 2), sp.pi / 6),
    (sp.Rational(-1, 2), -sp.pi / 6),
    (sp.sqrt(2) / 2, sp.pi / 4),
    (-sp.sqrt(2) / 2, -sp.pi / 4),
    (sp.sqrt(3) / 2, sp.pi / 3),
    (-sp.sqrt(3) / 2, -sp.pi / 3),
]

_COS_SPECIAL: list[tuple[sp.Expr, sp.Expr]] = [
    (sp.Integer(0), sp.pi / 2),
    (sp.Integer(1), sp.Integer(0)),
    (sp.Integer(-1), sp.pi),
    (sp.Rational(1, 2), sp.pi / 3),
    (sp.Rational(-1, 2), 2 * sp.pi / 3),
    (sp.sqrt(2) / 2, sp.pi / 4),
    (-sp.sqrt(2) / 2, 3 * sp.pi / 4),
    (sp.sqrt(3) / 2, sp.pi / 6),
    (-sp.sqrt(3) / 2, 5 * sp.pi / 6),
]

_TAN_SPECIAL: list[tuple[sp.Expr, sp.Expr]] = [
    (sp.Integer(0), sp.Integer(0)),
    (sp.sqrt(3) / 3, sp.pi / 6),
    (-sp.sqrt(3) / 3, -sp.pi / 6),
    (sp.Integer(1), sp.pi / 4),
    (sp.Integer(-1), -sp.pi / 4),
    (sp.sqrt(3), sp.pi / 3),
    (-sp.sqrt(3), -sp.pi / 3),
]

_COT_SPECIAL: list[tuple[sp.Expr, sp.Expr]] = [
    (sp.Integer(0), sp.pi / 2),
    (sp.sqrt(3), sp.pi / 6),
    (-sp.sqrt(3), -sp.pi / 6),
    (sp.Integer(1), sp.pi / 4),
    (sp.Integer(-1), -sp.pi / 4),
    (sp.sqrt(3) / 3, sp.pi / 3),
    (-sp.sqrt(3) / 3, -sp.pi / 3),
]


def _lookup_special(table: list[tuple[sp.Expr, sp.Expr]], val: sp.Expr) -> Optional[sp.Expr]:
    for target, angle in table:
        if sp.simplify(val - target) == 0:
            return angle
    return None


def _format_period_latex(period_coeff_pi: sp.Expr) -> str:
    """Format `period_coeff_pi * k * pi` cleanly in MoEYS style (`2k\\pi`, `k\\pi`, `\\frac{k\\pi}{2}`)."""
    coeff = sp.simplify(sp.Abs(period_coeff_pi))
    if coeff == 1:
        return r"k\pi"
    if coeff.is_Integer:
        return rf"{int(coeff)}k\pi"
    if coeff.is_Rational:
        p, q = coeff.p, coeff.q
        if p == 1:
            return rf"\frac{{k\pi}}{{{q}}}"
        return rf"\frac{{{p}k\pi}}{{{q}}}"
    return rf"{sp.latex(coeff)} k\pi"


def _format_family_latex(var_name: str, base_angle: sp.Expr, period_coeff_pi: sp.Expr) -> str:
    """Format `x = base + period * k` cleanly without `0 + ...`."""
    base_s = sp.simplify(base_angle)
    per_tex = _format_period_latex(period_coeff_pi)
    if base_s == 0:
        return rf"{var_name} = {per_tex}"
    base_tex = sp.latex(base_s).replace(r"- \frac", r"-\frac")
    return rf"{var_name} = {base_tex} + {per_tex}"


def _fn_latex(fn_name: str, arg_expr: sp.Expr) -> str:
    arg_tex = sp.latex(arg_expr)
    if arg_expr.is_Symbol:
        return rf"\{fn_name} {arg_tex}"
    return rf"\{fn_name}\left({arg_tex}\right)"


def _solve_basic_u_branches(
    fn_name: str, c_val: sp.Expr
) -> Optional[tuple[list[tuple[sp.Expr, sp.Expr]], bool, Optional[sp.Expr]]]:
    """
    Given `fn(u) = c_val`, return:
      `(branches, is_special_single, alpha_for_display)`
    where each branch is `(base_angle_u, period_in_pi)` representing
    `u = base_angle_u + period_in_pi * k * pi`.
    Returns `None` if `|c_val| > 1` for sin/cos (meaning no solution),
    or raises ValueError if non-real / unsupported.
    """
    c_s = sp.simplify(c_val)
    try:
        c_num = complex(c_s.evalf())
    except Exception as exc:
        raise ValueError("Non-numeric RHS") from exc
    if abs(c_num.imag) > 1e-9:
        raise ValueError("Complex RHS")

    if fn_name in ("sin", "cos"):
        if abs(c_num.real) > 1.0 + 1e-12:
            return None  # No real solution

    if fn_name == "sin":
        if sp.simplify(c_s) == 0:
            return [(sp.Integer(0), sp.Integer(1))], True, sp.Integer(0)
        if sp.simplify(c_s - 1) == 0:
            return [(sp.pi / 2, sp.Integer(2))], True, sp.pi / 2
        if sp.simplify(c_s + 1) == 0:
            return [(-sp.pi / 2, sp.Integer(2))], True, -sp.pi / 2
        alpha = _lookup_special(_SIN_SPECIAL, c_s)
        if alpha is None:
            alpha = sp.asin(c_s)
        second = sp.simplify(sp.pi - alpha)
        return [(alpha, sp.Integer(2)), (second, sp.Integer(2))], False, alpha

    if fn_name == "cos":
        if sp.simplify(c_s) == 0:
            return [(sp.pi / 2, sp.Integer(1))], True, sp.pi / 2
        if sp.simplify(c_s - 1) == 0:
            return [(sp.Integer(0), sp.Integer(2))], True, sp.Integer(0)
        if sp.simplify(c_s + 1) == 0:
            return [(sp.pi, sp.Integer(2))], True, sp.pi
        alpha = _lookup_special(_COS_SPECIAL, c_s)
        if alpha is None:
            alpha = sp.acos(c_s)
        return [(alpha, sp.Integer(2)), (sp.simplify(-alpha), sp.Integer(2))], False, alpha

    if fn_name == "tan":
        alpha = _lookup_special(_TAN_SPECIAL, c_s)
        if alpha is None:
            alpha = sp.atan(c_s)
        return [(alpha, sp.Integer(1))], False, alpha

    if fn_name == "cot":
        alpha = _lookup_special(_COT_SPECIAL, c_s)
        if alpha is None:
            alpha = sp.acot(c_s)
        return [(alpha, sp.Integer(1))], False, alpha

    raise ValueError("Unsupported trig function")


def _extract_linear_arg(arg: sp.Expr, x: sp.Symbol) -> Optional[tuple[sp.Expr, sp.Expr]]:
    """If `arg = p*x + q` with `p != 0` free of `x`, return `(p, q)` else `None`."""
    try:
        poly = sp.Poly(sp.expand(arg), x)
    except Exception:
        return None
    if poly.degree() != 1:
        return None
    p = sp.simplify(poly.nth(1))
    q = sp.simplify(poly.nth(0))
    if p == 0 or p.has(x) or q.has(x):
        return None
    return p, q


class TrigEqSolver:
    """MoEYS Grade 11–12 Trigonometric Equations solver."""

    def try_solve(self, parsed: ParsedTrigEq) -> Optional[TrigEqDraft]:
        x = parsed.var
        diff = sp.expand(parsed.lhs - parsed.rhs)

        trig_atoms = [
            a for a in diff.atoms(sp.sin, sp.cos, sp.tan, sp.cot) if a.has(x)
        ]
        if not trig_atoms:
            return None

        # Verify all trig atoms share the same linear argument u = p*x + q
        first_arg = sp.simplify(trig_atoms[0].args[0])
        lin = _extract_linear_arg(first_arg, x)
        if lin is None:
            return None
        for atom in trig_atoms[1:]:
            if sp.simplify(atom.args[0] - first_arg) != 0:
                return None

        p, q = lin
        u = first_arg

        # Map function types present
        by_fn: dict[str, sp.Expr] = {}
        for atom in trig_atoms:
            by_fn[atom.func.__name__] = atom

        # Case 1: Single trig function present (linear or quadratic)
        if len(by_fn) == 1:
            fn_name, atom = next(iter(by_fn.items()))
            return self._solve_single_fn(parsed, diff, x, u, p, q, fn_name, atom)

        # Case 2: Both sin(u) and cos(u) present -> check homogeneous linear OR Pythagorean rewrite
        if set(by_fn.keys()) == {"sin", "cos"}:
            sin_a = by_fn["sin"]
            cos_a = by_fn["cos"]
            return self._solve_sin_cos_mix(parsed, diff, x, u, p, q, sin_a, cos_a)

        return None

    def _solve_single_fn(
        self,
        parsed: ParsedTrigEq,
        diff: sp.Expr,
        x: sp.Symbol,
        u: sp.Expr,
        p: sp.Expr,
        q: sp.Expr,
        fn_name: str,
        atom: sp.Expr,
        prefix_steps: Optional[list[SolutionStep]] = None,
    ) -> Optional[TrigEqDraft]:
        t = sp.Symbol("_t_trig")
        poly_expr = sp.expand(diff.subs(atom, t))
        if poly_expr.has(x):
            return None
        try:
            poly = sp.Poly(poly_expr, t)
        except Exception:
            return None

        deg = poly.degree()
        if deg == 1:
            A = sp.simplify(poly.nth(1))
            B = sp.simplify(poly.nth(0))
            if A == 0:
                return None
            c_val = sp.simplify(-B / A)
            return self._solve_basic(parsed, x, u, p, q, fn_name, c_val, prefix_steps)
        if deg == 2:
            A = sp.simplify(poly.nth(2))
            B = sp.simplify(poly.nth(1))
            C = sp.simplify(poly.nth(0))
            return self._solve_quadratic_in_trig(parsed, x, u, p, q, fn_name, A, B, C, prefix_steps)
        return None

    def _solve_basic(
        self,
        parsed: ParsedTrigEq,
        x: sp.Symbol,
        u: sp.Expr,
        p: sp.Expr,
        q: sp.Expr,
        fn_name: str,
        c_val: sp.Expr,
        prefix_steps: Optional[list[SolutionStep]] = None,
    ) -> Optional[TrigEqDraft]:
        steps: list[SolutionStep] = list(prefix_steps or [])
        n_step = len(steps) + 1
        fn_u_tex = _fn_latex(fn_name, u)

        km_iso, en_iso = kp.trig_isolate_explanation(fn_name)
        steps.append(
            SolutionStep(
                step_number=n_step,
                formal_khmer_prefix=kp.FORMAL_WE_GET if n_step > 1 else kp.FORMAL_GIVEN,
                formal_latex=rf"{fn_u_tex} = {sp.latex(c_val)}",
                explanation_km=km_iso,
                explanation_en=en_iso,
            )
        )
        n_step += 1

        try:
            solved_u = _solve_basic_u_branches(fn_name, c_val)
        except ValueError:
            return None

        if solved_u is None:
            km_ns, en_ns = kp.trig_no_solution_domain_explanation(fn_name)
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=rf"S = \emptyset",
                    inline_note_km=f"ព្រោះ -1 ≤ {fn_name} ≤ 1 តែ |{sp.latex(c_val)}| > 1",
                    inline_note_en=f"because −1 ≤ {fn_name} ≤ 1 and |{sp.latex(c_val)}| > 1",
                    explanation_km=km_ns,
                    explanation_en=en_ns,
                )
            )
            return TrigEqDraft(
                steps=steps,
                k_symbol=K_SYM,
                families=[],
                no_solution=True,
                final_answer_latex=r"S = \emptyset",
            )

        u_branches, is_special, alpha = solved_u
        u_tex = sp.latex(u)

        # Build general-form step for u
        u_lines = [_format_family_latex(u_tex, base_u, per_u) for base_u, per_u in u_branches]
        km_gen, en_gen = (
            kp.trig_special_case_explanation(fn_name)
            if is_special
            else kp.trig_general_form_explanation(fn_name)
        )
        if len(u_lines) == 1:
            gen_latex = rf"{u_lines[0]} \quad (k \in \mathbb{{Z}})"
        else:
            gen_latex = (
                rf"\begin{{cases}} {u_lines[0]} \\ {u_lines[1]} \end{{cases}} \quad (k \in \mathbb{{Z}})"
            )
        if not is_special and alpha is not None and fn_name in ("sin", "cos", "tan", "cot"):
            alpha_tex = _fn_latex(fn_name, alpha)
            gen_latex = rf"{fn_u_tex} = {alpha_tex} \iff {gen_latex}"

        steps.append(
            SolutionStep(
                step_number=n_step,
                formal_khmer_prefix="គេបាន",
                formal_latex=gen_latex,
                explanation_km=km_gen,
                explanation_en=en_gen,
            )
        )
        n_step += 1

        # Isolate x from p*x + q = base_u + per_u * k * pi
        x_families: list[sp.Expr] = []
        x_lines: list[str] = []
        for base_u, per_u in u_branches:
            base_x = sp.simplify((base_u - q) / p)
            per_x = sp.simplify(sp.Abs(per_u / p))
            fam_expr = sp.simplify(base_x + per_x * K_SYM * sp.pi)
            x_families.append(fam_expr)
            x_lines.append(_format_family_latex(x.name, base_x, per_x))

        needs_isolate = not (p == 1 and q == 0)
        if needs_isolate:
            km_ix, en_ix = kp.trig_isolate_x_explanation()
            iso_tex = (
                rf"{x_lines[0]} \quad (k \in \mathbb{{Z}})"
                if len(x_lines) == 1
                else rf"\begin{{cases}} {x_lines[0]} \\ {x_lines[1]} \end{{cases}} \quad (k \in \mathbb{{Z}})"
            )
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=iso_tex,
                    explanation_km=km_ix,
                    explanation_en=en_ix,
                )
            )
            final_tex = iso_tex
        else:
            final_tex = (
                rf"{x_lines[0]} \quad (k \in \mathbb{{Z}})"
                if len(x_lines) == 1
                else rf"{x_lines[0]} \text{{ ឬ }} {x_lines[1]} \quad (k \in \mathbb{{Z}})"
            )

        return TrigEqDraft(
            steps=steps,
            k_symbol=K_SYM,
            families=x_families,
            no_solution=False,
            final_answer_latex=final_tex,
        )

    def _solve_sin_cos_mix(
        self,
        parsed: ParsedTrigEq,
        diff: sp.Expr,
        x: sp.Symbol,
        u: sp.Expr,
        p: sp.Expr,
        q: sp.Expr,
        sin_a: sp.Expr,
        cos_a: sp.Expr,
    ) -> Optional[TrigEqDraft]:
        s_sym, c_sym = sp.Symbol("_s"), sp.Symbol("_c")
        expr_sc = sp.expand(diff.subs({sin_a: s_sym, cos_a: c_sym}))
        if expr_sc.has(x):
            return None

        # Subcase A: Homogeneous linear a*sin(u) + b*cos(u) = 0
        try:
            poly_sc = sp.Poly(expr_sc, s_sym, c_sym)
        except Exception:
            return None
        if poly_sc.total_degree() == 1 and sp.simplify(expr_sc.subs({s_sym: 0, c_sym: 0})) == 0:
            a_coeff = sp.simplify(poly_sc.coeff_monomial(s_sym))
            b_coeff = sp.simplify(poly_sc.coeff_monomial(c_sym))
            if a_coeff != 0 and b_coeff != 0:
                km_div, en_div = kp.trig_div_cos_explanation()
                tan_val = sp.simplify(-b_coeff / a_coeff)
                prefix = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_WE_GET,
                        formal_latex=rf"{_fn_latex('tan', u)} = {sp.latex(tan_val)}",
                        inline_note_km="ព្រោះ cos ≠ 0",
                        inline_note_en="since cos ≠ 0",
                        explanation_km=km_div,
                        explanation_en=en_div,
                    )
                ]
                return self._solve_basic(parsed, x, u, p, q, "tan", tan_val, prefix_steps=prefix)

        # Subcase B: Pythagorean rewrite sin^2(u) = 1 - cos^2(u)
        poly_s = sp.Poly(expr_sc, s_sym)
        if poly_s.degree() == 2 and sp.simplify(poly_s.nth(1)) == 0:
            rewritten = sp.expand(expr_sc.subs(s_sym**2, 1 - c_sym**2))
            if not rewritten.has(s_sym):
                km_py, en_py = kp.trig_pythagorean_rewrite_explanation("sin", "cos")
                rewritten_trig = rewritten.subs(c_sym, cos_a)
                prefix = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_SINCE,
                        formal_latex=rf"\sin^2({sp.latex(u)}) = 1 - \cos^2({sp.latex(u)}) \implies {sp.latex(rewritten_trig)} = 0",
                        explanation_km=km_py,
                        explanation_en=en_py,
                    )
                ]
                return self._solve_single_fn(
                    parsed, rewritten_trig, x, u, p, q, "cos", cos_a, prefix_steps=prefix
                )

        # Subcase C: Pythagorean rewrite cos^2(u) = 1 - sin^2(u)
        poly_c = sp.Poly(expr_sc, c_sym)
        if poly_c.degree() == 2 and sp.simplify(poly_c.nth(1)) == 0:
            rewritten = sp.expand(expr_sc.subs(c_sym**2, 1 - s_sym**2))
            if not rewritten.has(c_sym):
                km_py, en_py = kp.trig_pythagorean_rewrite_explanation("cos", "sin")
                rewritten_trig = rewritten.subs(s_sym, sin_a)
                prefix = [
                    SolutionStep(
                        step_number=1,
                        formal_khmer_prefix=kp.FORMAL_SINCE,
                        formal_latex=rf"\cos^2({sp.latex(u)}) = 1 - \sin^2({sp.latex(u)}) \implies {sp.latex(rewritten_trig)} = 0",
                        explanation_km=km_py,
                        explanation_en=en_py,
                    )
                ]
                return self._solve_single_fn(
                    parsed, rewritten_trig, x, u, p, q, "sin", sin_a, prefix_steps=prefix
                )

        return None

    def _solve_quadratic_in_trig(
        self,
        parsed: ParsedTrigEq,
        x: sp.Symbol,
        u: sp.Expr,
        p: sp.Expr,
        q: sp.Expr,
        fn_name: str,
        A: sp.Expr,
        B: sp.Expr,
        C: sp.Expr,
        prefix_steps: Optional[list[SolutionStep]] = None,
    ) -> Optional[TrigEqDraft]:
        steps: list[SolutionStep] = list(prefix_steps or [])
        n_step = len(steps) + 1
        t = sp.Symbol("t")
        quad_t = sp.expand(A * t**2 + B * t + C)
        if A.is_number and A < 0:
            quad_t = -quad_t
            A, B, C = -A, -B, -C

        bounded = fn_name in ("sin", "cos")
        fn_u_tex = _fn_latex(fn_name, u)
        cond_tex = r", \; -1 \le t \le 1" if bounded else ""
        km_sub, en_sub = kp.trig_quad_sub_explanation(fn_name, bounded)

        steps.append(
            SolutionStep(
                step_number=n_step,
                formal_khmer_prefix="តាង",
                formal_latex=rf"t = {fn_u_tex}{cond_tex} \implies {sp.latex(quad_t)} = 0",
                explanation_km=km_sub,
                explanation_en=en_sub,
            )
        )
        n_step += 1

        delta = sp.simplify(B**2 - 4 * A * C)
        try:
            delta_num = complex(delta.evalf())
            if abs(delta_num.imag) > 1e-9:
                return None
        except Exception:
            return None

        if delta_num.real < -1e-12:
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix="ដោយ",
                    formal_latex=rf"\Delta = {sp.latex(delta)} < 0 \implies S = \emptyset",
                    explanation_km="ដោយ Δ < 0 សមីការដឺក្រេទី ២ តាម t គ្មានឫសពិត ដូច្នេះសមីការគ្មានឫស (S = ∅)។",
                    explanation_en="Since Δ < 0, the quadratic in t has no real roots, so the equation has no real solution.",
                )
            )
            return TrigEqDraft(
                steps=steps,
                k_symbol=K_SYM,
                families=[],
                no_solution=True,
                final_answer_latex=r"S = \emptyset",
            )

        raw_roots = [sp.simplify(r) for r in sp.solve(quad_t, t)]
        valid_roots: list[sp.Expr] = []
        root_labels: list[str] = []

        for r in raw_roots:
            try:
                rv = complex(r.evalf())
            except Exception:
                return None
            if abs(rv.imag) > 1e-9:
                continue
            if bounded and abs(rv.real) > 1.0 + 1e-12:
                root_labels.append(rf"t = {sp.latex(r)} \; (\text{{មិនយក}})")
            else:
                if not any(sp.simplify(r - vr) == 0 for vr in valid_roots):
                    valid_roots.append(r)
                root_labels.append(rf"t = {sp.latex(r)} \; (\text{{យក}})")

        steps.append(
            SolutionStep(
                step_number=n_step,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"\Delta = {sp.latex(delta)} \implies " + r", \quad ".join(root_labels),
                explanation_km="ដោះស្រាយរកឫស t រួចពិនិត្យលក្ខខណ្ឌតម្លៃត្រីកោណមាត្រ។",
                explanation_en="Solve for t and filter roots against the valid trigonometric range.",
            )
        )
        n_step += 1

        if not valid_roots:
            km_ns, en_ns = kp.trig_no_solution_domain_explanation(fn_name)
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix="ដូចនេះ",
                    formal_latex=r"\text{សមីការគ្មានឫស} \quad (S = \emptyset)",
                    explanation_km=km_ns,
                    explanation_en=en_ns,
                )
            )
            return TrigEqDraft(
                steps=steps,
                k_symbol=K_SYM,
                families=[],
                no_solution=True,
                final_answer_latex=r"S = \emptyset",
            )

        all_families: list[sp.Expr] = []
        all_lines: list[str] = []
        for vr in valid_roots:
            try:
                solved_u = _solve_basic_u_branches(fn_name, vr)
            except ValueError:
                return None
            if solved_u is None:
                continue
            u_branches, _, _ = solved_u
            branch_lines: list[str] = []
            for base_u, per_u in u_branches:
                base_x = sp.simplify((base_u - q) / p)
                per_x = sp.simplify(sp.Abs(per_u / p))
                fam_expr = sp.simplify(base_x + per_x * K_SYM * sp.pi)
                all_families.append(fam_expr)
                line_tex = _format_family_latex(x.name, base_x, per_x)
                branch_lines.append(line_tex)
                all_lines.append(line_tex)

            km_g, en_g = kp.trig_general_form_explanation(fn_name)
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix="ករណី",
                    formal_latex=rf"{fn_u_tex} = {sp.latex(vr)} \iff " + r" \text{ ឬ } ".join(branch_lines),
                    explanation_km=km_g,
                    explanation_en=en_g,
                )
            )
            n_step += 1

        if not all_families:
            return None

        final_tex = r"; \; ".join(all_lines) + r" \quad (k \in \mathbb{Z})"
        return TrigEqDraft(
            steps=steps,
            k_symbol=K_SYM,
            families=all_families,
            no_solution=False,
            final_answer_latex=final_tex,
        )
