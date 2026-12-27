"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import type { Language, SolveResponse } from "@/types/solver";
import type { AppMode } from "@/types/functionStudy";
import { UI_STRINGS } from "@/lib/i18n";
import { solveProblemApi, type ConicType } from "@/lib/api";
import {
  clearSolveHistory,
  loadSolveHistory,
  prependHistoryEntry,
  removeHistoryEntry,
  saveSolveHistory,
  type NewHistoryEntryInput,
  type SolveHistoryEntry,
} from "@/lib/solveHistory";
import { QUICK_EXAMPLES } from "@/data/mockSolutions";
import { Header, type ThemeMode } from "@/components/Header";
import { FormulaDrawer } from "@/components/FormulaDrawer";
import { HistoryDrawer } from "@/components/shared/HistoryDrawer";
import { CameraScanModal } from "@/components/CameraScanModal";
import {
  MathInputPad,
  type MathInputPadHandle,
} from "@/components/MathInputPad";
import { FormalSolution } from "@/components/FormalSolution";
import { FinalAnswerBox } from "@/components/FinalAnswerBox";
import { UnsupportedCard } from "@/components/UnsupportedCard";
import {
  FunctionStudyWorkspace,
  type FunctionStudyWorkspaceHandle,
} from "@/components/function-study/FunctionStudyWorkspace";
import {
  VectorWorkspace,
  type VectorWorkspaceHandle,
} from "@/components/VectorWorkspace";
import {
  ConicsWorkspace,
  type ConicsWorkspaceHandle,
} from "@/components/ConicsWorkspace";
import {
  ComplexWorkspace,
  type ComplexWorkspaceHandle,
} from "@/components/ComplexWorkspace";

const THEME_STORAGE_KEY = "khmermath-theme";
const THEME_EVENT = "khmermath-theme-change";

function subscribeTheme(callback: () => void): () => void {
  window.addEventListener("storage", callback);
  window.addEventListener(THEME_EVENT, callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(THEME_EVENT, callback);
  };
}

