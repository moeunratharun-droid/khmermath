# KhmerMath — MoEYS BacII Official Exam Key (`អត្រាកំណែ`) Style Guide

Use this style guide for **all existing 15 solver modules** and **all future modules (Batch 5+, Function Study, Conics, Matrices, Probability)** so every solution reads like an official Cambodian MoEYS exam scoring key (`អត្រាកំណែ`) instead of a verbose chatbot.

---

## 1. Core Principle — Strict Separation
- **Visible Exam Line (`formal_khmer_prefix` / `connector_km` + `formal_latex` + optional `inline_note_km`):**
  - Short 1–2 word official Khmer connector in the left margin (or aligned continuation with `is_continuation = True`).
  - Clean, continuous KaTeX math (`=`, `\Rightarrow`, `\iff`, `\left[ F(x) \right]_a^b`, `r\left[\cos(\theta) + i\sin(\theta)\right]`).
  - Optional short inline justification (`inline_note_km` / `inline_note_en`, e.g., `ព្រោះ e^x > 0` or `ព្រោះ -1 \le \sin x \le 1`).
- **Hidden Tap-to-Reveal Explanation (`explanation_km`, `explanation_en`):**
  - Full pedagogical "why" reasoning stays strictly inside the collapsible toggle (`ពន្យល់`) revealed only when a student taps that line.

---

## 2. Official MoEYS Connector Dictionary (`backend/app/templates/khmer_phrases.py`)

| Khmer (`connector_km`) | English (`connector_en`) | Exam Usage |
| :--- | :--- | :--- |
| `គេមាន` / `យើងមាន` | Given / We have | Opening statement of the problem or known identity |
| `លក្ខខណ្ឌ` | Domain | Domain / positivity / natural-number condition (`n \in \mathbb{N}`, `u(x) > 0`) |
| `តាង` | Let | Substitution (`តាង t = e^x`, `តាង u = ... \Rightarrow du = ...`) |
| `តាមរូបមន្ត` | By formula | Stating an official formula (`A_n^k`, `C_n^k`, `u_n`, `S_n`, derivative rule) |
| `ដោយ` | Since | Stating a justifying condition (`ដោយ \Delta > 0`, `ដោយ a > 1`) |
| `គេបាន` / `យើងបាន` | We get | Starting the main algebraic/calculus derivation |
| `តែ` | Where / However | Substituting an intermediate result or noting a boundary |
| `ហើយ` / `និង` | And | Connecting parallel conditions or roots |
| `នោះ` / `នាំឱ្យ` | Therefore / Implies | Logical implication (`\Rightarrow`) |
| `ព្រោះ` | Because | Short inline justification (`ព្រោះ e^{rx} > 0`) |
| `តាម (1):` / `តាម (2):` | From (1): / From (2): | Back-substitution in numbered systems of equations |
| `ដូចនេះ` / `ដូច្នេះ` | Therefore | Final boxed conclusion repeating the clean result |

---

## 3. Domain-Specific `អត្រាកំណែ` Rules
1. **Limits (`limits/`):**
   - Do NOT force `តាង L = ...` unless genuinely helpful.
   - Show indeterminate form right after the limit expression: `(មានរាងមិនកំណត់ \frac{0}{0})`, `(មានរាងមិនកំណត់ \frac{\infty}{\infty})`, `(មានរាងមិនកំណត់ \infty - \infty)`, `(មានរាងមិនកំណត់ 1^{\infty})`, `(មានរាងមិនកំណត់ 0 \cdot \infty)`.
   - Begin calculation with `គេបាន`, continue with aligned `=` lines (`is_continuation=True`), and conclude with `ដូចនេះ` + full `\lim_{...} ... = <value>`.
2. **Integrals (`integrals/`):**
   - Start with `គេបាន` (`I = \int ...`), continue with aligned `=` lines (`is_continuation=True`), and write definite Newton-Leibniz evaluation with square brackets `\left[ F(x) \right]_a^b`.
   - Keep substitution and by-parts setup compact (`តាង u = ... \Rightarrow du = ...`).
   - Conclude with `ដូចនេះ` + full integral or `I = <value>`.
3. **Complex Numbers (`complex_nums/`):**
   - Factor out modulus `r` cleanly and write Cambodian square-bracket trigonometric form: `r\left[\cos(\theta) + i\sin(\theta)\right]`.
   - Use `នោះ` for De Moivre powers: `r^n\left[\cos(n\theta) + i\sin(n\theta)\right]`.
   - Conclude with `ដូចនេះ`.
4. **Equations, 2×2 Systems & ODEs (`equations/`, `diff_eq/`):**
   - Flow concisely: `គេមាន` → `គេបាន` → vertical `\Rightarrow` chains (`is_continuation=True`).
   - Use short inline `ព្រោះ ...` notes for discriminant/positivity checks (`ព្រោះ e^{rx} > 0`, `ព្រោះ \Delta > 0`).
   - Number 2×2 systems `(1)` and `(2)` inside `\begin{cases}...\end{cases}` and back-substitute with `តាម (1):`.
5. **Combinatorics, Trig Equations & Sequences (`combinatorics/`, `trig_eq/`, `sequences/`):**
   - **Combinatorics:** `តាមរូបមន្ត` / `លក្ខខណ្ឌ` / `គេបាន` + `យក` / `មិនយក` for roots → `ដូចនេះ`.
   - **Trig Equations:** `គេមាន` → `គេបាន` → `\Rightarrow` branches (`k \in \mathbb{Z}`), inline `ព្រោះ -1 \le \sin x \le 1` for empty set → `ដូចនេះ`.
   - **Sequences & Sums:** `តាមរូបមន្ត` → `គេបាន` → aligned `=` lines (`is_continuation=True`) → `ដូចនេះ`.
6. **Derivatives, Exponentials, Logarithms, Inequalities, Polynomials, Number Theory & Arithmetic:**
   - Replace long prose step labels with official 1–2 word connectors (`គេមាន`, `លក្ខខណ្ឌ`, `តាមរូបមន្ត`, `គេបាន`, `ដោយ`, `នោះ`, `ដូចនេះ`) and aligned continuation lines.

---

## 4. `SolutionStep` Backwards-Compatible Schema
```python
class SolutionStep(BaseModel):
    step_number: int
    formal_latex: str
    formal_khmer_prefix: str = ""
    connector_km: Optional[str] = None
    connector_en: Optional[str] = None
    inline_note_km: Optional[str] = None
    inline_note_en: Optional[str] = None
    is_continuation: bool = False
    explanation_km: str
    explanation_en: str
```

- When `connector_km` is omitted, `SolutionStep` automatically mirrors `formal_khmer_prefix` and populates `connector_en` from `MOEYS_CONNECTORS`.
- Always preserve `formal_khmer_prefix` in Khmer so the formal exam output stays authentic even when the UI toggles to `EN`.
