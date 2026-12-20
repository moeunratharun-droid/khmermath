import type { Language } from "@/types/solver";

export interface UiStrings {
  inputLabel: string;
  inputPlaceholder: string;
  examplesLabel: string;
  solveButton: string;
  solvingButton: string;
  clearButton: string;
  copyLatexLabel: string;
  copiedLabel: string;
  pasteLatexLabel: string;
  pastedLabel: string;
  pasteFallbackPlaceholder: string;
  pasteApplyLabel: string;
  scanMathLabel: string;
  scanReadyNotice: string;
  formulasButton: string;
  formulasTitle: string;
  sympyVerified: string;
  formalSolutionHeading: string;
  tapStepHint: string;
  whyThisStep: string;
  finalAnswerHeading: string;
  editProblemButton: string;
  unsupportedTitle: string;
  currentlySupportedHeading: string;
  trySupportedExample: string;
  emptyInputError: string;
  networkError: string;
  tabs: {
    numbers: string;
    functions: string;
    calculus: string;
  };
}

export const UI_STRINGS: Record<Language, UiStrings> = {
  km: {
    inputLabel: "បញ្ចូលលំហាត់គណិតវិទ្យា",
    inputPlaceholder: "វាយបញ្ចូល",
    examplesLabel: "សាកល្បងលំហាត់គំរូ",
    solveButton: "ដោះស្រាយលំហាត់",
    solvingButton: "កំពុងដោះស្រាយ...",
    clearButton: "លុប",
    copyLatexLabel: "ចម្លង",
    copiedLabel: "បានចម្លង",
    pasteLatexLabel: "បិទភ្ជាប់",
    pastedLabel: "បានបិទភ្ជាប់",
    pasteFallbackPlaceholder: "បិទភ្ជាប់នៅទីនេះ...",
    pasteApplyLabel: "បញ្ចូល",
    scanMathLabel: "ស្កេនលំហាត់",
    scanReadyNotice: "ស្កេនរួចរាល់ — សូមពិនិត្យរូបមន្តមុនចុចដោះស្រាយ",
    formulasButton: "រូបមន្ត",
    formulasTitle: "បណ្ណរូបមន្តគណិតវិទ្យា",
    sympyVerified: "ផ្ទៀងផ្ទាត់ SymPy",
    formalSolutionHeading: "ដំណោះស្រាយផ្លូវការ",
    tapStepHint: "ចុចលើជំហានណាមួយ ដើម្បីមើលការពន្យល់",
    whyThisStep: "ហេតុអ្វីជំហាននេះត្រឹមត្រូវ?",
    finalAnswerHeading: "ចម្លើយចុងក្រោយ",
    editProblemButton: "កែលំហាត់ឡើងវិញ",
    unsupportedTitle: "មិនទាន់គាំទ្រប្រភេទលំហាត់នេះទេ",
    currentlySupportedHeading: "ប្រភេទលំហាត់ដែលគាំទ្របច្ចុប្បន្ន",
    trySupportedExample: "សាកល្បងលំហាត់លីមីត",
    emptyInputError: "សូមបញ្ចូលលំហាត់គណិតវិទ្យាជាមុនសិន។",
    networkError:
      "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
    tabs: {
      numbers: "123",
      functions: "f(x)",
      calculus: "lim / ∫",
    },
  },
  en: {
    inputLabel: "Enter a math problem",
    inputPlaceholder: "Type here",
    examplesLabel: "Quick-try examples",
    solveButton: "Solve Problem",
    solvingButton: "Solving...",
    clearButton: "Clear",
    copyLatexLabel: "Copy",
    copiedLabel: "Copied",
    pasteLatexLabel: "Paste",
    pastedLabel: "Pasted",
    pasteFallbackPlaceholder: "Paste here...",
    pasteApplyLabel: "Apply",
    scanMathLabel: "Scan Math",
    scanReadyNotice: "Scanned — check the expression before solving",
    formulasButton: "Formulas",
    formulasTitle: "Formula Reference",
    sympyVerified: "SymPy Verified",
    formalSolutionHeading: "ដំណោះស្រាយផ្លូវការ", // Formal solution heading stays Khmer
    tapStepHint: "Tap any step to reveal why it works",
    whyThisStep: "Why this step?",
    finalAnswerHeading: "ចម្លើយចុងក្រោយ",
    editProblemButton: "Edit problem",
    unsupportedTitle: "Problem Type Not Supported Yet",
    currentlySupportedHeading: "Currently supported topics",
    trySupportedExample: "Try a supported limit",
    emptyInputError: "Please enter a math problem first.",
    networkError:
      "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    tabs: {
      numbers: "123",
      functions: "f(x)",
      calculus: "lim / ∫",
    },
  },
};
