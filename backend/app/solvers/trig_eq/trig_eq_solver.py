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


def _dedupe_trig_families(
    raw_pairs: list[tuple[sp.Expr, sp.Expr]],
) -> list[tuple[sp.Expr, sp.Expr]]:
    """
    Merge and deduplicate periodic families `(base_x, period_coeff_pi)` representing
    `x = base_x + period_coeff_pi * k * pi` (with `period_coeff_pi > 0`).
    1. Drops any family already strictly contained inside another family.
    2. Merges pairs with equal period `2*P` whose bases differ by an odd multiple of `P*pi`
       into a single cleaner family with period `P`.
    """
    # Normalize periods positive and simplify bases
    cleaned: list[tuple[sp.Expr, sp.Expr]] = [
        (sp.simplify(b), sp.simplify(sp.Abs(p))) for b, p in raw_pairs
    ]

    # Sort smallest period first so broader families swallow narrower duplicates
    cleaned.sort(key=lambda item: float(item[1].evalf()))

    def _is_subset(b_sub: sp.Expr, p_sub: sp.Expr, b_sup: sp.Expr, p_sup: sp.Expr) -> bool:
        try:
            ratio_p = sp.simplify(p_sub / p_sup)
            if not ratio_p.is_Integer or int(ratio_p) <= 0:
                return False
            shift = sp.simplify((b_sub - b_sup) / (p_sup * sp.pi))
            return bool(shift.is_Integer)
        except Exception:
            return False

    # Pass 1: Remove families already covered by a broader or identical family
    unique: list[tuple[sp.Expr, sp.Expr]] = []
    for b, p in cleaned:
        if any(_is_subset(b, p, ub, up) for ub, up in unique):
            continue
        unique.append((b, p))

    # Pass 2: Merge half-period complementary pairs `(b1, P)` + `(b1 + P/2 * pi, P)` -> `(b1, P/2)`
    merged = True
    while merged:
        merged = False
        for i in range(len(unique)):
            b1, p1 = unique[i]
            half_p = sp.simplify(p1 / 2)
            for j in range(i + 1, len(unique)):
                b2, p2 = unique[j]
                if sp.simplify(p1 - p2) == 0:
                    try:
                        half_shift = sp.simplify((b2 - b1) / (half_p * sp.pi))
                        if half_shift.is_Integer and int(half_shift) % 2 != 0:
                            # Pick smaller |base| for cleanest display
                            chosen_b = b1 if abs(float(b1.evalf())) <= abs(float(b2.evalf())) else b2
                            unique[i] = (chosen_b, half_p)
                            unique.pop(j)
                            merged = True
                            break
                    except Exception:
                        pass
            if merged:
                break

    # Final subset sweep in case merging created a broader family covering another
    unique.sort(key=lambda item: float(item[1].evalf()))
    final: list[tuple[sp.Expr, sp.Expr]] = []
    for b, p in unique:
        if any(_is_subset(b, p, fb, fp) for fb, fp in final):
            continue
        final.append((b, p))
    return final


_UNIT_SPECIAL_ANGLES: list[tuple[sp.Expr, sp.Expr, sp.Expr]] = [
    # (cos(alpha), sin(alpha), alpha) for alpha in [0, pi/2]
    (sp.Integer(1), sp.Integer(0), sp.Integer(0)),
    (sp.sqrt(3) / 2, sp.Rational(1, 2), sp.pi / 6),
    (sp.sqrt(2) / 2, sp.sqrt(2) / 2, sp.pi / 4),
    (sp.Rational(1, 2), sp.sqrt(3) / 2, sp.pi / 3),
    (sp.Integer(0), sp.Integer(1), sp.pi / 2),
]


