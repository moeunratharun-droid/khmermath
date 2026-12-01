# KhmerMath — Repository Inventory & Next-Module Checklist

> Verified against `backend/` and `frontend/` (**13 router classifiers across 12 solver modules**, **438 passing `pytest` tests**).

---

## 1. Active Backend Router & Solver Modules (`POST /api/solve`)

Wired in `backend/app/core/router.py` in exact priority order:

- [x] **1. Limits** (`domain: "limits"`) — `backend/app/solvers/limits/` (`classifier.py`, `direct_sub.py`, `poly_factor.py`, `radical_conj.py`, `infinity_rat.py`, `infinity_rad.py`, `one_sided.py`, `trig_limits.py`, `exp_log_limits.py`, `advanced_limits.py`)
- [x] **2. Integrals** (`domain: "integrals"`) — `backend/app/solvers/integrals/` (`classifier.py`, `basic_integrals.py`, `substitution.py`, `by_parts.py`, `definite.py`)
- [x] **3. Differential Equations** (`domain: "diff_eq"`) — `backend/app/solvers/diff_eq/` (`classifier.py`, `ode_solver.py`)
- [x] **4. Derivatives** (`domain: "derivatives"`) — `backend/app/solvers/derivatives/` (`classifier.py`, `rules.py`)
- [x] **5. Complex Numbers** (`domain: "complex_nums"`) — `backend/app/solvers/complex_nums/` (`classifier.py`, `complex_solver.py`)
- [x] **6. Exponentials** (`domain: "exponentials"`) — `backend/app/solvers/exponentials/` (`classifier.py`, `exp_solver.py`)
- [x] **7. Logarithms** (`domain: "logarithms"`) — `backend/app/solvers/logarithms/` (`classifier.py`, `log_solver.py`)
- [x] **8. Inequalities** (`domain: "inequalities"`) — `backend/app/solvers/inequalities/` (`classifier.py`, `inequality_solver.py`)
- [x] **9. Systems of Equations (2×2)** (`domain: "equations"`) — `backend/app/solvers/equations/systems.py`
- [x] **10. Single Equations** (`domain: "equations"`) — `backend/app/solvers/equations/` (`classifier.py`, `rational_eq.py`, `linear.py`, `quadratic.py`, `biquadratic.py`)
- [x] **11. Number Theory (GCD / LCM / Primes)** (`domain: "number_theory"`) — `backend/app/solvers/number_theory/` (`classifier.py`, `nt_solver.py`)
- [x] **12. Polynomials** (`domain: "polynomials"`) — `backend/app/solvers/polynomials/` (`classifier.py`, `poly_solver.py`)
- [x] **13. Arithmetic** (`domain: "arithmetic"`) — `backend/app/solvers/arithmetic/evaluator.py`

> **Frontend `SUPPORTED_TOPICS` (`frontend/src/lib/api.ts`):** Synced with all **19** entries (8 Limit categories + Derivatives, Integrals, Exponentials, Logarithms, Complex Numbers, ODEs, Inequalities, Equations/Systems, Polynomials, GCD/LCM/Primes, and Basic Arithmetic).

---

## 2. Implemented Sub-Types per Module

- **Limits:**
  - [x] Direct substitution
  - [x] `0/0` polynomial factoring (`Δ`, `a² - b²`, `a³ ± b³`) & square/cube-root conjugates
  - [x] `∞/∞` rational polynomials & `∞ ± ∞` / `∞/∞` radical limits at `±∞` (with `√(x²) = |x|` sign handling)
  - [x] One-sided `c/0± → ±∞` & two-sided `c/0` (constant-sign `±∞` vs. DNE)
  - [x] Trig limits (at `0` & via `t = x - a` shift)
  - [x] Exp/Log (`(e^u - 1)/u`, `ln(1+u)/u`, comparative growth at `∞` / `0+`, `∞ - ∞` & `∞/∞` factoring), Euler `1^∞`, and `0 · ∞` forms
- **Integrals:**
  - [x] Indefinite basic primitives (power, `1/x → ln|x|`, radicals, trig, `e^x`, `a^x`)
  - [x] `u`-substitution (linear `ax + b` & `u' · f(u)`)
  - [x] Integration by parts (`∫ P(x)e^{ax}`, `∫ P(x)sin/cos(ax)`, `∫ P(x)ln(ax)`)
  - [x] Definite integrals via Newton-Leibniz `[F(x)]_a^b` (auto-rejects improper/pole integrals)
- **Differential Equations:**
  - [x] 1st-order linear homogeneous (`ay' + by = 0`) & constant RHS (`y' + ay = b`)
  - [x] 2nd-order homogeneous constant coefficients (`ay'' + by' + cy = 0`, `Δ/Δ' > 0, = 0, < 0`)
- **Derivatives:**
  - [x] 1st & 2nd derivatives (`\frac{d}{dx}`, `\frac{d^2}{dx^2}`, `'`, `''`)
  - [x] Constant, power, sum/diff, product, quotient, chain, `√u`, `ⁿ√u`, trig (`sin`, `cos`, `tan`, `cot`), exp (`e^u`, `a^u`), log (`ln u`, `ln|u|`, `log_a u`)
