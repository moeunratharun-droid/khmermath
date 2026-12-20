import grade12Raw from "@/data/formulas_grade12.json";

export type GradeLevel = 7 | 8 | 9 | 10 | 11 | 12;
export type GradeFilter = "all" | GradeLevel;

export interface FormulaItem {
  id: string;
  label_km: string;
  label_en: string;
  noteKm?: string;
  noteEn?: string;
  display_latex: string;
  insert_latex: string;
  grades?: GradeLevel[];
  keywords?: string[];
}

export interface FormulaSection {
  id: string;
  title_km: string;
  title_en: string;
  grades?: GradeLevel[];
  try_example?: string;
  svg_diagram?: "parabola" | "ellipse" | "hyperbola";
  keywords?: string[];
  formulas: FormulaItem[];
}

export interface FormulaChapter {
  id: string;
  title_km: string;
  title_en: string;
  grades: GradeLevel[];
  /** Custom curriculum sort priority per grade (lower appears first). */
  gradeOrder?: Partial<Record<GradeLevel, number>>;
  solver_supported: boolean;
  has_unit_circle?: boolean;
  unit_circle_grades?: GradeLevel[];
  keywords?: string[];
  sections: FormulaSection[];
}

export interface UnitCircleAngle {
  id: string;
  deg: number;
  deg_label: string;
  short_label: string;
  rad_latex: string;
  sin_latex: string;
  cos_latex: string;
  tan_latex: string;
  cot_latex: string;
  cos_val: number;
  sin_val: number;
}

export const GRADE_LEVELS: GradeLevel[] = [7, 8, 9, 10, 11, 12];

export const UNIT_CIRCLE_ANGLES: UnitCircleAngle[] = (
  grade12Raw as unknown as { unit_circle_angles: UnitCircleAngle[] }
).unit_circle_angles;

const KHMER_DIGITS = ["០", "១", "២", "៣", "៤", "៥", "៦", "៧", "៨", "៩"];

export function toKhmerNumber(n: number): string {
  return String(n)
    .split("")
    .map((ch) => {
      const code = ch.charCodeAt(0) - 48;
      return code >= 0 && code <= 9 ? KHMER_DIGITS[code] : ch;
    })
    .join("");
}

/**
 * Unified Grades 7–12 MoEYS Formula Catalog.
 *
 * All 65 existing Grade 12 formula IDs are preserved verbatim so saved
 * favorites and recents in `localStorage` remain 100% compatible.
 */
