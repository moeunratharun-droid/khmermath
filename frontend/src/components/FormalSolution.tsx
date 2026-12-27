"use client";

import { useState } from "react";
import type { Language, SolvedResponse } from "@/types/solver";
import { UI_STRINGS } from "@/lib/i18n";
import { useSwipeTabs } from "@/lib/useSwipeNavigation";
import { MathDisplay } from "@/components/MathDisplay";
import { StepPopover } from "@/components/StepPopover";
import { UnderlineTabBar } from "@/components/UnderlineTabBar";

interface FormalSolutionProps {
  solution: SolvedResponse;
  language: Language;
  onSelectAction?: (actionId: string) => void;
  isSwitchingAction?: boolean;
}

/**
 * Displays the Formal Exam Solution (`ដំណោះស្រាយផ្លូវការ`) in a continuous
 * Cambodian BacII `អត្រាកំណែ` notebook-flow exam sheet.
 *
 * Strict separation rule preserved:
 *  - Visible lines show concise MoEYS connectors (`គេមាន`, `គេបាន`, `នោះ`, `ដោយ`)
 *    or aligned continuation indents (`=`, `⇒`) paired with crisp KaTeX math.
 *  - Detailed bilingual explanations stay collapsed until the student taps a line.
 */
export function FormalSolution({
  solution,
  language,
  onSelectAction,
  isSwitchingAction = false,
}: FormalSolutionProps) {
  const t = UI_STRINGS[language];
  const [expandedStepId, setExpandedStepId] = useState<string | null>(null);

  const actions = solution.availableActions ?? [];
  const hasMultipleActions = actions.length > 1 && Boolean(onSelectAction);
  const activeActionIndex = Math.max(
    0,
    actions.findIndex((a) => a.isActive)
  );
  const activeActionId = actions[activeActionIndex]?.id ?? "";

  const handleSelectMethod = (actionId: string) => {
    if (isSwitchingAction || actionId === activeActionId) return;
    setExpandedStepId(null);
    onSelectAction?.(actionId);
  };

  const methodSwipeHandlers = useSwipeTabs({
    currentIndex: activeActionIndex,
    totalTabs: actions.length,
    disabled: !hasMultipleActions || isSwitchingAction,
    onSelectIndex: (nextIndex) => {
      const next = actions[nextIndex];
      if (next) handleSelectMethod(next.id);
    },
  });

  function toggleStep(stepId: string) {
    setExpandedStepId((current) => (current === stepId ? null : stepId));
  }

  return (
    <section
      {...(hasMultipleActions ? methodSwipeHandlers : {})}
      className="rounded-2xl border border-[#E2E8F0] bg-[#FFFFFF] p-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:border-[#232327] dark:bg-[#111113] dark:shadow-none"
    >
      {/* Exam Sheet Header */}
      <div className="flex items-start justify-between gap-2 border-b border-[#E2E8F0] pb-3 dark:border-[#232327]">
        <div>
          <h2 className="khmer-safe text-base font-bold text-[#0F172A] dark:text-[#FAFAFA]">
            {t.formalSolutionHeading}
          </h2>
          <p className="khmer-safe mt-0.5 text-xs text-[#64748B] dark:text-[#A1A1AA]">
            {t.tapStepHint}
          </p>
        </div>
        <span className="khmer-safe shrink-0 rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-0.5 text-[11px] font-semibold text-[#475569] dark:border-[#232327] dark:bg-[#0C0C0E] dark:text-[#A1A1AA]">
          {solution.formalIntroKhmer}
        </span>
      </div>

      {/* Flat Underline Method Tabs (`វិធីដោះស្រាយ`) when multiple actions exist */}
      {hasMultipleActions && (
        <UnderlineTabBar
          layout="scrollable"
          ariaLabel={language === "km" ? "វិធីដោះស្រាយ" : "Solution methods"}
          activeId={activeActionId}
          onSelect={handleSelectMethod}
          tabs={actions.map((act) => ({
            id: act.id,
            label: language === "km" ? act.labelKm : act.labelEn,
            disabled: isSwitchingAction,
          }))}
          className="mt-1"
        />
      )}

      {/* Continuous BacII Notebook-Flow Exam Sheet */}
      <div
        className={`mt-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC]/70 px-2.5 py-2 transition-opacity dark:border-[#232327] dark:bg-[#0C0C0E] ${
          isSwitchingAction ? "opacity-60" : "opacity-100"
        }`}
      >
        <ol className="flex flex-col">
          {solution.steps.map((step, index) => {
            const isSelected = expandedStepId === step.id;
            const isCont = Boolean(step.isContinuation);
            const rawConnector =
              language === "en"
                ? step.connectorEn || step.connectorKm || step.khmerLead
                : step.connectorKm || step.khmerLead;
            const connector = isCont ? undefined : rawConnector;
            const isLongConnector = Boolean(connector && connector.length > 10);
            const inlineNote =
              language === "en"
                ? step.inlineNoteEn || step.inlineNoteKm
                : step.inlineNoteKm;

            const showTopHairline = index > 0 && !isCont;

            return (
              <li
                key={step.id}
                className={
                  showTopHairline
                    ? "border-t border-[#E2E8F0]/75 pt-1.5 mt-1.5 dark:border-[#232327]/80"
                    : index > 0
                      ? "mt-0.5"
                      : ""
                }
              >
                <div
                  role="button"
                  tabIndex={0}
                  onClick={() => toggleStep(step.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      toggleStep(step.id);
                    }
                  }}
                  aria-expanded={isSelected}
                  className={`group flex cursor-pointer items-start justify-between gap-2 rounded-lg px-2 py-1.5 transition-colors ${
                    isSelected
                      ? "bg-[#EFF6FF]/80 dark:bg-[#18181B]"
                      : "hover:bg-[#FFFFFF] dark:hover:bg-[#161619]"
                  }`}
                >
                  {/* Left Margin Connector + Flowing KaTeX Line */}
                  <div
                    className={`flex min-w-0 flex-1 ${
                      isLongConnector
                        ? "flex-col gap-0.5"
                        : "flex-col gap-0.5 sm:flex-row sm:items-baseline sm:gap-3"
                    }`}
                  >
                    {isCont ? (
                      <span
                        aria-hidden="true"
                        className="hidden sm:inline-block sm:w-[5.25rem] sm:shrink-0"
                      />
                    ) : connector ? (
                      <span className="khmer-safe shrink-0 text-xs font-bold text-[#0A84FF] sm:w-[5.25rem] sm:text-[13px] dark:text-[#D4D4D8]">
                        {connector}
                      </span>
                    ) : (
                      <span
                        aria-hidden="true"
                        className="hidden sm:inline-block sm:w-[5.25rem] sm:shrink-0"
                      />
                    )}

                    <div
                      className={`min-w-0 flex-1 overflow-x-auto overflow-y-hidden no-scrollbar py-1 ${
                        isCont ? "pl-4 sm:pl-2" : ""
                      }`}
                    >
                      <div className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1 text-[#0F172A] dark:text-[#FAFAFA]">
                        <MathDisplay
                          latex={
                            step.khmerNote
                              ? `${step.latex} ${step.khmerNote}`
                              : step.latex
                          }
                          className="text-sm sm:text-[15.5px]"
                        />
                        {inlineNote && (
                          <span className="khmer-safe text-xs font-medium text-[#64748B] dark:text-[#A1A1AA]">
                            ({inlineNote})
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Quiet Right-Edge Explanation Toggle */}
                  <span
                    aria-hidden="true"
                    title={language === "km" ? "ពន្យល់" : "Explain"}
                    className={`mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold transition-colors ${
                      isSelected
                        ? "border-[#0A84FF] bg-[#0A84FF] text-[#FFFFFF] dark:border-[#F4F4F5] dark:bg-[#F4F4F5] dark:text-[#09090B]"
                        : "border-[#E2E8F0] bg-[#FFFFFF] text-[#64748B] group-hover:border-[#BFDBFE] group-hover:text-[#0A84FF] dark:border-[#27272A] dark:bg-[#111113] dark:text-[#71717A] dark:group-hover:border-[#3F3F46] dark:group-hover:text-[#FAFAFA]"
                    }`}
                  >
                    {isSelected ? "▴" : "?"}
                  </span>
                </div>

                {/* Collapsible Bilingual Explanation Drawer */}
                <div className="px-2">
                  <StepPopover
                    isOpen={isSelected}
                    language={language}
                    title={step.explanation.title}
                    body={step.explanation.body}
                  />
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
