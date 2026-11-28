"""
MoEYS Grades 7–8 Number Theory Solver (Topic #23) — KhmerMath

Supports positive integers:
  1. Prime Factorization (`factor(n)` / `prime(n)`):
     Step-by-step division by smallest prime factors -> canonical power form
     (e.g., `360 = 2^3 × 3^2 × 5`), or identifies prime numbers (`ចំនួនបឋម`).
  2. GCD (`gcd(a, b[, c])` / `PGCD(...)` — `តួចែករួមធំបំផុត ត.រ.ធ`):
     Prime factorization of each integer -> common primes with lowest exponent -> product
     (notes coprime numbers when `GCD = 1`).
  3. LCM (`lcm(a, b[, c])` / `PPCM(...)` — `ពហុគុណរួមតូចបំផុត ព.រ.ត`):
     Prime factorization of each integer -> all primes with highest exponent -> product.
"""

from typing import Optional
import sympy as sp

from app.core.models import SolutionStep
from app.core.parser import ParsedNumberTheory
from app.solvers.base import NumberTheoryDraft
from app.templates import khmer_phrases as kp


def _format_prime_powers(factors: dict[int, int]) -> str:
    """Format `{2: 3, 3: 2, 5: 1}` as `2^{3} \\times 3^{2} \\times 5`."""
    if not factors:
        return "1"
    parts: list[str] = []
    for p in sorted(factors.keys()):
        e = factors[p]
        if e == 1:
            parts.append(str(p))
        else:
            parts.append(f"{p}^{{{e}}}")
    return r" \times ".join(parts)


def _division_chain_latex(n: int, factors: dict[int, int]) -> str:
    """
    Build a concise step-by-step division chain by smallest prime factors, e.g.:
    `360 = 2 \\times 180 = 2 \\times 2 \\times 90 = ...` (capped cleanly for readability).
    """
    primes_flat: list[int] = []
    for p in sorted(factors.keys()):
        primes_flat.extend([p] * factors[p])

    if len(primes_flat) <= 1:
        return str(n)

    # Show intermediate peel steps up to 5 divisions to keep mobile layout crisp
    chain: list[str] = [str(n)]
    rem = n
    shown_primes: list[str] = []
    for idx, p in enumerate(primes_flat[:-1]):
        rem //= p
        shown_primes.append(str(p))
        if idx < 4 or idx == len(primes_flat) - 2:
            prefix = r" \times ".join(shown_primes)
            chain.append(f"{prefix} \\times {rem}")
    return " = ".join(chain)


