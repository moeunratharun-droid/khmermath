# KhmerMath — Spoken Speaker Notes (11-Slide Stage 1 HTML Preview)

- **Palette Rationale (EdTech / MoEYS Math):** Deep Petrol Teal (`#0F3A47`) + Soft Cerulean (`#2F809E`) + Mint-to-Teal-to-Steel progression (`#2E8B78` → `#1F4B6E`) keeps the slides calm, readable on projectors, and specific to an academic math tool.
- **Auto-Scaled Slide Count:** 11 slides — expanded cleanly so `router.py` (Slide 7) and `verifier.py` (Slide 9) each get their own uncrowded code walkthrough, separated by the live UI demo (Slide 8) with zero consecutive layout repeats.
- **Deck File:** `presentation/khmermath-aupp-slides.html`
- **Controls:** Click / `ArrowRight` / `Space` to step through animations & slides; `ArrowLeft` to go back; `R` to replay the current slide; `A` to toggle Show All; `N` for live notes; `F` for fullscreen.
- **Stage 2 Status:** Waiting for your feedback/approval on this 11-slide HTML deck before updating `KhmerMath-Presentation.pptx`.

---

## Slide 1 — SymPy-Verified MoEYS Math Solver *(Cover — 2 Clicks)*
- **On entry:** Hey everyone—I built KhmerMath, a mobile-first math solver made for Cambodian students studying the Grades 7 to 12 MoEYS curriculum.
- **Click 1 (subtitle):** Instead of guessing answers with an LLM, it checks every single exam step using SymPy before showing anything on screen.
- **Click 2 (metadata):** All 438 automated tests are passing right now, and the code is live on GitHub.

---

## Slide 2 — What We'll Cover *(2-Column Roadmap + Right Hex — 2 Clicks)*
- **On entry:** Here's what I'll walk through in the next few minutes.
- **Click 1 (left column `01–04`):** First, why Cambodian students run into trouble with existing math apps, the five rules I set for v1, how a request moves from Next.js to FastAPI, and our 12 MoEYS solver modules.
- **Click 2 (right column `05–08` + hex):** Then we'll look at real code in `router.py`, walk through the UI demo, check how `verifier.py` catches bad steps, and finish with our 438-test suite and next roadmap.

---

## Slide 3 — Problem & Scope *(Diagonal Dark-Anchor Split — 3 Clicks)*
- **On entry:** When Cambodian high schoolers study for BacII, two things usually break down with current math apps.
- **Click 1 (hex + first banner):** Foreign apps don't write solutions in MoEYS Khmer exam style—they mix casual hints right into the steps, so students don't know what to actually write on paper.
- **Click 2 (second banner):** Meanwhile, general AI chatbots flip signs inside radicals or forget log domain conditions like `u(x) > 0`, and they never warn you.
- **Click 3 (scope banner):** So for Version 1, I kept scope tight: 12 verified symbolic domains with instant keypad entry—no login screens, no camera OCR, and no geometry drawings yet.

---

## Slide 4 — Five Rules We Built Around *(`01`–`05` Slot Pop-Up Columns — 5 Clicks)*
- **On entry:** We wrote five strict rules into `AGENTS.md` before writing solver code, so the app wouldn't drift.
- **Click 1 (`01` Direct Entry):** Open straight into the MathLive input and 60-key keypad—no login screen or grade menu blocking the student.
- **Click 2 (`02` 13-Tier Router):** Route inputs through a 13-tier priority list so differential equations and complex `i` never collide with regular algebra.
- **Click 3 (`03` 12 Solvers):** Every MoEYS topic plugs into the same `BaseSolver` interface so we can add lessons one by one.
- **Click 4 (`04` Never Guess):** If SymPy can't verify a step or answer, return `status: "unsupported"`.
- **Click 5 (`05` Exam Split UX):** Keep formal Khmer exam steps separate from tap-to-reveal Khmer or English explanations.

---

## Slide 5 — How a Request Moves *(3-Column Arrow Cards — 4 Clicks)*
- **On entry:** Here's what happens behind the scenes when a student taps Solve.
- **Click 1 (`01 • INPUT`):** On the frontend, Next.js 16 and MathLive capture the visual equation—plus we added a static SVG unit circle drawer for trig values—and serialize clean LaTeX.
- **Click 2 (wipe arrow + `02 • PROCESS`):** That JSON hits FastAPI. Pydantic checks the payload, `MathRouter` picks the matching `BaseSolver`, and `verifier.py` re-checks every step in SymPy.
- **Click 3 (wipe arrow + `03 • OUTPUT`):** Finally, KaTeX renders the formal Khmer exam lines with hidden KM/EN why-notes, or shows a clean `unsupported` card if verification fails.
- **Click 4 (API bar):** Both `/health` and `POST /api/solve` are wired for Vercel cloud deployment.

---

