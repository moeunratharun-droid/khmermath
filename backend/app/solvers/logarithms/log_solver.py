"""
MoEYS Grade 12 Logarithms Solver (Topic #14) — KhmerMath

Supports:
  1. Numeric Simplification:
     `\\log_2(8) + \\log_2(4)`, `\\ln(e^3) - \\ln(e)`, `\\log_3(27)`, `\\log(100)`
  2. Basic & Equal-Base Log Equations (always states `លក្ខខណ្ឌ: u(x) > 0` first!):
     - `\\log_a(u(x)) = b <=> u(x) = a^b`, `\\ln(u(x)) = b <=> u(x) = e^b`
     - `\\log_a(u) = \\log_a(v)`
     - `\\log_a(u) + \\log_a(v) = c` and `\\log_a(u) - \\log_a(v) = c`
     - Explicitly checks and rejects extraneous roots violating `u(x) > 0`
  3. Quadratic-in-`\\ln x` / `\\log_a x` (Classic BacII):
     - `A(\\ln x)^2 + B\\ln x + C = 0`, `\\ln^2 x - \\ln x - 2 = 0`, `\\log_2^2(x) - 3\\log_2(x) + 2 = 0`
  4. Logarithmic Inequalities:
     - `\\log_a(u(x)) ≶ b` and `\\log_a(u) ≶ \\log_a(v)`
     - Domain condition `u(x) > 0` + base monotonicity (`a > 1` keeps sign, `0 < a < 1` flips sign)
       + intersection with domain -> interval notation
"""

import re
from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedLogarithm, _extract_braced_group, _preprocess_latex, parse_latex_expression
from app.solvers.base import LogarithmDraft
from app.solvers.inequalities.inequality_solver import set_to_interval_latex
from app.templates import khmer_phrases as kp


_OP_LATEX = {"=": "=", "<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}
_OP_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
_REL_MAP = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}


def _tex(expr: sp.Expr) -> str:
    return sp.latex(expr, ln_notation=True)


def _detect_log_bases_from_latex(raw_latex: str) -> list[sp.Expr]:
    """Extract distinct logarithm bases written in `raw_latex` (preserving fractional bases like 1/2)."""
    cleaned = _preprocess_latex(raw_latex)
    bases: list[sp.Expr] = []

    if re.search(r"\\ln(?![a-zA-Z])", cleaned):
        bases.append(sp.E)

    for m in re.finditer(r"\\log(?![a-zA-Z])", cleaned):
        pos = m.end()
        while pos < len(cleaned) and cleaned[pos].isspace():
            pos += 1
        if pos < len(cleaned) and cleaned[pos] == "_":
            pos += 1
            while pos < len(cleaned) and cleaned[pos].isspace():
                pos += 1
            if pos < len(cleaned) and cleaned[pos] == "{":
                try:
                    base_raw, _ = _extract_braced_group(cleaned, pos)
                    b_expr = sp.simplify(parse_latex_expression(base_raw))
                except Exception:
                    continue
            else:
                bm = re.match(r"([0-9a-zA-Z.]+)", cleaned[pos:])
                if not bm:
                    continue
                try:
                    b_expr = sp.simplify(parse_latex_expression(bm.group(1)))
                except Exception:
                    continue
        else:
            b_expr = sp.Integer(10)

        if b_expr.is_real and bool(b_expr > 0) and b_expr != 1:
            if not any(sp.simplify(b_expr - ex) == 0 for ex in bases):
                bases.append(b_expr)

    return bases


def _collect_log_domain_conditions(exprs: list[sp.Expr], x: sp.Symbol) -> list[sp.Expr]:
    """Collect all distinct arguments `u(x)` inside `sp.log(u)` containing `x`."""
    conds: list[sp.Expr] = []
    for expr in exprs:
        for lg in expr.atoms(sp.log):
            arg = sp.simplify(lg.args[0])
            if arg.has(x):
                if not any(sp.simplify(arg - ex) == 0 for ex in conds):
                    conds.append(arg)
    return conds


