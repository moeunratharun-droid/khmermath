/**
 * TypeScript types matching `backend/app/solvers/function_study/schemas.py`
 * and the live `POST /api/function-study` contract 100%.
 */

export type AppMode =
  | "solve"
  | "function-study"
  | "vectors"
  | "conics"
  | "complex";

export type FunctionName = string;

export interface FunctionDef {
  name: FunctionName;
  latex: string;
  domain_override?: string | null;
}

export type StudyHintKind =
  | "positive_expr"
  | "limit_given"
  | "approx_value"
  | "raw_note";

export interface StudyHint {
  kind: StudyHintKind;
  expr_latex?: string | null;
  target_latex?: string | null;
  value?: number | null;
  text_km?: string | null;
}

export type CanonicalTaskType =
  | "domain"
  | "rewrite_verify"
  | "limits"
  | "asymptotes"
  | "relative_position"
  | "derivative_verify"
  | "variation_table"
  | "tangent_line"
  | "ivt_root"
  | "evaluate_points"
  | "parity"
  | "sign_study"
  | "auxiliary_derivative"
  | "area"
  | "symmetry"
  | "inflection_point"
  | "tangent_condition"
  | "root_discussion";

export interface StudyTaskInput {
  id: string;
  label: string;
  target_fn: FunctionName;
  type: CanonicalTaskType | string;
  params: Record<string, unknown>;
}

export interface FunctionStudyRequest {
  function_name?: string;
  primary_function: FunctionDef;
  auxiliary_function?: FunctionDef | null;
  hints: StudyHint[];
  tasks: StudyTaskInput[];
}

export interface StudyStep {
  connector_km: string;
  connector_en: string;
  text_km: string;
  text_en: string;
  latex: string;
  is_continuation: boolean;
}

export interface VariationNode {
  x_latex: string;
  is_asymptote: boolean;
  is_endpoint: boolean;
  deriv_mark: string; // "0" | "||" | ""
  f_value_latex?: string | null;
  f_left_latex?: string | null;
  f_right_latex?: string | null;
}

export interface VariationInterval {
  interval_latex: string;
  deriv_sign: "+" | "-" | "0";
  direction: "up" | "down" | "const";
  monotone_km: string;
  monotone_en: string;
}

export interface ExtremumPoint {
  kind: "min" | "max";
  x_latex: string;
  y_latex: string;
  y_approx?: number | null;
  label_km: string;
  label_en: string;
}

export interface VariationTableData {
  fn_name: string;
  domain_latex: string;
  x_nodes: VariationNode[];
  intervals: VariationInterval[];
  deriv_signs: string[];
  f_values: string[];
  directions: string[];
  extrema: ExtremumPoint[];
  skip_endpoint_limits: boolean;
}

export interface RootDiscussionCase {
  condition_latex: string;
  condition_latex_en?: string;
  root_count: number | "inf";
  description_km: string;
  description_en: string;
}

export interface StudyTaskResult {
  id: string;
  label: string;
  target_fn: FunctionName;
  type: string;
  status: "solved" | "unsupported" | "needs_manual";
  verified: boolean;
  summary_km: string;
  summary_en: string;
  final_latex: string;
  steps: StudyStep[];
  data: Record<string, unknown>;
  variation_table?: VariationTableData | null;
  reason_km?: string | null;
  reason_en?: string | null;
}

export interface PlotPoint {
  x: number;
  y: number;
}

export interface PlotCurve {
  name: string;
  latex: string;
  segments: PlotPoint[][];
}

export interface PlotLine {
  kind:
    | "vertical_asymptote"
    | "horizontal_asymptote"
    | "oblique_asymptote"
    | "tangent";
  label: string;
  latex: string;
  x_const?: number | null;
  slope?: number | null;
  intercept?: number | null;
  points: PlotPoint[];
}

export interface PlotMarker {
  kind: "extremum" | "intersection" | "tangent_point" | "root" | "point";
  label: string;
  x: number;
  y: number;
  x_latex: string;
  y_latex: string;
}

export interface PlotData {
  x_min: number;
  x_max: number;
  y_min: number;
  y_max: number;
  curves: PlotCurve[];
  asymptotes: PlotLine[];
  tangents: PlotLine[];
  markers: PlotMarker[];
}

export interface FunctionStudyResponse {
  status: "solved" | "partial" | "unsupported";
  function_name?: string;
  primary_function: FunctionDef;
  auxiliary_function?: FunctionDef | null;
  results: StudyTaskResult[];
  plot_data: PlotData;
}

/** UI state helpers for the Pre-solve task & hint builder. */
export interface BuilderTaskItem extends StudyTaskInput {
  enabled: boolean;
  isCore?: boolean;
}

export interface BuilderHintItem extends StudyHint {
  id: string;
}

export type FunctionStudyOcrConfidence = "high" | "medium" | "low";

export type FunctionStudyOcrResponse =
  | {
      status: "ok";
      confidence: FunctionStudyOcrConfidence;
      function_name?: string;
      primary_function: FunctionDef;
      auxiliary_function?: FunctionDef | null;
      hints: StudyHint[];
      tasks: StudyTaskInput[];
      warnings: string[];
      warningsKm?: string[];
      warningsEn?: string[];
    }
  | {
      status: "no_function_study" | "unreadable";
      confidence: FunctionStudyOcrConfidence;
      warnings: string[];
      messageKm: string;
      messageEn: string;
    }
  | {
      status: "error";
      httpStatus: number;
      messageKm: string;
      messageEn: string;
    };