def _match_special_alpha(cos_val: sp.Expr, sin_val: sp.Expr) -> Optional[sp.Expr]:
    """Match `(cos_val, sin_val)` with `cos_val >= 0, sin_val >= 0` to a standard special angle."""
    for c_t, s_t, ang in _UNIT_SPECIAL_ANGLES:
        if sp.simplify(cos_val - c_t) == 0 and sp.simplify(sin_val - s_t) == 0:
            return ang
    return None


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

        # Check if all trig atoms share the same linear argument u = p*x + q
        first_arg = sp.simplify(trig_atoms[0].args[0])
        lin = _extract_linear_arg(first_arg, x)
        if lin is None:
            return None
        same_arg = all(sp.simplify(atom.args[0] - first_arg) == 0 for atom in trig_atoms[1:])

        if same_arg:
            p, q = lin
            u = first_arg

            by_fn: dict[str, sp.Expr] = {}
            for atom in trig_atoms:
                by_fn[atom.func.__name__] = atom

            # Case 1: Single trig function present (linear or quadratic)
            if len(by_fn) == 1:
                fn_name, atom = next(iter(by_fn.items()))
                return self._solve_single_fn(parsed, diff, x, u, p, q, fn_name, atom)

            # Case 2: Both sin(u) and cos(u) present -> homogeneous, linear a sin + b cos = c, or Pythagorean
            if set(by_fn.keys()) == {"sin", "cos"}:
                sin_a = by_fn["sin"]
                cos_a = by_fn["cos"]
                return self._solve_sin_cos_mix(parsed, diff, x, u, p, q, sin_a, cos_a)

            return None

        # Multi-argument Grade 12 MoEYS equations:
        # Case 3: Double-angle (2u and u) equations
        da_draft = self._try_double_angle(parsed, diff, x, trig_atoms)
        if da_draft is not None:
            return da_draft

        # Case 4: Sum-to-product (`sin(A) ± sin(B) = 0`, `cos(A) ± cos(B) = 0`)
        stp_draft = self._try_sum_to_product(parsed, diff, x, trig_atoms)
        if stp_draft is not None:
            return stp_draft

        # Case 5: Direct co-function (`sin(A) = ±cos(B)`)
        cf_draft = self._try_cofunction(parsed, diff, x, trig_atoms)
        if cf_draft is not None:
            return cf_draft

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

        # Subcase A: Linear a*sin(u) + b*cos(u) = c
        try:
            poly_sc = sp.Poly(expr_sc, s_sym, c_sym)
        except Exception:
            return None
        const_term = sp.simplify(expr_sc.subs({s_sym: 0, c_sym: 0}))
        if poly_sc.total_degree() == 1 and const_term == 0:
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

        # Subcase A2: Classical linear `a*sin(u) + b*cos(u) = c` (`c != 0`) via R = sqrt(a^2 + b^2)
        if poly_sc.total_degree() == 1 and const_term != 0:
            a_coeff = sp.simplify(poly_sc.coeff_monomial(s_sym))
            b_coeff = sp.simplify(poly_sc.coeff_monomial(c_sym))
            c_rhs = sp.simplify(-const_term)
            if a_coeff != 0 and b_coeff != 0:
                # Normalize a_coeff > 0 so sin(u ± alpha) has clean leading + sign
                try:
                    if float(a_coeff.evalf()) < 0:
                        a_coeff, b_coeff, c_rhs = -a_coeff, -b_coeff, -c_rhs
                except Exception:
                    return None
                r_val = sp.simplify(sp.sqrt(a_coeff**2 + b_coeff**2))
                a_over_r = sp.simplify(a_coeff / r_val)
                b_over_r = sp.simplify(b_coeff / r_val)
                c_over_r = sp.simplify(c_rhs / r_val)
                r_tex = sp.latex(r_val)
                km_ab, en_ab = kp.trig_linear_ab_explanation(r_tex)

                b_neg = b_over_r.could_extract_minus_sign()
                b_mag = sp.simplify(-b_over_r if b_neg else b_over_r)
                sign_op = "-" if b_neg else "+"

                step1 = SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                    formal_latex=(
                        rf"{sp.latex(a_over_r)}{_fn_latex('sin', u)} {sign_op} "
                        rf"{sp.latex(b_mag)}{_fn_latex('cos', u)} = {sp.latex(c_over_r)}"
                    ),
                    inline_note_km=f"ដោយចែកនឹង R = {r_tex}",
                    inline_note_en=f"dividing by R = {r_tex}",
                    explanation_km=km_ab,
                    explanation_en=en_ab,
                )

                # Immediate domain check |c/R| > 1 -> S = empty (even if alpha is non-special)
                try:
                    if abs(float(c_over_r.evalf())) > 1.0 + 1e-12:
                        km_ns, en_ns = kp.trig_no_solution_domain_explanation("sin")
                        step2 = SolutionStep(
                            step_number=2,
                            formal_khmer_prefix=kp.FORMAL_THEREFORE,
                            formal_latex=r"S = \emptyset",
                            inline_note_km=rf"ព្រោះ |\sin(\cdot)| \le 1 តែ \left|{sp.latex(c_over_r)}\right| > 1",
                            inline_note_en=rf"since |\sin(\cdot)| \le 1 and |{sp.latex(c_over_r)}| > 1",
                            explanation_km=km_ns,
                            explanation_en=en_ns,
                        )
                        return TrigEqDraft(
                            steps=[step1, step2],
                            k_symbol=K_SYM,
                            families=[],
                            no_solution=True,
                            final_answer_latex=r"S = \emptyset",
                        )
                except Exception:
                    return None

                alpha = _match_special_alpha(a_over_r, b_mag)
                if alpha is not None:
                    shifted_u = sp.simplify(u - alpha if b_neg else u + alpha)
                    shifted_q = sp.simplify(q - alpha if b_neg else q + alpha)
                    return self._solve_basic(
                        parsed, x, shifted_u, p, shifted_q, "sin", c_over_r, prefix_steps=[step1]
                    )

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

        # Deduplicate/merge overlapping periodic branches
        raw_pairs: list[tuple[sp.Expr, sp.Expr]] = []
        for fam in all_families:
            per_x = sp.simplify(sp.diff(fam, K_SYM) / sp.pi)
            base_x = sp.simplify(fam.subs(K_SYM, 0))
            raw_pairs.append((base_x, per_x))
        deduped = _dedupe_trig_families(raw_pairs)
        clean_families = [sp.simplify(b + per * K_SYM * sp.pi) for b, per in deduped]
        clean_lines = [_format_family_latex(x.name, b, per) for b, per in deduped]

        final_tex = r"; \; ".join(clean_lines) + r" \quad (k \in \mathbb{Z})"
        return TrigEqDraft(
            steps=steps,
            k_symbol=K_SYM,
            families=clean_families,
            no_solution=False,
            final_answer_latex=final_tex,
        )

    # -----------------------------------------------------------------------
    # Wave 2: Double-Angle, Sum-to-Product & Co-Function Trig Equations
    # -----------------------------------------------------------------------

    def _finalize_branches(
        self,
        x: sp.Symbol,
        steps: list[SolutionStep],
        branch_specs: list[tuple[str, sp.Expr, sp.Expr, sp.Expr, sp.Expr]],
    ) -> Optional[TrigEqDraft]:
        """
        Solve a list of basic trig factor branches `(fn_name, u_expr, p, q, rhs_val)`,
        append `ករណី` steps, deduplicate overlapping periodic families, and build `TrigEqDraft`.
        """
        n_step = len(steps) + 1
        raw_pairs: list[tuple[sp.Expr, sp.Expr]] = []

        for fn_name, u_expr, p, q, c_val in branch_specs:
            try:
                solved_u = _solve_basic_u_branches(fn_name, c_val)
            except ValueError:
                return None
            fn_u_tex = _fn_latex(fn_name, u_expr)
            if solved_u is None:
                km_ns, en_ns = kp.trig_no_solution_domain_explanation(fn_name)
                steps.append(
                    SolutionStep(
                        step_number=n_step,
                        formal_khmer_prefix="ករណី",
                        formal_latex=rf"{fn_u_tex} = {sp.latex(c_val)} \implies S = \emptyset",
                        inline_note_km=rf"ព្រោះ -1 \le \{fn_name} \le 1",
                        inline_note_en=rf"since -1 \le \{fn_name} \le 1",
                        explanation_km=km_ns,
                        explanation_en=en_ns,
                    )
                )
                n_step += 1
                continue

            u_branches, _, _ = solved_u
            branch_lines: list[str] = []
            for base_u, per_u in u_branches:
                base_x = sp.simplify((base_u - q) / p)
                per_x = sp.simplify(sp.Abs(per_u / p))
                raw_pairs.append((base_x, per_x))
                branch_lines.append(_format_family_latex(x.name, base_x, per_x))

            km_g, en_g = kp.trig_general_form_explanation(fn_name)
            steps.append(
                SolutionStep(
                    step_number=n_step,
                    formal_khmer_prefix="ករណី",
                    formal_latex=rf"{fn_u_tex} = {sp.latex(c_val)} \iff " + r" \text{ ឬ } ".join(branch_lines),
                    explanation_km=km_g,
                    explanation_en=en_g,
                )
            )
            n_step += 1

        if not raw_pairs:
            return TrigEqDraft(
                steps=steps,
                k_symbol=K_SYM,
                families=[],
                no_solution=True,
                final_answer_latex=r"S = \emptyset",
            )

        deduped = _dedupe_trig_families(raw_pairs)
        clean_families = [sp.simplify(b + per * K_SYM * sp.pi) for b, per in deduped]
        clean_lines = [_format_family_latex(x.name, b, per) for b, per in deduped]
        final_tex = r"; \; ".join(clean_lines) + r" \quad (k \in \mathbb{Z})"

        return TrigEqDraft(
            steps=steps,
            k_symbol=K_SYM,
            families=clean_families,
            no_solution=False,
            final_answer_latex=final_tex,
        )

    def _try_double_angle(
        self,
        parsed: ParsedTrigEq,
        diff: sp.Expr,
        x: sp.Symbol,
        trig_atoms: list[sp.Expr],
    ) -> Optional[TrigEqDraft]:
        """
        Support double-angle equations pairing `2u` and `u`:
          - `sin(2u) = ±cos(u)`, `a*sin(2u) + b*cos(u) = 0` -> `cos(u)(2a*sin(u) + b) = 0`
          - `sin(2u) = ±sin(u)`, `a*sin(2u) + b*sin(u) = 0` -> `sin(u)(2a*cos(u) + b) = 0`
          - `cos(2u)` with `sin(u)` -> `cos(2u) = 1 - 2*sin^2(u)` (quadratic in `sin(u)`)
          - `cos(2u)` with `cos(u)` -> `cos(2u) = 2*cos^2(u) - 1` (quadratic in `cos(u)`)
        """
        # Collect unique linear arguments
        unique_args: list[tuple[sp.Expr, sp.Expr, sp.Expr]] = []
        for atom in trig_atoms:
            if not isinstance(atom, (sp.sin, sp.cos)):
                return None
            arg = sp.simplify(atom.args[0])
            lin = _extract_linear_arg(arg, x)
            if lin is None:
                return None
            if not any(sp.simplify(arg - ex[0]) == 0 for ex in unique_args):
                unique_args.append((arg, lin[0], lin[1]))

        if len(unique_args) != 2:
            return None

        # Identify (u_small, u_big) where u_big == 2 * u_small
        (arg1, p1, q1), (arg2, p2, q2) = unique_args
        if sp.simplify(arg2 - 2 * arg1) == 0:
            u, p, q, two_u = arg1, p1, q1, arg2
        elif sp.simplify(arg1 - 2 * arg2) == 0:
            u, p, q, two_u = arg2, p2, q2, arg1
        else:
            return None

        sin_2u = sp.sin(two_u)
        cos_2u = sp.cos(two_u)
        sin_u = sp.sin(u)
        cos_u = sp.cos(u)

        has_sin_2u = diff.has(sin_2u)
        has_cos_2u = diff.has(cos_2u)
        has_sin_u = diff.has(sin_u)
        has_cos_u = diff.has(cos_u)

        # Subcase 1: `cos(2u)` paired with ONLY `sin(u)` -> `1 - 2 sin^2(u)`
        if has_cos_2u and not has_sin_2u and has_sin_u and not has_cos_u:
            rewritten = sp.expand(diff.subs(cos_2u, 1 - 2 * sin_u**2))
            km_id, en_id = kp.trig_double_angle_explanation("cos(2u) = 1 - 2sin²(u)")
            u_tex = sp.latex(u)
            prefix = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                    formal_latex=rf"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                    explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                    explanation_en="State the given trigonometric equation.",
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"\cos({sp.latex(two_u)}) = 1 - 2\sin^2({u_tex}) \implies {sp.latex(rewritten)} = 0",
                    explanation_km=km_id,
                    explanation_en=en_id,
                ),
            ]
            return self._solve_single_fn(
                parsed, rewritten, x, u, p, q, "sin", sin_u, prefix_steps=prefix
            )

        # Subcase 2: `cos(2u)` paired with ONLY `cos(u)` -> `2 cos^2(u) - 1`
        if has_cos_2u and not has_sin_2u and has_cos_u and not has_sin_u:
            rewritten = sp.expand(diff.subs(cos_2u, 2 * cos_u**2 - 1))
            km_id, en_id = kp.trig_double_angle_explanation("cos(2u) = 2cos²(u) - 1")
            u_tex = sp.latex(u)
            prefix = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                    formal_latex=rf"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                    explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                    explanation_en="State the given trigonometric equation.",
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=rf"\cos({sp.latex(two_u)}) = 2\cos^2({u_tex}) - 1 \implies {sp.latex(rewritten)} = 0",
                    explanation_km=km_id,
                    explanation_en=en_id,
                ),
            ]
            return self._solve_single_fn(
                parsed, rewritten, x, u, p, q, "cos", cos_u, prefix_steps=prefix
            )

        # Subcase 3: `sin(2u)` paired with `cos(u)` or `sin(u)` -> `2 sin(u) cos(u)` & factor!
        if has_sin_2u and not has_cos_2u:
            s_sym, c_sym = sp.Symbol("_s2"), sp.Symbol("_c2")
            expanded_sc = sp.expand(diff.subs(sin_2u, 2 * sin_u * cos_u).subs({sin_u: s_sym, cos_u: c_sym}))
            if expanded_sc.has(x):
                return None

            # Factor `a * (2*s*c) + b * c = c * (2a*s + b)`
            if has_cos_u and not has_sin_u:
                try:
                    rem = sp.simplify(expanded_sc / c_sym)
                    poly_s = sp.Poly(sp.expand(rem), s_sym)
                except Exception:
                    return None
                if poly_s.degree() == 1 and not rem.has(c_sym):
                    a2 = sp.simplify(poly_s.nth(1))
                    b0 = sp.simplify(poly_s.nth(0))
                    if a2 != 0:
                        sin_rhs = sp.simplify(-b0 / a2)
                        km_id, en_id = kp.trig_double_angle_explanation("sin(2u) = 2sin(u)cos(u)")
                        factored_expr = cos_u * (a2 * sin_u + b0)
                        steps = [
                            SolutionStep(
                                step_number=1,
                                formal_khmer_prefix=kp.FORMAL_GIVEN,
                                formal_latex=rf"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                                explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                                explanation_en="State the given trigonometric equation.",
                            ),
                            SolutionStep(
                                step_number=2,
                                formal_khmer_prefix=kp.FORMAL_WE_GET,
                                formal_latex=rf"{sp.latex(factored_expr)} = 0",
                                inline_note_km=rf"ព្រោះ \sin({sp.latex(two_u)}) = 2\sin({sp.latex(u)})\cos({sp.latex(u)})",
                                inline_note_en=rf"since \sin({sp.latex(two_u)}) = 2\sin({sp.latex(u)})\cos({sp.latex(u)})",
                                explanation_km=km_id,
                                explanation_en=en_id,
                            ),
                        ]
                        return self._finalize_branches(
                            x,
                            steps,
                            [
                                ("cos", u, p, q, sp.Integer(0)),
                                ("sin", u, p, q, sin_rhs),
                            ],
                        )

            # Factor `a * (2*s*c) + b * s = s * (2a*c + b)`
            if has_sin_u and not has_cos_u:
                try:
                    rem = sp.simplify(expanded_sc / s_sym)
                    poly_c = sp.Poly(sp.expand(rem), c_sym)
                except Exception:
                    return None
                if poly_c.degree() == 1 and not rem.has(s_sym):
                    a2 = sp.simplify(poly_c.nth(1))
                    b0 = sp.simplify(poly_c.nth(0))
                    if a2 != 0:
                        cos_rhs = sp.simplify(-b0 / a2)
                        km_id, en_id = kp.trig_double_angle_explanation("sin(2u) = 2sin(u)cos(u)")
                        factored_expr = sin_u * (a2 * cos_u + b0)
                        steps = [
                            SolutionStep(
                                step_number=1,
                                formal_khmer_prefix=kp.FORMAL_GIVEN,
                                formal_latex=rf"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                                explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                                explanation_en="State the given trigonometric equation.",
                            ),
                            SolutionStep(
                                step_number=2,
                                formal_khmer_prefix=kp.FORMAL_WE_GET,
                                formal_latex=rf"{sp.latex(factored_expr)} = 0",
                                inline_note_km=rf"ព្រោះ \sin({sp.latex(two_u)}) = 2\sin({sp.latex(u)})\cos({sp.latex(u)})",
                                inline_note_en=rf"since \sin({sp.latex(two_u)}) = 2\sin({sp.latex(u)})\cos({sp.latex(u)})",
                                explanation_km=km_id,
                                explanation_en=en_id,
                            ),
                        ]
                        return self._finalize_branches(
                            x,
                            steps,
                            [
                                ("sin", u, p, q, sp.Integer(0)),
                                ("cos", u, p, q, cos_rhs),
                            ],
                        )

        return None

    def _try_sum_to_product(
        self,
        parsed: ParsedTrigEq,
        diff: sp.Expr,
        x: sp.Symbol,
        trig_atoms: list[sp.Expr],
    ) -> Optional[TrigEqDraft]:
        """
        Solve `sin(A) ± sin(B) = 0` and `cos(A) ± cos(B) = 0` via MoEYS sum-to-product identities.
        """
        terms = list(sp.Add.make_args(diff))
        if len(terms) != 2:
            return None

        parsed_terms: list[tuple[sp.Expr, str, sp.Expr]] = []
        for term in terms:
            c, rest = term.as_independent(x, as_Add=False)
            if c == 0 or not c.is_real or not isinstance(rest, (sp.sin, sp.cos)):
                return None
            arg = sp.simplify(rest.args[0])
            if _extract_linear_arg(arg, x) is None:
                return None
            parsed_terms.append((sp.simplify(c), rest.func.__name__, arg))

        (c1, fn1, A), (c2, fn2, B) = parsed_terms
        if fn1 != fn2:
            return None

        is_sum = sp.simplify(c1 - c2) == 0
        is_diff = sp.simplify(c1 + c2) == 0
        if not (is_sum or is_diff):
            return None

        # Keep larger slope first for clean (A - B)/2
        linA = _extract_linear_arg(A, x)
        linB = _extract_linear_arg(B, x)
        if linA is None or linB is None:
            return None
        if abs(float(linA[0].evalf())) < abs(float(linB[0].evalf())):
            A, B = B, A

        half_sum = sp.simplify((A + B) / 2)
        half_diff = sp.simplify((A - B) / 2)

        if fn1 == "sin" and is_sum:
            f1_name, f2_name, lead_tex = "sin", "cos", "2"
        elif fn1 == "sin" and is_diff:
            f1_name, f2_name, lead_tex = "cos", "sin", "2"
        elif fn1 == "cos" and is_sum:
            f1_name, f2_name, lead_tex = "cos", "cos", "2"
        else:  # cos - cos
            f1_name, f2_name, lead_tex = "sin", "sin", "-2"

        km_stp, en_stp = kp.trig_sum_to_product_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=rf"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}",
                explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                explanation_en="State the given trigonometric equation.",
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"{lead_tex}{_fn_latex(f1_name, half_sum)}{_fn_latex(f2_name, half_diff)} = 0",
                explanation_km=km_stp,
                explanation_en=en_stp,
            ),
        ]

        branch_specs: list[tuple[str, sp.Expr, sp.Expr, sp.Expr, sp.Expr]] = []
        for fn_i, arg_i in ((f1_name, half_sum), (f2_name, half_diff)):
            lin_i = _extract_linear_arg(arg_i, x)
            if lin_i is not None:
                branch_specs.append((fn_i, arg_i, lin_i[0], lin_i[1], sp.Integer(0)))
            else:
                # Constant factor: if it equals 0, every x is a solution (unsupported identity)
                fn_obj = sp.sin if fn_i == "sin" else sp.cos
                if sp.simplify(fn_obj(arg_i)) == 0:
                    return None

        if not branch_specs:
            return None
        return self._finalize_branches(x, steps, branch_specs)

    def _try_cofunction(
        self,
        parsed: ParsedTrigEq,
        diff: sp.Expr,
        x: sp.Symbol,
        trig_atoms: list[sp.Expr],
    ) -> Optional[TrigEqDraft]:
        """
        Solve general `sin(A) = cos(B)` or `sin(A) = -cos(B)` via co-function:
          `cos(B) = sin(pi/2 - B)` and `-cos(B) = sin(B - pi/2)`.
        """
        terms = list(sp.Add.make_args(diff))
        if len(terms) != 2:
            return None

        sin_item = None
        cos_item = None
        for term in terms:
            c, rest = term.as_independent(x, as_Add=False)
            if c == 0 or not c.is_real:
                return None
            if isinstance(rest, sp.sin) and _extract_linear_arg(rest.args[0], x) is not None:
                sin_item = (sp.simplify(c), sp.simplify(rest.args[0]))
            elif isinstance(rest, sp.cos) and _extract_linear_arg(rest.args[0], x) is not None:
                cos_item = (sp.simplify(c), sp.simplify(rest.args[0]))
            else:
                return None

        if sin_item is None or cos_item is None:
            return None

        cs, A = sin_item
        cc, B = cos_item
        # sin(A) - cos(B) = 0  => cs = -cc  => sin(A) = cos(B) = sin(pi/2 - B)
        # sin(A) + cos(B) = 0  => cs =  cc  => sin(A) = -cos(B) = sin(B - pi/2)
        if sp.simplify(cs + cc) == 0:
            rhs_angle = sp.simplify(sp.pi / 2 - B)
            rhs_sign_tex = r"\cos"
        elif sp.simplify(cs - cc) == 0:
            rhs_angle = sp.simplify(B - sp.pi / 2)
            rhs_sign_tex = r"-\cos"
        else:
            return None

        # Solve A = rhs_angle + 2k*pi  OR  A = pi - rhs_angle + 2k*pi
        raw_pairs: list[tuple[sp.Expr, sp.Expr]] = []
        branch_lines: list[str] = []
        for target_expr in (rhs_angle, sp.simplify(sp.pi - rhs_angle)):
            lin_eq = sp.expand(A - target_expr)
            lin_info = _extract_linear_arg(lin_eq, x)
            if lin_info is None:
                continue
            p_eff, q_eff = lin_info
            # p_eff * x + q_eff = 2k*pi => x = -q_eff/p_eff + (2/|p_eff|)k*pi
            base_x = sp.simplify(-q_eff / p_eff)
            per_x = sp.simplify(sp.Abs(2 / p_eff))
            raw_pairs.append((base_x, per_x))
            branch_lines.append(_format_family_latex(x.name, base_x, per_x))

        if not raw_pairs:
            return None

        deduped = _dedupe_trig_families(raw_pairs)
        clean_families = [sp.simplify(b + per * K_SYM * sp.pi) for b, per in deduped]
        clean_lines = [_format_family_latex(x.name, b, per) for b, per in deduped]

        km_cf, en_cf = kp.trig_cofunction_explanation()
        km_g, en_g = kp.trig_general_form_explanation("sin")
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=rf"{_fn_latex('sin', A)} = {rhs_sign_tex}\left({sp.latex(B)}\right)",
                explanation_km="សរសេរសមីការត្រីកោណមាត្រដើម។",
                explanation_en="State the given trigonometric equation.",
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                formal_latex=rf"{_fn_latex('sin', A)} = \sin\left({sp.latex(rhs_angle)}\right)",
                explanation_km=km_cf,
                explanation_en=en_cf,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    rf"\begin{{cases}} {sp.latex(A)} = {sp.latex(rhs_angle)} + 2k\pi \\ "
                    rf"{sp.latex(A)} = \pi - \left({sp.latex(rhs_angle)}\right) + 2k\pi \end{{cases}} \quad (k \in \mathbb{{Z}})"
                ),
                explanation_km=km_g,
                explanation_en=en_g,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=r"; \; ".join(clean_lines) + r" \quad (k \in \mathbb{Z})",
                explanation_km="ដោះស្រាយទាញរក x ពីករណីនីមួយៗ។",
                explanation_en="Isolate x from each branch.",
            ),
        ]

        final_tex = r"; \; ".join(clean_lines) + r" \quad (k \in \mathbb{Z})"
        return TrigEqDraft(
            steps=steps,
            k_symbol=K_SYM,
            families=clean_families,
            no_solution=False,
            final_answer_latex=final_tex,
        )
