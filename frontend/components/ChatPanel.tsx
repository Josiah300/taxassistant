"use client";

import { useRef, useEffect } from "react";
import { ChatMessage } from "@/types";
import MessageBubble from "./MessageBubble";

interface ChatPanelProps {
  messages: ChatMessage[];
  input: string;
  isLoading: boolean;
  isStreaming: boolean;
  onInputChange: (value: string) => void;
  onSend: () => void;
}

export default function ChatPanel({
  messages,
  input,
  isLoading,
  isStreaming,
  onInputChange,
  onSend,
}: ChatPanelProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  return (
    <div className="flex flex-1 flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto p-6">
        {messages.length === 0 && (
          <div className="flex h-full items-center justify-center">
            <div className="max-w-2xl px-4 text-center">
              <div className="mb-4">
                <h2 className="mb-3 text-4xl font-bold tracking-tight text-[#F8FAFC]">
                  TaxAssistant
                </h2>
                <p className="mb-4 text-base font-medium text-[#06B6D4]">
                  Your AI-Powered Tax Consultant
                </p>
              </div>
              <p className="text-sm leading-relaxed text-[#94A3B8]">
                Ask any question about Nigerian tax law - CIT, PIT, VAT,
                withholding tax, state laws, and more. I provide strategic tax planning,
                compliance verification, and detailed legal analysis.
              </p>
            </div>
          </div>
        )}
        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}
        {isLoading && !isStreaming && (
          <div className="flex justify-start">
            <div className="rounded-2xl border border-[#334155] bg-[#1E293B] px-5 py-3 text-sm text-[#06B6D4]">
              <span className="inline-flex items-center gap-2">
                <svg className="h-4 w-4 animate-spin" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span className="animate-pulse">Searching tax provisions...</span>
              </span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="border-t border-[#334155] bg-[#1E293B] p-4">
        <div className="mx-auto flex max-w-4xl items-end gap-3">
          <textarea
            value={input}
            onChange={(e) => onInputChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a tax question..."
            rows={1}
            className="flex-1 resize-none rounded-xl border border-[#334155] bg-[#0A1628] px-4 py-3 text-sm text-[#F8FAFC] transition-all placeholder-[#64748B] focus:border-[#06B6D4] focus:outline-none focus:ring-2 focus:ring-[#06B6D4]/20"
          />
          <button
            onClick={onSend}
            disabled={isLoading || !input.trim()}
            className="rounded-xl bg-[#06B6D4] px-6 py-3 text-sm font-semibold text-[#0A1628] shadow-md transition-all duration-200 hover:bg-[#0891B2] hover:shadow-lg disabled:cursor-not-allowed disabled:opacity-40"
          >
            Ask
          </button>
        </div>
      </div>
    </div>
  );
}
