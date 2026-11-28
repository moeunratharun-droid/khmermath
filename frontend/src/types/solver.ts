/**
 * Shared TypeScript types for KhmerMath (Phase 1 Mock + Future API Contract).
 *
 * Notice the strict separation between:
 *  - `formalLine`: What the student writes on a Cambodian exam paper (always Khmer + LaTeX).
 *  - `explanation`: Short "why" note hidden by default and revealed only on tap (bilingual).
 */

export type Language = "km" | "en";

export interface BilingualText {
  km: string;
  en: string;
}

export interface SolutionStep {
  id: string;
  /** Short Khmer exam phrase before the math expression (always stays in Khmer). */
  khmerLead?: string;
  /** LaTeX expression rendered by KaTeX on the formal solution line. */
  latex: string;
  /** Optional Khmer trailing note on the exam line, e.g. "(រាងមិនកំណត់ 0/0)". */
  khmerNote?: string;
  /** Short "why" explanation revealed only when the student taps this line. */
  explanation: {
    title: BilingualText;
    body: BilingualText;
  };
}

export interface SolvedResponse {
  status: "solved";
  topic: BilingualText;
  problemLatex: string;
  /** Header line written at the start of a formal Khmer exam solution. */
  formalIntroKhmer: string;
  steps: SolutionStep[];
  finalAnswerLatex: string;
  finalAnswerKhmerPrefix: string;
}

export interface UnsupportedResponse {
  status: "unsupported";
  problemLatex: string;
  reason: BilingualText;
  supportedTopics: BilingualText[];
}

export type SolveResponse = SolvedResponse | UnsupportedResponse;

export interface ExampleProblem {
  id: string;
  label: BilingualText;
  badge: BilingualText;
  latex: string;
}