export const FORMULA_CHAPTERS: FormulaChapter[] = [
  // =========================================================================
  // GRADE 7 CURATED CHAPTERS (MoEYS Grade 7)
  // =========================================================================
  {
    id: "g7-ch-1",
    title_km: "លេខនព្វន្ត និង តួចែក",
    title_en: "Number Theory & PGCD/PPCM",
    grades: [7],
    gradeOrder: { 7: 1 },
    solver_supported: true,
    keywords: ["pgcd", "ppcm", "gcd", "lcm", "power", "root", "តួចែក", "ពហុគុណ", "ស្វ័យគុណ", "ឫស"],
    sections: [
      {
        id: "g7-ch1-powers",
        title_km: "ស្វ័យគុណ និងឫស",
        title_en: "Powers & Roots",
        keywords: ["square", "cube", "sqrt", "cbrt", "ការ៉េ", "គីប", "ឫស"],
        formulas: [
          {
            id: "g7-pow-sq-cube",
            label_km: "ការ៉េ និងគីប",
            label_en: "Square & cube",
            display_latex: String.raw`a^2 = a \times a,\quad a^3 = a \times a \times a`,
            insert_latex: String.raw`(#0)^2`,
          },
          {
            id: "g7-sqrt-eq",
            label_km: "ឫសការ៉េ",
            label_en: "Square root equation",
            display_latex: String.raw`x^2 = a \Rightarrow x = \pm\sqrt{a}\ (a \ge 0)`,
            insert_latex: String.raw`\sqrt{#0}`,
          },
          {
            id: "g7-cbrt-eq",
            label_km: "ឫសគីប",
            label_en: "Cube root equation",
            display_latex: String.raw`x^3 = a \Rightarrow x = \sqrt[3]{a}`,
            insert_latex: String.raw`\sqrt[3]{#0}`,
          },
        ],
      },
      {
        id: "g7-ch1-pgcd",
        title_km: "ត.រ.ធ (PGCD) និង ព.រ.ត (PPCM)",
        title_en: "PGCD & PPCM",
        keywords: ["pgcd", "ppcm", "gcd", "lcm", "coprime", "តួចែករួមធំបំផុត", "ពហុគុណរួមតូចបំផុត"],
        formulas: [
          {
            id: "g7-pgcd-ppcm",
            label_km: "ទំនាក់ទំនង PGCD និង PPCM",
            label_en: "PGCD and PPCM product identity",
            noteKm: "ទំនាក់ទំនងតួចែករួម និងពហុគុណរួម",
            noteEn: "GCD & LCM product relation",
            display_latex: String.raw`\text{PGCD}(a,b) \times \text{PPCM}(a,b) = a \times b`,
            insert_latex: String.raw`\text{gcd}(#0, #?)`,
          },
          {
            id: "g7-coprime",
            label_km: "ចំនួនបឋមនឹងគ្នា",
            label_en: "Coprime numbers",
            noteKm: "ចំនួនបឋមរវាងគ្នា",
            noteEn: "Coprime numbers",
            display_latex: String.raw`\text{PGCD}(a,b) = 1`,
            insert_latex: String.raw`\text{gcd}(#0, #?)`,
          },
        ],
      },
    ],
  },
  {
    id: "g7-ch-2",
    title_km: "ចំនួនគត់រ៉ឺឡាទីប និង ប្រភាគ",
    title_en: "Integers & Fractions",
    grades: [7],
    gradeOrder: { 7: 2 },
    solver_supported: true,
    keywords: ["integer", "fraction", "absolute", "ប្រភាគ", "ចំនួនគត់", "តម្លៃដាច់ខាត"],
    sections: [
      {
        id: "g7-ch2-integers",
        title_km: "ចំនួនគត់រ៉ឺឡាទីប",
        title_en: "Integers",
        keywords: ["abs", "negative", "តម្លៃដាច់ខាត", "ចំនួនគត់"],
        formulas: [
          {
            id: "g7-abs",
            label_km: "តម្លៃដាច់ខាត",
            label_en: "Absolute value",
            noteKm: "តម្លៃដាច់ខាត",
            noteEn: "Absolute value",
            display_latex: String.raw`|a| = \begin{cases} a, & a \ge 0 \\ -a, & a < 0 \end{cases}`,
            insert_latex: String.raw`|#0|`,
          },
          {
            id: "g7-sub",
            label_km: "វិធីដកចំនួនគត់",
            label_en: "Integer subtraction",
            display_latex: String.raw`a - b = a + (-b)`,
            insert_latex: String.raw`#0 - #?`,
          },
        ],
      },
      {
        id: "g7-ch2-fractions",
        title_km: "ប្រមាណវិធីលើប្រភាគ",
        title_en: "Fractions",
        try_example: String.raw`\frac{2}{3} + \frac{1}{4}`,
        keywords: ["fraction", "mixed", "ប្រភាគ", "ចំនួនចម្រុះ"],
        formulas: [
          {
            id: "g7-frac-same-den",
            label_km: "បូកដកប្រភាគភាគបែងដូចគ្នា",
            label_en: "Add & subtract like fractions",
            display_latex: String.raw`\frac{a}{c} \pm \frac{b}{c} = \frac{a \pm b}{c}\ (c \ne 0)`,
            insert_latex: String.raw`\frac{#0}{#?} + \frac{#?}{#?}`,
          },
          {
            id: "g7-frac-add",
            label_km: "បូកប្រភាគភាគបែងខុសគ្នា",
            label_en: "Add unlike fractions",
            display_latex: String.raw`\frac{a}{b} + \frac{c}{d} = \frac{ad + bc}{bd}\ (b,d \ne 0)`,
            insert_latex: String.raw`\frac{#0}{#?} + \frac{#?}{#?}`,
          },
          {
            id: "g7-frac-mul",
            label_km: "គុណប្រភាគ",
            label_en: "Multiply fractions",
            display_latex: String.raw`\frac{a}{b} \times \frac{c}{d} = \frac{ac}{bd}`,
            insert_latex: String.raw`\frac{#0}{#?} \times \frac{#?}{#?}`,
          },
          {
            id: "g7-frac-div",
            label_km: "ចែកប្រភាគ",
            label_en: "Divide fractions",
            display_latex: String.raw`\frac{a}{b} \div \frac{c}{d} = \frac{ad}{bc}`,
            insert_latex: String.raw`\frac{#0}{#?} \div \frac{#?}{#?}`,
          },
          {
            id: "g7-mixed-num",
            label_km: "ចំនួនចម្រុះទៅប្រភាគ",
            label_en: "Mixed number to improper fraction",
            noteKm: "ចំនួនចម្រុះទៅប្រភាគ",
            noteEn: "Mixed number to fraction",
            display_latex: String.raw`A\frac{b}{c} = \frac{Ac + b}{c}`,
            insert_latex: String.raw`\frac{#0 \times #? + #?}{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g7-ch-3",
    title_km: "ភាគរយ ផលធៀប និង សមាមាត្រ",
    title_en: "Percentages, Ratios & Proportions",
    grades: [7],
    gradeOrder: { 7: 3 },
    solver_supported: false,
    keywords: ["percent", "interest", "ratio", "proportion", "speed", "ភាគរយ", "ការប្រាក់", "សមាមាត្រ", "ល្បឿន"],
    sections: [
      {
        id: "g7-ch3-percent",
        title_km: "ភាគរយ និងការប្រាក់សាមញ្ញ",
        title_en: "Percentages & Interest",
        keywords: ["percent", "interest", "ភាគរយ", "ការប្រាក់"],
        formulas: [
          {
            id: "g7-pct-def",
            label_km: "និយមន័យភាគរយ",
            label_en: "Percentage definition",
            display_latex: String.raw`a\% = \frac{a}{100}`,
            insert_latex: String.raw`\frac{#0}{100}`,
          },
          {
            id: "g7-pct-ratio",
            label_km: "ភាគរយនៃផលធៀប",
            label_en: "Percentage of ratio",
            noteKm: "ភាគរយនៃ A ធៀបនឹង B",
            noteEn: "Percentage of A in B",
            display_latex: String.raw`\frac{A}{B} \times 100\%`,
            insert_latex: String.raw`\frac{#0}{#?} \times 100`,
          },
          {
            id: "g7-simple-interest",
            label_km: "រូបមន្តការប្រាក់សាមញ្ញ",
            label_en: "Simple interest formula",
            noteKm: "ការប្រាក់ (P: ដើម, R: %, T: ឆ្នាំ)",
            noteEn: "Simple interest (P: principal, R: %, T: years)",
            display_latex: String.raw`I = \frac{PRT}{100}`,
            insert_latex: String.raw`\frac{#0 \times #? \times #?}{100}`,
          },
        ],
      },
      {
        id: "g7-ch3-prop",
        title_km: "សមាមាត្រ និងល្បឿន",
        title_en: "Proportions & Speed",
        keywords: ["proportion", "direct", "inverse", "speed", "សមាមាត្រ", "ល្បឿន"],
        formulas: [
          {
            id: "g7-prop-cross",
            label_km: "លក្ខណៈសមាមាត្រ",
            label_en: "Cross-multiplication",
            display_latex: String.raw`\frac{a}{b} = \frac{c}{d} \Leftrightarrow ad = bc`,
            insert_latex: String.raw`\frac{#0}{#?} = \frac{#?}{#?}`,
          },
          {
            id: "g7-direct-prop",
            label_km: "សមាមាត្រស្រប",
            label_en: "Direct proportion",
            noteKm: "សមាមាត្រស្រប",
            noteEn: "Direct proportion",
            display_latex: String.raw`y = kx`,
            insert_latex: String.raw`y = #0 x`,
          },
          {
            id: "g7-inv-prop",
            label_km: "សមាមាត្រច្រាស",
            label_en: "Inverse proportion",
            noteKm: "សមាមាត្រច្រាស",
            noteEn: "Inverse proportion",
            display_latex: String.raw`xy = k \Leftrightarrow x_1 y_1 = x_2 y_2`,
            insert_latex: String.raw`#0 \times #? = #?`,
          },
          {
            id: "g7-speed",
            label_km: "រូបមន្តល្បឿន",
            label_en: "Speed formula",
            noteKm: "ល្បឿនមធ្យម (d: ចម្ងាយ, t: រយៈពេល)",
            noteEn: "Average speed (d: distance, t: time)",
            display_latex: String.raw`v = \frac{d}{t}`,
            insert_latex: String.raw`\frac{#0}{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g7-ch-4",
    title_km: "ពីជគណិត និង សមីការ",
    title_en: "Algebraic Expressions, Equations & Inequalities",
    grades: [7],
    gradeOrder: { 7: 4 },
    solver_supported: true,
    keywords: ["algebra", "expand", "factor", "linear", "equation", "inequality", "ពន្លាត", "កត្តា", "សមីការ", "វិសមីការ"],
    sections: [
      {
        id: "g7-ch4-expand",
        title_km: "ពន្លាត និងដាក់ជាកត្តា",
        title_en: "Expand & Factor",
        try_example: String.raw`(2x+3)(x-4)`,
        keywords: ["expand", "factor", "distributive", "ពន្លាត", "កត្តា"],
        formulas: [
          {
            id: "g7-distributive",
            label_km: "លក្ខណៈបំណែកនៃផលគុណ",
            label_en: "Distributive property",
            display_latex: String.raw`a(b \pm c) = ab \pm ac`,
            insert_latex: String.raw`#0(#? + #?)`,
          },
          {
            id: "g7-foil",
            label_km: "ពន្លាតផលគុណទ្វេធា",
            label_en: "Binomial expansion",
            display_latex: String.raw`(a+b)(c+d) = ac+ad+bc+bd`,
            insert_latex: String.raw`(#0 + #?)(#? + #?)`,
          },
          {
            id: "g7-common-factor",
            label_km: "ដាក់កត្តារួម",
            label_en: "Common factor",
            display_latex: String.raw`ab \pm ac = a(b \pm c)`,
            insert_latex: String.raw`#0(#? + #?)`,
          },
        ],
      },
      {
        id: "g7-ch4-linear",
        title_km: "សមីការ និងវិសមីការដឺក្រេទី ១",
        title_en: "Linear Equations & Inequalities",
        try_example: String.raw`2x - 6 = 0`,
        keywords: ["linear", "equation", "inequality", "សមីការ", "វិសមីការ"],
        formulas: [
          {
            id: "g7-linear-eq",
            label_km: "សមីការដឺក្រេទី ១",
            label_en: "Linear equation",
            display_latex: String.raw`ax + b = 0 \Rightarrow x = -\frac{b}{a}\ (a \ne 0)`,
            insert_latex: String.raw`#0 x + #? = 0`,
          },
          {
            id: "g7-ineq-neg",
            label_km: "គុណវិសមីការនឹងចំនួនអវិជ្ជមាន",
            label_en: "Multiplying inequality by negative",
            noteKm: "គុណចំនួនអវិជ្ជមានត្រូវប្តូរទិសដៅ",
            noteEn: "Multiplying by negative flips sign",
            display_latex: String.raw`a > b,\ c < 0 \Rightarrow ac < bc`,
            insert_latex: String.raw`#0 x + #? > 0`,
          },
        ],
      },
    ],
  },
  {
    id: "g7-ch-5",
    title_km: "ធរណីមាត្រ 2D & 3D",
    title_en: "2D & 3D Geometry",
    grades: [7],
    gradeOrder: { 7: 5 },
    solver_supported: false,
    keywords: ["geometry", "angle", "rectangle", "square", "triangle", "circle", "sector", "cube", "cylinder", "ធរណីមាត្រ", "មុំ", "រង្វង់", "ត្រីកោណ", "ស៊ីឡាំង", "គូប"],
    sections: [
      {
        id: "g7-ch5-angles",
        title_km: "មុំ និងពហុកោណ",
        title_en: "Angles & Polygons",
        keywords: ["angle", "rectangle", "square", "triangle", "perimeter", "area", "មុំ", "ចតុកោណ", "ការ៉េ", "ត្រីកោណ"],
        formulas: [
          {
            id: "g7-comp-angle",
            label_km: "មុំបំពេញគ្នា",
            label_en: "Complementary angles",
            noteKm: "មុំបំពេញ",
            noteEn: "Complementary angles",
            display_latex: String.raw`\alpha + \beta = 90^\circ`,
            insert_latex: String.raw`90 - #0`,
          },
          {
            id: "g7-supp-angle",
            label_km: "មុំបន្ថែមគ្នា",
            label_en: "Supplementary angles",
            noteKm: "មុំបន្ថែម",
            noteEn: "Supplementary angles",
            display_latex: String.raw`\alpha + \beta = 180^\circ`,
            insert_latex: String.raw`180 - #0`,
          },
          {
            id: "g7-rect",
            label_km: "ចតុកោណកែង",
            label_en: "Rectangle perimeter & area",
            noteKm: "ចតុកោណកែង",
            noteEn: "Rectangle",
            display_latex: String.raw`P = 2(a+b),\ S = ab`,
            insert_latex: String.raw`2(#0 + #?)`,
          },
          {
            id: "g7-square",
            label_km: "ការ៉េ",
            label_en: "Square perimeter & area",
            noteKm: "ការេ",
            noteEn: "Square",
            display_latex: String.raw`P = 4a,\ S = a^2`,
            insert_latex: String.raw`(#0)^2`,
          },
          {
            id: "g7-triangle",
            label_km: "ផ្ទៃក្រឡាត្រីកោណ",
            label_en: "Triangle area",
            noteKm: "ត្រីកោណ (b: បាត, h: កម្ពស់)",
            noteEn: "Triangle (b: base, h: height)",
            display_latex: String.raw`S = \frac{bh}{2}`,
            insert_latex: String.raw`\frac{#0 \times #?}{2}`,
          },
        ],
      },
      {
        id: "g7-ch5-circle",
        title_km: "រង្វង់ និងចម្រៀករង្វង់",
        title_en: "Circle & Sector",
        keywords: ["circle", "arc", "sector", "circumference", "រង្វង់", "ធ្នូ", "ចម្រៀក"],
        formulas: [
          {
            id: "g7-circle-c",
            label_km: "បរិមាត្ររង្វង់",
            label_en: "Circumference",
            noteKm: "បរិមាត្ររង្វង់",
            noteEn: "Circumference",
            display_latex: String.raw`C = 2\pi r = \pi D`,
            insert_latex: String.raw`2\pi (#0)`,
          },
          {
            id: "g7-circle-s",
            label_km: "ផ្ទៃក្រឡារង្វង់",
            label_en: "Circle area",
            noteKm: "ផ្ទៃក្រឡាថាស",
            noteEn: "Area of disk",
            display_latex: String.raw`S = \pi r^2`,
            insert_latex: String.raw`\pi (#0)^2`,
          },
          {
            id: "g7-arc-len",
            label_km: "ប្រវែងធ្នូរង្វង់",
            label_en: "Arc length",
            noteKm: "ប្រវែងធ្នូ",
            noteEn: "Arc length",
            display_latex: String.raw`L = \pi r \frac{\alpha^\circ}{180^\circ}`,
            insert_latex: String.raw`\pi (#0) \frac{#?}{180}`,
          },
          {
            id: "g7-sector-s",
            label_km: "ផ្ទៃក្រឡាចម្រៀករង្វង់",
            label_en: "Sector area",
            noteKm: "ផ្ទៃក្រឡាចម្រៀកថាស",
            noteEn: "Sector area",
            display_latex: String.raw`S_{\text{sector}} = \pi r^2 \frac{\alpha^\circ}{360^\circ}`,
            insert_latex: String.raw`\pi (#0)^2 \frac{#?}{360}`,
          },
        ],
      },
      {
        id: "g7-ch5-solids",
        title_km: "រូបធរណីមាត្រក្នុងលំហ",
        title_en: "3D Solids",
        keywords: ["cube", "cuboid", "prism", "cylinder", "volume", "surface", "គូប", "ប្រអប់", "ស៊ីឡាំង", "មាឌ"],
        formulas: [
          {
            id: "g7-cube",
            label_km: "គូប",
            label_en: "Cube surface & volume",
            noteKm: "គូប (a: ទ្រនុង)",
            noteEn: "Cube (a: edge)",
            display_latex: String.raw`S_T = 6a^2,\ V = a^3`,
            insert_latex: String.raw`(#0)^3`,
          },
          {
            id: "g7-cuboid",
            label_km: "ប្រលេពីប៉ែតកែង",
            label_en: "Rectangular prism",
            noteKm: "ប្រលេពីប៉ែតកែង",
            noteEn: "Rectangular prism",
            display_latex: String.raw`S_T = 2(ab+bc+ca),\ V = abc`,
            insert_latex: String.raw`#0 \times #? \times #?`,
          },
          {
            id: "g7-cylinder",
            label_km: "ស៊ីឡាំង",
            label_en: "Cylinder surface & volume",
            noteKm: "ស៊ីឡាំង (r: កាំ, h: កម្ពស់)",
            noteEn: "Cylinder (r: radius, h: height)",
            display_latex: String.raw`S_L = 2\pi rh,\ S_T = 2\pi r(h+r),\ V = \pi r^2 h`,
            insert_latex: String.raw`\pi (#0)^2 (#?)`,
          },
        ],
      },
    ],
  },
  {
    id: "g7-ch-6",
    title_km: "ប្រូបាប និង ក្រាបផ្ចិត",
    title_en: "Probability & Pie Charts",
    grades: [7],
    gradeOrder: { 7: 6 },
    solver_supported: false,
    keywords: ["probability", "pie", "chart", "statistics", "ប្រូបាប", "ក្រាបផ្ចិត", "ស្ថិតិ"],
    sections: [
      {
        id: "g7-ch6-prob",
        title_km: "ប្រូបាប និងមុំក្រាបផ្ចិត",
        title_en: "Probability & Pie Chart Angle",
        formulas: [
          {
            id: "g7-prob-basic",
            label_km: "រូបមន្តប្រូបាប",
            label_en: "Basic probability",
            noteKm: "ប្រូបាប (ករណីស្រប / ករណីអាច)",
            noteEn: "Probability (favorable / total)",
            display_latex: String.raw`P(A) = \frac{n(A)}{n(S)}\ (0 \le P(A) \le 1)`,
            insert_latex: String.raw`\frac{#0}{#?}`,
          },
          {
            id: "g7-pie-angle",
            label_km: "មុំក្រាបផ្ចិត",
            label_en: "Pie chart angle",
            noteKm: "មុំផ្ចិតក្រាបផ្ចិត",
            noteEn: "Pie chart central angle",
            display_latex: String.raw`\alpha = \frac{f}{N} \times 360^\circ`,
            insert_latex: String.raw`\frac{#0}{#?} \times 360`,
          },
        ],
      },
    ],
  },

  // =========================================================================
  // GRADE 8 CURATED CHAPTERS (MoEYS Grade 8)
  // =========================================================================
  {
    id: "g8-ch-1",
    title_km: "ស្វ័យគុណ និង កន្សោមសនិទាន",
    title_en: "Exponents & Rational Expressions",
    grades: [8],
    gradeOrder: { 8: 1 },
    solver_supported: false,
    keywords: ["exponent", "power", "scientific", "notation", "zero", "ស្វ័យគុណ", "ទម្រង់វិទ្យាសាស្ត្រ", "កន្សោមសនិទាន"],
    sections: [
      {
        id: "g8-ch1-exp",
        title_km: "ច្បាប់ស្វ័យគុណ",
        title_en: "Exponent Laws",
        keywords: ["exponent", "power", "root", "ស្វ័យគុណ", "ឫស"],
        formulas: [
          {
            id: "g8-exp-mul-div",
            label_km: "ផលគុណ និងផលចែកស្វ័យគុណ",
            label_en: "Product & quotient of powers",
            display_latex: String.raw`a^m \cdot a^n = a^{m+n}, \quad \frac{a^m}{a^n} = a^{m-n}`,
            insert_latex: String.raw`(#0)^{#?}`,
          },
          {
            id: "g8-exp-pow-prod",
            label_km: "ស្វ័យគុណនៃស្វ័យគុណ និងផលគុណ",
            label_en: "Power of power & product",
            display_latex: String.raw`(a^m)^n = a^{mn}, \quad (ab)^n = a^n b^n`,
            insert_latex: String.raw`(#0)^{#?}`,
          },
          {
            id: "g8-exp-neg-zero",
            label_km: "ស្វ័យគុណអវិជ្ជមាន ស្វ័យគុណសូន្យ និងឫស",
            label_en: "Negative, zero & root exponents",
            display_latex: String.raw`a^{-n} = \frac{1}{a^n}, \quad a^0 = 1, \quad \sqrt[n]{a^n} = a^{\frac{n}{n}}`,
            insert_latex: String.raw`\frac{1}{(#0)^{#?}}`,
          },
        ],
      },
      {
        id: "g8-ch1-sci-zero",
        title_km: "ទម្រង់ស្វ័យគុណគោល ១០ និងផលគុណសូន្យ",
        title_en: "Scientific Notation & Zero-Product Rule",
        keywords: ["scientific", "notation", "zero product", "ស្វ័យគុណគោល១០", "ផលគុណសូន្យ"],
        formulas: [
          {
            id: "g8-sci-notation",
            label_km: "ទម្រង់ស្វ័យគុណគោល ១០",
            label_en: "Scientific notation",
            noteKm: "ទម្រង់ស្វ័យគុណគោល ១០",
            noteEn: "Scientific notation",
            display_latex: String.raw`A \times 10^n\ (1 \le A < 10,\ n \in \mathbb{Z})`,
            insert_latex: String.raw`#0 \times 10^{#?}`,
          },
          {
            id: "g8-zero-product",
            label_km: "សមីការផលគុណសូន្យ",
            label_en: "Zero-product rule",
            display_latex: String.raw`ab = 0 \Leftrightarrow a = 0 \text{ ឬ } b = 0`,
            insert_latex: String.raw`(#0)(#?) = 0`,
          },
        ],
      },
    ],
  },
  {
    id: "g8-ch-2",
    title_km: "ឯកសណ្ឋាន និង ផលធៀប",
    title_en: "Proportions & Percentages",
    grades: [8],
    gradeOrder: { 8: 2 },
    solver_supported: false,
    keywords: ["proportion", "ratio", "percentage", "increase", "decrease", "ឯកសណ្ឋាន", "ផលធៀប", "សមាមាត្រ", "ភាគរយ"],
    sections: [
      {
        id: "g8-ch2-prop",
        title_km: "សមាមាត្រស្រប និងច្រាស",
        title_en: "Direct & Inverse Proportion",
        formulas: [
          {
            id: "g8-prop-direct",
            label_km: "សមាមាត្រស្រប",
            label_en: "Direct proportion",
            display_latex: String.raw`y = ax, \quad x_1 y_2 = x_2 y_1`,
            insert_latex: String.raw`y = #0 x`,
          },
          {
            id: "g8-prop-series",
            label_km: "ផលធៀបស្មើគ្នា និងសមាមាត្រច្រាស",
            label_en: "Equal ratios & inverse proportion",
            display_latex: String.raw`\frac{y_1}{x_1} = \frac{y_2}{x_2} = \frac{y_1 + y_2}{x_1 + x_2}, \quad xy = a`,
            insert_latex: String.raw`\frac{#0}{#?} = \frac{#?}{#?}`,
          },
        ],
      },
      {
        id: "g8-ch2-pct-change",
        title_km: "ភាគរយកើន និងភាគរយថយ",
        title_en: "Percentage Change",
        formulas: [
          {
            id: "g8-pct-inc",
            label_km: "ភាគរយកើន",
            label_en: "Percent increase",
            noteKm: "ភាគរយកើន (a → b)",
            noteEn: "Percent increase (a to b)",
            display_latex: String.raw`\frac{b - a}{a} \times 100\%`,
            insert_latex: String.raw`\frac{#0 - #?}{#?} \times 100`,
          },
          {
            id: "g8-pct-dec",
            label_km: "ភាគរយថយ",
            label_en: "Percent decrease",
            noteKm: "ភាគរយថយ (b → a)",
            noteEn: "Percent decrease (b to a)",
            display_latex: String.raw`\frac{b - a}{b} \times 100\%`,
            insert_latex: String.raw`\frac{#0 - #?}{#0} \times 100`,
          },
        ],
      },
    ],
  },
  {
    id: "g8-ch-3",
    title_km: "រង្វាស់រង្វាល់ និង ដង់ស៊ីតេ",
    title_en: "Units & Density",
    grades: [8],
    gradeOrder: { 8: 3 },
    solver_supported: false,
    keywords: ["units", "density", "mass", "volume", "cylinder", "wire", "ដង់ស៊ីតេ", "ម៉ាសមាឌ", "ស៊ីឡាំង", "រង្វាស់"],
    sections: [
      {
        id: "g8-ch3-density",
        title_km: "លួស ម៉ាសស៊ីឡាំង និងដង់ស៊ីតេ",
        title_en: "Wire, Cylinder Mass & Density",
        formulas: [
          {
            id: "g8-cyl-section-vol",
            label_km: "ផ្ទៃមុខកាត់ និងមាឌស៊ីឡាំងតាមអង្កត់ផ្ចិត",
            label_en: "Cross-section & cylinder volume",
            noteKm: "d: អង្កត់ផ្ចិត, l: ប្រវែង",
            noteEn: "d: diameter, l: length",
            display_latex: String.raw`S = \pi \frac{d^2}{4}, \quad V = \pi \frac{d^2}{4} l`,
            insert_latex: String.raw`\pi \frac{(#0)^2}{4} (#?)`,
          },
          {
            id: "g8-cyl-mass",
            label_km: "ម៉ាសស៊ីឡាំង",
            label_en: "Cylinder mass",
            noteKm: "d: អង្កត់ផ្ចិត, l: ប្រវែង, μ: ម៉ាសមាឌ",
            noteEn: "d: diameter, l: length, μ: density",
            display_latex: String.raw`m = V \times \mu = \pi \frac{d^2}{4} l \mu`,
            insert_latex: String.raw`\pi \frac{(#0)^2}{4} (#?)(#?)`,
          },
          {
            id: "g8-density-ratios",
            label_km: "ដង់ស៊ីតេផ្ទៃ និងម៉ាសមាឌ",
            label_en: "Surface & volume density",
            noteKm: "d: ម៉ាសលើផ្ទៃ, μ: ម៉ាសមាឌ",
            noteEn: "d: area density, μ: volume density",
            display_latex: String.raw`d = \frac{m}{S}, \quad \mu = \frac{m}{V}`,
            insert_latex: String.raw`\frac{#0}{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g8-ch-4",
    title_km: "ស្ថិតិ និង ធរណីមាត្រ",
    title_en: "Statistics & 2D Polygons",
    grades: [8],
    gradeOrder: { 8: 4 },
    solver_supported: false,
    keywords: ["statistics", "mean", "median", "parallelogram", "rhombus", "trapezoid", "area", "ស្ថិតិ", "មធ្យម", "មេដ្យាន", "ប្រលេឡូក្រាម", "ចតុកោណព្នាយ"],
    sections: [
      {
        id: "g8-ch4-stats",
        title_km: "ស្ថិតិមូលដ្ឋាន",
        title_en: "Mean & Median Position",
        formulas: [
          {
            id: "g8-mean-median",
            label_km: "មធ្យម និងទីតាំងមេដ្យាន",
            label_en: "Mean & median index",
            noteKm: "មធ្យម និងទីតាំងមេដ្យាន",
            noteEn: "Mean & median index",
            display_latex: String.raw`\bar{x} = \frac{x_1 + x_2 + \dots + x_n}{n}, \quad \text{pos} = \frac{n+1}{2}`,
            insert_latex: String.raw`\frac{#0 + #?}{#?}`,
          },
        ],
      },
      {
        id: "g8-ch4-polygons",
        title_km: "ផ្ទៃក្រឡាពហុកោណ 2D",
        title_en: "2D Polygon Areas",
        formulas: [
          {
            id: "g8-area-parallelogram",
            label_km: "ផ្ទៃក្រឡាប្រលេឡូក្រាម",
            label_en: "Parallelogram area",
            noteKm: "ប្រលេឡូក្រាម",
            noteEn: "Parallelogram",
            display_latex: String.raw`S = bh`,
            insert_latex: String.raw`#0 \times #?`,
          },
          {
            id: "g8-area-rhombus",
            label_km: "ផ្ទៃក្រឡាចតុកោណស្មើ",
            label_en: "Rhombus area",
            noteKm: "ចតុកោណស្មើ",
            noteEn: "Rhombus",
            display_latex: String.raw`S = \frac{1}{2} d d'`,
            insert_latex: String.raw`\frac{1}{2}(#0)(#?)`,
          },
          {
            id: "g8-area-trapezoid",
            label_km: "ផ្ទៃក្រឡាចតុកោណព្នាយ",
            label_en: "Trapezoid area",
            noteKm: "ចតុកោណព្នាយ",
            noteEn: "Trapezoid",
            display_latex: String.raw`S = \frac{(b + b')h}{2}`,
            insert_latex: String.raw`\frac{(#0 + #?)(#?)}{2}`,
          },
        ],
      },
    ],
  },

  // =========================================================================
  // GRADE 9 CURATED CHAPTERS (MoEYS Grade 9, plus shared [8, 9] identities)
  // =========================================================================
  {
    id: "g9-ch-1",
    title_km: "ចំនួនអសនិទាន និង សមាមាត្រ",
    title_en: "Radicals, Proportions & Interest",
    grades: [9],
    gradeOrder: { 9: 1 },
    solver_supported: false,
    keywords: ["radical", "root", "irrational", "compound", "interest", "ចំនួនអសនិទាន", "ឫស", "ការប្រាក់សមាស"],
    sections: [
      {
        id: "g9-ch1-roots",
        title_km: "ឫសការ៉េ និងឫសគីប",
        title_en: "Square & Cube Roots",
        formulas: [
          {
            id: "g9-root-sq",
            label_km: "ឫសការ៉េ",
            label_en: "Square root",
            display_latex: String.raw`x^2 = a \Rightarrow x = \pm\sqrt{a}\ (a > 0)`,
            insert_latex: String.raw`\sqrt{#0}`,
          },
          {
            id: "g9-root-cube",
            label_km: "ឫសគីប",
            label_en: "Cube root",
            display_latex: String.raw`x^3 = a \Rightarrow x = \sqrt[3]{a}`,
            insert_latex: String.raw`\sqrt[3]{#0}`,
          },
        ],
      },
      {
        id: "g9-ch1-interest",
        title_km: "ការប្រាក់សមាស",
        title_en: "Compound Interest",
        formulas: [
          {
            id: "g9-compound-interest",
            label_km: "រូបមន្តការប្រាក់សមាស",
            label_en: "Compound interest",
            noteKm: "P₀: ដើម, r: អត្រា, t: ឆ្នាំ",
            noteEn: "P₀: principal, r: rate, t: years",
            display_latex: String.raw`P = P_0(1 + r)^t`,
            insert_latex: String.raw`#0(1 + #?)^{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g9-ch-2",
    title_km: "សមភាពពហុធា",
    title_en: "Polynomial Identities",
    grades: [8, 9],
    gradeOrder: { 8: 5, 9: 2 },
    solver_supported: true,
    keywords: ["polynomial", "identity", "expand", "factor", "cube", "square", "សមភាពពហុធា", "អត្តសញ្ញាណ"],
    sections: [
      {
        id: "g9-ch2-identities",
        title_km: "អត្តសញ្ញាណគួរចងចាំ",
        title_en: "Notable Polynomial Identities",
        try_example: String.raw`(x - 3)^2`,
        formulas: [
          {
            id: "g89-id-sq-sum",
            label_km: "ការ៉េនៃផលបូក និងផលដក",
            label_en: "Square of sum & difference",
            display_latex: String.raw`(a+b)^2 = a^2 + 2ab + b^2, \quad (a-b)^2 = a^2 - 2ab + b^2`,
            insert_latex: String.raw`(#0 + #?)^2`,
          },
          {
            id: "g89-id-diff-sq",
            label_km: "ផលដកនៃពីរការ៉េ",
            label_en: "Difference of squares",
            display_latex: String.raw`(a-b)(a+b) = a^2 - b^2`,
            insert_latex: String.raw`(#0 - #?)(#0 + #?)`,
          },
          {
            id: "g89-id-cube-binom",
            label_km: "គីបនៃផលបូក និងផលដក",
            label_en: "Cube of sum & difference",
            display_latex: String.raw`(a+b)^3 = a^3 + 3a^2 b + 3ab^2 + b^3, \quad (a-b)^3 = a^3 - 3a^2 b + 3ab^2 - b^3`,
            insert_latex: String.raw`(#0 + #?)^3`,
          },
          {
            id: "g89-id-sum-diff-cube",
            label_km: "ផលបូក និងផលដកនៃពីរគីប",
            label_en: "Sum & difference of cubes",
            display_latex: String.raw`(a-b)(a^2 + ab + b^2) = a^3 - b^3, \quad (a+b)(a^2 - ab + b^2) = a^3 + b^3`,
            insert_latex: String.raw`#0^3 - #?^3`,
          },
          {
            id: "g89-id-trinomial-sq",
            label_km: "ការ៉េនៃត្រីធា",
            label_en: "Square of a trinomial",
            display_latex: String.raw`(a+b+c)^2 = a^2 + b^2 + c^2 + 2ab + 2bc + 2ac`,
            insert_latex: String.raw`(#0 + #? + #?)^2`,
          },
        ],
      },
    ],
  },
  {
    id: "g9-ch-3",
    title_km: "ស្ថិតិ និង ប្រូបាប",
    title_en: "Statistics & Probability",
    grades: [9],
    gradeOrder: { 9: 3 },
    solver_supported: false,
    keywords: ["statistics", "weighted", "mean", "frequency", "probability", "complement", "ស្ថិតិ", "ប្រេកង់", "ប្រូបាប"],
    sections: [
      {
        id: "g9-ch3-stats-prob",
        title_km: "មធ្យមមានប្រេកង់ និងប្រូបាប",
        title_en: "Weighted Mean & Complement Rule",
        formulas: [
          {
            id: "g9-weighted-mean",
            label_km: "មធ្យមទិន្នន័យមានប្រេកង់",
            label_en: "Frequency-weighted mean",
            noteKm: "មធ្យមទិន្នន័យមានប្រេកង់",
            noteEn: "Frequency-weighted mean",
            display_latex: String.raw`\bar{x} = \frac{\sum x_i f_i}{\sum f_i}`,
            insert_latex: String.raw`\frac{#0}{#?}`,
          },
          {
            id: "g9-prob-comp",
            label_km: "ប្រូបាបព្រឹត្តិការណ៍ផ្ទុយ",
            label_en: "Complementary probability",
            noteKm: "ប្រូបាបព្រឹត្តិការណ៍ផ្ទុយ",
            noteEn: "Complementary probability",
            display_latex: String.raw`p + p' = 1`,
            insert_latex: String.raw`1 - #0`,
          },
        ],
      },
    ],
  },
  {
    id: "g9-ch-4",
    title_km: "ធរណីមាត្រវិភាគ 2D និង ប្រព័ន្ធសមីការ",
    title_en: "Coordinate Geometry & 2×2 Systems",
    grades: [9],
    gradeOrder: { 9: 4 },
    solver_supported: true,
    keywords: ["coordinate", "distance", "midpoint", "slope", "line", "parallel", "perpendicular", "cramer", "system", "បន្ទាត់", "ប្រព័ន្ធសមីការ", "ក្រាមែរ"],
    sections: [
      {
        id: "g9-ch4-coord",
        title_km: "ចម្ងាយ និងចំណុចកណ្តាល 2D",
        title_en: "Distance & Midpoint",
        formulas: [
          {
            id: "g9-dist-2d",
            label_km: "ចម្ងាយរវាងពីរចំណុច",
            label_en: "Distance between two points",
            display_latex: String.raw`AB = \sqrt{(x_2-x_1)^2 + (y_2-y_1)^2}`,
            insert_latex: String.raw`\sqrt{(#0 - #?)^2 + (#? - #?)^2}`,
          },
          {
            id: "g9-mid-2d",
            label_km: "ចំណុចកណ្តាលអង្កត់",
            label_en: "Midpoint of segment",
            display_latex: String.raw`I\left(\frac{x_1+x_2}{2}, \frac{y_1+y_2}{2}\right)`,
            insert_latex: String.raw`\left(\frac{#0+#?}{2}, \frac{#?+#?}{2}\right)`,
          },
        ],
      },
      {
        id: "g9-ch4-lines",
        title_km: "សមីការបន្ទាត់ និងមេគុណប្រាប់ទិស",
        title_en: "Lines & Slopes",
        formulas: [
          {
            id: "g9-line-eqs",
            label_km: "សមីការបន្ទាត់ និងមេគុណប្រាប់ទិស",
            label_en: "Line equations & slope",
            display_latex: String.raw`y = ax + b, \quad y - y_0 = a(x - x_0), \quad a = \frac{y_B - y_A}{x_B - x_A}`,
            insert_latex: String.raw`\frac{#0 - #?}{#? - #?}`,
          },
          {
            id: "g9-line-parallel",
            label_km: "បន្ទាត់ស្របគ្នា",
            label_en: "Parallel lines",
            noteKm: "ស្របគ្នា",
            noteEn: "Parallel",
            display_latex: String.raw`a = a'`,
            insert_latex: String.raw`y = #0 x + #?`,
          },
          {
            id: "g9-line-perp",
            label_km: "បន្ទាត់កែងគ្នា",
            label_en: "Perpendicular lines",
            noteKm: "កែងគ្នា",
            noteEn: "Perpendicular",
            display_latex: String.raw`a \cdot a' = -1`,
            insert_latex: String.raw`-\frac{1}{#0}`,
          },
        ],
      },
      {
        id: "g9-ch4-cramer",
        title_km: "ប្រព័ន្ធសមីការ ២×២ (វិធីក្រាមែរ)",
        title_en: "2×2 Linear Systems (Cramer's Rule)",
        try_example: String.raw`2x + y = 5, x - y = 1`,
        formulas: [
          {
            id: "g9-cramer-dets",
            label_km: "ដេទែមីណង់ក្រាមែរ",
            label_en: "Cramer determinants",
            noteKm: "ប្រព័ន្ធ ax+by=c, a'x+b'y=c'",
            noteEn: "Cramer's rule for 2×2 linear system",
            display_latex: String.raw`D = ab' - a'b, \quad D_x = cb' - c'b, \quad D_y = ac' - a'c`,
            insert_latex: String.raw`#0 x + #? y = #?, #? x + #? y = #?`,
          },
          {
            id: "g9-cramer-sol",
            label_km: "ចម្លើយប្រព័ន្ធសមីការ",
            label_en: "Cramer's solution",
            display_latex: String.raw`x = \frac{D_x}{D},\ y = \frac{D_y}{D}\ (D \ne 0)`,
            insert_latex: String.raw`\frac{#0}{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g9-ch-5",
    title_km: "ពីតាគ័រ និង រង្វង់",
    title_en: "Pythagoras & Circles",
    grades: [9],
    gradeOrder: { 9: 5 },
    solver_supported: false,
    keywords: ["pythagoras", "circle", "tangent", "quadrilateral", "intersecting", "ពីតាគ័រ", "រង្វង់", "បន្ទាត់ប៉ះ"],
    sections: [
      {
        id: "g9-ch5-pyth-tang",
        title_km: "ពីតាគ័រ និងបន្ទាត់ប៉ះរង្វង់",
        title_en: "Pythagoras & Tangents",
        formulas: [
          {
            id: "g9-pythagoras",
            label_km: "ទ្រឹស្តីបទពីតាគ័រ",
            label_en: "Pythagorean theorem",
            noteKm: "ទ្រឹស្តីបទពីតាគ័រ",
            noteEn: "Pythagorean theorem",
            display_latex: String.raw`c^2 = a^2 + b^2`,
            insert_latex: String.raw`\sqrt{(#0)^2 + (#?)^2}`,
          },
          {
            id: "g9-tangents-quad",
            label_km: "បន្ទាត់ប៉ះ និងចតុកោណចារឹកក្រៅរង្វង់",
            label_en: "Equal tangents & circumscribed quad",
            noteKm: "បន្ទាត់ប៉ះ និងចតុកោណចារឹកក្រៅរង្វង់",
            noteEn: "Equal tangents & circumscribed quad",
            display_latex: String.raw`AB = AC, \quad AB + CD = AD + BC`,
            insert_latex: String.raw`#0 + #? = #? + #?`,
          },
        ],
      },
      {
        id: "g9-ch5-circle-pos",
        title_km: "ទីតាំងធៀបនៃរង្វង់ពីរ",
        title_en: "Relative Circle Positions",
        formulas: [
          {
            id: "g9-circ-disjoint",
            label_km: "រង្វង់ពីរដាច់ពីគ្នា",
            label_en: "Disjoint exterior circles",
            noteKm: "ដាច់ពីគ្នា",
            noteEn: "Disjoint exterior",
            display_latex: String.raw`d > r + r'`,
            insert_latex: String.raw`#0 + #?`,
          },
          {
            id: "g9-circ-ext-tan",
            label_km: "រង្វង់ពីរប៉ះក្រៅគ្នា",
            label_en: "Externally tangent circles",
            noteKm: "ប៉ះក្រៅ",
            noteEn: "Externally tangent",
            display_latex: String.raw`d = r + r'`,
            insert_latex: String.raw`#0 + #?`,
          },
          {
            id: "g9-circ-intersect",
            label_km: "រង្វង់ពីរកាត់គ្នា ២ ចំណុច",
            label_en: "Intersecting circles",
            noteKm: "កាត់គ្នា ២ ចំណុច",
            noteEn: "Intersecting",
            display_latex: String.raw`|r - r'| < d < r + r'`,
            insert_latex: String.raw`|#0 - #?|`,
          },
          {
            id: "g9-circ-int-tan",
            label_km: "រង្វង់ពីរប៉ះក្នុងគ្នា",
            label_en: "Internally tangent circles",
            noteKm: "ប៉ះក្នុង",
            noteEn: "Internally tangent",
            display_latex: String.raw`d = |r - r'|`,
            insert_latex: String.raw`|#0 - #?|`,
          },
          {
            id: "g9-circ-nested",
            label_km: "រង្វង់មួយនៅក្នុងរង្វង់មួយទៀត",
            label_en: "Nested interior circles",
            noteKm: "នៅក្នុងគ្នា",
            noteEn: "Nested interior",
            display_latex: String.raw`d < |r - r'|`,
            insert_latex: String.raw`|#0 - #?|`,
          },
        ],
      },
    ],
  },

  // =========================================================================
  // GRADE 10 CURATED CHAPTERS (MoEYS Grade 10)
  // =========================================================================
  {
    id: "g10-ch-1",
    title_km: "តក្កវិទ្យា សំណុំ និង ពហុធា",
    title_en: "Logic, Sets & Polynomials",
    grades: [10],
    gradeOrder: { 10: 1 },
    solver_supported: false,
    keywords: ["logic", "demorgan", "sets", "union", "intersection", "remainder", "polynomial", "តក្កវិទ្យា", "សំណុំ", "ពហុធា", "សំណល់"],
    sections: [
      {
        id: "g10-ch1-logic-sets",
        title_km: "តក្កវិទ្យា និងសំណុំ",
        title_en: "Logic & Sets",
        formulas: [
          {
            id: "g10-demorgan",
            label_km: "ច្បាប់ដឺម័រហ្គង់",
            label_en: "De Morgan's laws",
            display_latex: String.raw`\overline{p \land q} \equiv \bar{p} \lor \bar{q}, \quad \overline{p \lor q} \equiv \bar{p} \land \bar{q}`,
            insert_latex: String.raw`\overline{p \land q}`,
          },
          {
            id: "g10-incl-excl",
            label_km: "ចំនួនធាតុប្រជុំសំណុំ",
            label_en: "Inclusion-exclusion principle",
            display_latex: String.raw`n(A \cup B) = n(A) + n(B) - n(A \cap B)`,
            insert_latex: String.raw`#0 + #? - #?`,
          },
        ],
      },
      {
        id: "g10-ch1-poly",
        title_km: "ទ្រឹស្តីបទសំណល់",
        title_en: "Remainder & Factor Theorem",
        formulas: [
          {
            id: "g10-remainder",
            label_km: "ទ្រឹស្តីបទសំណល់",
            label_en: "Remainder theorem",
            noteKm: "សំណល់ចែកនឹង (x - a)",
            noteEn: "Remainder theorem",
            display_latex: String.raw`R = f(a)`,
            insert_latex: String.raw`f(#0)`,
          },
        ],
      },
    ],
  },
  {
    id: "g10-ch-2",
    title_km: "សមីការ និង វិសមីការដឺក្រេទី ២",
    title_en: "Quadratics & Inequalities",
    grades: [10],
    gradeOrder: { 10: 2 },
    solver_supported: true,
    keywords: ["quadratic", "delta", "vieta", "amgm", "cauchy", "inequality", "សមីការដឺក្រេទី២", "វិសមីការកូស៊ី", "វិយែត"],
    sections: [
      {
        id: "g10-ch2-quad",
        title_km: "សមីការដឺក្រេទី ២ និងវិយែត",
        title_en: "Discriminant, Vieta & Factored Form",
        try_example: String.raw`x^2 - 5x + 6 = 0`,
        formulas: [
          {
            id: "g10-quad-vieta",
            label_km: "ឌីស្គ្រីមីណង់ និងវិយែត",
            label_en: "Discriminant & Vieta formulas",
            display_latex: String.raw`\Delta = b^2 - 4ac, \quad S = -\frac{b}{a}, \quad P = \frac{c}{a}, \quad x^2 - Sx + P = 0`,
            insert_latex: String.raw`#0 x^2 + #? x + #? = 0`,
          },
          {
            id: "g10-quad-factored",
            label_km: "ទម្រង់កត្តាត្រីធាដឺក្រេទី ២",
            label_en: "Factored quadratic form",
            display_latex: String.raw`ax^2 + bx + c = a(x - \alpha)(x - \beta)`,
            insert_latex: String.raw`#0(x - #?)(x - #?)`,
          },
        ],
      },
      {
        id: "g10-ch2-amgm",
        title_km: "វិសមីការកូស៊ី (AM-GM)",
        title_en: "AM-GM Inequality",
        formulas: [
          {
            id: "g10-amgm-2",
            label_km: "វិសមីការកូស៊ី ២ តួ",
            label_en: "2-variable AM-GM",
            noteKm: "វិសមីការកូស៊ី",
            noteEn: "AM-GM inequality",
            display_latex: String.raw`a + b \ge 2\sqrt{ab}\ (a, b \ge 0)`,
            insert_latex: String.raw`2\sqrt{#0 \cdot #?}`,
          },
          {
            id: "g10-amgm-3",
            label_km: "វិសមីការកូស៊ី ៣ តួ",
            label_en: "3-variable AM-GM",
            noteKm: "វិសមីការកូស៊ី",
            noteEn: "AM-GM inequality",
            display_latex: String.raw`a + b + c \ge 3\sqrt[3]{abc}\ (a, b, c \ge 0)`,
            insert_latex: String.raw`3\sqrt[3]{#0 \cdot #? \cdot #?}`,
          },
        ],
      },
    ],
  },
  {
    id: "g10-ch-3",
    title_km: "ធរណីមាត្រវិភាគ 2D និង អនុគមន៍",
    title_en: "Coord Geometry & Functions",
    grades: [10],
    gradeOrder: { 10: 3 },
    solver_supported: false,
    keywords: ["distance", "line", "parabola", "vertex", "composition", "function", "ចម្ងាយ", "ប៉ារ៉ាបូល", "កំពូល", "បណ្តាក់អនុគមន៍"],
    sections: [
      {
        id: "g10-ch3-coord-fn",
        title_km: "ចម្ងាយ ប៉ារ៉ាបូល និងបណ្តាក់អនុគមន៍",
        title_en: "Distance, Parabola Vertex & Composition",
        formulas: [
          {
            id: "g10-pt-line-dist",
            label_km: "ចម្ងាយពីចំណុចទៅបន្ទាត់ 2D",
            label_en: "Point-to-line distance",
            display_latex: String.raw`d = \frac{|ax_1 + by_1 + c|}{\sqrt{a^2 + b^2}}`,
            insert_latex: String.raw`\frac{|#0|}{\sqrt{(#?)^2 + (#?)^2}}`,
          },
          {
            id: "g10-parabola-vertex",
            label_km: "កូអរដោនេកំពូលប៉ារ៉ាបូល",
            label_en: "Parabola vertex",
            noteKm: "កំពូលប៉ារ៉ាបូល",
            noteEn: "Parabola vertex",
            display_latex: String.raw`p = -\frac{b}{2a},\quad q = -\frac{\Delta}{4a}`,
            insert_latex: String.raw`-\frac{#0}{2(#?)}`,
          },
          {
            id: "g10-fn-comp",
            label_km: "អនុគមន៍បណ្តាក់",
            label_en: "Function composition",
            display_latex: String.raw`(f \circ g)(x) = f(g(x))`,
            insert_latex: String.raw`f(g(#0))`,
          },
        ],
      },
    ],
  },
  {
    id: "g10-ch-4",
    title_km: "ត្រីកោណមាត្រ និង វ៉ិចទ័រ 2D",
    title_en: "Trigonometry & 2D Vectors",
    grades: [10],
    gradeOrder: { 10: 4 },
    solver_supported: false,
    has_unit_circle: true,
    unit_circle_grades: [10],
    keywords: ["sin", "cos", "law of sines", "law of cosines", "heron", "vector", "dot", "centroid", "ត្រីកោណមាត្រ", "អេរ៉ុង", "វ៉ិចទ័រ", "ទីប្រជុំទម្ងន់"],
    sections: [
      {
        id: "g10-ch4-trig",
        title_km: "ទ្រឹស្តីបទស៊ីនុស កូស៊ីនុស និងអេរ៉ុង",
        title_en: "Law of Sines, Cosines & Heron",
        formulas: [
          {
            id: "g10-law-sines",
            label_km: "ទ្រឹស្តីបទស៊ីនុស",
            label_en: "Law of Sines",
            display_latex: String.raw`\frac{a}{\sin A} = \frac{b}{\sin B} = \frac{c}{\sin C} = 2R`,
            insert_latex: String.raw`\frac{#0}{\sin(#?)}`,
          },
          {
            id: "g10-law-cosines",
            label_km: "ទ្រឹស្តីបទកូស៊ីនុស",
            label_en: "Law of Cosines",
            display_latex: String.raw`a^2 = b^2 + c^2 - 2bc\cos A`,
            insert_latex: String.raw`(#0)^2 + (#?)^2 - 2(#0)(#?)\cos(#?)`,
          },
          {
            id: "g10-heron",
            label_km: "រូបមន្តអេរ៉ុង",
            label_en: "Heron's formula",
            noteKm: "p = (a+b+c)/2",
            noteEn: "Semiperimeter p",
            display_latex: String.raw`S = \sqrt{p(p-a)(p-b)(p-c)}`,
            insert_latex: String.raw`\sqrt{#0(#0 - #?)(#0 - #?)(#0 - #?)}`,
          },
        ],
      },
      {
        id: "g10-ch4-vec2d",
        title_km: "វ៉ិចទ័រក្នុងប្លង់ 2D",
        title_en: "2D Vectors & Centroid",
        formulas: [
          {
            id: "g10-dot-2d",
            label_km: "ផលគុណស្កាលែក្នុងប្លង់ 2D",
            label_en: "2D vector dot product",
            display_latex: String.raw`\vec{u}\cdot\vec{v} = xx' + yy'`,
            insert_latex: String.raw`#0 \cdot #? + #? \cdot #?`,
          },
          {
            id: "g10-centroid",
            label_km: "ទីប្រជុំទម្ងន់ត្រីកោណ",
            label_en: "Triangle centroid vector identity",
            display_latex: String.raw`\vec{GA} + \vec{GB} + \vec{GC} = \vec{0}`,
            insert_latex: String.raw`\frac{#0 + #? + #?}{3}`,
          },
        ],
      },
    ],
  },

  // =========================================================================
  // GRADES 11–12 & SHARED BACII CHAPTERS (ALL EXISTING IDs PRESERVED VERBATIM)
  // =========================================================================
  {
    id: "ch-1",
    title_km: "លីមីត និងភាពជាប់",
    title_en: "Limits & Continuity",
    grades: [11, 12],
    gradeOrder: { 11: 4, 12: 1 },
    solver_supported: true,
    keywords: ["limit", "lim", "continuity", "euler", "sin", "tan", "cos", "លីមីត", "ភាពជាប់"],
    sections: [
      {
        id: "ch1-trig-limits",
        title_km: "លីមីតត្រីកោណមាត្រគោល",
        title_en: "Standard Trigonometric Limits",
        try_example: String.raw`\lim_{x \to 0} \frac{\sin(3x)}{x}`,
        formulas: [
          {
            id: "lim-sin-x",
            label_km: "លីមីតស៊ីនុសគោល",
            label_en: "Fundamental sine limit",
            display_latex: String.raw`\lim_{x \to 0} \frac{\sin x}{x} = 1`,
            insert_latex: String.raw`\lim_{x \to 0} \frac{\sin(#0)}{#?}`,
          },
          {
            id: "lim-tan-x",
            label_km: "លីមីតតង់សង់គោល",
            label_en: "Fundamental tangent limit",
            display_latex: String.raw`\lim_{x \to 0} \frac{\tan x}{x} = 1`,
            insert_latex: String.raw`\lim_{x \to 0} \frac{\tan(#0)}{#?}`,
          },
          {
            id: "lim-1-cos-x",
            label_km: "លីមីតកូស៊ីនុសគោល",
            label_en: "Standard cosine limit",
            display_latex: String.raw`\lim_{x \to 0} \frac{1 - \cos x}{x^2} = \frac{1}{2}`,
            insert_latex: String.raw`\lim_{x \to 0} \frac{1 - \cos(#0)}{x^2}`,
          },
        ],
      },
      {
        id: "ch1-exp-log-limits",
        title_km: "អនុគមន៍អិចស្ប៉ូណង់ស្យែល និងលោការីត",
        title_en: "Exponential & Logarithmic Limits",
        try_example: String.raw`\lim_{x \to 0} \frac{e^{2x} - 1}{x}`,
        formulas: [
          {
            id: "lim-exp-0",
            label_km: "លីមីតអិចស្ប៉ូណង់ស្យែលត្រង់សូន្យ",
            label_en: "Exponential limit at zero",
            display_latex: String.raw`\lim_{x \to 0} \frac{e^x - 1}{x} = 1`,
            insert_latex: String.raw`\lim_{x \to 0} \frac{e^{#0} - 1}{#?}`,
          },
          {
            id: "lim-ln-0",
            label_km: "លីមីតលោការីតនេពែរត្រង់សូន្យ",
            label_en: "Natural log limit at zero",
            display_latex: String.raw`\lim_{x \to 0} \frac{\ln(1 + x)}{x} = 1`,
            insert_latex: String.raw`\lim_{x \to 0} \frac{\ln(1 + #0)}{#?}`,
          },
          {
            id: "lim-euler",
            label_km: "លីមីតចំនួនអឺលែរ",
            label_en: "Euler number limit",
            display_latex: String.raw`\lim_{x \to 0} (1 + x)^{\frac{1}{x}} = e`,
            insert_latex: String.raw`\lim_{x \to 0} (1 + #0)^{\frac{1}{x}}`,
          },
          {
            id: "lim-ln-inf",
            label_km: "កំណើនលោការីតនៅអនន្ត",
            label_en: "Logarithmic growth at infinity",
            display_latex: String.raw`\lim_{x \to +\infty} \frac{\ln x}{x} = 0, \quad \lim_{x \to +\infty} \frac{e^x}{x} = +\infty`,
            insert_latex: String.raw`\lim_{x \to +\infty} \frac{\ln(#0)}{x}`,
          },
        ],
      },
      {
        id: "ch1-radical-inf",
        title_km: "លីមីតរាងមិនកំណត់ និងឫសការ៉េ",
        title_en: "Indeterminate Forms & Radicals",
        try_example: String.raw`\lim_{x \to 2} \frac{x^2 - 4}{x - 2}`,
        formulas: [
          {
            id: "lim-abs-sqrt",
            label_km: "ទាញឫសការ៉េនៅអនន្ត",
            label_en: "Square root at infinity",
            display_latex: String.raw`\sqrt{x^2} = |x| = \begin{cases} x, & x \to +\infty \\ -x, & x \to -\infty \end{cases}`,
            insert_latex: String.raw`\lim_{x \to -\infty} \frac{\sqrt{#0}}{#?}`,
          },
          {
            id: "lim-conj",
            label_km: "គុណកន្សោមឆ្លាស់",
            label_en: "Conjugate rationalization",
            display_latex: String.raw`(\sqrt{A} - \sqrt{B})(\sqrt{A} + \sqrt{B}) = A - B`,
            insert_latex: String.raw`\lim_{x \to #0} \frac{\sqrt{#?} - #?}{#?}`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-2",
    title_km: "ដេរីវេនៃអនុគមន៍",
    title_en: "Derivatives",
    grades: [11, 12],
    gradeOrder: { 11: 5, 12: 2 },
    solver_supported: true,
    keywords: ["derivative", "diff", "chain", "tangent", "inflection", "ដេរីវេ", "បន្ទាត់ប៉ះ", "ចំណុចរបត់"],
    sections: [
      {
        id: "ch2-rules",
        title_km: "វិធានគណនាដេរីវេ",
        title_en: "Differentiation Rules",
        try_example: String.raw`\frac{d}{dx}(x^3 - 3x^2 + 2)`,
        formulas: [
          {
            id: "der-product",
            label_km: "ដេរីវេផលគុណ",
            label_en: "Product rule",
            display_latex: String.raw`(u \cdot v)' = u'v + uv'`,
            insert_latex: String.raw`\frac{d}{dx}\left((#0)(#?)\right)`,
          },
          {
            id: "der-quotient",
            label_km: "ដេរីវេផលចែក",
            label_en: "Quotient rule",
            display_latex: String.raw`\left(\frac{u}{v}\right)' = \frac{u'v - uv'}{v^2}`,
            insert_latex: String.raw`\frac{d}{dx}\left(\frac{#0}{#?}\right)`,
          },
          {
            id: "der-power",
            label_km: "ដេរីវេស្វ័យគុណ និងឫសការ៉េ",
            label_en: "Power & square root rules",
            display_latex: String.raw`(u^n)' = n u^{n-1} u', \quad (\sqrt{u})' = \frac{u'}{2\sqrt{u}}`,
            insert_latex: String.raw`\frac{d}{dx}\left(\sqrt{#0}\right)`,
          },
          {
            id: "der-chain",
            label_km: "ដេរីវេអនុគមន៍បណ្តាក់",
            label_en: "Chain rule",
            display_latex: String.raw`\left(f(g(x))\right)' = f'(g(x)) \cdot g'(x)`,
            insert_latex: String.raw`\frac{d}{dx}\left((#0)^{#?}\right)`,
          },
        ],
      },
      {
        id: "ch2-trig",
        title_km: "ដេរីវេអនុគមន៍ត្រីកោណមាត្រ",
        title_en: "Trigonometric Derivatives",
        try_example: String.raw`\frac{d}{dx}(\sin(2x))`,
        formulas: [
          {
            id: "der-sin-cos",
            label_km: "ដេរីវេស៊ីនុស និងកូស៊ីនុស",
            label_en: "Sine & cosine derivatives",
            display_latex: String.raw`(\sin u)' = u' \cos u, \quad (\cos u)' = -u' \sin u`,
            insert_latex: String.raw`\frac{d}{dx}(\sin(#0))`,
          },
          {
            id: "der-tan-cot",
            label_km: "ដេរីវេតង់សង់ និងកូតង់សង់",
            label_en: "Tangent & cotangent derivatives",
            display_latex: String.raw`(\tan u)' = \frac{u'}{\cos^2 u}, \quad (\cot u)' = -\frac{u'}{\sin^2 u}`,
            insert_latex: String.raw`\frac{d}{dx}(\tan(#0))`,
          },
        ],
      },
      {
        id: "ch2-exp-log",
        title_km: "អនុគមន៍អិចស្ប៉ូណង់ស្យែល និងលោការីត",
        title_en: "Exponential & Logarithmic Derivatives",
        try_example: String.raw`\frac{d}{dx}(x e^x)`,
        formulas: [
          {
            id: "der-exp",
            label_km: "ដេរីវេអិចស្ប៉ូណង់ស្យែល",
            label_en: "Exponential derivatives",
            display_latex: String.raw`(e^u)' = u' e^u, \quad (a^u)' = u' a^u \ln a`,
            insert_latex: String.raw`\frac{d}{dx}(e^{#0})`,
          },
          {
            id: "der-log",
            label_km: "ដេរីវេលោការីត",
            label_en: "Logarithmic derivatives",
            display_latex: String.raw`(\ln|u|)' = \frac{u'}{u}, \quad (\log_a|u|)' = \frac{u'}{u \ln a}`,
            insert_latex: String.raw`\frac{d}{dx}(\ln(#0))`,
          },
        ],
      },
      {
        id: "ch2-apps",
        title_km: "បន្ទាត់ប៉ះ និងចំណុចរបត់",
        title_en: "Tangent Line & Inflection",
        keywords: ["tangent", "inflection", "cubic", "បន្ទាត់ប៉ះ", "ចំណុចរបត់"],
        formulas: [
          {
            id: "der-tangent",
            label_km: "សមីការបន្ទាត់ប៉ះ",
            label_en: "Tangent line equation",
            noteKm: "សមីការបន្ទាត់ប៉ះ",
            noteEn: "Tangent line",
            display_latex: String.raw`y - f(a) = f'(a)(x - a)`,
            insert_latex: String.raw`y = #0(x - #?) + #?`,
          },
          {
            id: "der-inflection",
            label_km: "ចំណុចរបត់ពហុធាដឺក្រេទី ៣",
            label_en: "Cubic inflection point",
            noteKm: "អាប់ស៊ីសចំណុចរបត់ពហុធាដឺក្រេទី ៣",
            noteEn: "Cubic inflection point",
            display_latex: String.raw`x = -\frac{b}{3a}`,
            insert_latex: String.raw`-\frac{#0}{3(#?)}`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-3",
    title_km: "អាំងតេក្រាល",
    title_en: "Integrals",
    grades: [12],
    gradeOrder: { 12: 3 },
    solver_supported: true,
    keywords: ["integral", "antiderivative", "newton", "leibniz", "parts", "អាំងតេក្រាល", "ព្រីមីទីវ"],
    sections: [
      {
        id: "ch3-basic",
        title_km: "ព្រីមីទីវមូលដ្ឋាន",
        title_en: "Basic Antiderivatives",
        try_example: String.raw`\int (3x^2 - 2x + 1)\,dx`,
        formulas: [
          {
            id: "int-power",
            label_km: "អាំងតេក្រាលស្វ័យគុណ",
            label_en: "Power rule",
            display_latex: String.raw`\int x^n \, dx = \frac{x^{n+1}}{n+1} + C \quad (n \neq -1)`,
            insert_latex: String.raw`\int #0 \, dx`,
          },
          {
            id: "int-inv-x",
            label_km: "អាំងតេក្រាលអនុគមន៍ច្រាស",
            label_en: "Reciprocal integral",
            display_latex: String.raw`\int \frac{1}{x} \, dx = \ln|x| + C`,
            insert_latex: String.raw`\int \frac{1}{#0} \, dx`,
          },
          {
            id: "int-exp",
            label_km: "អាំងតេក្រាលអិចស្ប៉ូណង់ស្យែល",
            label_en: "Exponential integral",
            display_latex: String.raw`\int e^{ax} \, dx = \frac{1}{a} e^{ax} + C`,
            insert_latex: String.raw`\int e^{#0} \, dx`,
          },
          {
            id: "int-trig",
            label_km: "អាំងតេក្រាលត្រីកោណមាត្រ",
            label_en: "Trigonometric integrals",
            display_latex: String.raw`\int \sin(ax)\,dx = -\frac{1}{a}\cos(ax)+C, \quad \int \cos(ax)\,dx = \frac{1}{a}\sin(ax)+C`,
            insert_latex: String.raw`\int \sin(#0) \, dx`,
          },
          {
            id: "int-sec2",
            label_km: "អាំងតេក្រាលប្រភាគកូស៊ីនុសការ៉េ",
            label_en: "Secant squared integral",
            display_latex: String.raw`\int \frac{1}{\cos^2 x} \, dx = \tan x + C`,
            insert_latex: String.raw`\int \frac{1}{\cos^2(#0)} \, dx`,
          },
        ],
      },
      {
        id: "ch3-methods",
        title_km: "អាំងតេក្រាលកំណត់ និងវិធីគណនា",
        title_en: "Definite Integrals & Techniques",
        try_example: String.raw`\int_{0}^{1} (3x^2 - 2x)\,dx`,
        formulas: [
          {
            id: "int-newton",
            label_km: "រូបមន្តញូតុន-ឡៃប៊ីនីស",
            label_en: "Newton-Leibniz formula",
            display_latex: String.raw`\int_{a}^{b} f(x)\,dx = \left[F(x)\right]_{a}^{b} = F(b) - F(a)`,
            insert_latex: String.raw`\int_{#0}^{#?} #? \, dx`,
          },
          {
            id: "int-parts",
            label_km: "អាំងតេក្រាលដោយផ្នែក",
            label_en: "Integration by parts",
            display_latex: String.raw`\int u\,dv = uv - \int v\,du`,
            insert_latex: String.raw`\int x e^{#0} \, dx`,
          },
          {
            id: "int-sub",
            label_km: "អាំងតេក្រាលដោយប្តូរអថេរ",
            label_en: "Substitution rule",
            display_latex: String.raw`\int \frac{u'(x)}{u(x)}\,dx = \ln|u(x)| + C`,
            insert_latex: String.raw`\int \frac{#0}{#?} \, dx`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-4",
    title_km: "សមីការឌីផេរ៉ង់ស្យែល",
    title_en: "Differential Equations",
    grades: [12],
    gradeOrder: { 12: 4 },
    solver_supported: true,
    keywords: ["ode", "differential", "characteristic", "ឌីផេរ៉ង់ស្យែល"],
    sections: [
      {
        id: "ch4-first-order",
        title_km: "សមីការឌីផេរ៉ង់ស្យែលលំដាប់ទី ១",
        title_en: "First-Order Linear ODEs",
        try_example: String.raw`y' + 2y = 0, y(0) = 3`,
        formulas: [
          {
            id: "ode-1-hom",
            label_km: "សមីការអូម៉ូសែនលំដាប់ទី ១",
            label_en: "First-order homogeneous",
            display_latex: String.raw`y' + ay = 0 \iff y = C e^{-ax} \quad (C \in \mathbb{R})`,
            insert_latex: String.raw`y' + #0 y = 0`,
          },
          {
            id: "ode-1-nonhom",
            label_km: "សមីការមេគុណថេរមិនអូម៉ូសែន",
            label_en: "First-order with constant RHS",
            display_latex: String.raw`y' + ay = b \iff y = C e^{-ax} + \frac{b}{a} \quad (a \neq 0)`,
            insert_latex: String.raw`y' + #0 y = #?`,
          },
        ],
      },
      {
        id: "ch4-second-order",
        title_km: "សមីការឌីផេរ៉ង់ស្យែលលំដាប់ទី ២",
        title_en: "Second-Order Constant-Coefficient ODEs",
        try_example: String.raw`y'' - y = 0`,
        formulas: [
          {
            id: "ode-2-char",
            label_km: "សមីការសម្គាល់",
            label_en: "Characteristic equation",
            display_latex: String.raw`ay'' + by' + cy = 0 \longrightarrow ar^2 + br + c = 0`,
            insert_latex: String.raw`y'' + #0 y' + #? y = 0`,
          },
          {
            id: "ode-2-real",
            label_km: "ករណីឫសពិតពីរផ្សេងគ្នា",
            label_en: "Two distinct real roots",
            display_latex: String.raw`\Delta > 0 \implies y = A e^{r_1 x} + B e^{r_2 x}`,
            insert_latex: String.raw`y'' - #0 y = 0`,
          },
          {
            id: "ode-2-double",
            label_km: "ករណីឫសឌុប",
            label_en: "Repeated real root",
            display_latex: String.raw`\Delta = 0 \implies y = (Ax + B) e^{r_0 x}`,
            insert_latex: String.raw`y'' - 2y' + y = 0`,
          },
          {
            id: "ode-2-complex",
            label_km: "ករណីឫសកុំផ្លិចឆ្លាស់គ្នា",
            label_en: "Complex conjugate roots",
            display_latex: String.raw`\Delta < 0 \implies y = e^{\alpha x}(A\cos\beta x + B\sin\beta x)`,
            insert_latex: String.raw`y'' + #0 y = 0`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-5",
    title_km: "ចំនួនកុំផ្លិច",
    title_en: "Complex Numbers",
    grades: [11, 12],
    gradeOrder: { 11: 7, 12: 5 },
    solver_supported: true,
    keywords: ["complex", "modulus", "argument", "demoivre", "root", "កុំផ្លិច", "ម៉ូឌុល", "ដឺម័រ"],
    sections: [
      {
        id: "ch5-algebraic",
        title_km: "ទម្រង់ពិជគណិត និងម៉ូឌុល",
        title_en: "Algebraic Form & Modulus",
        try_example: String.raw`z^2 - 2z + 5 = 0`,
        formulas: [
          {
            id: "cplx-mod",
            label_km: "ចំនួនឆ្លាស់ និងម៉ូឌុល",
            label_en: "Conjugate & modulus",
            display_latex: String.raw`z = a + bi \implies \bar{z} = a - bi, \quad |z| = \sqrt{a^2 + b^2}`,
            insert_latex: String.raw`|#0 + #? i|`,
          },
          {
            id: "cplx-prod",
            label_km: "ផលគុណនឹងចំនួនឆ្លាស់",
            label_en: "Product with conjugate",
            display_latex: String.raw`z \cdot \bar{z} = |z|^2 = a^2 + b^2, \quad i^2 = -1`,
            insert_latex: String.raw`(#0 + #? i)(#? + #? i)`,
          },
          {
            id: "cplx-div",
            label_km: "ផលចែកចំនួនកុំផ្លិច",
            label_en: "Complex division",
            display_latex: String.raw`\frac{a+bi}{c+di} = \frac{ac+bd}{c^2+d^2} + \frac{bc-ad}{c^2+d^2}i`,
            insert_latex: String.raw`\frac{#0 + #? i}{#? + #? i}`,
          },
        ],
      },
      {
        id: "ch5-trig-demoivre",
        title_km: "ទម្រង់ត្រីកោណមាត្រ និងដឺម័រ",
        title_en: "Trigonometric Form & De Moivre",
        try_example: String.raw`z^2 = 3 + 4i`,
        formulas: [
          {
            id: "cplx-trig",
            label_km: "ទម្រង់ត្រីកោណមាត្រ",
            label_en: "Trigonometric form",
            noteKm: "ទម្រង់ត្រីកោណមាត្រ",
            noteEn: "Trigonometric form",
            display_latex: String.raw`z = r\left[\cos\theta + i\sin\theta\right]`,
            insert_latex: String.raw`\text{trig}(#0 + #? i)`,
          },
          {
            id: "cplx-trig-mul",
            label_km: "ផលគុណទម្រង់ត្រីកោណមាត្រ",
            label_en: "Trigonometric product",
            display_latex: String.raw`z_1 z_2 = r_1 r_2\left[\cos(\theta_1+\theta_2) + i\sin(\theta_1+\theta_2)\right]`,
            insert_latex: String.raw`(#0 + #? i)(#? + #? i)`,
          },
          {
            id: "cplx-trig-div",
            label_km: "ផលចែកទម្រង់ត្រីកោណមាត្រ",
            label_en: "Trigonometric quotient",
            display_latex: String.raw`\frac{z_1}{z_2} = \frac{r_1}{r_2}\left[\cos(\theta_1-\theta_2) + i\sin(\theta_1-\theta_2)\right]`,
            insert_latex: String.raw`\frac{#0 + #? i}{#? + #? i}`,
          },
          {
            id: "cplx-demoivre",
            label_km: "រូបមន្តដឺម័រ",
            label_en: "De Moivre's theorem",
            noteKm: "រូបមន្តដឺម័រ",
            noteEn: "De Moivre's formula",
            display_latex: String.raw`z^n = r^n\left[\cos(n\theta) + i\sin(n\theta)\right]`,
            insert_latex: String.raw`(#0 + #? i)^{#?}`,
          },
          {
            id: "cplx-nth-root",
            label_km: "ឫសទី n នៃចំនួនកុំផ្លិច",
            label_en: "nth roots of a complex number",
            noteKm: "ឫសទី n (k = 0, 1, ..., n-1)",
            noteEn: "n-th roots (k = 0, 1, ..., n-1)",
            display_latex: String.raw`w_k = \sqrt[n]{r}\left[\cos\frac{\theta+2k\pi}{n} + i\sin\frac{\theta+2k\pi}{n}\right]`,
            insert_latex: String.raw`z^{#0} = #? + #? i`,
          },
          {
            id: "cplx-sqrt",
            label_km: "ប្រព័ន្ធរកឫសការ៉េចំនួនកុំផ្លិច",
            label_en: "Complex square root system",
            display_latex: String.raw`\begin{cases} x^2 - y^2 = a \\ x^2 + y^2 = \sqrt{a^2 + b^2} \\ 2xy = b \end{cases}`,
            insert_latex: String.raw`z^2 = #0 + #? i`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-6",
    title_km: "អិចស្ប៉ូណង់ស្យែល និងលោការីត",
    title_en: "Exponentials & Logarithms",
    grades: [11, 12],
    gradeOrder: { 11: 2, 12: 6 },
    solver_supported: true,
    keywords: ["exp", "log", "ln", "exponent", "logarithm", "compound", "អិចស្ប៉ូណង់ស្យែល", "លោការីត", "ស្វ័យគុណ"],
    sections: [
      {
        id: "ch6-exp",
        title_km: "លក្ខណៈអនុគមន៍អិចស្ប៉ូណង់ស្យែល និងស្វ័យគុណ",
        title_en: "Exponents, Roots & Exponential Properties",
        try_example: String.raw`e^{2x} - 3e^x + 2 = 0`,
        formulas: [
          {
            id: "exp-pow-mul-div",
            label_km: "ផលគុណ ផលចែក និងស្វ័យគុណនៃស្វ័យគុណ",
            label_en: "Exponent laws",
            display_latex: String.raw`a^m \cdot a^n = a^{m+n}, \quad \frac{a^m}{a^n} = a^{m-n}, \quad (a^m)^n = a^{mn}`,
            insert_latex: String.raw`(#0)^{#?}`,
          },
          {
            id: "exp-neg-root",
            label_km: "ស្វ័យគុណអវិជ្ជមាន និងប្រភាគ",
            label_en: "Negative & rational exponents",
            display_latex: String.raw`a^{-n} = \frac{1}{a^n}, \quad \sqrt[n]{a^m} = a^{\frac{m}{n}}`,
            insert_latex: String.raw`\sqrt[#0]{#?}`,
          },
          {
            id: "exp-rules",
            label_km: "ប្រមាណវិធីស្វ័យគុណគោលអឺលែរ",
            label_en: "Exponential algebra rules",
            display_latex: String.raw`e^{a+b} = e^a e^b, \quad e^{a-b} = \frac{e^a}{e^b}, \quad (e^a)^n = e^{na}`,
            insert_latex: String.raw`e^{#0} = #?`,
          },
          {
            id: "exp-mono",
            label_km: "សមីការ និងវិសមីការអិចស្ប៉ូណង់ស្យែល",
            label_en: "Monotonicity & equality",
            display_latex: String.raw`e^u = e^v \iff u = v, \quad e^u > e^v \iff u > v`,
            insert_latex: String.raw`e^{2x} - #0 e^x + #? = 0`,
          },
          {
            id: "exp-compound",
            label_km: "ការប្រាក់សមាស",
            label_en: "Compound interest",
            noteKm: "ការប្រាក់សមាស",
            noteEn: "Compound interest",
            display_latex: String.raw`A = P\left(1 + \frac{i}{n}\right)^{nt}`,
            insert_latex: String.raw`#0\left(1 + \frac{#?}{#?}\right)^{#?}`,
          },
        ],
      },
      {
        id: "ch6-log",
        title_km: "លក្ខណៈអនុគមន៍លោការីត",
        title_en: "Logarithm Laws",
        try_example: String.raw`\ln(x+1) = 2`,
        formulas: [
          {
            id: "log-prod-quot",
            label_km: "លោការីតនេពែរផលគុណ និងផលចែក",
            label_en: "Natural log product & quotient",
            display_latex: String.raw`\ln(ab) = \ln a + \ln b, \quad \ln\left(\frac{a}{b}\right) = \ln a - \ln b`,
            insert_latex: String.raw`\ln(#0) + \ln(#?) = #?`,
          },
          {
            id: "log-pow-base",
            label_km: "លោការីតស្វ័យគុណ និងប្តូរគោល",
            label_en: "Power & change-of-base rules",
            display_latex: String.raw`\ln(a^n) = n\ln a, \quad \log_a b = \frac{\ln b}{\ln a}`,
            insert_latex: String.raw`\log_{#0}(#?) = #?`,
          },
          {
            id: "log-general-prod-quot",
            label_km: "លោការីតគោល a នៃផលគុណ និងផលចែក",
            label_en: "Log base a product & quotient",
            display_latex: String.raw`\log_a(xy) = \log_a x + \log_a y, \quad \log_a\left(\frac{x}{y}\right) = \log_a x - \log_a y`,
            insert_latex: String.raw`\log_{#0}(#?)`,
          },
          {
            id: "log-general-pow-base",
            label_km: "ស្វ័យគុណ និងប្តូរគោលទូទៅ",
            label_en: "Log power & general change of base",
            display_latex: String.raw`\log_a(x^n) = n\log_a x, \quad \log_b a = \frac{\log_m a}{\log_m b}`,
            insert_latex: String.raw`\log_{#0}(#?)`,
          },
          {
            id: "log-base-pow-id",
            label_km: "លោការីតគោលស្វ័យគុណ និងអត្តសញ្ញាណ",
            label_en: "Power base & inverse log identity",
            display_latex: String.raw`\log_{a^\alpha} b^\beta = \frac{\beta}{\alpha}\log_a b, \quad a^{\log_a x} = x`,
            insert_latex: String.raw`\log_{#0}(#?)`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-7",
    title_km: "កោនិច",
    title_en: "Conic Sections",
    grades: [12],
    gradeOrder: { 12: 7 },
    solver_supported: true,
    keywords: ["conic", "parabola", "ellipse", "hyperbola", "focus", "កោនិច", "ប៉ារ៉ាបូល", "អេលីប", "អ៊ីពែបូល"],
    sections: [
      {
        id: "ch7-parabola",
        title_km: "ប៉ារ៉ាបូល",
        title_en: "Parabola",
        svg_diagram: "parabola",
        try_example: String.raw`y^2 = 8x`,
        formulas: [
          {
            id: "conic-para-h",
            label_km: "ប៉ារ៉ាបូលអ័ក្សឆ្លុះស្របអ័ក្សអាប់ស៊ីស",
            label_en: "Horizontal parabola",
            display_latex: String.raw`(y - k)^2 = 4p(x - h), \quad F(h + p, k), \quad D: x = h - p`,
            insert_latex: String.raw`(y - #0)^2 = #?(x - #?)`,
          },
          {
            id: "conic-para-v",
            label_km: "ប៉ារ៉ាបូលអ័ក្សឆ្លុះស្របអ័ក្សអរដោនេ",
            label_en: "Vertical parabola",
            display_latex: String.raw`(x - h)^2 = 4p(y - k), \quad F(h, k + p), \quad D: y = k - p`,
            insert_latex: String.raw`(x - #0)^2 = #?(y - #?)`,
          },
        ],
      },
      {
        id: "ch7-ellipse",
        title_km: "អេលីប",
        title_en: "Ellipse",
        svg_diagram: "ellipse",
        try_example: String.raw`4x^2 + 9y^2 - 16x + 18y - 11 = 0`,
        formulas: [
          {
            id: "conic-ell-std",
            label_km: "សមីការស្តង់ដានៃអេលីប",
            label_en: "Standard ellipse equation",
            display_latex: String.raw`\frac{(x - h)^2}{a^2} + \frac{(y - k)^2}{b^2} = 1 \quad (a > b > 0)`,
            insert_latex: String.raw`\frac{(x - #0)^2}{#?} + \frac{(y - #?)^2}{#?} = 1`,
          },
          {
            id: "conic-ell-ecc",
            label_km: "ចម្ងាយកំណុំ និងអ៊ិចសង់ទ្រីស៊ីតេ",
            label_en: "Focal distance & eccentricity",
            display_latex: String.raw`c^2 = a^2 - b^2, \quad e = \frac{c}{a} < 1`,
            insert_latex: String.raw`\frac{x^2}{#0} + \frac{y^2}{#?} = 1`,
          },
        ],
      },
      {
        id: "ch7-hyperbola",
        title_km: "អ៊ីពែបូល",
        title_en: "Hyperbola",
        svg_diagram: "hyperbola",
        try_example: String.raw`9x^2 - 4y^2 = 36`,
        formulas: [
          {
            id: "conic-hyp-std",
            label_km: "សមីការស្តង់ដានៃអ៊ីពែបូល",
            label_en: "Standard hyperbola equation",
            display_latex: String.raw`\frac{(x - h)^2}{a^2} - \frac{(y - k)^2}{b^2} = 1`,
            insert_latex: String.raw`\frac{(x - #0)^2}{#?} - \frac{(y - #?)^2}{#?} = 1`,
          },
          {
            id: "conic-hyp-asymp",
            label_km: "ចម្ងាយកំណុំ និងអាស៊ីមតូត",
            label_en: "Foci & asymptotes",
            display_latex: String.raw`c^2 = a^2 + b^2, \quad y - k = \pm\frac{b}{a}(x - h)`,
            insert_latex: String.raw`\frac{x^2}{#0} - \frac{y^2}{#?} = 1`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-8",
    title_km: "វ៉ិចទ័រ និងធរណីមាត្រក្នុងលំហ",
    title_en: "3D Vectors, Lines, Planes & Spheres",
    grades: [11, 12],
    gradeOrder: { 11: 8, 12: 8 },
    solver_supported: true,
    keywords: ["vector", "dot", "cross", "plane", "line", "distance", "sphere", "cylinder", "cone", "វ៉ិចទ័រ", "ប្លង់", "ស្វ៊ែរ", "ចម្ងាយ"],
    sections: [
      {
        id: "ch8-vectors",
        title_km: "វ៉ិចទ័រ ផលគុណស្កាលែ និងផលគុណវ៉ិចទ័រ",
        title_en: "Vectors, Dot & Cross Products",
        try_example: String.raw`(1,2,-1)\times(2,0,3)`,
        formulas: [
          {
            id: "vec-ab-mid",
            label_km: "កូអរដោនេវ៉ិចទ័រ",
            label_en: "Vector coordinates",
            display_latex: String.raw`\vec{AB} = (x_B-x_A,\ y_B-y_A,\ z_B-z_A), \quad |\vec{u}| = \sqrt{x^2+y^2+z^2}`,
            insert_latex: String.raw`(#0, #?, #?)`,
          },
          {
            id: "vec-midpoint",
            label_km: "ចំណុចកណ្តាលអង្កត់ AB",
            label_en: "Midpoint of segment AB",
            noteKm: "ចំណុចកណ្តាលអង្កត់ AB",
            noteEn: "Midpoint of segment AB",
            display_latex: String.raw`I\left(\frac{x_A+x_B}{2},\ \frac{y_A+y_B}{2},\ \frac{z_A+z_B}{2}\right)`,
            insert_latex: String.raw`\left(\frac{#0+#?}{2}, \frac{#?+#?}{2}, \frac{#?+#?}{2}\right)`,
          },
          {
            id: "vec-dot",
            label_km: "ផលគុណស្កាលែ និងប្រវែងវ៉ិចទ័រ",
            label_en: "Dot product & magnitude",
            display_latex: String.raw`\vec{u}\cdot\vec{v} = xx'+yy'+zz' = |\vec{u}||\vec{v}|\cos\theta, \quad |\vec{u}| = \sqrt{x^2+y^2+z^2}`,
            insert_latex: String.raw`(#0,#?,#?)\cdot(#?,#?,#?)`,
          },
          {
            id: "vec-perp",
            label_km: "លក្ខខណ្ឌវ៉ិចទ័រកែងគ្នា",
            label_en: "Perpendicular vectors",
            display_latex: String.raw`\vec{u}\perp\vec{v} \Leftrightarrow \vec{u}\cdot\vec{v} = 0`,
            insert_latex: String.raw`(#0,#?,#?)\cdot(#?,#?,#?) = 0`,
          },
          {
            id: "vec-angle",
            label_km: "មុំរវាងវ៉ិចទ័រពីរ",
            label_en: "Angle between two vectors",
            display_latex: String.raw`\cos\theta = \frac{\vec{u}\cdot\vec{v}}{\|\vec{u}\|\|\vec{v}\|}`,
            insert_latex: String.raw`\vec{u}=(#0,#?,#?), \vec{v}=(#?,#?,#?), \angle(\vec{u},\vec{v})`,
          },
          {
            id: "vec-area",
            label_km: "ក្រឡាផ្ទៃត្រីកោណក្នុងលំហ",
            label_en: "Triangle area in 3D space",
            display_latex: String.raw`S_{ABC} = \frac{1}{2}\left\|\overrightarrow{AB} \times \overrightarrow{AC}\right\|`,
            insert_latex: String.raw`(#0,#?,#?)\times(#?,#?,#?)`,
          },
        ],
      },
      {
        id: "ch8-plane",
        title_km: "បន្ទាត់ ប្លង់ ចម្ងាយ និងស្វ៊ែរក្នុងលំហ",
        title_en: "Lines, Planes, Distance & Spheres",
        try_example: String.raw`d(M(1,-2,3), 2x - y + 2z - 5 = 0)`,
        keywords: ["sphere", "plane", "line", "distance", "ស្វ៊ែរ", "ប្លង់", "បន្ទាត់", "ចម្ងាយ"],
        formulas: [
          {
            id: "vec-line-sym",
            label_km: "សមីការឆ្លុះនៃបន្ទាត់ក្នុងលំហ",
            label_en: "Symmetric equation of 3D line",
            noteKm: "សមីការឆ្លុះបន្ទាត់ក្នុងលំហ",
            noteEn: "Symmetric line equation",
            display_latex: String.raw`\frac{x-x_0}{a} = \frac{y-y_0}{b} = \frac{z-z_0}{c}`,
            insert_latex: String.raw`\frac{x-#0}{#?} = \frac{y-#?}{#?} = \frac{z-#?}{#?}`,
          },
          {
            id: "vec-plane-eq",
            label_km: "សមីការប្លង់កាត់តាមមួយចំណុច",
            label_en: "Plane equation (point & normal)",
            display_latex: String.raw`a(x - x_0) + b(y - y_0) + c(z - z_0) = 0`,
            insert_latex: String.raw`M(#0,#?,#?), \vec{n}=(#?,#?,#?), (P)`,
          },
          {
            id: "vec-dist",
            label_km: "ចម្ងាយពីចំណុចទៅប្លង់",
            label_en: "Point-to-plane distance",
            noteKm: "ចម្ងាយពីចំណុចទៅប្លង់",
            noteEn: "Point-to-plane distance",
            display_latex: String.raw`d(M,\alpha) = \frac{|ax_M + by_M + cz_M + d|}{\sqrt{a^2 + b^2 + c^2}}`,
            insert_latex: String.raw`d(M(#0,#?,#?), #?)`,
          },
          {
            id: "vec-dist-line",
            label_km: "ចម្ងាយពីចំណុចទៅបន្ទាត់ក្នុងលំហ",
            label_en: "Point-to-line distance",
            noteKm: "ចម្ងាយពីចំណុចទៅបន្ទាត់",
            noteEn: "Point-to-line distance",
            display_latex: String.raw`d(M,L) = \frac{|\vec{PM}\times\vec{u}|}{|\vec{u}|}`,
            insert_latex: String.raw`(#0,#?,#?)\times(#?,#?,#?)`,
          },
          {
            id: "vec-plane-angle",
            label_km: "មុំរវាងប្លង់ពីរ",
            label_en: "Angle between two planes",
            noteKm: "មុំរវាងប្លង់ពីរ",
            noteEn: "Angle between two planes",
            display_latex: String.raw`\cos\theta = \frac{|\vec{n}_1\cdot\vec{n}_2|}{|\vec{n}_1||\vec{n}_2|}`,
            insert_latex: String.raw`\vec{u}=(#0,#?,#?), \vec{v}=(#?,#?,#?), \angle(\vec{u},\vec{v})`,
          },
          {
            id: "vec-sphere-eq",
            label_km: "សមីការស្វ៊ែរ",
            label_en: "Sphere equation",
            noteKm: "សមីការស្វ៊ែរ (ផ្ចិត (a,b,c), កាំ R)",
            noteEn: "Sphere equation",
            display_latex: String.raw`(x-a)^2 + (y-b)^2 + (z-c)^2 = R^2`,
            insert_latex: String.raw`(x-#0)^2 + (y-#?)^2 + (z-#?)^2 = #?`,
          },
        ],
      },
      {
        id: "ch8-solids",
        title_km: "ផ្ទៃក្រឡា និងមាឌរូបធរណីមាត្រ",
        title_en: "Solid Geometry Surfaces & Volumes",
        keywords: ["sphere", "cylinder", "cone", "volume", "surface", "ស្វ៊ែរ", "ស៊ីឡាំង", "កោណ", "មាឌ"],
        formulas: [
          {
            id: "solid-sphere",
            label_km: "ស្វ៊ែរ",
            label_en: "Sphere",
            display_latex: String.raw`S = 4\pi R^2, \quad V = \frac{4}{3}\pi R^3`,
            insert_latex: String.raw`\frac{4}{3}\pi (#0)^3`,
          },
          {
            id: "solid-cylinder",
            label_km: "ស៊ីឡាំង និងកោណ",
            label_en: "Cylinder & cone",
            display_latex: String.raw`V_{\text{ស៊ីឡាំង}} = \pi R^2 h, \quad V_{\text{កោណ}} = \frac{1}{3}\pi R^2 h`,
            insert_latex: String.raw`\pi (#0)^2 (#?)`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-9",
    title_km: "ប្រូបាប៊ីលីតេ និងចម្លាស់-បន្សំ",
    title_en: "Combinatorics & Probability",
    grades: [11, 12],
    gradeOrder: { 11: 6, 12: 9 },
    solver_supported: true,
    keywords: ["combinatorics", "permutation", "combination", "binomial", "probability", "bayes", "npr", "ncr", "បន្សំ", "ចម្លាស់", "ប្រូបាប"],
    sections: [
      {
        id: "ch9-comb",
        title_km: "ចម្លាស់ បន្សំ និងទ្វេធាញូតុន",
        title_en: "Permutations, Combinations & Binomial Theorem",
        try_example: String.raw`C_n^2 = 15`,
        formulas: [
          {
            id: "comb-perm",
            label_km: "ចម្លាស់ធាតុទាំងអស់",
            label_en: "Factorial permutation",
            noteKm: "ចម្លាស់ n ធាតុ",
            noteEn: "Permutation of n items",
            display_latex: String.raw`P_n = n!`,
            insert_latex: String.raw`#0!`,
          },
          {
            id: "comb-ank",
            label_km: "រូបមន្តចម្លាស់",
            label_en: "Arrangements (permutations)",
            noteKm: "ចម្លាស់ r ពី n",
            noteEn: "Permutation r from n",
            display_latex: String.raw`A_n^r = {}_nP_r = \frac{n!}{(n - r)!} \quad (0 \le r \le n)`,
            insert_latex: String.raw`A_{#0}^{#?}`,
          },
          {
            id: "comb-cnk",
            label_km: "រូបមន្តបន្សំ",
            label_en: "Combinations",
            noteKm: "បន្សំ r ពី n",
            noteEn: "Combination r from n",
            display_latex: String.raw`C_n^r = {}_nC_r = \frac{n!}{(n - r)!r!} \quad (0 \le r \le n)`,
            insert_latex: String.raw`C_{#0}^{#?}`,
          },
          {
            id: "comb-binom-thm",
            label_km: "ទ្វេធាញូតុន",
            label_en: "Binomial theorem",
            noteKm: "ទ្រឹស្តីបទទ្វេធា",
            noteEn: "Binomial theorem",
            display_latex: String.raw`(a+b)^n = \sum_{k=0}^{n} {}_nC_k a^{n-k}b^k`,
            insert_latex: String.raw`(#0 + #?)^{#?}`,
          },
        ],
      },
      {
        id: "ch9-prob",
        title_km: "ប្រូបាប៊ីលីតេ និងរូបមន្តបាយែស",
        title_en: "Probability & Bayes' Theorem",
        try_example: String.raw`P(A) = \frac{C_5^2 \cdot C_3^1}{C_8^3}`,
        formulas: [
          {
            id: "prob-classic",
            label_km: "ប្រូបាប៊ីលីតេបុរាណ និងព្រឹត្តិការណ៍ផ្ទុយ",
            label_en: "Classical & complement rules",
            display_latex: String.raw`P(A) = \frac{n(A)}{n(\Omega)}, \quad P(\bar{A}) = 1 - P(A)`,
            insert_latex: String.raw`P(A) = \frac{C_{#0}^{#?}}{C_{#?}^{#?}}`,
          },
          {
            id: "prob-union",
            label_km: "ប្រូបាប៊ីលីតេប្រជុំ",
            label_en: "Union probability rule",
            display_latex: String.raw`P(A \cup B) = P(A) + P(B) - P(A \cap B)`,
            insert_latex: String.raw`P(A \cup B)`,
          },
          {
            id: "prob-cond",
            label_km: "ប្រូបាប៊ីលីតេមានលក្ខខណ្ឌ",
            label_en: "Conditional probability",
            display_latex: String.raw`P(A|B) = \frac{P(A \cap B)}{P(B)} \quad (P(B) > 0)`,
            insert_latex: String.raw`P(A|B)`,
            grades: [12],
          },
          {
            id: "prob-bayes",
            label_km: "រូបមន្តបាយែស",
            label_en: "Bayes' theorem",
            display_latex: String.raw`P(A|B) = \frac{P(A)P(B|A)}{P(A)P(B|A) + P(\bar{A})P(B|\bar{A})}`,
            insert_latex: String.raw`P(A)=#0, P(B|A)=#?, P(B|\bar{A})=#?, P(A|B)`,
            grades: [12],
          },
        ],
      },
      {
        id: "ch9-binomial",
        title_km: "បំណែងចែកទ្វេធា",
        title_en: "Binomial Distribution",
        grades: [12],
        try_example: String.raw`X \sim B(5, \frac{1}{3}), P(X = 2)`,
        formulas: [
          {
            id: "prob-binom-pmf",
            label_km: "រូបមន្តបំណែងចែកទ្វេធា",
            label_en: "Binomial probability mass",
            display_latex: String.raw`P(X = k) = C_n^k p^k (1 - p)^{n - k}`,
            insert_latex: String.raw`X \sim B(#0, #?), P(X = #?)`,
          },
          {
            id: "prob-binom-ge1",
            label_km: "ប្រូបាប៊ីលីតេយ៉ាងតិចមួយដង",
            label_en: "At-least-one complement",
            display_latex: String.raw`P(X \ge 1) = 1 - P(X = 0) = 1 - (1 - p)^n`,
            insert_latex: String.raw`X \sim B(#0, #?), P(X \ge 1)`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-10",
    title_km: "ស្វ៊ីត និងម៉ាទ្រីស",
    title_en: "Sequences & Matrices",
    grades: [11, 12],
    gradeOrder: { 11: 1, 12: 10 },
    solver_supported: true,
    keywords: ["sequence", "arithmetic", "geometric", "sigma", "sum", "recurrence", "matrix", "determinant", "ស្វ៊ីត", "ផលបូក", "ម៉ាទ្រីស"],
    sections: [
      {
        id: "ch10-seq",
        title_km: "ស្វ៊ីតនព្វន្ត ស្វ៊ីតធរណីមាត្រ និងផលបូក",
        title_en: "Arithmetic, Geometric & Sigma Sums",
        grades: [11, 12],
        try_example: String.raw`\sum_{k=1}^{10} k`,
        formulas: [
          {
            id: "seq-arith",
            label_km: "ស្វ៊ីតនព្វន្ត",
            label_en: "Arithmetic sequence",
            noteKm: "តួទូទៅស្វ៊ីតនព្វន្ត (d: ផលសងរួម)",
            noteEn: "General term (d: common difference)",
            display_latex: String.raw`U_n = U_1 + (n - 1)d`,
            insert_latex: String.raw`u_1 = #0, d = #?, u_{#?}`,
          },
          {
            id: "seq-arith-sum",
            label_km: "ផលបូក n តួដំបូងស្វ៊ីតនព្វន្ត",
            label_en: "Arithmetic sum of first n terms",
            noteKm: "ផលបូក n តួដំបូង (ស្វ៊ីតនព្វន្ត)",
            noteEn: "Sum of first n terms (arithmetic)",
            display_latex: String.raw`S_n = \frac{n(U_1 + U_n)}{2}`,
            insert_latex: String.raw`u_1 = #0, d = #?, S_{#?}`,
          },
          {
            id: "seq-geom",
            label_km: "ស្វ៊ីតធរណីមាត្រ",
            label_en: "Geometric sequence",
            noteKm: "តួទូទៅស្វ៊ីតធរណីមាត្រ (q: ផលធៀបរួម)",
            noteEn: "General term (q: common ratio)",
            display_latex: String.raw`U_n = U_1 q^{n-1}`,
            insert_latex: String.raw`u_1 = #0, q = #?, u_{#?}`,
          },
          {
            id: "seq-geom-sum",
            label_km: "ផលបូក n តួដំបូងស្វ៊ីតធរណីមាត្រ",
            label_en: "Geometric sum of first n terms",
            noteKm: "ផលបូក n តួដំបូង (ស្វ៊ីតធរណីមាត្រ)",
            noteEn: "Sum of first n terms (geometric)",
            display_latex: String.raw`S_n = \frac{U_1(q^n - 1)}{q - 1}\ (q \neq 1)`,
            insert_latex: String.raw`u_1 = #0, q = #?, S_{#?}`,
          },
          {
            id: "seq-geom-inf",
            label_km: "ផលបូកស្វ៊ីតធរណីមាត្រអនន្ត",
            label_en: "Infinite geometric sum",
            noteKm: "ផលបូកស្វ៊ីតអនន្ត",
            noteEn: "Infinite geometric sum",
            display_latex: String.raw`S = \frac{U_1}{1 - q}\ (|q| < 1)`,
            insert_latex: String.raw`\frac{#0}{1 - #?}`,
          },
          {
            id: "seq-sigma",
            label_km: "ផលបូកស៊ីកម៉ាគោល",
            label_en: "Standard sigma sums",
            display_latex: String.raw`\sum_{k=1}^{n} k = \frac{n(n+1)}{2}, \quad \sum_{k=1}^{n} k^2 = \frac{n(n+1)(2n+1)}{6}`,
            insert_latex: String.raw`\sum_{k=1}^{#0} #?`,
          },
          {
            id: "seq-sigma-cube-tele",
            label_km: "ផលបូកគីប និងតេឡេស្កូប",
            label_en: "Cube & telescoping sums",
            display_latex: String.raw`\sum_{k=1}^{n} k^3 = \left[\frac{n(n+1)}{2}\right]^2, \quad \sum_{k=1}^{n} \frac{1}{k(k+1)} = \frac{n}{n+1}`,
            insert_latex: String.raw`\sum_{k=1}^{#0} k^3`,
          },
          {
            id: "seq-recurrence",
            label_km: "ទំនាក់ទំនងរវាង a_n និង S_n",
            label_en: "Relation between a_n and S_n",
            noteKm: "ទំនាក់ទំនងរវាង a_n និង S_n",
            noteEn: "Relation between a_n and S_n",
            display_latex: String.raw`a_n = S_n - S_{n-1}\ (n \ge 2)`,
            insert_latex: String.raw`S_{n} - S_{n-1}`,
          },
          {
            id: "seq-recurrence-char",
            label_km: "សមីការសម្គាល់ស្វ៊ីត",
            label_en: "Recurrence characteristic equation",
            noteKm: "សមីការសម្គាល់",
            noteEn: "Characteristic equation",
            display_latex: String.raw`a_{n+2} + pa_{n+1} + qa_n = 0 \Rightarrow x^2 + px + q = 0`,
            insert_latex: String.raw`x^2 + #0 x + #? = 0`,
          },
        ],
      },
      {
        id: "ch10-matrices",
        title_km: "ដេទែមីណង់ និងម៉ាទ្រីសច្រាស",
        title_en: "Determinants & Matrix Inverse",
        grades: [12],
        try_example: String.raw`\begin{pmatrix}2 & 1 \\ 5 & 3\end{pmatrix}^{-1}`,
        formulas: [
          {
            id: "mat-det2",
            label_km: "ដេទែមីណង់លំដាប់ពីរ",
            label_en: "2×2 determinant",
            display_latex: String.raw`\det\begin{pmatrix} a & b \\ c & d \end{pmatrix} = ad - bc`,
            insert_latex: String.raw`\det\begin{pmatrix} #0 & #? \\ #? & #? \end{pmatrix}`,
          },
          {
            id: "mat-inv2",
            label_km: "ម៉ាទ្រីសច្រាសលំដាប់ពីរ",
            label_en: "2×2 inverse matrix",
            display_latex: String.raw`A^{-1} = \frac{1}{\det(A)} \begin{pmatrix} d & -b \\ -c & a \end{pmatrix} \quad (\det(A) \neq 0)`,
            insert_latex: String.raw`\begin{pmatrix} #0 & #? \\ #? & #? \end{pmatrix}^{-1}`,
          },
          {
            id: "mat-axb",
            label_km: "សមីការម៉ាទ្រីស",
            label_en: "Matrix linear equation",
            display_latex: String.raw`AX = B \iff X = A^{-1} B \quad (\det(A) \neq 0)`,
            insert_latex: String.raw`\begin{pmatrix} #0 & #? \\ #? & #? \end{pmatrix} X = \begin{pmatrix} #? \\ #? \end{pmatrix}`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-11",
    title_km: "ត្រីកោណមាត្រ",
    title_en: "Trigonometry",
    grades: [11, 12],
    gradeOrder: { 11: 3, 12: 11 },
    solver_supported: true,
    has_unit_circle: true,
    unit_circle_grades: [11, 12],
    keywords: ["trig", "sin", "cos", "tan", "cot", "angle", "unit circle", "ត្រីកោណមាត្រ", "ស៊ីនុស", "កូស៊ីនុស"],
    sections: [
      {
        id: "ch11-identities",
        title_km: "រូបមន្តត្រីកោណមាត្រសំខាន់ៗ",
        title_en: "Core Trigonometric Identities",
        grades: [11, 12],
        try_example: String.raw`\sin(2x) = \cos(x)`,
        formulas: [
          {
            id: "trig-pyth",
            label_km: "ទំនាក់ទំនងគ្រឹះត្រីកោណមាត្រ",
            label_en: "Pythagorean identity",
            display_latex: String.raw`\sin^2\theta + \cos^2\theta = 1, \quad 1 + \tan^2\theta = \frac{1}{\cos^2\theta}`,
            insert_latex: String.raw`\sin^2(#0) + \cos^2(#0)`,
          },
          {
            id: "trig-cot-ratio",
            label_km: "តង់សង់ និងកូតង់សង់",
            label_en: "Tangent & cotangent identities",
            display_latex: String.raw`1 + \cot^2\theta = \frac{1}{\sin^2\theta}, \quad \tan\theta = \frac{\sin\theta}{\cos\theta}, \quad \cot\theta = \frac{\cos\theta}{\sin\theta}`,
            insert_latex: String.raw`\tan(#0)`,
          },
          {
            id: "trig-add-sin-cos",
            label_km: "រូបមន្តផលបូក និងផលដកមុំ",
            label_en: "Sine & cosine addition",
            display_latex: String.raw`\sin(a \pm b) = \sin a\cos b \pm \cos a\sin b, \quad \cos(a \pm b) = \cos a\cos b \mp \sin a\sin b`,
            insert_latex: String.raw`\sin(#0 + #?)`,
            grades: [11, 12],
          },
          {
            id: "trig-add-tan",
            label_km: "តង់សង់នៃផលបូក និងផលដកមុំ",
            label_en: "Tangent addition",
            display_latex: String.raw`\tan(a \pm b) = \frac{\tan a \pm \tan b}{1 \mp \tan a\tan b}`,
            insert_latex: String.raw`\tan(#0 + #?)`,
            grades: [11, 12],
          },
          {
            id: "trig-double",
            label_km: "រូបមន្តមុំឌុប",
            label_en: "Double-angle identities",
            display_latex: String.raw`\sin 2x = 2\sin x\cos x, \quad \cos 2x = \cos^2 x - \sin^2 x = 2\cos^2 x - 1 = 1 - 2\sin^2 x`,
            insert_latex: String.raw`\sin(2x) = #0`,
            grades: [11, 12],
          },
          {
            id: "trig-half",
            label_km: "រូបមន្តបន្ថយដឺក្រេ",
            label_en: "Power-reduction formulas",
            display_latex: String.raw`\sin^2 x = \frac{1 - \cos 2x}{2}, \quad \cos^2 x = \frac{1 + \cos 2x}{2}`,
            insert_latex: String.raw`\frac{1 - \cos(2x)}{2}`,
            grades: [11, 12],
          },
          {
            id: "trig-t-sub",
            label_km: "រូបមន្តតាម t = tan(α/2)",
            label_en: "Weierstrass half-angle substitution",
            display_latex: String.raw`\sin\alpha = \frac{2t}{1+t^2},\ \cos\alpha = \frac{1-t^2}{1+t^2}\ \left(t = \tan\frac{\alpha}{2}\right)`,
            insert_latex: String.raw`\frac{2t}{1 + t^2}`,
            grades: [11, 12],
          },
          {
            id: "trig-sum-prod-cos",
            label_km: "បម្លែងផលបូកកូស៊ីនុសទៅជាផលគុណ",
            label_en: "Cosine sum-to-product",
            display_latex: String.raw`\cos\alpha + \cos\beta = 2\cos\frac{\alpha+\beta}{2}\cos\frac{\alpha-\beta}{2}, \quad \cos\alpha - \cos\beta = -2\sin\frac{\alpha+\beta}{2}\sin\frac{\alpha-\beta}{2}`,
            insert_latex: String.raw`\cos(#0) + \cos(#?)`,
            grades: [11, 12],
          },
          {
            id: "trig-sum-prod-sin",
            label_km: "បម្លែងផលបូកស៊ីនុសទៅជាផលគុណ",
            label_en: "Sine sum-to-product",
            display_latex: String.raw`\sin\alpha \pm \sin\beta = 2\sin\frac{\alpha\pm\beta}{2}\cos\frac{\alpha\mp\beta}{2}`,
            insert_latex: String.raw`\sin(#0) + \sin(#?)`,
            grades: [11, 12],
          },
        ],
      },
      {
        id: "ch11-equations",
        title_km: "សមីការត្រីកោណមាត្រមូលដ្ឋាន",
        title_en: "Basic Trigonometric Equations",
        grades: [11, 12],
        try_example: String.raw`2\sin(x) - 1 = 0`,
        formulas: [
          {
            id: "trig-eq-sin",
            label_km: "សមីការស៊ីនុស",
            label_en: "Sine equation",
            display_latex: String.raw`\sin x = \sin\alpha \Leftrightarrow x = \alpha + 2k\pi \text{ ឬ } \pi - \alpha + 2k\pi`,
            insert_latex: String.raw`\sin(#0) = #?`,
          },
          {
            id: "trig-eq-cos",
            label_km: "សមីការកូស៊ីនុស",
            label_en: "Cosine equation",
            display_latex: String.raw`\cos x = \cos\alpha \Leftrightarrow x = \pm\alpha + 2k\pi \quad (k \in \mathbb{Z})`,
            insert_latex: String.raw`\cos(#0) = #?`,
          },
          {
            id: "trig-eq-tan",
            label_km: "សមីការតង់សង់ និងកូតង់សង់",
            label_en: "Tangent & cotangent equations",
            display_latex: String.raw`\tan x = \tan\alpha \Leftrightarrow x = \alpha + k\pi, \quad \cot x = \cot\alpha \Leftrightarrow x = \alpha + k\pi`,
            insert_latex: String.raw`\tan(#0) = #?`,
          },
        ],
      },
    ],
  },
  {
    id: "ch-12",
    title_km: "ពិជគណិត និងអត្តសញ្ញាណ",
    title_en: "Algebra & Identities",
    grades: [11, 12],
    gradeOrder: { 11: 9, 12: 12 },
    solver_supported: true,
    keywords: ["algebra", "identity", "quadratic", "delta", "vieta", "ពិជគណិត", "អត្តសញ្ញាណ", "សមីការដឺក្រេទី២"],
    sections: [
      {
        id: "ch12-identities",
        title_km: "អត្តសញ្ញាណគួរចងចាំ",
        title_en: "Algebraic Identities",
        grades: [11, 12],
        try_example: String.raw`(x - 3)^2`,
        formulas: [
          {
            id: "alg-sq",
            label_km: "ការ៉េនៃផលបូក និងផលដក",
            label_en: "Square of sum & difference",
            display_latex: String.raw`(a \pm b)^2 = a^2 \pm 2ab + b^2, \quad a^2 - b^2 = (a - b)(a + b)`,
            insert_latex: String.raw`(#0 - #?)^2`,
          },
          {
            id: "alg-cube",
            label_km: "គីបនៃផលបូក និងផលដក",
            label_en: "Sum & difference of cubes",
            display_latex: String.raw`a^3 \pm b^3 = (a \pm b)(a^2 \mp ab + b^2)`,
            insert_latex: String.raw`#0^3 - #?^3`,
          },
        ],
      },
      {
        id: "ch12-quadratic",
        title_km: "សមីការដឺក្រេទី ២ និងវិយែត",
        title_en: "Quadratic Formula & Vieta",
        grades: [11, 12],
        try_example: String.raw`x^2 - 5x + 6 = 0`,
        formulas: [
          {
            id: "alg-delta",
            label_km: "ឌីស្គ្រីមីណង់ និងឫសសមីការ",
            label_en: "Discriminant & roots",
            display_latex: String.raw`\Delta = b^2 - 4ac, \quad x_{1,2} = \frac{-b \pm \sqrt{\Delta}}{2a}`,
            insert_latex: String.raw`#0 x^2 + #? x + #? = 0`,
          },
          {
            id: "alg-vieta",
            label_km: "ផលបូក និងផលគុណឫស",
            label_en: "Sum & product of roots",
            display_latex: String.raw`S = x_1 + x_2 = -\frac{b}{a}, \quad P = x_1 x_2 = \frac{c}{a}`,
            insert_latex: String.raw`x^2 - #0 x + #? = 0`,
          },
        ],
      },
    ],
  },
];

/** Check if a chapter/section/formula applies to the selected grade filter. */
export function matchesGrade(
  itemGrades: GradeLevel[],
  selectedGrade: GradeFilter
): boolean {
  if (selectedGrade === "all") return true;
  return itemGrades.includes(selectedGrade);
}

/**
 * Return chapters visible for `selectedGrade`, ordered in that grade's MoEYS
 * curriculum sequence, with sections and formulas filtered to that grade.
 */
export function getChaptersForGrade(
  selectedGrade: GradeFilter
): FormulaChapter[] {
  const matched = FORMULA_CHAPTERS.filter((ch) =>
    matchesGrade(ch.grades, selectedGrade)
  )
    .map((ch) => {
      const sections = ch.sections
        .filter((sec) => matchesGrade(sec.grades ?? ch.grades, selectedGrade))
        .map((sec) => ({
          ...sec,
          formulas: sec.formulas.filter((f) =>
            matchesGrade(f.grades ?? sec.grades ?? ch.grades, selectedGrade)
          ),
        }))
        .filter((sec) => sec.formulas.length > 0);

      const hasUnitCircle =
        Boolean(ch.has_unit_circle) &&
        matchesGrade(ch.unit_circle_grades ?? ch.grades, selectedGrade);

      return {
        ...ch,
        has_unit_circle: hasUnitCircle,
        sections,
      };
    })
    .filter((ch) => ch.sections.length > 0 || ch.has_unit_circle);

  if (selectedGrade === "all") {
    return matched;
  }

  return [...matched].sort((a, b) => {
    const oa = a.gradeOrder?.[selectedGrade] ?? 999;
    const ob = b.gradeOrder?.[selectedGrade] ?? 999;
    return oa - ob;
  });
}

/** Count total formulas available for a specific grade (or all grades). */
export function countFormulasForGrade(selectedGrade: GradeFilter): number {
  const chapters = getChaptersForGrade(selectedGrade);
  let count = 0;
  for (const ch of chapters) {
    for (const sec of ch.sections) {
      count += sec.formulas.length;
    }
  }
  return count;
}
