"""
MoEYS Grade 12 Complex Numbers Solver (Topic #16 — BacII) — KhmerMath

Supports:
  1. Algebraic Form (`a + bi`):
     - Addition, subtraction, multiplication (showing `i^2 = -1`)
     - Division `\\frac{a+bi}{c+di}` via complex conjugate `c - di` and `c^2 + d^2`
     - Integer powers of `i` (`i^n` using `n mod 4`)
     - Powers `(a + bi)^n` via De Moivre's theorem `r^n(cos nθ + i sin nθ)` for special angles
       or algebraic expansion
  2. Modulus, Argument & Trigonometric Form:
     - `|a + bi| = sqrt(a^2 + b^2)`
     - `\\arg(a + bi)` via `cos θ = a/r`, `sin θ = b/r` (exact special angles in `(-π, π]`)
     - `trig(a + bi)` / `polar(a + bi)` -> `r(cos θ + i sin θ)`
  3. Complex Equations in `z`:
     - Linear `(a + bi)z + (c + di) = e + fi` (conjugate rationalization)
     - Quadratic `az^2 + bz + c = 0` over C (explicit `Δ = (i sqrt(|Δ|))^2` when `Δ < 0`)
"""

import re
from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import (
    ParsedComplex,
    _extract_braced_group,
    _preprocess_latex,
    parse_complex_expression,
)
from app.solvers.base import ComplexDraft
from app.templates import khmer_phrases as kp


def _fmt_imag_unit(im_val: sp.Expr) -> str:
    """Format `b * i` cleanly as `i`, `-i`, `3i`, `\\frac{5}{2}i`, `i\\sqrt{3}`, etc."""
    im_s = sp.simplify(im_val)
    if im_s == 0:
        return "0"
    if im_s == 1:
        return "i"
    if im_s == -1:
        return "-i"
    if im_s.could_extract_minus_sign():
        mag = sp.simplify(-im_s)
        if mag == 1:
            return "-i"
        return f"-{sp.latex(mag)}i"
    return f"{sp.latex(im_s)}i"


def fmt_complex(val: sp.Expr) -> str:
    """Format any complex constant in clean MoEYS algebraic form `a + bi`."""
    c_val = sp.simplify(sp.expand_complex(val))
    re_p, im_p = c_val.as_real_imag()
    re_p = sp.simplify(re_p)
    im_p = sp.simplify(im_p)

    if im_p == 0:
        return sp.latex(re_p)
    if re_p == 0:
        return _fmt_imag_unit(im_p)

    if im_p.could_extract_minus_sign():
        mag = sp.simplify(-im_p)
        im_part = "i" if mag == 1 else f"{sp.latex(mag)}i"
        return f"{sp.latex(re_p)} - {im_part}"
    im_part = "i" if im_p == 1 else f"{sp.latex(im_p)}i"
    return f"{sp.latex(re_p)} + {im_part}"


def _is_special_angle(theta: sp.Expr) -> bool:
    """Return True if `theta` is an exact rational multiple of `pi` (or 0)."""
    try:
        if theta == 0:
            return True
        ratio = sp.simplify(theta / sp.pi)
        return bool(ratio.is_rational)
    except Exception:
        return False


def _extract_top_level_frac(cleaned: str) -> Optional[tuple[str, str]]:
    """If the entire cleaned string is a single `\\frac{num}{den}`, return `(num, den)`."""
    s = cleaned.strip()
    if not s.startswith(r"\frac"):
        return None
    pos = len(r"\frac")
    while pos < len(s) and s[pos].isspace():
        pos += 1
    if pos >= len(s) or s[pos] != "{":
        return None
    try:
        num, pos = _extract_braced_group(s, pos)
        while pos < len(s) and s[pos].isspace():
            pos += 1
        if pos >= len(s) or s[pos] != "{":
            return None
        den, pos = _extract_braced_group(s, pos)
    except ValueError:
        return None
    if s[pos:].strip():
        return None
    return num.strip(), den.strip()


