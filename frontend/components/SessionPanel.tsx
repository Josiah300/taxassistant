"use client";

import { useEffect, useState } from "react";
import {
  SessionSummary,
  listSessions,
  deleteSession,
  exportSessionMarkdown,
  exportSessionPDF,
} from "@/lib/api";

interface SessionPanelProps {
  sessionId: string | null;
  onNewSession: () => void;
  onLoadSession: (sessionId: string) => void;
}

export default function SessionPanel({
  sessionId,
  onNewSession,
  onLoadSession,
}: SessionPanelProps) {
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [showExportMenu, setShowExportMenu] = useState<string | null>(null);

  const refreshSessions = async () => {
    const data = await listSessions();
    setSessions(data);
  };

  useEffect(() => {
    refreshSessions();
  }, [sessionId]);

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    await deleteSession(id);
    if (id === sessionId) {
      onNewSession();
    }
    refreshSessions();
  };

  const handleExportMarkdown = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await exportSessionMarkdown(id);
    } catch (error) {
      console.error("Export failed:", error);
    }
    setShowExportMenu(null);
  };

  const handleExportPDF = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await exportSessionPDF(id);
    } catch (error) {
      console.error("Export failed:", error);
    }
    setShowExportMenu(null);
  };

  const toggleExportMenu = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    setShowExportMenu(showExportMenu === id ? null : id);
  };

  return (
    <div className="hidden w-64 flex-col border-r border-[#334155] bg-[#1E293B] md:flex">
      <div className="p-6 pb-3">
        <h1 className="mb-1 text-xl font-bold tracking-tight text-[#F8FAFC]">TaxAssistant</h1>
        <p className="mb-4 text-xs font-medium text-[#64748B]">AI-Powered Tax Consultant</p>

        <button
          onClick={onNewSession}
          className="w-full rounded-lg border border-[#334155] bg-[#06B6D4] px-4 py-2.5 text-sm font-medium text-[#0A1628] shadow-sm transition-all duration-200 hover:bg-[#0891B2] hover:shadow-md"
        >
          + New Inquiry
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 pb-4">
        {sessions.length > 0 && (
          <p className="mb-2 px-3 text-xs font-semibold uppercase tracking-wider text-[#64748B]">
            History
          </p>
        )}
        {sessions.map((s) => (
          <div
            key={s.id}
            onClick={() => onLoadSession(s.id)}
            className={`group relative mb-1 flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-sm transition-all duration-200 ${
              s.id === sessionId
                ? "bg-[#334155] text-[#F8FAFC] shadow-sm"
                : "text-[#94A3B8] hover:bg-[#334155]/50 hover:text-[#CBD5E1]"
            }`}
          >
            <span className="flex-1 truncate">{s.title}</span>
            <div className="hidden shrink-0 items-center gap-1 group-hover:flex">
              <div className="relative">
                <button
                  onClick={(e) => toggleExportMenu(e, s.id)}
                  className="px-1 text-xs text-[#64748B] transition-colors hover:text-[#06B6D4]"
                  title="Export session"
                >
                  Export
                </button>
                {showExportMenu === s.id && (
                  <div className="absolute right-0 top-full z-10 mt-1 min-w-[120px] rounded-lg border border-[#334155] bg-[#0A1628] py-1 shadow-lg">
                    <button
                      onClick={(e) => handleExportMarkdown(e, s.id)}
                      className="w-full px-3 py-2 text-left text-xs text-[#CBD5E1] transition-colors hover:bg-[#334155]"
                    >
                      Markdown
                    </button>
                    <button
                      onClick={(e) => handleExportPDF(e, s.id)}
                      className="w-full px-3 py-2 text-left text-xs text-[#CBD5E1] transition-colors hover:bg-[#334155]"
                    >
                      PDF
                    </button>
                  </div>
                )}
              </div>
              <button
                onClick={(e) => handleDelete(e, s.id)}
                className="px-1 text-xs text-[#64748B] transition-colors hover:text-red-400"
                title="Delete session"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