def _solve_poly_roots_real(expr_zero: sp.Expr, x: sp.Symbol) -> Optional[list[sp.Expr]]:
    try:
        poly = sp.Poly(sp.expand(expr_zero), x)
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return None
    deg = poly.degree()
    if deg <= 0:
        return [] if not poly.is_zero else None
    if deg == 1:
        return [sp.simplify(-poly.nth(0) / poly.nth(1))]
    if deg == 2:
        a, b, c = sp.simplify(poly.nth(2)), sp.simplify(poly.nth(1)), sp.simplify(poly.nth(0))
        disc = sp.simplify(b**2 - 4 * a * c)
        if disc < 0:
            return []
        if disc == 0:
            return [sp.simplify(-b / (2 * a))]
        sq = sp.simplify(sp.sqrt(disc))
        r1 = sp.simplify((-b - sq) / (2 * a))
        r2 = sp.simplify((-b + sq) / (2 * a))
        if float(r1.evalf()) > float(r2.evalf()):
            r1, r2 = r2, r1
        return [r1, r2]
    return None


def _satisfies_domain(val: sp.Expr, conds: list[sp.Expr], x: sp.Symbol) -> bool:
    for c in conds:
        try:
            ev = complex(c.subs(x, val).evalf())
            if abs(ev.imag) > 1e-9 or ev.real <= 1e-12:
                return False
        except Exception:
            return False
    return True


def _extract_linear_log_terms(
    expr: sp.Expr, x: sp.Symbol, base: sp.Expr
) -> Optional[tuple[list[tuple[sp.Expr, sp.Expr]], sp.Expr]]:
    """
    Decompose `expr * log(base)` into `sum(k_i * log(u_i(x))) + const_term * log(base)`.
    Returns `(list_of_(coeff_k, arg_u), constant_b)` such that:
        `expr == sum(k_i * log_base(u_i(x))) + constant_b`
    """
    scaled = sp.expand(expr * sp.log(base))
    log_terms: list[tuple[sp.Expr, sp.Expr]] = []
    const_scaled = sp.Integer(0)

    for term in sp.Add.make_args(scaled):
        if not term.has(x):
            const_scaled += term
            continue
        # Expect `k * log(u(x))`
        logs_in_term = [lg for lg in term.atoms(sp.log) if lg.has(x)]
        if len(logs_in_term) != 1:
            return None
        lg = logs_in_term[0]
        coeff_k = sp.simplify(term / lg)
        if coeff_k.has(x) or not coeff_k.is_real:
            return None
        log_terms.append((coeff_k, sp.simplify(lg.args[0])))

    const_b = sp.simplify(const_scaled / sp.log(base))
    if not const_b.is_real:
        return None
    return log_terms, const_b


def _unify_compatible_log_bases(bases: list[sp.Expr]) -> Optional[tuple[sp.Expr, bool]]:
    """
    If all detected bases are exact rational powers of a single common base `base_0`,
    return `(base_0, was_mixed)` where `was_mixed` is True when `len(bases) >= 2`.
    """
    if not bases:
        return None
    if len(bases) == 1:
        return bases[0], False

    ordered = sorted(
        bases,
        key=lambda b: (0 if float(b.evalf()) > 1 else 1, abs(float(sp.log(b).evalf()))),
    )
    for cand in ordered:
        ok = True
        for b in bases:
            try:
                ratio = sp.simplify(sp.log(b) / sp.log(cand))
                if not ratio.is_rational or ratio == 0:
                    ok = False
                    break
            except Exception:
                ok = False
                break
        if ok:
            return cand, True
    return None


def _clear_rational_log_denominators(
    log_terms: list[tuple[sp.Expr, sp.Expr]], const_b: sp.Expr
) -> Optional[tuple[list[tuple[sp.Integer, sp.Expr]], sp.Expr, int]]:
    """
    Multiply rational log coefficients by positive LCD so every `k_i` is an integer.
    Also merges terms with identical argument `u_i` (e.g. `log_2(x) + (1/2)log_2(x) -> (3/2)log_2(x)`).
    """
    merged: list[tuple[sp.Expr, sp.Expr]] = []
    for k, u in log_terms:
        if not k.is_rational:
            return None
        found_idx = None
        for idx, (ek, eu) in enumerate(merged):
            if sp.simplify(u - eu) == 0:
                found_idx = idx
                break
        if found_idx is not None:
            ek, eu = merged[found_idx]
            merged[found_idx] = (sp.simplify(ek + k), eu)
        else:
            merged.append((sp.Rational(k), u))

    merged = [(k, u) for k, u in merged if k != 0]
    if not merged:
        return None

    # Special fast path: single merged term `(p/q) * log_a(u) + const_b = 0` -> `log_a(u) = -const_b * (q/p)`
    if len(merged) == 1:
        k_only, u_only = merged[0]
        if k_only != 0:
            sign = 1 if float(k_only.evalf()) > 0 else -1
            return [(sp.Integer(sign), u_only)], sp.simplify(const_b / sp.Abs(k_only)), 1

    lcd = 1
    for k, _ in merged:
        lcd = int(sp.ilcm(lcd, int(sp.Rational(k).q)))
    int_terms = [(sp.Integer(sp.Rational(k) * lcd), u) for k, u in merged]
    return int_terms, sp.simplify(const_b * lcd), lcd