function getThemeSnapshot(): ThemeMode {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    return saved === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

function getServerThemeSnapshot(): ThemeMode {
  return "dark";
}

export default function Home() {
  const [appMode, setAppMode] = useState<AppMode>("solve");
  const [conicType, setConicType] = useState<ConicType>("parabola");
  const [language, setLanguage] = useState<Language>("km");
  const [latexInput, setLatexInput] = useState<string>("");
  const [result, setResult] = useState<SolveResponse | null>(null);
  const [isSolving, setIsSolving] = useState<boolean>(false);
  const [isSwitchingAction, setIsSwitchingAction] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isFormulasOpen, setIsFormulasOpen] = useState<boolean>(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState<boolean>(false);
  const [historyEntries, setHistoryEntries] = useState<SolveHistoryEntry[]>([]);
  const [isCameraOpen, setIsCameraOpen] = useState<boolean>(false);
  const [showScanNotice, setShowScanNotice] = useState<boolean>(false);
  const [formulaToast, setFormulaToast] = useState<boolean>(false);
  const [inputPulse, setInputPulse] = useState<boolean>(false);
  const mathPadRef = useRef<MathInputPadHandle | null>(null);
  const fsWorkspaceRef = useRef<FunctionStudyWorkspaceHandle | null>(null);
  const vectorWorkspaceRef = useRef<VectorWorkspaceHandle | null>(null);
  const conicsWorkspaceRef = useRef<ConicsWorkspaceHandle | null>(null);
  const complexWorkspaceRef = useRef<ComplexWorkspaceHandle | null>(null);

  // Hydrate local solve history client-side only (zero SSR hydration mismatch)
  useEffect(() => {
    const raf = window.requestAnimationFrame(() => {
      setHistoryEntries(loadSolveHistory(window.localStorage));
    });
    return () => window.cancelAnimationFrame(raf);
  }, []);

  const recordHistory = useCallback((entry: NewHistoryEntryInput) => {
    setHistoryEntries((prev) => {
      const next = prependHistoryEntry(prev, entry);
      saveSolveHistory(window.localStorage, next);
      return next;
    });
  }, []);

  const handleDeleteHistory = useCallback((id: string) => {
    setHistoryEntries((prev) => {
      const next = removeHistoryEntry(prev, id);
      saveSolveHistory(window.localStorage, next);
      return next;
    });
  }, []);

  const handleClearHistory = useCallback(() => {
    setHistoryEntries([]);
    clearSolveHistory(window.localStorage);
  }, []);

  const handleRestoreHistory = useCallback((entry: SolveHistoryEntry) => {
    setAppMode(entry.mode);
    const payload = entry.payload ?? {};
    if (entry.mode === "solve") {
      const latex = typeof payload.latex === "string" ? payload.latex : entry.titleText;
      setLatexInput(latex);
      setErrorMessage(null);
      if (payload.result && typeof payload.result === "object") {
        setResult(payload.result as SolveResponse);
      } else {
        setResult(null);
      }
      return;
    }
    if (entry.mode === "function-study") {
      fsWorkspaceRef.current?.restoreHistorySnapshot(payload);
      return;
    }
    if (entry.mode === "vectors") {
      vectorWorkspaceRef.current?.restoreHistorySnapshot(payload);
      return;
    }
    if (entry.mode === "conics") {
      conicsWorkspaceRef.current?.restoreHistorySnapshot(payload);
      return;
    }
    if (entry.mode === "complex") {
      complexWorkspaceRef.current?.restoreHistorySnapshot(payload);
    }
  }, []);
  const scanNoticeTimerRef = useRef<number | null>(null);
  const formulaToastTimerRef = useRef<number | null>(null);
  const inputPulseTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (scanNoticeTimerRef.current !== null) {
        window.clearTimeout(scanNoticeTimerRef.current);
      }
      if (formulaToastTimerRef.current !== null) {
        window.clearTimeout(formulaToastTimerRef.current);
      }
      if (inputPulseTimerRef.current !== null) {
        window.clearTimeout(inputPulseTimerRef.current);
      }
    };
  }, []);

  const theme = useSyncExternalStore(
    subscribeTheme,
    getThemeSnapshot,
    getServerThemeSnapshot
  );

  // Sync Tailwind dark class on <html> whenever theme changes.
  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  const handleToggleTheme = useCallback(() => {
    const next: ThemeMode = theme === "dark" ? "light" : "dark";
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      // Ignore storage errors in private browsing
    }
    window.dispatchEvent(new Event(THEME_EVENT));
  }, [theme]);

  const t = UI_STRINGS[language];

  const handleSolve = useCallback(
    async (latexToSolve: string) => {
      const trimmed = latexToSolve.trim();
      if (!trimmed) {
        setErrorMessage(UI_STRINGS[language].emptyInputError);
        return;
      }

      setErrorMessage(null);
      setShowScanNotice(false);
      setIsSolving(true);

      try {
        const apiResponse = await solveProblemApi(trimmed);
        setResult(apiResponse);
        if (apiResponse.status === "solved") {
          recordHistory({
            mode: "solve",
            titleLatex: trimmed,
            titleText: trimmed,
            subtitleKm: apiResponse.topic.km,
            subtitleEn: apiResponse.topic.en,
            payload: { latex: trimmed, result: apiResponse },
          });
        }
      } catch {
        setErrorMessage(UI_STRINGS[language].networkError);
      } finally {
        setIsSolving(false);
      }
    },
    [language, recordHistory]
  );

  const handleSelectAction = useCallback(
    async (actionId: string) => {
      if (!result || result.status !== "solved") return;
      const targetLatex = (result.problemLatex || latexInput).trim();
      if (!targetLatex) return;

      setErrorMessage(null);
      setIsSwitchingAction(true);

      try {
        const apiResponse = await solveProblemApi(targetLatex, actionId);
        setResult(apiResponse);
      } catch {
        setErrorMessage(UI_STRINGS[language].networkError);
      } finally {
        setIsSwitchingAction(false);
      }
    },
    [result, latexInput, language]
  );

  const handleInputChange = useCallback((nextLatex: string) => {
    setLatexInput(nextLatex);
    setErrorMessage(null);
  }, []);

  const triggerInputPulse = useCallback(() => {
    setInputPulse(false);
    if (inputPulseTimerRef.current !== null) {
      window.clearTimeout(inputPulseTimerRef.current);
    }
    window.requestAnimationFrame(() => {
      setInputPulse(true);
      inputPulseTimerRef.current = window.setTimeout(() => {
        setInputPulse(false);
        inputPulseTimerRef.current = null;
      }, 560);
    });
  }, []);

  const handleSelectConicType = useCallback((nextType: ConicType) => {
    setConicType(nextType);
    setAppMode("conics");
    conicsWorkspaceRef.current?.resetSolutionView();
  }, []);

  const handleInsertSymbolFromDrawer = useCallback(
    (symbolLatex: string) => {
      if (appMode === "function-study") {
        fsWorkspaceRef.current?.insertLatex(symbolLatex);
      } else if (appMode === "conics") {
        conicsWorkspaceRef.current?.insertLatex(symbolLatex);
      } else if (appMode === "complex") {
        complexWorkspaceRef.current?.insertLatex(symbolLatex);
      } else {
        setErrorMessage(null);
        setResult(null);
        if (mathPadRef.current) {
          mathPadRef.current.insertLatex(symbolLatex);
        } else {
          setLatexInput((prev) => prev + symbolLatex);
        }
        triggerInputPulse();
      }
      setFormulaToast(true);
      if (formulaToastTimerRef.current !== null) {
        window.clearTimeout(formulaToastTimerRef.current);
      }
      formulaToastTimerRef.current = window.setTimeout(() => {
        setFormulaToast(false);
        formulaToastTimerRef.current = null;
      }, 1800);
    },
    [appMode, triggerInputPulse]
  );

  const handleTryFormulaExample = useCallback(
    (exampleLatex: string) => {
      setAppMode("solve");
      setErrorMessage(null);
      setShowScanNotice(false);
      setResult(null);
      if (mathPadRef.current) {
        mathPadRef.current.setLatexAndFocus(exampleLatex);
      } else {
        setLatexInput(exampleLatex);
      }
      triggerInputPulse();
    },
    [triggerInputPulse]
  );

  const handleCameraScanned = useCallback((scannedLatex: string) => {
    setIsCameraOpen(false);
    setErrorMessage(null);
    setResult(null);

    if (mathPadRef.current) {
      mathPadRef.current.setLatexAndFocus(scannedLatex);
    } else {
      setLatexInput(scannedLatex);
    }

    setShowScanNotice(true);
    if (scanNoticeTimerRef.current !== null) {
      window.clearTimeout(scanNoticeTimerRef.current);
    }
    scanNoticeTimerRef.current = window.setTimeout(() => {
      setShowScanNotice(false);
      scanNoticeTimerRef.current = null;
    }, 5000);
  }, []);

  const handleDismissScanNotice = useCallback(() => {
    setShowScanNotice(false);
    if (scanNoticeTimerRef.current !== null) {
      window.clearTimeout(scanNoticeTimerRef.current);
      scanNoticeTimerRef.current = null;
    }
  }, []);

  function handleResetToInput() {
    setResult(null);
    setErrorMessage(null);
  }

  async function handleTrySupportedExample() {
    const supportedLatex = QUICK_EXAMPLES[0].latex;
    setLatexInput(supportedLatex);
    setResult(null);
    await handleSolve(supportedLatex);
  }

  return (
    <div className="flex min-h-screen flex-col bg-[var(--fh-canvas)] text-[var(--fh-text)]">
      <Header
        language={language}
        onLanguageChange={setLanguage}
        theme={theme}
        onToggleTheme={handleToggleTheme}
        onOpenFormulas={() => setIsFormulasOpen(true)}
        onOpenHistory={() => setIsHistoryOpen(true)}
        historyCount={historyEntries.length}
        onLogoClick={handleResetToInput}
        appMode={appMode}
        onAppModeChange={setAppMode}
        conicType={conicType}
        onSelectConicType={handleSelectConicType}
      />

      {/* Responsive Workspace: single-column stack on mobile (375px+), 2-column split on desktop (lg+) */}
      <main className="mx-auto w-full max-w-[1120px] flex-1 px-3.5 py-4 sm:px-6 lg:py-6">
        <div className={appMode === "solve" ? "block" : "hidden"}>
          <div className="mx-auto grid w-full max-w-[440px] grid-cols-1 gap-4 lg:max-w-none lg:grid-cols-12 lg:items-start lg:gap-6">
          {/* Left Column: Math Input Card + Primary Solve Button + Keypad */}
          <div
            className={`lg:col-span-5 ${
              result !== null ? "hidden lg:block" : "block"
            }`}
          >
            <MathInputPad
              ref={mathPadRef}
              language={language}
              value={latexInput}
              onChange={handleInputChange}
              onSolve={(latex) => void handleSolve(latex)}
              onOpenCameraScan={() => setIsCameraOpen(true)}
              isSolving={isSolving}
              errorMessage={errorMessage}
              scanNotice={showScanNotice ? t.scanReadyNotice : null}
              onDismissScanNotice={handleDismissScanNotice}
              highlightPulse={inputPulse}
            />
          </div>

          {/* Right Column: Solution Card / Unsupported Card (or clean desktop empty state) */}
          <div
            className={`lg:col-span-7 ${
              result === null ? "hidden lg:block" : "block"
            }`}
          >
            {result === null ? (
              <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-8 text-center shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] text-xl font-bold text-[#0A84FF] dark:border-[#27272A] dark:bg-[#18181B] dark:text-[#FAFAFA]">
                  Σ
                </div>
                <p className="khmer-safe mt-4 text-base font-bold text-[#0F172A] dark:text-[#FAFAFA]">
                  {language === "km"
                    ? "ដំណោះស្រាយបង្ហាញនៅទីនេះ"
                    : "Solution appears here"}
                </p>
              </div>
            ) : (
              <div className="flex flex-col gap-3.5">
                {/* Mobile Back / Edit Button (Desktop already keeps keypad visible on the left) */}
                <div className="flex items-center justify-between lg:hidden">
                  <button
                    type="button"
                    onClick={handleResetToInput}
                    className="khmer-safe inline-flex items-center gap-1.5 rounded-xl border border-[#E2E8F0] bg-[#FFFFFF] px-3 py-1.5 text-xs font-semibold text-[#0F172A] shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[#0A84FF] hover:text-[#0A84FF] dark:border-[#232327] dark:bg-[#111113] dark:text-[#FAFAFA] dark:shadow-none dark:hover:border-[#3F3F46]"
                  >
                    <span aria-hidden="true">←</span>
                    <span>{t.editProblemButton}</span>
                  </button>
                </div>

                {result.status === "solved" ? (
                  <div className="flex flex-col gap-3.5">
                    <FinalAnswerBox
                      language={language}
                      khmerPrefix={result.finalAnswerKhmerPrefix}
                      answerLatex={result.finalAnswerLatex}
                      topicLabel={result.topic[language]}
                    />
                    <FormalSolution
                      solution={result}
                      language={language}
                      onSelectAction={(actionId) =>
                        void handleSelectAction(actionId)
                      }
                      isSwitchingAction={isSwitchingAction}
                    />
                  </div>
                ) : (
                  <UnsupportedCard
                    response={result}
                    language={language}
                    onTrySupportedExample={() =>
                      void handleTrySupportedExample()
                    }
                    onEditProblem={handleResetToInput}
                  />
                )}
              </div>
            )}
          </div>
          </div>
        </div>

        <div className={appMode === "function-study" ? "block" : "hidden"}>
          <FunctionStudyWorkspace
            ref={fsWorkspaceRef}
            language={language}
            onSolvedHistory={recordHistory}
          />
        </div>

        <div className={appMode === "vectors" ? "block" : "hidden"}>
          <VectorWorkspace
            ref={vectorWorkspaceRef}
            language={language}
            onSolvedHistory={recordHistory}
          />
        </div>

        <div className={appMode === "conics" ? "block" : "hidden"}>
          <ConicsWorkspace
            ref={conicsWorkspaceRef}
            language={language}
            conicType={conicType}
            onConicTypeChange={setConicType}
            onSolvedHistory={recordHistory}
          />
        </div>

        <div className={appMode === "complex" ? "block" : "hidden"}>
          <ComplexWorkspace
            ref={complexWorkspaceRef}
            language={language}
            onSolvedHistory={recordHistory}
          />
        </div>
      </main>

      <HistoryDrawer
        isOpen={isHistoryOpen}
        language={language}
        entries={historyEntries}
        onClose={() => setIsHistoryOpen(false)}
        onSelectEntry={handleRestoreHistory}
        onDeleteEntry={handleDeleteHistory}
        onClearAll={handleClearHistory}
      />

      <FormulaDrawer
        isOpen={isFormulasOpen}
        language={language}
        onClose={() => setIsFormulasOpen(false)}
        onInsertSymbol={handleInsertSymbolFromDrawer}
        onTryExample={handleTryFormulaExample}
      />

      {formulaToast && !isFormulasOpen && (
        <div
          role="status"
          aria-live="polite"
          className="khmer-safe pointer-events-none fixed inset-x-4 bottom-5 z-40 flex justify-center"
        >
          <span className="fh-toast rounded-lg border border-[var(--fh-border)] bg-[var(--fh-cta-bg)] px-3.5 py-2 text-xs font-semibold text-[var(--fh-cta-fg)]">
            ✓ {t.formulaInsertedToast}
          </span>
        </div>
      )}

      <CameraScanModal
        isOpen={isCameraOpen}
        language={language}
        onClose={() => setIsCameraOpen(false)}
        onScanned={handleCameraScanned}
      />
    </div>
  );
}