class NumberTheorySolver:
    """Builds MoEYS Grade 7–8 solutions for prime factorization, GCD, and LCM."""

    def try_solve(self, parsed: ParsedNumberTheory) -> Optional[NumberTheoryDraft]:
        if parsed.op == "prime_factor":
            return self._solve_prime_factor(parsed)
        if parsed.op == "gcd":
            return self._solve_gcd(parsed)
        if parsed.op == "lcm":
            return self._solve_lcm(parsed)
        return None

    def _solve_prime_factor(self, parsed: ParsedNumberTheory) -> NumberTheoryDraft:
        n = parsed.args[0]
        factors = {int(k): int(v) for k, v in sp.factorint(n).items()}

        if sp.isprime(n):
            km_p, en_p = kp.nt_prime_already_explanation(n)
            ans_tex = f"{n} \\; \\text{{(ជាចំនួនបឋម)}}"
            steps = [
                SolutionStep(
                    step_number=1,
                    formal_khmer_prefix=kp.FORMAL_PRIME_FACTOR,
                    formal_latex=f"{n} = 1 \\times {n} \\Rightarrow {ans_tex}",
                    explanation_km=km_p,
                    explanation_en=en_p,
                )
            ]
            return NumberTheoryDraft(
                steps=steps,
                op="prime_factor",
                args=parsed.args,
                result_value=n,
                prime_factors=factors,
                final_answer_latex=ans_tex,
            )

        km_div, en_div = kp.nt_prime_division_explanation()
        chain_tex = _division_chain_latex(n, factors)
        canon_tex = _format_prime_powers(factors)
        ans_tex = f"{n} = {canon_tex}"

        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_PRIME_FACTOR,
                formal_latex=chain_tex,
                explanation_km=km_div,
                explanation_en=en_div,
            ),
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_THEREFORE,
                formal_latex=ans_tex,
                explanation_km=km_div,
                explanation_en=en_div,
            ),
        ]
        return NumberTheoryDraft(
            steps=steps,
            op="prime_factor",
            args=parsed.args,
            result_value=n,
            prime_factors=factors,
            final_answer_latex=ans_tex,
        )

    def _solve_gcd(self, parsed: ParsedNumberTheory) -> NumberTheoryDraft:
        nums = parsed.args
        all_factors = [{int(k): int(v) for k, v in sp.factorint(n).items()} for n in nums]

        # Common primes across all numbers with minimum exponent
        common_primes = set(all_factors[0].keys())
        for f in all_factors[1:]:
            common_primes &= set(f.keys())

        gcd_factors: dict[int, int] = {}
        gcd_val = 1
        for p in sorted(common_primes):
            min_exp = min(f[p] for f in all_factors)
            gcd_factors[p] = min_exp
            gcd_val *= p**min_exp

        nums_csv = ",\\; ".join(str(n) for n in nums)
        km_div, en_div = kp.nt_prime_division_explanation()
        km_gcd, en_gcd = kp.nt_gcd_rule_explanation(is_coprime=(gcd_val == 1))

        # Step 1: Prime factorization of each integer
        fact_lines = [f"{n} = {_format_prime_powers(f)}" for n, f in zip(nums, all_factors)]
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_PRIME_FACTOR,
                formal_latex=",\\quad ".join(fact_lines),
                explanation_km=km_div,
                explanation_en=en_div,
            )
        ]

        # Step 2: Select common prime factors with lowest exponent
        if gcd_val == 1:
            step2_tex = f"\\gcd({nums_csv}) = 1 \\; \\text{{(ចំនួនបឋមនឹងគ្នា)}}"
            ans_tex = step2_tex
        else:
            prod_tex = _format_prime_powers(gcd_factors)
            if prod_tex == str(gcd_val):
                step2_tex = f"\\gcd({nums_csv}) = {gcd_val}"
            else:
                step2_tex = f"\\gcd({nums_csv}) = {prod_tex} = {gcd_val}"
            ans_tex = f"\\gcd({nums_csv}) = {gcd_val}"

        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_GCD_LABEL,
                formal_latex=step2_tex,
                explanation_km=km_gcd,
                explanation_en=en_gcd,
            )
        )

        return NumberTheoryDraft(
            steps=steps,
            op="gcd",
            args=nums,
            result_value=gcd_val,
            prime_factors=gcd_factors,
            final_answer_latex=ans_tex,
        )

    def _solve_lcm(self, parsed: ParsedNumberTheory) -> NumberTheoryDraft:
        nums = parsed.args
        all_factors = [{int(k): int(v) for k, v in sp.factorint(n).items()} for n in nums]

        # All primes appearing in any number with maximum exponent
        union_primes: set[int] = set()
        for f in all_factors:
            union_primes |= set(f.keys())

        lcm_factors: dict[int, int] = {}
        lcm_val = 1
        for p in sorted(union_primes):
            max_exp = max(f.get(p, 0) for f in all_factors)
            lcm_factors[p] = max_exp
            lcm_val *= p**max_exp

        nums_csv = ",\\; ".join(str(n) for n in nums)
        km_div, en_div = kp.nt_prime_division_explanation()
        km_lcm, en_lcm = kp.nt_lcm_rule_explanation()

        fact_lines = [f"{n} = {_format_prime_powers(f)}" for n, f in zip(nums, all_factors)]
        steps = [
            SolutionStep(
                step_number=1,
                formal_khmer_prefix=kp.FORMAL_PRIME_FACTOR,
                formal_latex=",\\quad ".join(fact_lines),
                explanation_km=km_div,
                explanation_en=en_div,
            )
        ]

        prod_tex = _format_prime_powers(lcm_factors)
        if prod_tex == str(lcm_val):
            step2_tex = f"\\operatorname{{lcm}}({nums_csv}) = {lcm_val}"
        else:
            step2_tex = f"\\operatorname{{lcm}}({nums_csv}) = {prod_tex} = {lcm_val}"
        ans_tex = f"\\operatorname{{lcm}}({nums_csv}) = {lcm_val}"

        steps.append(
            SolutionStep(
                step_number=2,
                formal_khmer_prefix=kp.FORMAL_LCM_LABEL,
                formal_latex=step2_tex,
                explanation_km=km_lcm,
                explanation_en=en_lcm,
            )
        )

        return NumberTheoryDraft(
            steps=steps,
            op="lcm",
            args=nums,
            result_value=lcm_val,
            prime_factors=lcm_factors,
            final_answer_latex=ans_tex,
        )
