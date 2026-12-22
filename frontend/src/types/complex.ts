/**
 * TypeScript interfaces matching `backend/app/solvers/complex/schemas.py` 1:1:
 *   - `POST /api/complex/solve`
 *   - `POST /api/complex/scan`
 */

import type { VectorSolutionStep } from "@/lib/api";

export type ComplexInputMode = "expression" | "equation" | "chained";

export type ComplexQuestionId =
  | "algebraic_form"
  | "conjugate"
  | "reciprocal"
  | "real_imag"
  | "modulus_arg"
  | "trig_form"
  | "exp_form"
  | "power"
  | "nth_roots"
  | "solve_equation"
  | "chained_eval"
  | "argand_graph";

export type ComplexUiQuestionId = Exclude<ComplexQuestionId, "argand_graph">;

export interface ComplexVariableDef {
  name: string;
  expression: string;
}

export interface ComplexPowerQuery {
  target: string;
  exponent: number;
}

export interface ComplexRootQuery {
  degree: number;
  target?: string | null;
}

export interface ComplexSolveRequest {
  input_mode: ComplexInputMode;
  expression?: string | null;
  equation?: string | null;
  definitions?: ComplexVariableDef[];
  power_exponent?: number | null;
  power_queries?: ComplexPowerQuery[];
  root_degree?: number | null;
  root_query?: ComplexRootQuery | null;
  target_variable?: string | null;
  requested_questions?: ComplexQuestionId[] | null;
}

export interface ComplexQuestionBlock {
  question_id: ComplexQuestionId;
  title_km: string;
  title_en: string;
  steps: VectorSolutionStep[];
  final_answer_latex: string;
}

export interface ComplexVariableSummary {
  name: string;
  algebraic_latex: string;
  re_latex: string;
  im_latex: string;
  modulus_latex: string;
  arg_latex: string;
  trig_latex?: string | null;
  exp_latex?: string | null;
}

export interface ComplexSolveResponse {
  status: "solved" | "error";
  input_mode: ComplexInputMode;
  verified: boolean;
  primary_latex?: string | null;
  variables: Record<string, ComplexVariableSummary>;
  blocks: ComplexQuestionBlock[];
  /** Present on backend schema, intentionally unused in UI (no Argand graph). */
  argand_graph?: unknown;
  message_km?: string | null;
  message_en?: string | null;
}

export interface ComplexScanRequest {
  image_base64: string;
  mime_type?: string;
}

export interface ComplexScanResponse {
  input_mode: ComplexInputMode;
  expression?: string | null;
  equation?: string | null;
  definitions: ComplexVariableDef[];
  power_queries: ComplexPowerQuery[];
  root_query?: ComplexRootQuery | null;
  target_variable?: string | null;
  requested_questions: ComplexQuestionId[];
  notes?: string | null;
}

export type ComplexSolveApiResult =
  | { ok: true; data: ComplexSolveResponse }
  | {
      ok: false;
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };

export type ComplexScanApiResult =
  | { ok: true; data: ComplexScanResponse; previewUrl: string }
  | {
      ok: false;
      httpStatus: number;
      previewUrl?: string;
      messageKm: string;
      messageEn: string;
    };