## Slide 6 — 12 MoEYS Solver Modules *(Central `01`–`06` Loop — 6 Clicks)*
- **On entry:** Inside `backend/app/solvers/`, we have 12 separate modules grouped into six math areas.
- **Click 1 (`01` Limits):** Handles all 8 Grade 11 and 12 forms, including `0/0` conjugate radicals and Euler `1^∞`.
- **Click 2 (`02` Derivatives & Integrals):** Covers 1st and 2nd order rules, u-substitution, integration by parts, and definite bounds.
- **Click 3 (`03` Differential Equations):** Solves 1st-order and 2nd-order constant-coefficient ODEs.
- **Click 4 (`04` Exp, Log & Complex):** Handles base flips, domain checks, and De Moivre powers.
- **Click 5 (`05` Equations & Inequalities):** Covers quadratics with `Δ` and `Δ'`, biquadratics, 2×2 systems, and intervals.
- **Click 6 (`06` Polynomials, GCD & PEMDAS):** Rounds out Grades 7 to 10 with factoring, prime powers, GCD/LCM, and exact fractions.

---

## Slide 7 — Priority Dispatch in `router.py` *(Code Walkthrough 1 — 3 Clicks)*
- **On entry:** Let's look at the first piece of core code: `backend/app/core/router.py`.
- **Click 1 (lines `4–5` + card 1):** Lines 4 and 5 walk through our registered solvers in strict order. Because we strip LaTeX commands before checking, things like `\sin` or `\lim` don't accidentally match the complex unit `i`, and ODEs get caught before regular algebra.
- **Click 2 (line `6` + card 2):** Once a solver claims the expression, line 6 calls `solver.solve()`, which runs its own SymPy verification gate.
- **Click 3 (lines `7–11` + card 3):** If nothing matches—or if input is broken—lines 7 through 11 return a clean `unsupported` JSON payload instead of crashing.

---

## Slide 8 — Mobile UI & Demo Flow *(UI Frame + `Step 1`–`4` Capsules — 4 Clicks)*
- **On entry:** On the left is how KhmerMath looks on a phone screen; on the right is the exact 4-step demo I'll run live.
- **Click 1 (`STEP 1`):** First, I'll type a Grade 12 exponential—`e^{2x} - 3e^x + 2 = 0`—using our MathLive keypad. The equals key strictly types `=` instead of accidentally submitting.
- **Click 2 (`STEP 2`):** Next, hitting the Solve button sends `POST /api/solve` to FastAPI, where SymPy proves both real roots.
- **Click 3 (`STEP 3`):** Then we read the formal Khmer steps—notice the tinted hint box only opens when you tap a line, and you can flip explanations between Khmer and English.
- **Click 4 (`STEP 4`):** Finally, I'll submit an improper integral with a pole to show our `unsupported` card working live.

---

## Slide 9 — SymPy Proof Gate in `verifier.py` *(Code Walkthrough 2 — 3 Clicks)*
- **On entry:** Now let's look at the second key file: `backend/app/core/verifier.py`. This is how we actually enforce the Never-Guess rule in code.
- **Click 1 (lines `2–4` + card 1):** Lines 2 to 4 ask SymPy to compute the limit on its own, completely ignoring our solver's work. If SymPy returns `None` or `NaN`, we stop immediately.
- **Click 2 (lines `5–6` + card 2):** Lines 5 and 6 compare our solver's final answer against SymPy's ground truth.
- **Click 3 (lines `7–10` + card 3):** And lines 7 to 10 loop through every intermediate step—if even one algebraic simplification breaks equivalence, the whole draft is rejected and turns into `status: "unsupported"`.

---

## Slide 10 — QA Results & Trade-Offs *(Hexagon Edge-Tabs + Right Metric Hex — 4 Clicks)*
- **On entry:** To make sure the math holds up under edge cases, we backed every module with automated tests.
- **Click 1 (tab 1):** Right now all 438 `pytest` cases pass with zero warnings in 6.31 seconds—that's roughly 14 milliseconds per verified solve.
- **Click 2 (tab 2):** We also wrote tampering tests that deliberately inject wrong signs, dropped domains, and interior poles to prove `verifier.py` blocks them.
- **Click 3 (tab 3):** Going with SymPy instead of wrapping an LLM API was an intentional trade-off: we write more parser code up front, but we get zero token cost, deterministic math, and exact Khmer wording in `khmer_phrases.py`.
- **Click 4 (right hex):** On the frontend, ESLint, TypeScript, and `next build` all pass with zero errors.

---

## Slide 11 — Built for Cambodian Students & Exams *(Closing — 2 Clicks)*
- **On entry:** That's KhmerMath—exam-formatted Khmer math steps backed by SymPy proofs at zero token cost.
- **Click 1 (left card):** Next up on my roadmap are matrices and determinants, arithmetic and geometric sequences, trig equations, and conic sections—all plugging into the same `BaseSolver` pattern.
- **Click 2 (right card):** Everything is pushed on GitHub, and I'm ready for questions or a live test on any Grade 7 to 12 problem.
