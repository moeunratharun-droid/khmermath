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
  /** Official MoEYS Khmer left-margin connector (e.g. គេមាន, គេបាន, នោះ, ដូចនេះ). */
  connectorKm?: string;
  /** Concise English equivalent of connectorKm for EN UI mode. */
  connectorEn?: string;
  /** Optional short inline Khmer justification (e.g. ព្រោះ e^x > 0). */
  inlineNoteKm?: string;
  /** Optional short inline English justification for EN UI mode. */
  inlineNoteEn?: string;
  /** True when this line continues an aligned `=` or `⇒` chain without a new margin connector. */
  isContinuation?: boolean;
  /** LaTeX expression rendered by KaTeX on the formal solution line. */
  latex: string;
  /** Optional Khmer trailing note on the exam line, e.g. "(មានរាងមិនកំណត់ 0/0)". */
  khmerNote?: string;
  /** Short "why" explanation revealed only when the student taps this line. */
  explanation: {
    title: BilingualText;
    body: BilingualText;
  };
}

export interface SolveAction {
  id: string;
  labelKm: string;
  labelEn: string;
  isActive: boolean;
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
  availableActions?: SolveAction[];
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
