import type {
  BilingualText,
  SolveAction,
  SolveResponse,
  SolutionStep,
} from "@/types/solver";
import type {
  ComplexScanApiResult,
  ComplexScanResponse,
  ComplexSolveApiResult,
  ComplexSolveRequest,
  ComplexSolveResponse,
} from "@/types/complex";
import type {
  FunctionDef,
  FunctionStudyOcrConfidence,
  FunctionStudyOcrResponse,
  FunctionStudyRequest,
  FunctionStudyResponse,
  StudyHint,
  StudyTaskInput,
} from "@/types/functionStudy";
import { prepareFunctionStudyImage } from "@/lib/imagePrep";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Raw JSON schema returned by FastAPI `POST /api/solve`. */
interface ApiSolutionStep {
  step_number: number;
  formal_latex: string;
  formal_khmer_prefix: string;
  connector_km?: string | null;
  connector_en?: string | null;
  inline_note_km?: string | null;
  inline_note_en?: string | null;
  is_continuation?: boolean;
  explanation_km: string;
  explanation_en: string;
}

interface ApiSolveAction {
  id: string;
  label_km: string;
  label_en: string;
  is_active: boolean;
}

interface ApiSolveResponse {
  status: "solved" | "unsupported";
  domain: string;
  problem_latex: string;
  steps: ApiSolutionStep[];
  final_answer_latex: string | null;
  available_actions?: ApiSolveAction[];
  unsupported_reason_km: string | null;
  unsupported_reason_en: string | null;
}

const SUPPORTED_TOPICS: BilingualText[] = [
  {
    km: "១. លីមីតជំនួសផ្ទាល់ (Direct Substitution)",
    en: "1. Direct Substitution Limits",
  },
  {
    km: "២. លីមីតរាង 0/0 ដោយដាក់ជាផលគុណកត្តា (0/0 Factoring)",
    en: "2. 0/0 Polynomial Factoring Limits",
  },
  {
    km: "៣. លីមីតរាង 0/0 ដោយគុណកន្សោមឆ្លាស់ឫសការ៉េ និងឫសគីប",
    en: "3. 0/0 Square-Root & Cube-Root Conjugates",
  },
  {
    km: "៤. លីមីតប្រភាគពហុធាត្រង់ ±∞ រាង ∞/∞",
    en: "4. ∞/∞ Rational Limits at ±∞",
  },
  {
    km: "៥. លីមីតមានឫសត្រង់ ±∞ រាង ∞ - ∞ និង ∞/∞ (BacII)",
    en: "5. Radical Limits at ±∞ (∞ − ∞ & ∞/∞, |x| = ±x)",
  },
  {
    km: "៦. លីមីតម្ខាងត្រង់ a⁺ / a⁻ រាង c/0 (→ ±∞)",
    en: "6. One-Sided Infinite Limits (c/0± → ±∞)",
  },
  {
    km: "៧. លីមីតត្រីកោណមាត្រ (ត្រង់ 0 និងប្ដូរអថេរ t = x - a)",
    en: "7. Trigonometric Limits (at 0 & via t = x − a)",
  },
  {
    km: "៨. លីមីតអ៊ិចស្ប៉ូណង់ស្យែល, លោការីត, អឺលែរ 1^∞, 0·∞ និងលីមីតពីរខាង c/0",
    en: "8. Exp/Log, Euler 1^∞, 0·∞ & Two-Sided c/0 Limits",
  },
  {
    km: "ដេរីវេលំដាប់ទី ១ និងទី ២ (ផលគុណ, ផលចែក, បណ្តាក់, cot, logₐ, ⁿ√u, ln|u|)",
    en: "1st & 2nd Derivatives (Power, Product, Quotient, Chain, Trig, Exp & Log)",
  },
  {
    km: "អាំងតេក្រាលមិនកំណត់ និងកំណត់ (គោល, ប្ដូរអថេរ u, ដោយផ្នែក, Newton-Leibniz)",
    en: "Indefinite & Definite Integrals (Basic, u-Sub, By Parts, Newton-Leibniz)",
  },
  {
    km: "សមីការ និងវិសមីការអ៊ិចស្ប៉ូណង់ស្យែល (គោលដូចគ្នា, តាង t = e^x, a > 1 / 0 < a < 1)",
    en: "Exponential Equations & Inequalities (Same-Base, Quadratic in e^x, Monotonicity)",
  },
  {
    km: "លោការីត៖ គណនា, សមីការ និងវិសមីការលោការីត (លក្ខខណ្ឌ u(x) > 0, តាង t = ln x)",
    en: "Logarithms: Evaluation, Equations & Inequalities (Domain u(x) > 0, Quadratic in ln x)",
  },
  {
    km: "ចំនួនកុំផ្លិច៖ ទម្រង់ពិជគណិត, ចែកឆ្លាស់, ដឺម័រ, ម៉ូឌុល, អាគុយម៉ង់ និងសមីការក្នុង ℂ",
    en: "Complex Numbers: Algebraic Form, Conjugates, De Moivre, Modulus, Arg & Equations in ℂ",
  },
  {
    km: "ចម្លាស់ និងបន្សំ៖ ហ្វាក់តូរីយ៉ែល (n!), ចម្លាស់ (Aₙᵏ), បន្សំ (Cₙᵏ) និងសមីការតាម n",
    en: "Combinatorics: Factorials (n!), Arrangements (Aₙᵏ), Combinations (Cₙᵏ) & Equations in n",
  },
  {
    km: "ប្រូបាប៊ីលីតេ៖ បន្សំ P(A), ព្រឹត្តិការណ៍ផ្ទុយ, ប្រជុំ/ប្រសព្វ, មានលក្ខខណ្ឌ, Bayes និងទ្វេធា X ~ B(n, p)",
    en: "Probability: Combinatorial P(A), Complement, Union/Intersection, Conditional, Bayes & Binomial X ~ B(n, p)",
  },
  {
    km: "ម៉ាទ្រីស (1×1 ដល់ 3×3)៖ បូក ដក គុណ ត្រង់ស្ប៉ូសេ, ដេទែមីណង់ det(A), ម៉ាទ្រីសច្រាស A⁻¹ និង AX = B",
    en: "Matrices (1×1 to 3×3): Add, Subtract, Multiply, Transpose, Determinant, Inverse A⁻¹ & AX = B",
  },
  {
    km: "សមីការត្រីកោណមាត្រ៖ មូលដ្ឋាន (sin, cos, tan, cot) និងសមីការដឺក្រេទី ២",
    en: "Trigonometric Equations: Basic (sin, cos, tan, cot) & Quadratic-in-Trig Equations",
  },
  {
    km: "ស្វ៊ីត និងផលបូក៖ ផលបូកស៊ីកម៉ាកំណត់ (∑), ស្វ៊ីតនព្វន្ត និងស្វ៊ីតធរណីមាត្រ",
    en: "Sequences & Finite Sums: Sigma Sums (∑), Arithmetic & Geometric Sequences",
  },
  {
    km: "កោនិច៖ ប៉ារ៉ាបូល, អេលីប, អ៊ីពែបូល និងរង្វង់ (ទម្រង់ទូទៅ និងស្តង់ដា)",
    en: "Conic Sections: Parabola, Ellipse, Hyperbola & Circle (Standard & General Form)",
  },
  {
    km: "វ៉ិចទ័រក្នុងលំហ៖ ផលគុណស្កាលែ/វ៉ិចទ័រ, មុំ, ក្រឡាផ្ទៃត្រីកោណ, សមីការប្លង់ និងចម្ងាយ d(M, P)",
    en: "3D Vectors & Space Geometry: Dot/Cross Product, Angle, Area, Planes & Distance",
  },
  {
    km: "សមីការឌីផេរ៉ង់ស្យែលលំដាប់ទី ១ និងទី ២ (y' + ay = b, ay'' + by' + cy = 0)",
    en: "1st & 2nd-Order Linear Differential Equations (ODEs)",
  },
  {
    km: "វិសមីការដឺក្រេទី ១, ដឺក្រេទី ២ និងវិសមីការប្រភាគពហុធា (<, >, ≤, ≥)",
    en: "Linear, Quadratic & Rational Inequalities (Interval Notation)",
  },
  {
    km: "សមីការដឺក្រេទី ១, សមីការប្រភាគ, ប្រព័ន្ធសមីការ ២×២, ដឺក្រេទី ២ (Δ, Δ', ℂ) និងដឺក្រេទី ៤",
    en: "Linear, Rational, 2×2 Systems, Quadratic (Δ, Δ', ℂ) & Biquadratic Equations",
  },
  {
    km: "ពហុធា៖ ពន្លាត និងបង្រួម (អត្តសញ្ញាណគួរចងចាំ), ដាក់ជាផលគុណកត្តា និងសម្រួលប្រភាគពហុធា",
    en: "Polynomials: Expand (Identities), Factor & Simplify Rational Fractions",
  },
  {
    km: "តួចែករួមធំបំផុត (ត.រ.ធ / GCD), ពហុគុណរួមតូចបំផុត (ព.រ.ត / LCM) និងកត្តាបឋម",
    en: "GCD (PGCD), LCM (PPCM) & Prime Factorization",
  },
  {
    km: "ប្រមាណវិធីគណិតវិទ្យាមូលដ្ឋាន +, -, ×, ÷ និងប្រភាគ",
    en: "Basic Arithmetic (+, −, ×, ÷), Fractions, Powers & Roots",
  },
];

