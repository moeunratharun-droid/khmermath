# Project Rules — KhmerMath

You are helping a Software Development student build **KhmerMath**, a mobile-first math solver website for the Cambodian MoEYS curriculum (inspired by Photomath's direct-entry flow).

## Core Product Rules
1. **Direct Entry:** No login screen, no grade selector, and no lesson menus. The home screen opens straight to the math input box and on-screen keyboard.
2. **Strict Separation:** Keep the **Formal Exam Solution** (what the student writes on an exam paper in Khmer) completely separate from **Step Explanations** (short "why" notes revealed only when the student taps a step).
3. **Never Guess:** Every step and final answer must be verified mathematically via SymPy before returning. If a problem type is unsupported or fails verification, return `status: "unsupported"` cleanly.
4. **No Invented MoEYS Rules:** Do not invent official Cambodian exam rules or unconfirmed Khmer math terminology. Isolate all Khmer phrasing in `backend/app/templates/khmer_phrases.py` and mark unverified terms with `# TODO: Needs MoEYS verification`.
5. **Extensible Architecture:** Design the backend router and solver interface (`BaseSolver`) so every MoEYS math lesson (Limits, Algebra, Equations, Trig, Derivatives, Integrals, Complex Numbers) plugs in cleanly one by one.

## UI & Code Standards
- **Theme:** Crisp white background (`#FFFFFF` / `#F8FAFC`) with royal blue (`#1D4ED8`) typography, borders, and primary buttons. Mobile-first (`360px` to `430px` primary viewport, centered cleanly on desktop).
- **Bilingual Toggle (`ខ្មែរ | EN`):** Translates UI labels and tap-to-reveal explanations, while keeping the Formal Exam Solution in Khmer.
- **Clarity:** Write clean, well-commented TypeScript and Python code that a student can easily read and learn from.

## Auto-Handoff Rule (Run After Every Completed Task)

At the end of EVERY coding, debugging, or audit task (right before your final reply):
1. Overwrite `HANDOFF.md` in the repo root with a concise, factual summary (max ~60 lines) using this exact structure:
   - **Updated:** current date & time
   - **Git Status:** latest commit hash + message (`git log -1 --oneline`), branch sync status (`git status -sb`)
   - **Completed This Run:** 3–6 bullets of what changed and key file paths touched
   - **Test & Build Status:** exact `pytest` pass/fail count and `npx tsc --noEmit` result
   - **Sample Outputs / Notes:** brief verification snippets (if requested) or any warnings/blockers
   - **Next Step:** the exact next logical task
2. Copy `HANDOFF.md` to `G:\My Drive\KhmerMath-Sync\KHMERMATH_HANDOFF.txt` (creating the `KhmerMath-Sync` folder if missing). If `G:\My Drive` is not mounted, warn the user in your reply.
3. **Security Rule:** NEVER write `.env` contents, `GEMINI_API_KEY`, tokens, or secrets into `HANDOFF.md` or the Drive copy.