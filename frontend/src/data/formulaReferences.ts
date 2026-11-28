import type { BilingualText } from "@/types/solver";

export interface SpecialAngleRow {
  id: string;
  deg: number;
  degLabel: string;
  radLatex: string;
  sinLatex: string;
  cosLatex: string;
  tanLatex: string;
  /** Exact cosine & sine values for positioning points on the interactive SVG unit circle. */
  cosVal: number;
  sinVal: number;
  /** Whether this angle appears as a clickable point on the Quadrant I SVG unit circle. */
  inSvg: boolean;
}

export interface ClickableSymbolItem {
  id: string;
  displayLatex: string;
  insertLatex: string;
  name: BilingualText;
  note: BilingualText;
}

export const SPECIAL_ANGLES: SpecialAngleRow[] = [
  {
    id: "deg-0",
    deg: 0,
    degLabel: "0°",
    radLatex: "0",
    sinLatex: "0",
    cosLatex: "1",
    tanLatex: "0",
    cosVal: 1,
    sinVal: 0,
    inSvg: true,
  },
  {
    id: "deg-30",
    deg: 30,
    degLabel: "30°",
    radLatex: "\\frac{\\pi}{6}",
    sinLatex: "\\frac{1}{2}",
    cosLatex: "\\frac{\\sqrt{3}}{2}",
    tanLatex: "\\frac{\\sqrt{3}}{3}",
    cosVal: Math.sqrt(3) / 2,
    sinVal: 0.5,
    inSvg: true,
  },
  {
    id: "deg-45",
    deg: 45,
    degLabel: "45°",
    radLatex: "\\frac{\\pi}{4}",
    sinLatex: "\\frac{\\sqrt{2}}{2}",
    cosLatex: "\\frac{\\sqrt{2}}{2}",
    tanLatex: "1",
    cosVal: Math.SQRT1_2,
    sinVal: Math.SQRT1_2,
    inSvg: true,
  },
  {
    id: "deg-60",
    deg: 60,
    degLabel: "60°",
    radLatex: "\\frac{\\pi}{3}",
    sinLatex: "\\frac{\\sqrt{3}}{2}",
    cosLatex: "\\frac{1}{2}",
    tanLatex: "\\sqrt{3}",
    cosVal: 0.5,
    sinVal: Math.sqrt(3) / 2,
    inSvg: true,
  },
  {
    id: "deg-90",
    deg: 90,
    degLabel: "90°",
    radLatex: "\\frac{\\pi}{2}",
    sinLatex: "1",
    cosLatex: "0",
    tanLatex: "\\text{—}",
    cosVal: 0,
    sinVal: 1,
    inSvg: true,
  },
  {
    id: "deg-180",
    deg: 180,
    degLabel: "180°",
    radLatex: "\\pi",
    sinLatex: "0",
    cosLatex: "-1",
    tanLatex: "0",
    cosVal: -1,
    sinVal: 0,
    inSvg: false,
  },
];

export const CLICKABLE_SYMBOLS: ClickableSymbolItem[] = [
  {
    id: "sym-pi",
    displayLatex: "\\pi",
    insertLatex: "\\pi",
    name: { km: "ផៃ (Pi)", en: "Pi" },
    note: { km: "≈ 3.14159", en: "≈ 3.14159" },
  },
  {
    id: "sym-e",
    displayLatex: "e",
    insertLatex: "e",
    name: { km: "ចំនួនអឺលែរ", en: "Euler's e" },
    note: { km: "≈ 2.71828", en: "≈ 2.71828" },
  },
  {
    id: "sym-inf",
    displayLatex: "\\infty",
    insertLatex: "\\infty",
    name: { km: "អនន្ត", en: "Infinity" },
    note: { km: "លីមីត / ចន្លោះ", en: "Limits / Intervals" },
  },
  {
    id: "sym-delta",
    displayLatex: "\\Delta",
    insertLatex: "\\Delta",
    name: { km: "ដែលតា", en: "Delta" },
    note: { km: "b² − 4ac", en: "b² − 4ac" },
  },
  {
    id: "sym-R",
    displayLatex: "\\mathbb{R}",
    insertLatex: "\\mathbb{R}",
    name: { km: "ចំនួនពិត", en: "Real Numbers" },
    note: { km: "សំណុំ ℝ", en: "Set ℝ" },
  },
  {
    id: "sym-C",
    displayLatex: "\\mathbb{C}",
    insertLatex: "\\mathbb{C}",
    name: { km: "ចំនួនកុំផ្លិច", en: "Complex Numbers" },
    note: { km: "សំណុំ ℂ", en: "Set ℂ" },
  },
  {
    id: "sym-in",
    displayLatex: "\\in",
    insertLatex: "\\in ",
    name: { km: "ជារបស់", en: "Element of" },
    note: { km: "x ∈ ℝ", en: "x ∈ ℝ" },
  },
  {
    id: "sym-neq",
    displayLatex: "\\neq",
    insertLatex: "\\neq ",
    name: { km: "ខុសពី", en: "Not equal" },
    note: { km: "លក្ខខណ្ឌ", en: "Restriction" },
  },
  {
    id: "sym-le",
    displayLatex: "\\le",
    insertLatex: "\\le ",
    name: { km: "តូចជាង ឬស្មើ", en: "Less or equal" },
    note: { km: "វិសមីការ", en: "Inequality" },
  },
  {
    id: "sym-ge",
    displayLatex: "\\ge",
    insertLatex: "\\ge ",
    name: { km: "ធំជាង ឬស្មើ", en: "Greater or equal" },
    note: { km: "វិសមីការ", en: "Inequality" },
  },
  {
    id: "sym-pm",
    displayLatex: "\\pm",
    insertLatex: "\\pm ",
    name: { km: "បូក ឬដក", en: "Plus-minus" },
    note: { km: "±√Δ", en: "±√Δ" },
  },
];