function getDomainLabel(domain: string): BilingualText {
  if (domain === "limits") {
    return {
      km: "លីមីតនៃអនុគមន៍",
      en: "Limits",
    };
  }
  if (domain === "integrals") {
    return {
      km: "អាំងតេក្រាលនៃអនុគមន៍",
      en: "Integrals",
    };
  }
  if (domain === "derivatives") {
    return {
      km: "ដេរីវេនៃអនុគមន៍",
      en: "Derivatives",
    };
  }
  if (domain === "diff_eq") {
    return {
      km: "សមីការឌីផេរ៉ង់ស្យែល",
      en: "Differential Equations",
    };
  }
  if (domain === "exponentials") {
    return {
      km: "អនុគមន៍អ៊ិចស្ប៉ូណង់ស្យែល",
      en: "Exponentials",
    };
  }
  if (domain === "logarithms") {
    return {
      km: "លោការីត",
      en: "Logarithms",
    };
  }
  if (domain === "complex_nums") {
    return {
      km: "ចំនួនកុំផ្លិច",
      en: "Complex Numbers",
    };
  }
  if (domain === "combinatorics") {
    return {
      km: "ចម្លាស់ និងបន្សំ",
      en: "Combinatorics",
    };
  }
  if (domain === "probability") {
    return {
      km: "ប្រូបាប៊ីលីតេ",
      en: "Probability",
    };
  }
  if (domain === "matrices") {
    return {
      km: "ម៉ាទ្រីស",
      en: "Matrices",
    };
  }
  if (domain === "trig_eq") {
    return {
      km: "សមីការត្រីកោណមាត្រ",
      en: "Trigonometric Equations",
    };
  }
  if (domain === "sequences") {
    return {
      km: "ស្វ៊ីត និងផលបូក",
      en: "Sequences & Sums",
    };
  }
  if (domain === "conics") {
    return {
      km: "កោនិច (ប៉ារ៉ាបូល អេលីប អ៊ីពែបូល រង្វង់)",
      en: "Conic Sections",
    };
  }
  if (domain === "vectors_3d") {
    return {
      km: "វ៉ិចទ័រ និងធរណីមាត្រក្នុងលំហ",
      en: "3D Vectors & Space Geometry",
    };
  }
  if (domain === "inequalities") {
    return {
      km: "វិសមីការ",
      en: "Inequalities",
    };
  }
  if (domain === "equations") {
    return {
      km: "សមីការ និងប្រព័ន្ធសមីការ",
      en: "Equations & Systems",
    };
  }
  if (domain === "polynomials") {
    return {
      km: "ពហុធា (ពន្លាត និងដាក់ជាកត្តា)",
      en: "Polynomials (Expand & Factor)",
    };
  }
  if (domain === "number_theory") {
    return {
      km: "ត.រ.ធ, ព.រ.ត និងកត្តាបឋម",
      en: "GCD, LCM & Primes",
    };
  }
  if (domain === "arithmetic") {
    return {
      km: "ប្រមាណវិធីគណិតវិទ្យា",
      en: "Arithmetic",
    };
  }
  return {
    km: "គណិតវិទ្យា",
    en: "Mathematics",
  };
}

