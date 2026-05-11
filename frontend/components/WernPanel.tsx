"use client";

import { useState } from "react";
import { analyzeWernSession, exportWernDocument, WernAnalysis } from "@/lib/api";

interface WernPanelProps {
  sessionId: string | null;
}

export default function WernPanel({ sessionId }: WernPanelProps) {
  const [wernData, setWernData] = useState<WernAnalysis | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [isPanelOpen, setIsPanelOpen] = useState(false);

  const analyzeWern = async () => {
    if (!sessionId) {
      alert("No active session. Please start a conversation first.");
      return;
    }

    setIsLoading(true);
    try {
      const data = await analyzeWernSession(sessionId);
      if (data.is_applicable && data.analysis) {
        setWernData(data.analysis);
        setIsExpanded(true);
      } else {
        alert("No deductibility question found in this conversation. Please ask about an expense deduction first.");
      }
    } catch (error) {
      console.error("WERN analysis failed:", error);
      alert("Failed to analyze deductibility. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const exportWern = async (format: "markdown" | "pdf") => {
    if (!sessionId) return;

    try {
      await exportWernDocument(sessionId, format);
    } catch (error) {
      console.error("Export failed:", error);
      alert("Failed to export WERN argument. Please try again.");
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk.toLowerCase()) {
      case "low":
        return "text-[#10B981]";
      case "medium":
        return "text-[#F59E0B]";
      case "high":
        return "text-red-400";
      default:
        return "text-[#94A3B8]";
    }
  };

  return (
    <>
      <button
        onClick={() => setIsPanelOpen(!isPanelOpen)}
        className="fixed right-0 top-1/2 z-40 -translate-y-1/2 rounded-l-lg bg-[#F59E0B] px-3 py-6 text-[#0A1628] shadow-lg transition-all duration-300 hover:bg-[#D97706]"
        title="WERN Argument Builder"
      >
        <div className="flex flex-col items-center text-xs font-bold leading-tight">
          <span>W</span>
          <span>E</span>
          <span>R</span>
          <span>N</span>
        </div>
      </button>

      <div
        className={`fixed right-0 top-0 z-30 h-screen w-96 transform border-l border-[#334155] bg-[#1E293B] shadow-2xl transition-transform duration-300 ease-in-out ${
          isPanelOpen ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="flex h-full flex-col">
          <div className="flex items-center justify-between border-b border-[#334155] p-6 pb-3">
            <h3 className="text-sm font-semibold uppercase tracking-wider text-[#F59E0B]">
              WERN Argument Builder
            </h3>
            <button
              onClick={() => setIsPanelOpen(false)}
              className="text-[#64748B] transition-colors hover:text-[#F8FAFC]"
            >
              x
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-6">
            {!wernData ? (
              <div>
                <p className="mb-4 text-xs leading-relaxed text-[#64748B]">
                  Build structured "Wholly, Exclusively, Reasonably, and Necessarily" arguments for expense deductibility.
                </p>
                <button
                  onClick={analyzeWern}
                  disabled={isLoading || !sessionId}
                  className="w-full rounded-lg bg-[#F59E0B] px-4 py-2.5 text-sm font-medium text-[#0A1628] transition-all duration-200 hover:bg-[#D97706] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {isLoading ? "Analyzing..." : "Analyze Deductibility"}
                </button>
              </div>
            ) : (
              <div>
                <div className="mb-4 rounded-lg border border-[#334155] bg-[#0A1628] p-3">
                  <p className="mb-2 text-xs font-medium text-[#F8FAFC]">
                    {wernData.expense_description}
                  </p>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-[#64748B]">Risk:</span>
                    <span className={`text-xs font-semibold ${getRiskColor(wernData.risk_assessment)}`}>
                      {wernData.risk_assessment}
                    </span>
                  </div>
                </div>

                <button
                  onClick={() => setIsExpanded(!isExpanded)}
                  className="mb-3 w-full text-center text-xs text-[#06B6D4] transition-colors hover:text-[#0891B2]"
                >
                  {isExpanded ? "Collapse Details" : "Expand Details"}
                </button>

                {isExpanded && (
                  <div className="mb-4 space-y-3">
                    <WernCategory title="WHOLLY" argument={wernData.wholly.argument} facts={wernData.wholly.supporting_facts} />
                    <WernCategory title="EXCLUSIVELY" argument={wernData.exclusively.argument} facts={wernData.exclusively.supporting_facts} />
                    <WernCategory title="REASONABLY" argument={wernData.reasonably.argument} facts={wernData.reasonably.supporting_facts} />
                    <WernCategory title="NECESSARILY" argument={wernData.necessarily.argument} facts={wernData.necessarily.supporting_facts} />

                    <div className="rounded-lg border border-[#10B981]/20 bg-[#0A1628] p-3">
                      <h4 className="mb-2 text-xs font-bold text-[#10B981]">LEGAL BASIS</h4>
                      <p className="text-xs text-[#CBD5E1]">{wernData.legal_basis}</p>
                    </div>

                    {wernData.recommendations.length > 0 && (
                      <div className="rounded-lg border border-[#F59E0B]/20 bg-[#0A1628] p-3">
                        <h4 className="mb-2 text-xs font-bold text-[#F59E0B]">RECOMMENDATIONS</h4>
                        <ul className="space-y-1 text-xs text-[#CBD5E1]">
                          {wernData.recommendations.map((rec, i) => (
                            <li key={i}>- {rec}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}

                <div className="space-y-2">
                  <div className="flex gap-2">
                    <button
                      onClick={() => exportWern("markdown")}
                      className="flex-1 rounded-lg bg-[#06B6D4] px-3 py-2 text-xs font-medium text-[#0A1628] transition-all duration-200 hover:bg-[#0891B2]"
                    >
                      Markdown
                    </button>
                    <button
                      onClick={() => exportWern("pdf")}
                      className="flex-1 rounded-lg bg-[#10B981] px-3 py-2 text-xs font-medium text-[#0A1628] transition-all duration-200 hover:bg-[#059669]"
                    >
                      PDF
                    </button>
                  </div>
                  <button
                    onClick={() => setWernData(null)}
                    className="w-full rounded-lg bg-[#334155] px-3 py-2 text-xs font-medium text-[#CBD5E1] transition-all duration-200 hover:bg-[#475569]"
                  >
                    Clear
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {isPanelOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/20 backdrop-blur-sm"
          onClick={() => setIsPanelOpen(false)}
        />
      )}
    </>
  );
}

function WernCategory({
  title,
  argument,
  facts,
}: {
  title: string;
  argument: string;
  facts: string[];
}) {
  return (
    <div className="rounded-lg border border-[#334155] bg-[#0A1628] p-3">
      <h4 className="mb-2 text-xs font-bold text-[#06B6D4]">{title}</h4>
      <p className="mb-2 text-xs text-[#CBD5E1]">{argument}</p>
      <ul className="space-y-1 text-xs text-[#94A3B8]">
        {facts.map((fact, i) => (
          <li key={i}>- {fact}</li>
        ))}
      </ul>
    </div>
  );
}