- **Complex Numbers:**
  - [x] Algebraic form `a + bi` (add, sub, mul with `i² = -1`, conjugate division), `i^n` (`n mod 4`), De Moivre `(a + bi)^n` for special angles
  - [x] Modulus `|a + bi|`, Argument `\arg(a + bi)`, Trig/Polar form `trig(...)` / `polar(...)`
  - [x] Linear & quadratic equations in `z` over `ℂ` (with `Δ = (i√|Δ|)²`)
- **Exponentials:**
  - [x] Same-base & direct equations (`a^u = a^v`, `a^u = b`, `b ≤ 0 ⇒ ∅`), quadratic-in-`e^x`/`a^x` (`t > 0`)
  - [x] Inequalities with base monotonicity (`a > 1` preserve, `0 < a < 1` flip)
- **Logarithms:**
  - [x] Numeric simplification (`log_2(8) + log_2(4)`, `ln(e³) - ln(e)`, `log_{1/2}(8)`)
  - [x] Basic, equal-base, product/quotient, and quadratic-in-`ln x`/`log_a x` equations (with `u(x) > 0` check)
  - [x] Inequalities (monotonicity + strict domain intersection)
- **Inequalities:**
  - [x] Linear (with negative-divisor flip), Quadratic (`Δ > 0, = 0, < 0`), Rational `P(x)/Q(x)` (pole exclusion) → interval notation
- **Equations & Systems:**
  - [x] Linear (parentheses, numeric fractions, `0x = 0` / `0x = c`), Fractional/Rational (`Q(x) ≠ 0`, rejects extraneous roots)
  - [x] Quadratic (incomplete, `a ± b + c = 0`, `Δ'`, `Δ`, complex roots in `ℂ`) & Biquadratic (`ax⁴ + bx² + c = 0`)
  - [x] 2×2 Linear Systems (`,`, `;`, `\begin{cases}...\end{cases}` via Elimination or Substitution, parallel/coincident cases)
- **Number Theory:**
  - [x] Prime factorization (`factor(n)`, `prime(n)`), GCD (`gcd`, `\gcd`, `PGCD`, 2–3 ints), LCM (`lcm`, `PPCM`, 2–3 ints)
- **Polynomials:**
  - [x] Auto-detect Expand & Simplify (MoEYS identities), Factor (GCF, identities, quadratics, irreducible over `ℚ`), and Rational fraction simplification (`Q(x) ≠ 0`)
- **Arithmetic:**
  - [x] Exact PEMDAS (`+`, `-`, `×`, `÷`, decimals, fractions, powers, `√`, trailing `=`, division-by-zero handling)

---

## 3. Frontend Keypad Symbol Audit (`frontend/src/components/MathInputPad.tsx`)

### Already Present (`123`, `f(x)`, `lim / ∫`)
- **Complex Numbers:** `i`, `z`, `|□|`
- **Definite Integrals:** `\int □ dx`, `\int_□^□ □ dx`, `dx`, `\pi`
- **Differential Equations:** `y'`, `y''`, `y`, `x`, `e^□`
- **Systems & Algebra:** `\begin{cases} □ \\ □ \end{cases}`, `,`, `=`, `<`, `>`, `\le`, `\ge`, `\gcd`, `\text{lcm}`, `\ln`, `\log_□`, `\sqrt{□}`

### Missing Keypad Symbols (for Existing & Upcoming Grade 12 Modules)
- [ ] **Complex Numbers extras:** `\arg(□)` button, `trig(` / `polar(` quick button, conjugate `\bar{z}`
- [ ] **Roots & Trig extras:** `n`-th root `\sqrt[□]{□}` (cube root `∛x`), `\cot(□)`, bare `\log(□)`
- [ ] **Number Theory extra:** `factor(` / `prime(` quick button
- [ ] **Upcoming MoEYS Roadmap modules:**
  - Permutations & Combinations: `n!`, `P(n,k)` / `A_n^k`, `C_n^k` / `\binom{n}{k}`
  - Matrices & Determinants: `\begin{pmatrix}...\end{pmatrix}`, `\det`, `\begin{vmatrix}...\end{vmatrix}`
  - Sequences & Series: `u_n`, `a_n`, `\sum_{n=1}^{□}`
  - Trigonometry Equations: `\arcsin`, `\arccos`, `k\pi`

---

## 4. Remaining Unbuilt Core MoEYS Topics (from `PLAN.md`)

- [ ] **Permutations & Combinations** (`ចម្លាស់-បន្សំ`)
- [ ] **Matrices** (`ម៉ាទ្រីស`) & **Determinants** (`ដេទែមីណង់`)
- [ ] **Sequences** (`ស្វ៊ីត` — Arithmetic & Geometric)
- [ ] **Trigonometry** (`សមីការ និងអត្តសញ្ញាណត្រីកោណមាត្រ`)
- [ ] **Functions** (`សិក្សាអនុគមន៍` — domain, parity, asymptotes, extrema)
- [ ] **Future Template Solvers:** Conic Sections (Parabola, Ellipse, Hyperbola), Perimeter/Area/Volume, Probability & Statistics