class LogarithmSolver:
    """Solves Grade 12 MoEYS numeric log evaluations, log equations, and log inequalities."""

    def try_solve(self, parsed: ParsedLogarithm) -> Optional[LogarithmDraft]:
        if parsed.kind == "numeric":
            return self._solve_numeric(parsed)
        if parsed.kind == "equation":
            return self._solve_equation(parsed)
        if parsed.kind == "inequality":
            return self._solve_inequality(parsed)
        return None

    # -----------------------------------------------------------------------
    # 1. Numeric Log Simplification
    # -----------------------------------------------------------------------

    def _solve_numeric(self, parsed: ParsedLogarithm) -> Optional[LogarithmDraft]:
        expr = parsed.lhs
        try:
            combined = sp.simplify(sp.logcombine(expr, force=True))
            val = sp.simplify(combined)
        except Exception:
            return None

        if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) or val.is_finite is not True:
            return None

        km_r, en_r = kp.log_numeric_rules_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_LOG_SIMPLIFY,
                formal_latex=f"A = {parsed.raw_latex}",
                explanation_km=km_r,
                explanation_en=en_r,
            )
        ]

        # If sum/difference of exact terms (e.g. log_2(8) + log_2(4) = 3 + 2 = 5), show term values!
        raw_terms = list(sp.Add.make_args(expr))
        if len(raw_terms) >= 2:
            simp_terms = [sp.simplify(t) for t in raw_terms]
            if all(st.is_rational for st in simp_terms):
                parts: list[str] = []
                for idx, st in enumerate(simp_terms):
                    is_neg = st.could_extract_minus_sign()
                    mag = -st if is_neg else st
                    prefix = ("-" if is_neg else "") if idx == 0 else (" - " if is_neg else " + ")
                    parts.append(f"{prefix}{sp.latex(mag)}")
                mid_tex = "".join(parts)
                if mid_tex != _tex(val):
                    steps.append(
                        SolutionStep(
                            step_number=2,
                            formal_khmer_prefix="",
                            formal_latex=f"= {mid_tex} = {_tex(val)}",
                            explanation_km=km_r,
                            explanation_en=en_r,
                        )
                    )
                    return LogarithmDraft(
                        steps=steps,
                        kind="numeric",
                        numeric_value=val,
                        roots=None,
                        solution_set=None,
                        domain_conditions=[],
                        final_answer_latex=f"{parsed.raw_latex} = {_tex(val)}",
                    )

        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                formal_latex=f"= {_tex(val)}",
                explanation_km=km_r,
                explanation_en=en_r,
            )
        )
        return LogarithmDraft(
            steps=steps,
            kind="numeric",
            numeric_value=val,
            roots=None,
            solution_set=None,
            domain_conditions=[],
            final_answer_latex=f"{parsed.raw_latex} = {_tex(val)}",
        )

    # -----------------------------------------------------------------------
    # 2. Logarithmic Equations
    # -----------------------------------------------------------------------

    def _solve_equation(self, parsed: ParsedLogarithm) -> Optional[LogarithmDraft]:
        if parsed.var is None or parsed.rhs is None:
            return None
        x = parsed.var
        var_tex = sp.latex(x)

        bases = _detect_log_bases_from_latex(parsed.raw_latex)
        unified = _unify_compatible_log_bases(bases)
        if unified is None:
            return None
        base, was_mixed = unified
        conds = _collect_log_domain_conditions([parsed.lhs, parsed.rhs], x)
        if not conds:
            return None

        # Try Quadratic-in-log(x) FIRST (e.g. (ln x)^2 - 3 ln x + 2 = 0)
        quad_res = self._try_quadratic_in_log_eq(parsed, base, conds)
        if quad_res is not None:
            return quad_res

        # Otherwise decompose `lhs - rhs` as linear combination of unified-base logs + constant
        decomp = _extract_linear_log_terms(parsed.lhs - parsed.rhs, x, base)
        if decomp is None:
            return None
        raw_log_terms, raw_const_b = decomp
        if not raw_log_terms:
            return None

        cleared = _clear_rational_log_denominators(raw_log_terms, raw_const_b)
        if cleared is None:
            return None
        log_terms, const_b, _lcd = cleared

        # Combine `sum(k_i * log_a(u_i)) = -const_b` -> `log_a(prod(u_i^k_i)) = rhs_c`
        rhs_c = sp.simplify(-const_b)
        num_prod = sp.Integer(1)
        den_prod = sp.Integer(1)
        for k, u in log_terms:
            ki = int(k)
            if ki > 0:
                num_prod = sp.expand(num_prod * (u**ki))
            elif ki < 0:
                den_prod = sp.expand(den_prod * (u ** (-ki)))

        # Equation: num_prod / den_prod = base**rhs_c  =>  num_prod - den_prod * base**rhs_c = 0
        power_rhs = sp.simplify(base**rhs_c)
        alg_eq_zero = sp.expand(num_prod - den_prod * power_rhs)
        candidates = _solve_poly_roots_real(alg_eq_zero, x)
        if candidates is None:
            return None

        cond_tex = ",\\; ".join(f"{_tex(c)} > 0" for c in conds)
        km_dom, en_dom = kp.log_domain_condition_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=f"{parsed.raw_latex},\\quad {cond_tex}",
                explanation_km=km_dom,
                explanation_en=en_dom,
            )
        ]

        # Step 2: Change-of-base note (if mixed bases) + combine logs + convert via log definition
        log_fn_tex = r"\ln" if base == sp.E else f"\\log_{{{sp.latex(base)}}}"
        if was_mixed:
            km_cb, en_cb = kp.log_change_base_explanation(_tex(base))
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_BY_FORMULA,
                    formal_latex=f"\\Leftrightarrow {log_fn_tex}\\left({_tex(num_prod)}\\right) = {_tex(rhs_c)}"
                    if den_prod == 1
                    else f"\\Leftrightarrow {log_fn_tex}\\left(\\frac{{{_tex(num_prod)}}}{{{_tex(den_prod)}}}\\right) = {_tex(rhs_c)}",
                    inline_note_km=r"\log_{a^k}(u) = \frac{1}{k}\log_a(u)",
                    inline_note_en=r"\log_{a^k}(u) = \frac{1}{k}\log_a(u)",
                    explanation_km=km_cb,
                    explanation_en=en_cb,
                )
            )
        elif len(log_terms) > 1 and den_prod == 1 and rhs_c != 0:
            km_comb, en_comb = kp.log_product_combine_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {log_fn_tex}\\left({_tex(num_prod)}\\right) = {_tex(rhs_c)}",
                    explanation_km=km_comb,
                    explanation_en=en_comb,
                )
            )

        km_def, en_def = kp.log_def_convert_explanation()
        if den_prod == 1:
            conv_tex = f"\\Leftrightarrow {_tex(num_prod)} = {_tex(power_rhs)}"
        elif rhs_c == 0:
            conv_tex = f"\\Leftrightarrow {_tex(num_prod)} = {_tex(den_prod)}"
        else:
            conv_tex = f"\\Leftrightarrow {_tex(num_prod)} = {_tex(sp.expand(den_prod * power_rhs))}"

        steps.append(
            SolutionStep(
                step_number=len(steps) + 1,
                formal_khmer_prefix="",
                formal_latex=conv_tex,
                explanation_km=km_def,
                explanation_en=en_def,
            )
        )

        # Step 3: Filter candidates against strict positivity domain
        valid_roots: list[sp.Expr] = []
        rejected_roots: list[sp.Expr] = []
        for cand in candidates:
            if _satisfies_domain(cand, conds, x):
                valid_roots.append(cand)
            else:
                rejected_roots.append(cand)

        km_chk, en_chk = kp.rational_eq_check_condition_explanation(bool(rejected_roots))
        if candidates:
            chk_parts = [
                f"{var_tex} = {_tex(r)} \\; \\text{{(មិនយក ព្រោះខុសលក្ខខណ្ឌ)}}"
                for r in rejected_roots
            ] + [f"{var_tex} = {_tex(r)} \\; \\text{{(យក)}}" for r in valid_roots]
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=",\\quad ".join(chk_parts),
                    explanation_km=km_chk,
                    explanation_en=en_chk,
                )
            )
        else:
            steps.append(
                SolutionStep(
                    step_number=len(steps) + 1,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=r"S = \emptyset \; \text{(គ្មានឫស)}",
                    explanation_km=km_chk,
                    explanation_en=en_chk,
                )
            )

        if not valid_roots:
            ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
        elif len(valid_roots) == 1:
            ans_tex = f"{var_tex} = {_tex(valid_roots[0])}"
        else:
            ans_tex = f"{var_tex}_1 = {_tex(valid_roots[0])},\\; {var_tex}_2 = {_tex(valid_roots[1])}"

        return LogarithmDraft(
            steps=steps,
            kind="equation",
            numeric_value=None,
            roots=valid_roots,
            solution_set=None,
            domain_conditions=conds,
            final_answer_latex=ans_tex,
        )

    def _try_quadratic_in_log_eq(
        self, parsed: ParsedLogarithm, base: sp.Expr, conds: list[sp.Expr]
    ) -> Optional[LogarithmDraft]:
        if parsed.var is None or parsed.rhs is None or len(conds) != 1:
            return None
        x = parsed.var
        var_tex = sp.latex(x)
        arg_u = conds[0]

        # Only substitute when argument is linear in x (typically `x`)
        try:
            u_poly = sp.Poly(sp.expand(arg_u), x)
            if u_poly.degree() != 1:
                return None
        except sp.PolynomialError:
            return None

        t = sp.Symbol("t")
        log_atom = sp.log(arg_u)
        diff = parsed.lhs - parsed.rhs
        # Replace `log(arg_u)` with `t * log(base)` so `log_base(arg_u) = log(arg_u)/log(base) -> t`
        subbed = sp.expand(diff.subs(log_atom, t * sp.log(base)))
        if subbed.has(x):
            return None

        try:
            poly_t = sp.Poly(subbed, t)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None
        if poly_t.degree() != 2:
            return None

        A, B, C = (
            sp.simplify(poly_t.nth(2)),
            sp.simplify(poly_t.nth(1)),
            sp.simplify(poly_t.nth(0)),
        )
        if A.could_extract_minus_sign():
            A, B, C = sp.simplify(-A), sp.simplify(-B), sp.simplify(-C)

        std_t = sp.expand(A * t**2 + B * t + C)
        disc = sp.simplify(B**2 - 4 * A * C)

        log_var_tex = (
            f"\\ln\\left({_tex(arg_u)}\\right)"
            if base == sp.E
            else f"\\log_{{{sp.latex(base)}}}\\left({_tex(arg_u)}\\right)"
        )
        km_dom, en_dom = kp.log_domain_condition_explanation()
        km_q, en_q = kp.log_quadratic_sub_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=f"{parsed.raw_latex},\\quad {_tex(arg_u)} > 0",
                explanation_km=km_dom,
                explanation_en=en_dom,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_LET,
                formal_latex=f"t = {log_var_tex} \\Rightarrow {_tex(std_t)} = 0",
                explanation_km=km_q,
                explanation_en=en_q,
            ),
        ]

        if disc < 0:
            ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
            km_d, en_d = kp.quadratic_delta_explanation(_tex(disc))
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=f"\\Delta = {_tex(disc)} < 0 \\Rightarrow {ans_tex}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )
            return LogarithmDraft(
                steps=steps,
                kind="equation",
                numeric_value=None,
                roots=[],
                solution_set=None,
                domain_conditions=conds,
                final_answer_latex=ans_tex,
            )

        sq = sp.simplify(sp.sqrt(disc))
        if disc == 0:
            t_roots = [sp.simplify(-B / (2 * A))]
        else:
            t1 = sp.simplify((-B - sq) / (2 * A))
            t2 = sp.simplify((-B + sq) / (2 * A))
            if float(t1.evalf()) > float(t2.evalf()):
                t1, t2 = t2, t1
            t_roots = [t1, t2]

        km_d, en_d = kp.quadratic_delta_explanation(_tex(disc))
        t_tex = ",\\; ".join(f"t_{i} = {_tex(tr)}" for i, tr in enumerate(t_roots, start=1)) if len(t_roots) == 2 else f"t = {_tex(t_roots[0])}"
        steps.append(
            SolutionStep(
                step_number=3,
                formal_khmer_prefix="",
                formal_latex=f"\\Delta = {_tex(disc)} \\Rightarrow {t_tex}",
                explanation_km=km_d,
                explanation_en=en_d,
            )
        )

        # Solve `arg_u = base**t_i`
        x_roots: list[sp.Expr] = []
        ua, ub = sp.simplify(u_poly.nth(1)), sp.simplify(u_poly.nth(0))
        for tr in t_roots:
            xr = sp.simplify((base**tr - ub) / ua)
            if _satisfies_domain(xr, conds, x):
                x_roots.append(xr)
        x_roots.sort(key=lambda v: float(v.evalf()))

        if not x_roots:
            ans_tex = r"S = \emptyset \; \text{(គ្មានឫស)}"
        elif len(x_roots) == 1:
            ans_tex = f"{var_tex} = {_tex(x_roots[0])}"
        else:
            ans_tex = f"{var_tex}_1 = {_tex(x_roots[0])},\\; {var_tex}_2 = {_tex(x_roots[1])}"

        km_def, en_def = kp.log_def_convert_explanation()
        steps.append(
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=km_def,
                explanation_en=en_def,
            )
        )
        return LogarithmDraft(
            steps=steps,
            kind="equation",
            numeric_value=None,
            roots=x_roots,
            solution_set=None,
            domain_conditions=conds,
            final_answer_latex=ans_tex,
        )

    # -----------------------------------------------------------------------
    # 3. Logarithmic Inequalities
    # -----------------------------------------------------------------------

    def _solve_inequality(self, parsed: ParsedLogarithm) -> Optional[LogarithmDraft]:
        if parsed.var is None or parsed.rhs is None or parsed.op is None:
            return None
        x = parsed.var
        var_tex = sp.latex(x)
        op = parsed.op

        bases = _detect_log_bases_from_latex(parsed.raw_latex)
        unified = _unify_compatible_log_bases(bases)
        if unified is None:
            return None
        base, was_mixed = unified
        conds = _collect_log_domain_conditions([parsed.lhs, parsed.rhs], x)
        if not conds:
            return None

        # Compute strict positivity domain D = {x in R : all u_i(x) > 0}
        dom_set: sp.Set = sp.S.Reals
        for c in conds:
            cs = sp.solveset(sp.Gt(c, 0), x, domain=sp.S.Reals)
            if isinstance(cs, sp.ConditionSet):
                return None
            dom_set = sp.Intersection(dom_set, cs)

        # Wave 2: Try Quadratic-in-log(x) Inequality first (`A(ln x)^2 + B ln x + C <op> 0`)
        quad_ineq = self._try_quadratic_in_log_ineq(parsed, base, conds, dom_set)
        if quad_ineq is not None:
            return quad_ineq

        decomp = _extract_linear_log_terms(parsed.lhs - parsed.rhs, x, base)
        if decomp is None:
            return None
        raw_log_terms, raw_const_b = decomp
        if not raw_log_terms:
            return None

        cleared = _clear_rational_log_denominators(raw_log_terms, raw_const_b)
        if cleared is None:
            return None
        log_terms, const_b, _lcd = cleared

        # Ensure `log_a(num/den) <op> rhs_c` (positive leading sign on combined log)
        rhs_c = sp.simplify(-const_b)
        num_prod = sp.Integer(1)
        den_prod = sp.Integer(1)
        for k, u in log_terms:
            ki = int(k)
            if ki > 0:
                num_prod = sp.expand(num_prod * (u**ki))
            elif ki < 0:
                den_prod = sp.expand(den_prod * (u ** (-ki)))

        # If all log terms were negative (e.g. `0 < log_2(x)` -> `-log_2(x) < 0`), flip!
        if num_prod == 1 and den_prod != 1:
            num_prod, den_prod = den_prod, sp.Integer(1)
            rhs_c = sp.simplify(-rhs_c)
            op = _OP_FLIP[op]

        base_gt_one = bool(base > 1)
        alg_op = op if base_gt_one else _OP_FLIP[op]
        power_rhs = sp.simplify(base**rhs_c)

        # Since every u_i > 0 on the domain, den_prod > 0 strictly, so multiplying by den_prod preserves sign!
        alg_lhs = num_prod
        alg_rhs = sp.expand(den_prod * power_rhs)
        ineq_set = sp.solveset(_REL_MAP[alg_op](alg_lhs, alg_rhs), x, domain=sp.S.Reals)
        if isinstance(ineq_set, sp.ConditionSet):
            return None

        final_set = sp.Intersection(ineq_set, dom_set)
        if isinstance(final_set, sp.ConditionSet):
            return None

        cond_tex = ",\\; ".join(f"{_tex(c)} > 0" for c in conds)
        dom_tex = set_to_interval_latex(dom_set, var_tex)
        km_dom, en_dom = kp.log_domain_condition_explanation()
        km_mono, en_mono = kp.log_ineq_monotonicity_explanation(base_gt_one)
        base_note = f"{_tex(base)} > 1" if base_gt_one else f"0 < {_tex(base)} < 1"

        ans_tex = set_to_interval_latex(final_set, var_tex)
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=f"{parsed.raw_latex},\\quad {cond_tex} \\Leftrightarrow {dom_tex}",
                explanation_km=km_dom,
                explanation_en=en_dom,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=(
                    f"\\Leftrightarrow {_tex(alg_lhs)} {_OP_LATEX[alg_op]} {_tex(alg_rhs)} "
                    f"\\quad \\left(\\text{{ព្រោះ }} {base_note}\\right)"
                ),
                explanation_km=km_mono,
                explanation_en=en_mono,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=kp.ineq_interval_answer_explanation()[0],
                explanation_en=kp.ineq_interval_answer_explanation()[1],
            ),
        ]

        return LogarithmDraft(
            steps=steps,
            kind="inequality",
            numeric_value=None,
            roots=None,
            solution_set=final_set,
            domain_conditions=conds,
            final_answer_latex=ans_tex,
        )

    def _try_quadratic_in_log_ineq(
        self,
        parsed: ParsedLogarithm,
        base: sp.Expr,
        conds: list[sp.Expr],
        dom_set: sp.Set,
    ) -> Optional[LogarithmDraft]:
        """Solve `A(log_a(u))^2 + B log_a(u) + C <op> 0` via `t = log_a(u)` + monotonicity + domain."""
        if parsed.var is None or parsed.rhs is None or parsed.op is None or len(conds) != 1:
            return None
        x = parsed.var
        var_tex = sp.latex(x)
        arg_u = conds[0]
        op = parsed.op

        try:
            u_poly = sp.Poly(sp.expand(arg_u), x)
            if u_poly.degree() != 1:
                return None
        except sp.PolynomialError:
            return None

        t = sp.Symbol("t", real=True)
        log_atom = sp.log(arg_u)
        diff = parsed.lhs - parsed.rhs
        subbed = sp.expand(diff.subs(log_atom, t * sp.log(base)))
        if subbed.has(x):
            return None

        try:
            poly_t = sp.Poly(subbed, t)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None
        if poly_t.degree() != 2:
            return None

        A, B, C = sp.simplify(poly_t.nth(2)), sp.simplify(poly_t.nth(1)), sp.simplify(poly_t.nth(0))
        eff_op = op
        if float(A.evalf()) < 0:
            A, B, C = sp.simplify(-A), sp.simplify(-B), sp.simplify(-C)
            eff_op = _OP_FLIP[eff_op]

        std_t = sp.expand(A * t**2 + B * t + C)
        t_set = sp.solveset(_REL_MAP[eff_op](std_t, 0), t, domain=sp.S.Reals)
        if isinstance(t_set, sp.ConditionSet):
            return None

        base_gt_one = bool(base > 1)
        ua, ub = sp.simplify(u_poly.nth(1)), sp.simplify(u_poly.nth(0))
        ua_pos = float(ua.evalf()) > 0

        def _t_to_x(t_val: sp.Expr) -> sp.Expr:
            u_val = sp.simplify(base**t_val)
            return sp.simplify((u_val - ub) / ua)

        def _map_t_set_to_x(s_t: sp.Set) -> Optional[sp.Set]:
            if s_t is sp.S.EmptySet:
                return sp.S.EmptySet
            if isinstance(s_t, sp.FiniteSet):
                return sp.FiniteSet(*[_t_to_x(pt) for pt in s_t])
            if isinstance(s_t, sp.Interval):
                lt, rt = s_t.start, s_t.end
                l_open, r_open = s_t.left_open, s_t.right_open
                # Map t -> u = base^t in (0, +oo)
                if lt == -sp.oo:
                    u_l = sp.Integer(0) if base_gt_one else sp.oo
                    ul_open = True
                else:
                    u_l = sp.simplify(base**lt)
                    ul_open = l_open
                if rt is sp.oo:
                    u_r = sp.oo if base_gt_one else sp.Integer(0)
                    ur_open = True
                else:
                    u_r = sp.simplify(base**rt)
                    ur_open = r_open

                if not base_gt_one:
                    u_l, u_r = u_r, u_l
                    ul_open, ur_open = ur_open, ul_open

                # Map u -> x = (u - ub) / ua
                x_l = sp.oo if (u_l is sp.oo and ua_pos) else (-sp.oo if (u_l is sp.oo and not ua_pos) else sp.simplify((u_l - ub) / ua))
                x_r = sp.oo if (u_r is sp.oo and ua_pos) else (-sp.oo if (u_r is sp.oo and not ua_pos) else sp.simplify((u_r - ub) / ua))
                if ua_pos:
                    return sp.Interval(x_l, x_r, left_open=ul_open, right_open=ur_open)
                return sp.Interval(x_r, x_l, left_open=ur_open, right_open=ul_open)
            if isinstance(s_t, sp.Union):
                parts = [_map_t_set_to_x(arg) for arg in s_t.args]
                if any(p is None for p in parts):
                    return None
                return sp.Union(*parts)  # type: ignore[arg-type]
            return None

        raw_x_set = _map_t_set_to_x(t_set)
        if raw_x_set is None:
            return None
        final_set = sp.Intersection(raw_x_set, dom_set)
        if isinstance(final_set, sp.ConditionSet):
            return None

        log_var_tex = (
            f"\\ln\\left({_tex(arg_u)}\\right)"
            if base == sp.E
            else f"\\log_{{{sp.latex(base)}}}\\left({_tex(arg_u)}\\right)"
        )
        km_dom, en_dom = kp.log_domain_condition_explanation()
        km_qi, en_qi = kp.log_quad_ineq_sub_explanation(log_var_tex)
        km_mono, en_mono = kp.log_ineq_monotonicity_explanation(base_gt_one)
        base_note = f"{_tex(base)} > 1" if base_gt_one else f"0 < {_tex(base)} < 1"
        t_set_tex = set_to_interval_latex(t_set, "t")
        ans_tex = set_to_interval_latex(final_set, var_tex)

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_CONDITION,
                formal_latex=f"{parsed.raw_latex},\\quad {_tex(arg_u)} > 0",
                explanation_km=km_dom,
                explanation_en=en_dom,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_LET,
                formal_latex=f"t = {log_var_tex} \\Rightarrow {_tex(std_t)} {_OP_LATEX[eff_op]} 0",
                explanation_km=km_qi,
                explanation_en=en_qi,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=t_set_tex,
                explanation_km=km_qi,
                explanation_en=en_qi,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                inline_note_km=f"ព្រោះ {base_note} និង {_tex(arg_u)} > 0",
                inline_note_en=f"since {base_note} and {_tex(arg_u)} > 0",
                explanation_km=km_mono,
                explanation_en=en_mono,
            ),
        ]
        return LogarithmDraft(
            steps=steps,
            kind="inequality",
            numeric_value=None,
            roots=None,
            solution_set=final_set,
            domain_conditions=conds,
            final_answer_latex=ans_tex,
        )