class ComplexSolver:
    """Builds MoEYS Grade 12 BacII solutions for complex numbers."""

    def try_solve(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.kind == "modulus":
            return self._solve_modulus(parsed)
        if parsed.kind == "argument":
            return self._solve_argument(parsed)
        if parsed.kind == "trig_form":
            return self._solve_trig_form(parsed)
        if parsed.kind == "sqrt":
            return self._solve_complex_sqrt_expr(parsed)
        if parsed.kind == "equation":
            return self._solve_equation(parsed)
        if parsed.kind == "algebraic":
            return self._solve_algebraic(parsed)
        return None

    # -----------------------------------------------------------------------
    # 1. Modulus |a + bi|
    # -----------------------------------------------------------------------

    def _solve_modulus(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.expr is None:
            return None
        z_val = sp.simplify(sp.expand_complex(parsed.expr))
        a, b = z_val.as_real_imag()
        a, b = sp.simplify(a), sp.simplify(b)
        r = sp.simplify(sp.sqrt(a**2 + b**2))
        if r.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
            return None

        km_m, en_m = kp.complex_modulus_explanation()
        a_sq_tex = f"({sp.latex(a)})^2" if a.could_extract_minus_sign() else f"{sp.latex(a)}^2"
        b_sq_tex = f"({sp.latex(b)})^2" if b.could_extract_minus_sign() else f"{sp.latex(b)}^2"
        radicand = sp.simplify(a**2 + b**2)
        z_tex = fmt_complex(z_val)

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_COMPLEX_MODULUS,
                formal_latex=f"\\left|{z_tex}\\right| = \\sqrt{{{a_sq_tex} + {b_sq_tex}}}",
                explanation_km=km_m,
                explanation_en=en_m,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=f"= \\sqrt{{{sp.latex(radicand)}}} = {sp.latex(r)}",
                explanation_km=km_m,
                explanation_en=en_m,
            ),
        ]
        return ComplexDraft(
            steps=steps,
            kind="modulus",
            final_expr=r,
            roots=None,
            r_val=r,
            theta_val=None,
            final_answer_latex=f"\\left|{z_tex}\\right| = {sp.latex(r)}",
        )

    # -----------------------------------------------------------------------
    # 2. Argument arg(a + bi)
    # -----------------------------------------------------------------------

    def _solve_argument(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.expr is None:
            return None
        z_val = sp.simplify(sp.expand_complex(parsed.expr))
        if z_val == 0:
            return None

        a, b = z_val.as_real_imag()
        a, b = sp.simplify(a), sp.simplify(b)
        r = sp.simplify(sp.sqrt(a**2 + b**2))
        theta = sp.simplify(sp.arg(z_val))
        if not _is_special_angle(theta):
            return None

        cos_v = sp.simplify(a / r)
        sin_v = sp.simplify(b / r)
        z_tex = fmt_complex(z_val)
        km_a, en_a = kp.complex_argument_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_COMPLEX_ARG,
                formal_latex=f"z = {z_tex} \\Rightarrow r = |z| = \\sqrt{{{sp.latex(a**2 + b**2)}}} = {sp.latex(r)}",
                explanation_km=km_a,
                explanation_en=en_a,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=(
                    f"\\begin{{cases}} \\cos\\theta = {sp.latex(cos_v)} \\\\ "
                    f"\\sin\\theta = {sp.latex(sin_v)} \\end{{cases}} \\Rightarrow \\theta = {sp.latex(theta)}"
                ),
                explanation_km=km_a,
                explanation_en=en_a,
            ),
        ]
        return ComplexDraft(
            steps=steps,
            kind="argument",
            final_expr=theta,
            roots=None,
            r_val=r,
            theta_val=theta,
            final_answer_latex=f"\\arg\\left({z_tex}\\right) = {sp.latex(theta)}",
        )

    # -----------------------------------------------------------------------
    # 3. Trigonometric Form trig(a + bi) / polar(a + bi)
    # -----------------------------------------------------------------------

    def _solve_trig_form(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.expr is None:
            return None
        z_val = sp.simplify(sp.expand_complex(parsed.expr))
        if z_val == 0:
            return None

        a, b = z_val.as_real_imag()
        a, b = sp.simplify(a), sp.simplify(b)
        r = sp.simplify(sp.sqrt(a**2 + b**2))
        theta = sp.simplify(sp.arg(z_val))
        if not _is_special_angle(theta):
            return None

        cos_v = sp.simplify(a / r)
        sin_v = sp.simplify(b / r)
        z_tex = fmt_complex(z_val)
        theta_tex = sp.latex(theta).replace(r"- \frac", r"-\frac")
        r_prefix = "" if r == 1 else f"{sp.latex(r)}"
        # Cambodian MoEYS square-bracket trigonometric form: r[\cos(\theta) + i\sin(\theta)]
        trig_tex = f"{r_prefix}\\left[\\cos\\left({theta_tex}\\right) + i\\sin\\left({theta_tex}\\right)\\right]"
        unit_tex = fmt_complex(cos_v + sp.I * sin_v)
        factored_tex = f"{r_prefix}\\left({unit_tex}\\right)" if r != 1 else unit_tex

        km_a, en_a = kp.complex_argument_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=f"z = {z_tex} \\Rightarrow r = |z| = \\sqrt{{{sp.latex(a**2 + b**2)}}} = {sp.latex(r)}",
                explanation_km=km_a,
                explanation_en=en_a,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    f"z = {factored_tex} \\quad "
                    f"\\begin{{cases}} \\cos\\theta = {sp.latex(cos_v)} \\\\ "
                    f"\\sin\\theta = {sp.latex(sin_v)} \\end{{cases}} \\Rightarrow \\theta = {theta_tex}"
                ),
                explanation_km=km_a,
                explanation_en=en_a,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=f"z = {trig_tex}",
                explanation_km=km_a,
                explanation_en=en_a,
            ),
        ]
        return ComplexDraft(
            steps=steps,
            kind="trig_form",
            final_expr=z_val,
            roots=None,
            r_val=r,
            theta_val=theta,
            final_answer_latex=f"{z_tex} = {trig_tex}",
        )

    # -----------------------------------------------------------------------
    # 4. Algebraic Operations (add/sub/mul, conjugate div, i^n, De Moivre)
    # -----------------------------------------------------------------------

    def _solve_algebraic(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.expr is None:
            return None
        cleaned = _preprocess_latex(parsed.raw_latex)
        final_val = sp.simplify(sp.expand_complex(parsed.expr))
        if final_val.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
            return None
        final_tex = fmt_complex(final_val)

        # Case 4a: Integer power of i (`i^n`)
        m_ipow = re.fullmatch(r"i\s*\^\s*\{?\s*(-?\d+)\s*\}?", cleaned)
        if m_ipow:
            n = int(m_ipow.group(1))
            rem = n % 4
            q = (n - rem) // 4
            km_i, en_i = kp.complex_power_i_explanation(n, rem)
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_COMPLEX_CALC,
                    formal_latex=f"i^{{{n}}} = i^{{4 \\times ({q}) + {rem}}} = \\left(i^4\\right)^{{{q}}} \\cdot i^{{{rem}}}",
                    explanation_km=km_i,
                    explanation_en=en_i,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"= 1 \\cdot i^{{{rem}}} = {final_tex}",
                    explanation_km=km_i,
                    explanation_en=en_i,
                ),
            ]
            return ComplexDraft(
                steps=steps,
                kind="algebraic",
                final_expr=final_val,
                roots=None,
                r_val=None,
                theta_val=None,
                final_answer_latex=f"i^{{{n}}} = {final_tex}",
            )

        # Case 4b: Power `(a + bi)^n` with n >= 3 and special angle -> De Moivre's Theorem!
        m_pow = re.fullmatch(r"\(([^()]+)\)\s*\^\s*\{?\s*(\d+)\s*\}?", cleaned)
        if m_pow:
            base_raw = m_pow.group(1).strip()
            n = int(m_pow.group(2))
            if n >= 3:
                try:
                    w = sp.simplify(sp.expand_complex(parse_complex_expression(base_raw)))
                    if w != 0 and w.as_real_imag()[1] != 0:
                        r = sp.simplify(sp.Abs(w))
                        theta = sp.simplify(sp.arg(w))
                        if _is_special_angle(theta):
                            n_theta = sp.simplify(n * theta)
                            r_n = sp.simplify(r**n)
                            w_tex = fmt_complex(w)
                            th_tex = sp.latex(theta)
                            nth_tex = sp.latex(n_theta)
                            km_dm, en_dm = kp.complex_demoivre_explanation()
                            steps = [
                                SolutionStep(
                                    step_number=1,
                                    formal_khmer_prefix=kp.FORMAL_GIVEN,
                                    formal_latex=(
                                        f"w = {w_tex} \\Rightarrow r = {sp.latex(r)},\\; "
                                        f"\\theta = {th_tex}"
                                    ),
                                    explanation_km=km_dm,
                                    explanation_en=en_dm,
                                ),
                                SolutionStep(
                                    step_number=2,
                                    formal_khmer_prefix=kp.FORMAL_THEREFORE_STEP,
                                    formal_latex=(
                                        f"\\left({w_tex}\\right)^{{{n}}} = "
                                        f"{sp.latex(r_n)}\\left[\\cos\\left({nth_tex}\\right) + "
                                        f"i\\sin\\left({nth_tex}\\right)\\right]"
                                    ),
                                    explanation_km=km_dm,
                                    explanation_en=en_dm,
                                ),
                                SolutionStep(
                                    step_number=3,
                                    formal_khmer_prefix="",
                                    is_continuation=True,
                                    formal_latex=f"= {final_tex}",
                                    explanation_km=km_dm,
                                    explanation_en=en_dm,
                                ),
                            ]
                            return ComplexDraft(
                                steps=steps,
                                kind="algebraic",
                                final_expr=final_val,
                                roots=None,
                                r_val=None,
                                theta_val=None,
                                final_answer_latex=f"\\left({w_tex}\\right)^{{{n}}} = {final_tex}",
                            )
                except Exception:
                    pass

        # Case 4c: Division `\frac{num}{den}` with non-real denominator -> Conjugate multiplication!
        frac_parts = _extract_top_level_frac(cleaned)
        if frac_parts is not None:
            num_s, den_s = frac_parts
            try:
                num_v = sp.simplify(sp.expand_complex(parse_complex_expression(num_s)))
                den_v = sp.simplify(sp.expand_complex(parse_complex_expression(den_s)))
            except Exception:
                num_v = den_v = None
            if num_v is not None and den_v is not None and den_v != 0:
                c, d = den_v.as_real_imag()
                c, d = sp.simplify(c), sp.simplify(d)
                if d != 0:
                    conj_den = c - sp.I * d
                    num_prod = sp.simplify(sp.expand_complex(num_v * conj_den))
                    den_sq = sp.simplify(c**2 + d**2)
                    km_div, en_div = kp.complex_conjugate_div_explanation()
                    km_alg, en_alg = kp.complex_algebraic_explanation()
                    steps = [
                        SolutionStep(
                            step_number=1,
                            formal_khmer_prefix=kp.FORMAL_COMPLEX_CALC,
                            formal_latex=(
                                f"\\frac{{{fmt_complex(num_v)}}}{{{fmt_complex(den_v)}}} = "
                                f"\\frac{{\\left({fmt_complex(num_v)}\\right)\\left({fmt_complex(conj_den)}\\right)}}"
                                f"{{\\left({fmt_complex(den_v)}\\right)\\left({fmt_complex(conj_den)}\\right)}}"
                            ),
                            explanation_km=km_div,
                            explanation_en=en_div,
                        ),
                        SolutionStep(
                            step_number=2,
                            formal_khmer_prefix="",
                            formal_latex=f"= \\frac{{{fmt_complex(num_prod)}}}{{{sp.latex(den_sq)}}}",
                            explanation_km=km_alg,
                            explanation_en=en_alg,
                        ),
                        SolutionStep(
                            step_number=3,
                            formal_khmer_prefix="",
                            formal_latex=f"= {final_tex}",
                            explanation_km=km_alg,
                            explanation_en=en_alg,
                        ),
                    ]
                    return ComplexDraft(
                        steps=steps,
                        kind="algebraic",
                        final_expr=final_val,
                        roots=None,
                        r_val=None,
                        theta_val=None,
                        final_answer_latex=f"{parsed.raw_latex} = {final_tex}",
                    )

        # Case 4d: General algebraic evaluation (add, sub, mul, small power)
        km_alg, en_alg = kp.complex_algebraic_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_COMPLEX_CALC,
                formal_latex=f"z = {parsed.raw_latex}",
                explanation_km=km_alg,
                explanation_en=en_alg,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=f"= {final_tex}",
                explanation_km=km_alg,
                explanation_en=en_alg,
            ),
        ]
        return ComplexDraft(
            steps=steps,
            kind="algebraic",
            final_expr=final_val,
            roots=None,
            r_val=None,
            theta_val=None,
            final_answer_latex=f"{parsed.raw_latex} = {final_tex}",
        )

    # -----------------------------------------------------------------------
    # 5. Complex Equations in z (Linear & Quadratic over C)
    # -----------------------------------------------------------------------

    def _solve_equation(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.lhs is None or parsed.rhs is None or parsed.var is None:
            return None
        z = parsed.var
        z_tex = sp.latex(z)

        diff = sp.expand(parsed.lhs - parsed.rhs)

        # Wave 2: Conjugate linear equation mixing `z` and `\bar{z}` / `\overline{z}`
        if diff.has(sp.conjugate):
            return self._solve_conjugate_linear_eq(parsed, diff, z)

        try:
            poly = sp.Poly(diff, z)
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        deg = poly.degree()
        if deg not in (1, 2):
            return None

        # Linear complex equation: A*z + B = 0  =>  z = -B / A
        if deg == 1:
            A = sp.simplify(sp.expand_complex(poly.nth(1)))
            B = sp.simplify(sp.expand_complex(poly.nth(0)))
            if A == 0:
                return None
            rhs_val = sp.simplify(sp.expand_complex(-B))
            root = sp.simplify(sp.expand_complex(rhs_val / A))
            root_tex = fmt_complex(root)

            km_div, en_div = kp.complex_conjugate_div_explanation()
            km_alg, en_alg = kp.complex_algebraic_explanation()
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_COMPLEX_EQ,
                    formal_latex=parsed.raw_latex,
                    explanation_km=km_alg,
                    explanation_en=en_alg,
                ),
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Leftrightarrow {z_tex} = \\frac{{{fmt_complex(rhs_val)}}}{{{fmt_complex(A)}}}",
                    explanation_km=km_div,
                    explanation_en=en_div,
                ),
            ]
            # Show explicit conjugate step if denominator A has imaginary part
            c, d = A.as_real_imag()
            if sp.simplify(d) != 0:
                conj_a = sp.simplify(c - sp.I * d)
                den_sq = sp.simplify(c**2 + d**2)
                num_p = sp.simplify(sp.expand_complex(rhs_val * conj_a))
                steps.append(
                    SolutionStep(
                        step_number=3,
                        formal_khmer_prefix="",
                        formal_latex=(
                            f"= \\frac{{\\left({fmt_complex(rhs_val)}\\right)\\left({fmt_complex(conj_a)}\\right)}}{{{sp.latex(den_sq)}}} "
                            f"= \\frac{{{fmt_complex(num_p)}}}{{{sp.latex(den_sq)}}} = {root_tex}"
                        ),
                        explanation_km=km_div,
                        explanation_en=en_div,
                    )
                )
            else:
                steps.append(
                    SolutionStep(
                        step_number=3,
                        formal_khmer_prefix=kp.FORMAL_THEREFORE,
                        formal_latex=f"{z_tex} = {root_tex}",
                        explanation_km=km_alg,
                        explanation_en=en_alg,
                    )
                )
            return ComplexDraft(
                steps=steps,
                kind="equation",
                final_expr=root,
                roots=[root],
                r_val=None,
                theta_val=None,
                final_answer_latex=f"{z_tex} = {root_tex}",
            )

        # Quadratic complex equation: A*z^2 + B*z + C = 0 over C
        A = sp.simplify(sp.expand_complex(poly.nth(2)))
        B = sp.simplify(sp.expand_complex(poly.nth(1)))
        C = sp.simplify(sp.expand_complex(poly.nth(0)))
        if A == 0:
            return None

        # Wave 2: Pure complex square root equation `z^2 = a + bi` (`b != 0`) -> MoEYS 3-eq system
        if B == 0:
            w = sp.simplify(sp.expand_complex(-C / A))
            _wa, wb = w.as_real_imag()
            if sp.simplify(wb) != 0:
                return self._build_complex_sqrt_draft(
                    w=w,
                    kind="equation",
                    z_tex=z_tex,
                    header_latex=parsed.raw_latex,
                )

        disc = sp.simplify(sp.expand_complex(B**2 - 4 * A * C))
        disc_re, disc_im = disc.as_real_imag()
        disc_re, disc_im = sp.simplify(disc_re), sp.simplify(disc_im)

        km_eq, en_eq = kp.quadratic_state_equation_explanation()
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_COMPLEX_EQ,
                formal_latex=parsed.raw_latex,
                explanation_km=km_eq,
                explanation_en=en_eq,
            )
        ]

        if disc == 0:
            z0 = sp.simplify(sp.expand_complex(-B / (2 * A)))
            km_d, en_d = kp.quadratic_delta_explanation("0")
            ans_tex = f"{z_tex}_1 = {z_tex}_2 = {fmt_complex(z0)}"
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = 0 \\Rightarrow {ans_tex}",
                    explanation_km=km_d,
                    explanation_en=en_d,
                )
            )
            return ComplexDraft(
                steps=steps,
                kind="equation",
                final_expr=None,
                roots=[z0],
                r_val=None,
                theta_val=None,
                final_answer_latex=ans_tex,
            )

        if disc_im == 0 and bool(disc_re < 0):
            abs_d = sp.simplify(-disc_re)
            sqrt_abs = sp.simplify(sp.sqrt(abs_d))
            delta_root = sp.I * sqrt_abs
            z1 = sp.simplify(sp.expand_complex((-B - delta_root) / (2 * A)))
            z2 = sp.simplify(sp.expand_complex((-B + delta_root) / (2 * A)))
            km_neg, en_neg = kp.complex_quad_delta_neg_explanation()
            steps.append(
                SolutionStep(
                    step_number=2,
                    formal_khmer_prefix="",
                    formal_latex=f"\\Delta = {sp.latex(disc_re)} = \\left({fmt_complex(delta_root)}\\right)^2",
                    explanation_km=km_neg,
                    explanation_en=en_neg,
                )
            )
            ans_tex = f"{z_tex}_1 = {fmt_complex(z1)},\\; {z_tex}_2 = {fmt_complex(z2)}"
            steps.append(
                SolutionStep(
                    step_number=3,
                    formal_khmer_prefix=kp.FORMAL_THEREFORE,
                    formal_latex=ans_tex,
                    explanation_km=km_neg,
                    explanation_en=en_neg,
                )
            )
            return ComplexDraft(
                steps=steps,
                kind="equation",
                final_expr=None,
                roots=[z1, z2],
                r_val=None,
                theta_val=None,
                final_answer_latex=ans_tex,
            )

        # Real positive Δ or general complex Δ
        delta_root = sp.simplify(sp.expand_complex(sp.sqrt(disc)))
        z1 = sp.simplify(sp.expand_complex((-B - delta_root) / (2 * A)))
        z2 = sp.simplify(sp.expand_complex((-B + delta_root) / (2 * A)))
        km_d, en_d = kp.quadratic_delta_explanation(fmt_complex(disc))
        ans_tex = f"{z_tex}_1 = {fmt_complex(z1)},\\; {z_tex}_2 = {fmt_complex(z2)}"
        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix="",
                formal_latex=f"\\Delta = {fmt_complex(disc)} \\Rightarrow {ans_tex}",
                explanation_km=km_d,
                explanation_en=en_d,
            )
        )
        return ComplexDraft(
            steps=steps,
            kind="equation",
            final_expr=None,
            roots=[z1, z2],
            r_val=None,
            theta_val=None,
            final_answer_latex=ans_tex,
        )

    # -----------------------------------------------------------------------
    # 6. Wave 2: Complex Square Roots (`ឫសការ៉េនៃចំនួនកុំផ្លិច`) & Conjugate Linear Eq
    # -----------------------------------------------------------------------

    def _solve_complex_sqrt_expr(self, parsed: ParsedComplex) -> Optional[ComplexDraft]:
        if parsed.expr is None:
            return None
        w = sp.simplify(sp.expand_complex(parsed.expr))
        return self._build_complex_sqrt_draft(
            w=w,
            kind="sqrt",
            z_tex="z",
            header_latex=f"z^2 = {fmt_complex(w)}",
        )

    def _build_complex_sqrt_draft(
        self,
        w: sp.Expr,
        kind: str,
        z_tex: str,
        header_latex: str,
    ) -> Optional[ComplexDraft]:
        """
        Solve `z^2 = a + bi` (`b != 0`) using the exact MoEYS BacII 3-equation system:
          `x^2 - y^2 = a`, `x^2 + y^2 = sqrt(a^2 + b^2)`, `2xy = b`.
        """
        a, b = w.as_real_imag()
        a, b = sp.simplify(a), sp.simplify(b)
        if b == 0:
            return None

        r = sp.simplify(sp.sqrt(a**2 + b**2))
        x_sq = sp.simplify((r + a) / 2)
        y_sq = sp.simplify((r - a) / 2)
        x0 = sp.simplify(sp.sqrt(x_sq))
        y0 = sp.simplify(sp.sqrt(y_sq))

        b_pos = float(b.evalf()) > 0
        if b_pos:
            z1 = sp.simplify(x0 + sp.I * y0)
            z2 = sp.simplify(-x0 - sp.I * y0)
            sign_note_km = f"ព្រោះ 2xy = {sp.latex(b)} > 0 ⇒ x និង y មានសញ្ញាដូចគ្នា"
            sign_note_en = f"since 2xy = {sp.latex(b)} > 0 ⇒ x and y have the same sign"
        else:
            z1 = sp.simplify(x0 - sp.I * y0)
            z2 = sp.simplify(-x0 + sp.I * y0)
            sign_note_km = f"ព្រោះ 2xy = {sp.latex(b)} < 0 ⇒ x និង y មានសញ្ញាផ្ទុយគ្នា"
            sign_note_en = f"since 2xy = {sp.latex(b)} < 0 ⇒ x and y have opposite signs"

        km_sys, en_sys = kp.complex_sqrt_system_explanation()
        km_sgn, en_sgn = kp.complex_sqrt_signs_explanation(b_pos)
        ans_tex = f"{z_tex}_1 = {fmt_complex(z1)},\\; {z_tex}_2 = {fmt_complex(z2)}"

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_LET,
                formal_latex=f"{z_tex} = x + yi \\; (x, y \\in \\mathbb{{R}}) \\Rightarrow {header_latex}",
                explanation_km=km_sys,
                explanation_en=en_sys,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    rf"\begin{{cases}} x^2 - y^2 = {sp.latex(a)} \\ "
                    rf"x^2 + y^2 = \sqrt{{{sp.latex(sp.simplify(a**2 + b**2))}}} = {sp.latex(r)} \\ "
                    rf"2xy = {sp.latex(b)} \end{{cases}}"
                ),
                explanation_km=km_sys,
                explanation_en=en_sys,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    rf"\begin{{cases}} x^2 = {sp.latex(x_sq)} \Rightarrow x = \pm {sp.latex(x0)} \\ "
                    rf"y^2 = {sp.latex(y_sq)} \Rightarrow y = \pm {sp.latex(y0)} \end{{cases}}"
                ),
                explanation_km="បូក និងដកសមីការ (1) និង (2) ដើម្បីទាញរក x² និង y²។",
                explanation_en="Add and subtract the first two equations to obtain x² and y².",
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                inline_note_km=sign_note_km,
                inline_note_en=sign_note_en,
                explanation_km=km_sgn,
                explanation_en=en_sgn,
            ),
        ]

        return ComplexDraft(
            steps=steps,
            kind=kind,  # type: ignore[arg-type]
            final_expr=None,
            roots=[z1, z2],
            r_val=None,
            theta_val=None,
            final_answer_latex=ans_tex,
        )

    def _solve_conjugate_linear_eq(
        self, parsed: ParsedComplex, diff: sp.Expr, z: sp.Symbol
    ) -> Optional[ComplexDraft]:
        """
        Solve linear complex equations mixing `z` and `\\bar{z}` / `\\overline{z}`
        by substituting `z = x + yi`, `\\bar{z} = x - yi` and equating real & imaginary parts.
        """
        rx, ry = sp.symbols("x y", real=True)
        expanded_xy = sp.expand_complex(diff.subs(z, rx + sp.I * ry))
        re_part, im_part = expanded_xy.as_real_imag()
        re_part = sp.expand(re_part)
        im_part = sp.expand(im_part)

        # Ensure both real & imaginary equations are linear (total degree <= 1) in (x, y)
        try:
            p_re = sp.Poly(re_part, rx, ry)
            p_im = sp.Poly(im_part, rx, ry)
            if p_re.total_degree() > 1 or p_im.total_degree() > 1:
                return None
        except (sp.PolynomialError, sp.GeneratorsNeeded):
            return None

        sol_set = sp.linsolve([re_part, im_part], [rx, ry])
        if not sol_set or len(sol_set) != 1:
            return None
        x_val, y_val = next(iter(sol_set))
        if x_val.free_symbols or y_val.free_symbols:
            return None
        x_val, y_val = sp.simplify(x_val), sp.simplify(y_val)
        root = sp.simplify(x_val + sp.I * y_val)

        z_tex = sp.latex(z)
        root_tex = fmt_complex(root)
        km_cj, en_cj = kp.complex_conj_eq_setup_explanation()

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_GIVEN,
                formal_latex=parsed.raw_latex,
                explanation_km="សរសេរសមីការចំនួនកុំផ្លិចដែលមានកុំផ្លិចឆ្លាស់។",
                explanation_en="State the given complex equation involving the conjugate.",
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_LET,
                formal_latex=rf"{z_tex} = x + yi \Rightarrow \overline{{{z_tex}}} = x - yi \quad (x, y \in \mathbb{{R}})",
                explanation_km=km_cj,
                explanation_en=en_cj,
            ),
            SolutionStep(
                step_number=3,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=rf"\left({sp.latex(re_part)}\right) + \left({sp.latex(im_part)}\right)i = 0",
                inline_note_km="ផ្ទឹមផ្នែកពិត និងផ្នែកនិម្មិត",
                inline_note_en="equating real and imaginary parts",
                explanation_km=km_cj,
                explanation_en=en_cj,
            ),
            SolutionStep(
                step_number=4,
                formal_khmer_prefix=kp.FORMAL_WE_GET,
                formal_latex=(
                    rf"\begin{{cases}} {sp.latex(re_part)} = 0 \\ {sp.latex(im_part)} = 0 \end{{cases}} "
                    rf"\Rightarrow \begin{{cases}} x = {sp.latex(x_val)} \\ y = {sp.latex(y_val)} \end{{cases}}"
                ),
                explanation_km="ដោះស្រាយប្រព័ន្ធសមីការដឺក្រេទី ១ តាម x និង y។",
                explanation_en="Solve the 2×2 real linear system for x and y.",
            ),
            SolutionStep(
                step_number=5,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=f"{z_tex} = {root_tex}",
                explanation_km="ជំនួសតម្លៃ x និង y ចូលក្នុង z = x + yi ដើម្បីទទួលបានចម្លើយ។",
                explanation_en="Substitute x and y back into z = x + yi to obtain the solution.",
            ),
        ]

        return ComplexDraft(
            steps=steps,
            kind="equation",
            final_expr=root,
            roots=[root],
            r_val=None,
            theta_val=None,
            final_answer_latex=f"{z_tex} = {root_tex}",
        )
