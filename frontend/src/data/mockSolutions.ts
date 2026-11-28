import type { ExampleProblem, SolveResponse } from "@/types/solver";

/**
 * Three quick-try examples shown directly below the MathLive input box:
 *  1. 0/0 factoring limit (supported mock)
 *  2. Direct substitution limit (supported mock)
 *  3. Indefinite integral (unsupported mock — lets us test UnsupportedCard)
 */
export const QUICK_EXAMPLES: ExampleProblem[] = [
  {
    id: "limit-factoring",
    label: {
      km: "លីមីតរាង 0/0",
      en: "0/0 Factoring Limit",
    },
    badge: {
      km: "ដាក់ជាផលគុណកត្តា",
      en: "Factoring",
    },
    latex: "\\lim_{x\\to 2}\\frac{x^2-4}{x-2}",
  },
  {
    id: "limit-direct",
    label: {
      km: "លីមីតជំនួសផ្ទាល់",
      en: "Direct Substitution",
    },
    badge: {
      km: "ជំនួសផ្ទាល់",
      en: "Direct",
    },
    latex: "\\lim_{x\\to 3}(2x^2-5x+1)",
  },
  {
    id: "quadratic-delta",
    label: {
      km: "សមីការដឺក្រេទី ២ (Δ)",
      en: "Quadratic (Δ)",
    },
    badge: {
      km: "សមីការ",
      en: "Quadratic",
    },
    latex: "x^2-5x+6=0",
  },
  {
    id: "integral-basic",
    label: {
      km: "អាំងតេក្រាល (ថ្នាក់ទី ១២)",
      en: "Indefinite Integral",
    },
    badge: {
      km: "អាំងតេក្រាល",
      en: "Integral",
    },
    latex: "\\int x^2\\,dx",
  },
];

const SUPPORTED_TOPICS = [
  {
    km: "លីមីតដោយជំនួសផ្ទាល់ (Direct Substitution Limits)",
    en: "Direct Substitution Limits",
  },
  {
    km: "លីមីតរាងមិនកំណត់ 0/0 ដោយដាក់ជាផលគុណកត្តា (0/0 Factoring Limits)",
    en: "0/0 Indeterminate Limits via Factoring",
  },
];

/**
 * Normalize LaTeX whitespace and minor MathLive formatting differences
 * so mock matching works whether the user clicks an example chip or types it manually.
 */
function normalizeLatex(raw: string): string {
  return raw
    .replace(/\\left/g, "")
    .replace(/\\right/g, "")
    .replace(/\\,/g, "")
    .replace(/\s+/g, "")
    .replace(/\\to/g, "\\rightarrow")
    .trim();
}

const FACTORING_LIMIT_SOLUTION: SolveResponse = {
  status: "solved",
  topic: {
    km: "លីមីតនៃអនុគមន៍ — រាងមិនកំណត់ 0/0",
    en: "Limits — 0/0 Indeterminate Form",
  },
  problemLatex: "\\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2}",
  formalIntroKhmer: "គណនាលីមីត",
  steps: [
    {
      id: "fact-1",
      khmerLead: "តាង",
      latex: "L = \\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2}",
      khmerNote: "\\text{ (រាងមិនកំណត់ } \\frac{0}{0}\\text{)}",
      explanation: {
        title: {
          km: "ពិនិត្យរាងមិនកំណត់ 0/0",
          en: "Check for 0/0 Indeterminate Form",
        },
        body: {
          km: "ពេលជំនួស x = 2 ចូល ភាគយក 2² - 4 = 0 និងភាគបែង 2 - 2 = 0 ដូច្នេះយើងមិនអាចជំនួសផ្ទាល់បានទេ ត្រូវបំបាត់រាងមិនកំណត់ជាមុនសិន។",
          en: "Substituting x = 2 gives 0/0 (both numerator and denominator equal 0), so we cannot substitute directly—we must simplify first.",
        },
      },
    },
    {
      id: "fact-2",
      latex: "= \\lim_{x \\to 2} \\frac{(x - 2)(x + 2)}{x - 2}",
      explanation: {
        title: {
          km: "ដាក់ភាគយកជាផលគុណកត្តា",
          en: "Factor the Numerator",
        },
        body: {
          km: "ប្រើរូបមន្តផលសងការ៉េ a² - b² = (a - b)(a + b) លើ x² - 4 = x² - 2² = (x - 2)(x + 2)។",
          en: "Apply the difference of squares identity a² − b² = (a − b)(a + b) to rewrite x² − 4 as (x − 2)(x + 2).",
        },
      },
    },
    {
      id: "fact-3",
      latex: "= \\lim_{x \\to 2} (x + 2)",
      explanation: {
        title: {
          km: "សម្រួលកត្តារួម (x - 2)",
          en: "Cancel the Common Factor (x − 2)",
        },
        body: {
          km: "ដោយសារ x → 2 មានន័យថា x ≠ 2 ដូច្នេះ x - 2 ≠ 0 ហើយយើងអាចសម្រួល (x - 2) នៅភាគយក និងភាគបែងបាន។",
          en: "As x approaches 2, x ≠ 2, so (x − 2) is non-zero and can be safely canceled from numerator and denominator.",
        },
      },
    },
    {
      id: "fact-4",
      latex: "= 2 + 2 = 4",
      explanation: {
        title: {
          km: "ជំនួសតម្លៃ x = 2",
          en: "Substitute x = 2",
        },
        body: {
          km: "បន្ទាប់ពីបំបាត់រាងមិនកំណត់រួច ជំនួស x = 2 ចូលក្នុង (x + 2) ដើម្បីទទួលបានតម្លៃលីមីតស្មើ 4។",
          en: "Now that the discontinuity is removed, directly substitute x = 2 into (x + 2) to get 4.",
        },
      },
    },
  ],
  finalAnswerKhmerPrefix: "ដូចនេះ",
  finalAnswerLatex: "\\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2} = 4",
};

