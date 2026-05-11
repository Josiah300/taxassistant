"use client";

import { Citation } from "@/types";

interface CitationsPanelProps {
  citations: Citation[];
}

export default function CitationsPanel({ citations }: CitationsPanelProps) {
  return (
    <div className="hidden lg:flex w-80 flex-col border-l border-[#334155] bg-[#1E293B] p-6">
      <h3 className="text-sm font-semibold text-[#10B981] uppercase tracking-wider mb-4">
        Legal References
      </h3>

      {citations.length === 0 ? (
        <p className="text-xs text-[#64748B] leading-relaxed">
          Citations from tax laws and circulars will appear here when you ask a
          question.
        </p>
      ) : (
        <div className="space-y-3 overflow-y-auto">
          {citations.map((c, i) => (
            <div
              key={i}
              className="rounded-lg border border-[#334155] bg-[#0A1628] p-3 hover:border-[#10B981]/30 transition-colors"
            >
              <div className="flex items-start justify-between mb-1">
                <span className="text-xs font-semibold text-[#10B981]">
                  [{i + 1}]
                </span>
                {c.page && (
                  <span className="text-xs text-[#64748B]">p. {c.page}</span>
                )}
              </div>
              <p className="text-xs font-medium text-[#F8FAFC] mb-1">
                {c.source}
              </p>
              {c.category && (
                <span className="inline-block text-xs text-[#94A3B8] bg-[#334155]/50 rounded px-1.5 py-0.5 mb-2">
                  {c.category.replace(/_/g, " ")}
                </span>
              )}
              <p className="text-xs text-[#CBD5E1] line-clamp-4">{c.excerpt}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