function getFormalIntroKhmer(domain: string): string {
  if (domain === "integrals") {
    return "គណនាអាំងតេក្រាល";
  }
  if (domain === "derivatives") {
    return "គណនាដេរីវេ";
  }
  if (domain === "diff_eq") {
    return "ដោះស្រាយសមីការឌីផេរ៉ង់ស្យែល";
  }
  if (domain === "exponentials") {
    return "ដោះស្រាយអ៊ិចស្ប៉ូណង់ស្យែល";
  }
  if (domain === "logarithms") {
    return "ដោះស្រាយលោការីត";
  }
  if (domain === "complex_nums") {
    return "ដោះស្រាយចំនួនកុំផ្លិច";
  }
  if (domain === "combinatorics") {
    return "គណនា ឬដោះស្រាយចម្លាស់-បន្សំ";
  }
  if (domain === "probability") {
    return "គណនាប្រូបាប៊ីលីតេ";
  }
  if (domain === "matrices") {
    return "គណនាម៉ាទ្រីស";
  }
  if (domain === "trig_eq") {
    return "ដោះស្រាយសមីការត្រីកោណមាត្រ";
  }
  if (domain === "sequences") {
    return "គណនាស្វ៊ីត និងផលបូក";
  }
  if (domain === "conics") {
    return "សិក្សាសមីការកោនិច";
  }
  if (domain === "vectors_3d") {
    return "គណនាវ៉ិចទ័រ និងធរណីមាត្រក្នុងលំហ";
  }
  if (domain === "inequalities") {
    return "ដោះស្រាយវិសមីការ";
  }
  if (domain === "equations") {
    return "ដោះស្រាយសមីការ";
  }
  if (domain === "polynomials") {
    return "ពន្លាត ឬដាក់ជាផលគុណកត្តា";
  }
  if (domain === "number_theory") {
    return "គណនាតួចែក ពហុគុណ និងកត្តាបឋម";
  }
  if (domain === "arithmetic") {
    return "គណនាកន្សោមលេខ";
  }
  return "គណនាលីមីត";
}

/**
 * Call the live FastAPI `POST /api/solve` endpoint and map the verified
 * backend response into the frontend UI model.
 */
export async function solveProblemApi(
  latex: string,
  action?: string
): Promise<SolveResponse> {
  const payload: { latex: string; action?: string } = { latex };
  if (action && action.trim()) {
    payload.action = action.trim();
  }

  const response = await fetch(`${API_BASE_URL}/api/solve`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Backend returned HTTP ${response.status}`);
  }

  const data: ApiSolveResponse = await response.json();

  if (data.status === "solved" && data.final_answer_latex) {
    const steps: SolutionStep[] = data.steps.map((step) => ({
      id: `step-${step.step_number}`,
      khmerLead: step.formal_khmer_prefix || undefined,
      connectorKm: step.connector_km || step.formal_khmer_prefix || undefined,
      connectorEn: step.connector_en || undefined,
      inlineNoteKm: step.inline_note_km || undefined,
      inlineNoteEn: step.inline_note_en || undefined,
      isContinuation: Boolean(step.is_continuation),
      latex: step.formal_latex,
      explanation: {
        title: {
          km: `ជំហានទី ${step.step_number}`,
          en: `Step ${step.step_number}`,
        },
        body: {
          km: step.explanation_km,
          en: step.explanation_en,
        },
      },
    }));

    const availableActions: SolveAction[] = Array.isArray(data.available_actions)
      ? data.available_actions.map((act) => ({
          id: act.id,
          labelKm: act.label_km,
          labelEn: act.label_en,
          isActive: Boolean(act.is_active),
        }))
      : [];

    return {
      status: "solved",
      topic: getDomainLabel(data.domain),
      problemLatex: data.problem_latex,
      formalIntroKhmer: getFormalIntroKhmer(data.domain),
      steps,
      finalAnswerKhmerPrefix: "ដូចនេះ",
      finalAnswerLatex: data.final_answer_latex,
      availableActions,
    };
  }

  return {
    status: "unsupported",
    problemLatex: data.problem_latex,
    reason: {
      km:
        data.unsupported_reason_km ??
        "ប្រភេទលំហាត់នេះមិនទាន់ត្រូវបានគាំទ្រនៅឡើយទេ។",
      en:
        data.unsupported_reason_en ??
        "This problem type is not supported yet.",
    },
    supportedTopics: SUPPORTED_TOPICS,
  };
}

export type OcrConfidence = "high" | "medium" | "low";

export type OcrResponse =
  | {
      status: "ok";
      latex: string;
      confidence: OcrConfidence;
    }
  | {
      status: "no_math";
      latex: "";
      messageKm: string;
      messageEn: string;
    }
  | {
      status: "error";
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };

interface ApiOcrRawResponse {
  status?: string;
  latex?: string;
  confidence?: string;
  message_km?: string;
  message_en?: string;
  detail?: string;
}

/**
 * Call FastAPI `POST /api/ocr` to transcribe a cropped math image into clean LaTeX.
 * Never solves the problem — only extracts LaTeX for MathLive review.
 */
export async function scanMathImage(
  imageBase64: string,
  mimeType: string = "image/jpeg"
): Promise<OcrResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/ocr`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_base64: imageBase64,
        mime_type: mimeType,
      }),
    });

    let data: ApiOcrRawResponse = {};
    try {
      data = (await response.json()) as ApiOcrRawResponse;
    } catch {
      data = {};
    }

    if (!response.ok) {
      return {
        status: "error",
        httpStatus: response.status,
        messageKm:
          data.message_km ??
          "មិនអាចស្កេនរូបភាពបាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀត។",
        messageEn:
          data.message_en ??
          "Could not scan the image right now. Please try again.",
      };
    }

    if (data.status === "ok" && typeof data.latex === "string" && data.latex.trim()) {
      const conf =
        data.confidence === "high" ||
        data.confidence === "medium" ||
        data.confidence === "low"
          ? data.confidence
          : "medium";
      return {
        status: "ok",
        latex: data.latex.trim(),
        confidence: conf,
      };
    }

    return {
      status: "no_math",
      latex: "",
      messageKm:
        data.message_km ??
        "មិនឃើញលំហាត់គណិតវិទ្យាក្នុងរូបភាពទេ សូមកាត់រូបឱ្យចំលំហាត់ ឬថតម្តងទៀត",
      messageEn:
        data.message_en ??
        "No math expression detected. Please crop tightly around one problem and try again.",
    };
  } catch {
    return {
      status: "error",
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេសម្រាប់ស្កេនបានទេ។ សូមពិនិត្យអ៊ីនធឺណិត ឬម៉ាស៊ីនមេ។",
      messageEn:
        "Could not reach the scan server. Please check your connection and try again.",
    };
  }
}