const DIRECT_LIMIT_SOLUTION: SolveResponse = {
  status: "solved",
  topic: {
    km: "លីមីតនៃអនុគមន៍ពហុធា — ជំនួសផ្ទាល់",
    en: "Polynomial Limit — Direct Substitution",
  },
  problemLatex: "\\lim_{x \\to 3} (2x^2 - 5x + 1)",
  formalIntroKhmer: "គណនាលីមីត",
  steps: [
    {
      id: "dir-1",
      khmerLead: "តាង",
      latex: "L = \\lim_{x \\to 3} (2x^2 - 5x + 1)",
      explanation: {
        title: {
          km: "សម្គាល់អនុគមន៍ពហុធា",
          en: "Identify a Continuous Polynomial",
        },
        body: {
          km: "អនុគមន៍ពហុធាជាប់ជានិច្ចលើ ℝ ដូច្នេះយើងអាចគណនាលីមីតដោយជំនួស x = 3 ផ្ទាល់តែម្ដង។",
          en: "Polynomial functions are continuous everywhere, so their limit is found directly by substituting x = 3.",
        },
      },
    },
    {
      id: "dir-2",
      latex: "= 2(3)^2 - 5(3) + 1",
      explanation: {
        title: {
          km: "ជំនួស x = 3 ចូលក្នុងកន្សោម",
          en: "Substitute x = 3",
        },
        body: {
          km: "ជំនួសរាល់អថេរ x ដោយលេខ 3 ដោយរក្សាវង់ក្រចកដើម្បីជៀសវាងកំហុសសញ្ញា និងស្វ័យគុណ។",
          en: "Replace every x with 3, using parentheses to keep powers and multiplication clear.",
        },
      },
    },
    {
      id: "dir-3",
      latex: "= 2(9) - 15 + 1",
      explanation: {
        title: {
          km: "គណនាស្វ័យគុណ និងផលគុណ",
          en: "Evaluate Exponent and Products",
        },
        body: {
          km: "គណនា 3² = 9 និង 5 × 3 = 15 តាមលំដាប់ប្រមាណវិធី។",
          en: "Follow order of operations: compute 3² = 9 first, then 5 × 3 = 15.",
        },
      },
    },
    {
      id: "dir-4",
      latex: "= 18 - 15 + 1 = 4",
      explanation: {
        title: {
          km: "បូក និងដកដើម្បីរកលទ្ធផល",
          en: "Combine Terms",
        },
        body: {
          km: "គណនា 2 × 9 = 18 បន្ទាប់មក 18 - 15 + 1 = 4។",
          en: "Multiply 2 × 9 = 18, then evaluate 18 − 15 + 1 = 4.",
        },
      },
    },
  ],
  finalAnswerKhmerPrefix: "ដូចនេះ",
  finalAnswerLatex: "\\lim_{x \\to 3} (2x^2 - 5x + 1) = 4",
};

/**
 * Phase 1 local mock solver.
 * Matches the supported mock examples and returns `status: "unsupported"`
 * for anything else (never guesses).
 */
export function solveMockProblem(rawLatex: string): SolveResponse {
  const normalized = normalizeLatex(rawLatex);

  if (
    normalized === normalizeLatex("\\lim_{x\\to 2}\\frac{x^2-4}{x-2}") ||
    normalized === normalizeLatex("\\lim_{x\\to 2}\\frac{x^{2}-4}{x-2}")
  ) {
    return FACTORING_LIMIT_SOLUTION;
  }

  if (
    normalized === normalizeLatex("\\lim_{x\\to 3}(2x^2-5x+1)") ||
    normalized === normalizeLatex("\\lim_{x\\to 3}(2x^{2}-5x+1)") ||
    normalized === normalizeLatex("\\lim_{x\\to 3}2x^2-5x+1")
  ) {
    return DIRECT_LIMIT_SOLUTION;
  }

  const isIntegral = normalized.includes("\\int");

  return {
    status: "unsupported",
    problemLatex: rawLatex,
    reason: isIntegral
      ? {
          km: "អាំងតេក្រាលមិនទាន់ត្រូវបានបញ្ចូលក្នុងដំណាក់កាលសាកល្បងនេះនៅឡើយទេ។",
          en: "Integrals are not enabled in this Phase 1 UI preview yet.",
        }
      : {
          km: "ដំណាក់កាលទី ១ នេះប្រើទិន្នន័យសាកល្បងសម្រាប់លំហាត់លីមីតគំរូតែប៉ុណ្ណោះ។ ម៉ាស៊ីនគណនា SymPy នឹងត្រូវភ្ជាប់នៅដំណាក់កាលបន្ទាប់។",
          en: "Phase 1 uses mock data for the sample limit problems only. The live SymPy solver will be connected in the next phase.",
        },
    supportedTopics: SUPPORTED_TOPICS,
  };
}