export type FunctionStudyApiResult =
  | {
      ok: true;
      data: FunctionStudyResponse;
    }
  | {
      ok: false;
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };

interface ApiFunctionStudyErrorRaw {
  message_km?: string;
  message_en?: string;
  detail?: string | Array<{ msg?: string }>;
}

/**
 * Call the live FastAPI `POST /api/function-study` endpoint with clean
 * timeout handling and bilingual error parsing.
 */
export async function solveFunctionStudy(
  payload: FunctionStudyRequest,
  timeoutMs: number = 25000
): Promise<FunctionStudyApiResult> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/function-study`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiFunctionStudyErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      } else if (Array.isArray(errObj.detail) && errObj.detail.length > 0) {
        const firstMsg = errObj.detail[0]?.msg;
        if (typeof firstMsg === "string" && firstMsg.trim()) {
          fallbackDetail = firstMsg;
        }
      }

      return {
        ok: false,
        httpStatus: response.status,
        messageKm:
          errObj.message_km ??
          "មិនអាចដោះស្រាយលំហាត់សិក្សាអនុគមន៍នេះបានទេ។ សូមពិនិត្យកន្សោមអនុគមន៍ ឬប៉ារ៉ាម៉ែត្រឡើងវិញ។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    return {
      ok: true,
      data: raw as FunctionStudyResponse,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        messageKm:
          "ការគណនាប្រើពេលយូរពេក។ សូមសាកល្បងកាត់បន្ថយចំនួនសំណួរ ឬសាកល្បងម្តងទៀត។",
        messageEn:
          "The request timed out. Please simplify the study tasks or try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
      messageEn:
        "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

interface ApiFunctionStudyOcrRaw {
  status?: string;
  confidence?: string;
  function_name?: string;
  primary_function?: FunctionDef | null;
  auxiliary_function?: FunctionDef | null;
  hints?: StudyHint[];
  tasks?: StudyTaskInput[];
  warnings?: string[];
  warnings_km?: string[];
  warnings_en?: string[];
  message_km?: string;
  message_en?: string;
  detail?: string;
}

/**
 * Call FastAPI `POST /api/ocr/function-study` to transcribe and structure a
 * photographed BacII Function Study exercise into a `Pre-solve` draft.
 * Strictly parser-only: never solves math.
 */
export async function scanFunctionStudyExercise(
  imageBase64: string,
  mimeType: string = "image/jpeg",
  timeoutMs: number = 28000
): Promise<FunctionStudyOcrResponse> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/ocr/function-study`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_base64: imageBase64,
        mime_type: mimeType,
      }),
      signal: controller.signal,
    });

    let raw: ApiFunctionStudyOcrRaw = {};
    try {
      raw = (await response.json()) as ApiFunctionStudyOcrRaw;
    } catch {
      raw = {};
    }

    if (!response.ok) {
      return {
        status: "error",
        httpStatus: response.status,
        messageKm:
          raw.message_km ??
          "មិនអាចស្កេនលំហាត់អនុគមន៍បាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀត។",
        messageEn:
          raw.message_en ??
          raw.detail ??
          "Could not scan the function exercise right now. Please try again.",
      };
    }

    const confidence: FunctionStudyOcrConfidence =
      raw.confidence === "high" ||
      raw.confidence === "medium" ||
      raw.confidence === "low"
        ? raw.confidence
        : "medium";
    const warnings = Array.isArray(raw.warnings)
      ? raw.warnings.filter((w): w is string => typeof w === "string" && w.trim().length > 0)
      : [];
    const warningsKm = Array.isArray(raw.warnings_km)
      ? raw.warnings_km.filter((w): w is string => typeof w === "string" && w.trim().length > 0)
      : [];
    const warningsEn = Array.isArray(raw.warnings_en)
      ? raw.warnings_en.filter((w): w is string => typeof w === "string" && w.trim().length > 0)
      : warnings;

    if (
      raw.status === "ok" &&
      raw.primary_function &&
      typeof raw.primary_function.latex === "string" &&
      raw.primary_function.latex.trim().length > 0
    ) {
      const fnName =
        typeof raw.function_name === "string" && /^[f-z]$/i.test(raw.function_name.trim())
          ? raw.function_name.trim().toLowerCase()
          : raw.primary_function.name || "f";
      return {
        status: "ok",
        confidence,
        function_name: fnName,
        primary_function: {
          ...raw.primary_function,
          name: fnName,
        },
        auxiliary_function: raw.auxiliary_function ?? null,
        hints: Array.isArray(raw.hints) ? raw.hints : [],
        tasks: Array.isArray(raw.tasks) ? raw.tasks : [],
        warnings,
        warningsKm,
        warningsEn,
      };
    }

    if (raw.status === "unreadable") {
      return {
        status: "unreadable",
        confidence: "low",
        warnings,
        messageKm:
          raw.message_km ??
          "រូបភាពព្រិល ឬមិនច្បាស់គ្រប់គ្រាន់ដើម្បីអានរូបមន្ត។ សូមថតឡើងវិញឱ្យច្បាស់។",
        messageEn:
          raw.message_en ??
          "The photo is too blurry or unreadable to extract the exercise. Please retake a clearer photo.",
      };
    }

    return {
      status: "no_function_study",
      confidence: "low",
      warnings,
      messageKm:
        raw.message_km ??
        "មិនឃើញលំហាត់សិក្សាអនុគមន៍ក្នុងរូបភាពទេ សូមថតឱ្យច្បាស់លំហាត់ f(x) ឬប្ដូរទៅវាយបញ្ចូលផ្ទាល់។",
      messageEn:
        raw.message_en ??
        "No Function Study exercise detected in this photo. Please retake a clearer photo or switch to manual input.",
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        status: "error",
        httpStatus: 408,
        messageKm:
          "ការអានរូបភាពប្រើពេលយូរពេក។ សូមពិនិត្យអ៊ីនធឺណិត រួចសាកល្បងម្តងទៀត។",
        messageEn:
          "Reading the photo timed out. Please check your connection and try again.",
      };
    }
    return {
      status: "error",
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេសម្រាប់ស្កេនបានទេ។ សូមពិនិត្យអ៊ីនធឺណិត ឬម៉ាស៊ីនមេ។",
      messageEn:
        "Could not reach the scan server. Please check your connection and try again.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/* ---------------------------------------------------------------------------
 * Grade 12 2D/3D Vector Solver (`POST /api/vectors/solve`)
 * Matches `backend/app/solvers/vectors_3d/schemas.py` 1:1.
 * ------------------------------------------------------------------------- */

export type VectorScalarInput = number | string;

export interface VectorLinearCombinationTerm {
  coeff: VectorScalarInput;
  vec: string;
}

export type VectorOperationKind =
  | "point_vector"
  | "magnitude"
  | "linear_combination"
  | "midpoint"
  | "parallelogram_vertex"
  | "dot"
  | "orthogonal"
  | "right_triangle"
  | "angle"
  | "cross"
  | "collinear"
  | "triangle_area"
  | "parallelogram_area"
  | "plane_equation"
  | "line_equation"
  | "point_to_plane_distance"
  | "sphere_equation"
  | "triangle_type"
  | "coplanar"
  | "tetrahedron_volume"
  | "quadrilateral_type"
  | "unit_vector"
  | "scalar_triple_product"
  | "parallelepiped_volume"
  | "plane_relation"
  | "point_to_line_distance"
  | "parallel_planes_distance"
  | "line_plane_intersection";

export type VectorExpectedShape =
  | "equilateral"
  | "isosceles"
  | "right_isosceles"
  | "right"
  | "parallelogram"
  | "rectangle"
  | "rhombus"
  | "square"
  | "auto";

export interface VectorOperationInput {
  kind: VectorOperationKind;
  from_pt?: string | null;
  to_pt?: string | null;
  pairs?: Array<[string, string]> | null;
  vec?: string | null;
  u?: string | null;
  v?: string | null;
  w?: string | null;
  terms?: VectorLinearCombinationTerm[] | null;
  points?: string[] | null;
  at_vertex?: string | null;
  label?: string | null;
  // Grade 12 Space Geometry fields (plane, line, point-to-plane distance, sphere)
  point?: string | null;
  normal?: VectorScalarInput[] | null;
  direction?: VectorScalarInput[] | null;
  plane_coeffs?: VectorScalarInput[] | null;
  plane2_coeffs?: VectorScalarInput[] | null;
  plane2_label?: string | null;
  line_point?: string | null;
  line_point_coords?: VectorScalarInput[] | null;
  radius?: VectorScalarInput | null;
  center?: string | null;
  surface_point?: string | null;
  diameter?: [string, string] | null;
  // BacII proof expectation (triangle_type, quadrilateral_type)
  expected?: VectorExpectedShape | null;
}

export interface VectorSolveRequest {
  dimension?: "2d" | "3d" | 2 | 3;
  points: Record<string, VectorScalarInput[]>;
  vectors?: Record<string, VectorScalarInput[]>;
  operations: VectorOperationInput[];
}

export interface VectorSolutionStep {
  step_number: number;
  formal_latex: string;
  formal_khmer_prefix: string;
  connector_km?: string | null;
  connector_en?: string | null;
  inline_note_km?: string | null;
  inline_note_en?: string | null;
  is_continuation: boolean;
  explanation_km: string;
  explanation_en: string;
}

export interface VectorSolveResponse {
  status: "solved" | "error";
  dimension?: 2 | 3 | null;
  verified: boolean;
  steps: VectorSolutionStep[];
  final_answer_latex?: string | null;
  results: Record<string, unknown>;
  message_km?: string | null;
  message_en?: string | null;
}

export type VectorSolveApiResult =
  | {
      ok: true;
      data: VectorSolveResponse;
    }
  | {
      ok: false;
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };

interface ApiVectorErrorRaw {
  status?: string;
  message_km?: string;
  message_en?: string;
  detail?: string | Array<{ msg?: string }>;
}

/**
 * Call the live FastAPI `POST /api/vectors/solve` endpoint with exact structured
 * 2D/3D points and operations, returning SymPy-verified MOF 2026 steps.
 */
export async function solveVectors(
  payload: VectorSolveRequest,
  timeoutMs: number = 20000
): Promise<VectorSolveApiResult> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/vectors/solve`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      } else if (Array.isArray(errObj.detail) && errObj.detail.length > 0) {
        const firstMsg = errObj.detail[0]?.msg;
        if (typeof firstMsg === "string" && firstMsg.trim()) {
          fallbackDetail = firstMsg;
        }
      }

      return {
        ok: false,
        httpStatus: response.status,
        messageKm:
          errObj.message_km ??
          "មិនអាចគណនាលំហាត់វ៉ិចទ័រនេះបានទេ។ សូមពិនិត្យកូអរដោនេចំណុច ឬប្រមាណវិធីឡើងវិញ។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as VectorSolveResponse;
    if (data.status === "error") {
      return {
        ok: false,
        httpStatus: 400,
        messageKm:
          data.message_km ??
          "មិនអាចគណនាលំហាត់វ៉ិចទ័រនេះបានទេ។",
        messageEn:
          data.message_en ?? "Could not solve this vector problem.",
      };
    }

    return {
      ok: true,
      data,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        messageKm: "ការគណនាវ៉ិចទ័រប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "The vector calculation timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
      messageEn:
        "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/* ---------------------------------------------------------------------------
 * Grade 12 Vector Scan-to-Fill OCR (`POST /api/vectors/ocr`)
 * ------------------------------------------------------------------------- */

export interface VectorOCRPoint {
  label: string;
  x: string;
  y: string;
  z?: string | null;
}

export interface VectorOCRResponse {
  status: "ok";
  dimension: 2 | 3;
  points: VectorOCRPoint[];
  tasks: VectorOperationInput[];
  unsupported_questions: string[];
  notes?: string | null;
  notes_km?: string | null;
  notes_en?: string | null;
  warnings?: string[];
  warnings_km?: string[];
  warnings_en?: string[];
}

export type VectorOcrApiResult =
  | {
      ok: true;
      data: VectorOCRResponse;
      previewUrl: string;
    }
  | {
      ok: false;
      httpStatus: number;
      previewUrl?: string;
      messageKm: string;
      messageEn: string;
    };

/**
 * Prepare a photographed/uploaded/pasted vector exercise image and call
 * `POST /api/vectors/ocr` to extract structured points & tasks for review.
 */
export async function scanVectorProblem(
  file: File,
  timeoutMs: number = 28000
): Promise<VectorOcrApiResult> {
  if (!file.type || !file.type.startsWith("image/")) {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "សូមជ្រើសរើសឯកសាររូបភាព (JPG, PNG, WebP)។",
      messageEn: "Please choose an image file (JPG, PNG, WebP).",
    };
  }

  let prepared: { dataUrl: string; base64: string; mimeType: "image/jpeg" };
  try {
    prepared = await prepareFunctionStudyImage(file);
  } catch {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "មិនអាចអានឯកសាររូបភាពនេះបានទេ។ សូមជ្រើសរូបភាពផ្សេង។",
      messageEn: "Could not read this image file. Please choose another photo.",
    };
  }

  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/vectors/ocr`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_base64: prepared.base64,
        mime_type: prepared.mimeType,
      }),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      }
      return {
        ok: false,
        httpStatus: response.status,
        previewUrl: prepared.dataUrl,
        messageKm:
          errObj.message_km ??
          "មិនអាចស្កេនលំហាត់វ៉ិចទ័របាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀត។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as VectorOCRResponse;
    const hasStandalone3DTask =
      Array.isArray(data.tasks) &&
      data.tasks.some(
        (task) =>
          task &&
          (task.kind === "plane_relation" ||
            task.kind === "parallel_planes_distance" ||
            task.kind === "line_plane_intersection" ||
            task.kind === "point_to_plane_distance" ||
            task.kind === "point_to_line_distance") &&
          (Array.isArray(task.plane_coeffs) || Array.isArray(task.line_point_coords))
      );
    if (
      data.status !== "ok" ||
      !Array.isArray(data.points) ||
      (data.points.length < 2 && !hasStandalone3DTask)
    ) {
      return {
        ok: false,
        httpStatus: 422,
        previewUrl: prepared.dataUrl,
        messageKm:
          "មិនឃើញកូអរដោនេចំណុចវ៉ិចទ័រក្នុងរូបភាពទេ។ សូមថតឱ្យច្បាស់ជាងនេះ។",
        messageEn:
          "No vector point coordinates detected in this image. Please try a clearer photo.",
      };
    }

    return {
      ok: true,
      data,
      previewUrl: prepared.dataUrl,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        previewUrl: prepared.dataUrl,
        messageKm: "ការស្កេនលំហាត់វ៉ិចទ័រប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "Scanning the vector problem timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      previewUrl: prepared.dataUrl,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេសម្រាប់ស្កេនបានទេ។ សូមពិនិត្យអ៊ីនធឺណិត ឬម៉ាស៊ីនមេ។",
      messageEn:
        "Could not reach the scan server. Please check your connection and try again.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/* ---------------------------------------------------------------------------
 * Grade 12 Conics (`កោនិក`) API (`POST /api/conics/solve` & `POST /api/conics/scan`)
 * Matches `backend/app/solvers/conics/schemas.py` 1:1.
 * ------------------------------------------------------------------------- */

export type ConicType = "parabola" | "ellipse" | "hyperbola";
export type ConicInputMode = "equation" | "conditions" | "construct";
export type ConicOrientation = "horizontal" | "vertical";
export type ConicTangentMode =
  | "at_point"
  | "from_point"
  | "parallel"
  | "perpendicular";
export type ConicQuestionId =
  | "standard_equation"
  | "elements"
  | "directrix_or_asymptotes"
  | "axis_intersections"
  | "eccentricity"
  | "tangent"
  | "unknown_points"
  | "graph";

export interface ConicPointInput {
  label?: string | null;
  x: number | string;
  y: number | string;
}

export interface UnknownPointQuery {
  label: string;
  x: number | string;
  y: number | string;
  unknown_var?: string | null;
}

export interface DirectrixInput {
  axis: "x" | "y";
  value: number | string;
}

export interface ConicTangentSpec {
  mode: ConicTangentMode;
  point?: ConicPointInput | null;
  line_a?: number | string | null;
  line_b?: number | string | null;
  line_c?: number | string | null;
  line_equation?: string | null;
}

export interface ConicConditionsInput {
  orientation?: ConicOrientation | null;
  vertex?: ConicPointInput | null;
  center?: ConicPointInput | null;
  focus?: ConicPointInput | null;
  vertices?: ConicPointInput[] | null;
  foci?: ConicPointInput[] | null;
  co_vertex?: ConicPointInput | null;
  co_vertices?: ConicPointInput[] | null;
  directrix?: DirectrixInput | null;
  passing_point?: ConicPointInput | null;
  passing_points?: ConicPointInput[] | null;
  a?: number | string | null;
  b?: number | string | null;
  c?: number | string | null;
  p?: number | string | null;
  eccentricity?: number | string | null;
  major_axis_length?: number | string | null;
  minor_axis_length?: number | string | null;
  distance_sum?: number | string | null;
  distance_diff?: number | string | null;
  x_intercepts?: Array<number | string> | null;
  y_intercepts?: Array<number | string> | null;
  asymptote_slope?: number | string | null;
  asymptote_equation?: string | null;
  asymptote_equations?: string[] | null;
  unknown_point_queries?: UnknownPointQuery[];
}

export interface ConicSolveRequest {
  conic_type?: ConicType | null;
  input_mode: ConicInputMode;
  equation?: string | null;
  conditions?: ConicConditionsInput | null;
  tangent_spec?: ConicTangentSpec | null;
  unknown_point_queries?: UnknownPointQuery[];
  requested_questions?: ConicQuestionId[] | null;
}

export interface ConicConstructRequest {
  conic_type: ConicType;
  conditions: ConicConditionsInput;
  tangent_spec?: ConicTangentSpec | null;
  unknown_point_queries?: UnknownPointQuery[];
  requested_questions?: ConicQuestionId[] | null;
}

export interface ConicQuestionBlock {
  question_id: ConicQuestionId;
  title_km: string;
  title_en: string;
  steps: VectorSolutionStep[];
  final_answer_latex: string;
}

export interface ConicGraphPoint {
  label: string;
  x: number;
  y: number;
  latex: string;
  role:
    | "vertex"
    | "center"
    | "focus"
    | "co_vertex"
    | "given"
    | "solved"
    | "intercept"
    | "tangent_contact";
}

export interface ConicGraphLine {
  axis: "x" | "y";
  value: number;
  latex: string;
}

export interface ConicGraphAsymptote {
  slope: number;
  intercept: number;
  latex: string;
}

export interface ConicGraphTangent {
  kind: "sloped" | "vertical";
  slope?: number | null;
  intercept?: number | null;
  x_val?: number | null;
  latex: string;
}

export interface ConicGraphViewport {
  x_min: number;
  x_max: number;
  y_min: number;
  y_max: number;
}

export interface ConicGraphPayload {
  conic_type: ConicType;
  orientation: ConicOrientation;
  center: [number, number];
  p?: number | null;
  a?: number | null;
  b?: number | null;
  c?: number | null;
  eccentricity?: number | null;
  vertices: ConicGraphPoint[];
  co_vertices: ConicGraphPoint[];
  foci: ConicGraphPoint[];
  directrix?: ConicGraphLine | null;
  axis_of_symmetry: ConicGraphLine;
  asymptotes: ConicGraphAsymptote[];
  axis_intersections?: ConicGraphPoint[];
  tangents?: ConicGraphTangent[];
  tangent_contacts?: ConicGraphPoint[];
  notable_points: ConicGraphPoint[];
  viewport: ConicGraphViewport;
}

export interface ConicSolveResponse {
  status: "solved" | "error";
  conic_type?: ConicType | null;
  orientation?: ConicOrientation | null;
  verified: boolean;
  standard_equation_latex?: string | null;
  general_equation_latex?: string | null;
  parameters: Record<string, unknown>;
  blocks: ConicQuestionBlock[];
  graph?: ConicGraphPayload | null;
  message_km?: string | null;
  message_en?: string | null;
}

export type ConicSolveApiResult =
  | {
      ok: true;
      data: ConicSolveResponse;
    }
  | {
      ok: false;
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };

export interface ConicScanResponse {
  conic_type?: ConicType | null;
  input_mode: ConicInputMode;
  equation?: string | null;
  conditions?: ConicConditionsInput | null;
  tangent_spec?: ConicTangentSpec | null;
  requested_questions: ConicQuestionId[];
  notes?: string | null;
  notes_km?: string | null;
  notes_en?: string | null;
  warnings?: string[];
  warnings_km?: string[];
  warnings_en?: string[];
}

export type ConicScanApiResult =
  | {
      ok: true;
      data: ConicScanResponse;
      previewUrl: string;
    }
  | {
      ok: false;
      httpStatus: number;
      previewUrl?: string;
      messageKm: string;
      messageEn: string;
    };

/**
 * Call `POST /api/conics/solve` to solve a Grade 12 Conics problem via SymPy.
 */
export async function solveConics(
  payload: ConicSolveRequest,
  timeoutMs: number = 20000
): Promise<ConicSolveApiResult> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/conics/solve`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      } else if (Array.isArray(errObj.detail) && errObj.detail.length > 0) {
        const firstMsg = errObj.detail[0]?.msg;
        if (typeof firstMsg === "string" && firstMsg.trim()) {
          fallbackDetail = firstMsg;
        }
      }
      return {
        ok: false,
        httpStatus: response.status,
        messageKm:
          errObj.message_km ??
          "មិនអាចដោះស្រាយសមីការកោនិកនេះបានទេ។ សូមពិនិត្យសមីការ ឬទិន្នន័យឡើងវិញ។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as ConicSolveResponse;
    if (data.status === "error") {
      return {
        ok: false,
        httpStatus: 400,
        messageKm: data.message_km ?? "មិនអាចដោះស្រាយលំហាត់កោនិកនេះបានទេ។",
        messageEn: data.message_en ?? "Could not solve this conic problem.",
      };
    }

    return { ok: true, data };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        messageKm: "ការគណនាកោនិកប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "The conic calculation timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
      messageEn:
        "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/**
 * Call `POST /api/conics/construct` to derive a Grade 12 Conic equation from geometric conditions.
 */
export async function constructConic(
  payload: ConicConstructRequest,
  timeoutMs: number = 20000
): Promise<ConicSolveApiResult> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/conics/construct`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      } else if (Array.isArray(errObj.detail) && errObj.detail.length > 0) {
        const firstMsg = errObj.detail[0]?.msg;
        if (typeof firstMsg === "string" && firstMsg.trim()) {
          fallbackDetail = firstMsg;
        }
      }
      return {
        ok: false,
        httpStatus: response.status,
        messageKm:
          errObj.message_km ??
          "មិនអាចរកសមីការកោនិកពីលក្ខខណ្ឌនេះបានទេ។ សូមពិនិត្យទិន្នន័យឡើងវិញ។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as ConicSolveResponse;
    if (data.status === "error") {
      return {
        ok: false,
        httpStatus: 400,
        messageKm: data.message_km ?? "មិនអាចរកសមីការកោនិកពីលក្ខខណ្ឌនេះបានទេ។",
        messageEn: data.message_en ?? "Could not construct conic from these conditions.",
      };
    }

    return { ok: true, data };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        messageKm: "ការគណនាកោនិកប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "The conic calculation timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
      messageEn:
        "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/**
 * Prepare a photographed/uploaded/pasted conic exercise image and call
 * `POST /api/conics/scan` (strictly read-only OCR).
 */
export async function scanConicProblem(
  file: File,
  timeoutMs: number = 28000
): Promise<ConicScanApiResult> {
  if (!file.type || !file.type.startsWith("image/")) {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "សូមជ្រើសរើសឯកសាររូបភាព (JPG, PNG, WebP)។",
      messageEn: "Please choose an image file (JPG, PNG, WebP).",
    };
  }

  let prepared: { dataUrl: string; base64: string; mimeType: "image/jpeg" };
  try {
    prepared = await prepareFunctionStudyImage(file);
  } catch {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "មិនអាចអានឯកសាររូបភាពនេះបានទេ។ សូមជ្រើសរូបភាពផ្សេង។",
      messageEn: "Could not read this image file. Please choose another photo.",
    };
  }

  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/conics/scan`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_base64: prepared.base64,
        mime_type: prepared.mimeType,
      }),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      }
      return {
        ok: false,
        httpStatus: response.status,
        previewUrl: prepared.dataUrl,
        messageKm:
          errObj.message_km ??
          "មិនអាចស្កេនលំហាត់កោនិកបាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀត។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as ConicScanResponse;
    return {
      ok: true,
      data,
      previewUrl: prepared.dataUrl,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        previewUrl: prepared.dataUrl,
        messageKm: "ការស្កេនលំហាត់កោនិកប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "Scanning the conic problem timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      previewUrl: prepared.dataUrl,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេសម្រាប់ស្កេនបានទេ។ សូមពិនិត្យអ៊ីនធឺណិត ឬម៉ាស៊ីនមេ។",
      messageEn:
        "Could not reach the scan server. Please check your connection and try again.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

/* ---------------------------------------------------------------------------
 * Grade 12 Complex Numbers (`POST /api/complex/solve` & `POST /api/complex/scan`)
 * Matches `backend/app/solvers/complex/schemas.py` 1:1.
 * ------------------------------------------------------------------------- */

export async function solveComplex(
  payload: ComplexSolveRequest,
  timeoutMs: number = 20000
): Promise<ComplexSolveApiResult> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/complex/solve`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      } else if (Array.isArray(errObj.detail) && errObj.detail.length > 0) {
        const firstMsg = errObj.detail[0]?.msg;
        if (typeof firstMsg === "string" && firstMsg.trim()) {
          fallbackDetail = firstMsg;
        }
      }
      return {
        ok: false,
        httpStatus: response.status,
        messageKm:
          errObj.message_km ??
          "មិនអាចដោះស្រាយលំហាត់ចំនួនកុំផ្លិចនេះបានទេ។ សូមពិនិត្យកន្សោម ឬសមីការឡើងវិញ។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as ComplexSolveResponse;
    if (data.status === "error") {
      return {
        ok: false,
        httpStatus: 400,
        messageKm:
          data.message_km ?? "មិនអាចដោះស្រាយលំហាត់ចំនួនកុំផ្លិចនេះបានទេ។",
        messageEn:
          data.message_en ?? "Could not solve this complex numbers problem.",
      };
    }

    return { ok: true, data };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        messageKm: "ការគណនាចំនួនកុំផ្លិចប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "The complex numbers calculation timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
      messageEn:
        "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}

export async function scanComplexProblem(
  file: File,
  timeoutMs: number = 28000
): Promise<ComplexScanApiResult> {
  if (!file.type || !file.type.startsWith("image/")) {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "សូមជ្រើសរើសឯកសាររូបភាព (JPG, PNG, WebP)។",
      messageEn: "Please choose an image file (JPG, PNG, WebP).",
    };
  }

  let prepared: { dataUrl: string; base64: string; mimeType: "image/jpeg" };
  try {
    prepared = await prepareFunctionStudyImage(file);
  } catch {
    return {
      ok: false,
      httpStatus: 400,
      messageKm: "មិនអាចអានឯកសាររូបភាពនេះបានទេ។ សូមជ្រើសរូបភាពផ្សេង។",
      messageEn: "Could not read this image file. Please choose another photo.",
    };
  }

  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/api/complex/scan`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        image_base64: prepared.base64,
        mime_type: prepared.mimeType,
      }),
      signal: controller.signal,
    });

    let raw: unknown = null;
    try {
      raw = await response.json();
    } catch {
      raw = null;
    }

    if (!response.ok) {
      const errObj = (raw && typeof raw === "object"
        ? raw
        : {}) as ApiVectorErrorRaw;
      let fallbackDetail = `Backend returned HTTP ${response.status}`;
      if (typeof errObj.detail === "string" && errObj.detail.trim()) {
        fallbackDetail = errObj.detail;
      }
      return {
        ok: false,
        httpStatus: response.status,
        previewUrl: prepared.dataUrl,
        messageKm:
          errObj.message_km ??
          "មិនអាចស្កេនលំហាត់ចំនួនកុំផ្លិចបាននៅពេលនេះទេ។ សូមសាកល្បងម្តងទៀត។",
        messageEn: errObj.message_en ?? fallbackDetail,
      };
    }

    const data = raw as ComplexScanResponse;
    return {
      ok: true,
      data,
      previewUrl: prepared.dataUrl,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return {
        ok: false,
        httpStatus: 408,
        previewUrl: prepared.dataUrl,
        messageKm: "ការស្កេនលំហាត់ចំនួនកុំផ្លិចប្រើពេលយូរពេក។ សូមសាកល្បងម្តងទៀត។",
        messageEn: "Scanning the complex problem timed out. Please try again.",
      };
    }
    return {
      ok: false,
      httpStatus: 0,
      previewUrl: prepared.dataUrl,
      messageKm:
        "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេសម្រាប់ស្កេនបានទេ។ សូមពិនិត្យអ៊ីនធឺណិត ឬម៉ាស៊ីនមេ។",
      messageEn:
        "Could not reach the scan server. Please check your connection and try again.",
    };
  } finally {
    globalThis.clearTimeout(timeoutId);
  }
}
