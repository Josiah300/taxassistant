"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import { ChatMessage, Citation } from "@/types";
import {
  askTaxQuestionStream,
  loadSession,
  isAuthRequired,
  getStoredApiKey,
  clearStoredApiKey,
  verifyApiKey,
} from "@/lib/api";
import ChatPanel from "@/components/ChatPanel";
import CitationsPanel from "@/components/CitationsPanel";
import SessionPanel from "@/components/SessionPanel";
import LoginScreen from "@/components/LoginScreen";
import WernPanel from "@/components/WernPanel";

export default function Home() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [citations, setCitations] = useState<Citation[]>([]);
  const streamContentRef = useRef("");

  // Auth state: null = checking, true = authenticated, false = needs login
  const [authenticated, setAuthenticated] = useState<boolean | null>(null);

  useEffect(() => {
    async function checkAuth() {
      const needsAuth = await isAuthRequired();
      if (!needsAuth) {
        setAuthenticated(true);
        return;
      }
      // Auth is required — check if we have a stored valid key
      const storedKey = getStoredApiKey();
      if (storedKey) {
        const valid = await verifyApiKey(storedKey);
        setAuthenticated(valid);
        if (!valid) clearStoredApiKey();
      } else {
        setAuthenticated(false);
      }
    }
    checkAuth();
  }, []);

  const handleSend = useCallback(async () => {
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;

    const userMessage: ChatMessage = { role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    setIsStreaming(false);
    streamContentRef.current = "";

    const aiMessageIndex = messages.length + 1;
    setMessages((prev) => [...prev, { role: "ai", content: "" }]);

    try {
      await askTaxQuestionStream(trimmed, {
        onToken: (token) => {
          setIsStreaming(true);
          streamContentRef.current += token;
          const content = streamContentRef.current;
          setMessages((prev) => {
            const updated = [...prev];
            updated[aiMessageIndex] = { role: "ai", content };
            return updated;
          });
        },
        onCitations: (newCitations, newSessionId) => {
          setSessionId(newSessionId);
          setCitations(newCitations);
          setMessages((prev) => {
            const updated = [...prev];
            updated[aiMessageIndex] = {
              ...updated[aiMessageIndex],
              citations: newCitations,
            };
            return updated;
          });
        },
        onError: (error) => {
          setMessages((prev) => {
            const updated = [...prev];
            updated[aiMessageIndex] = {
              role: "ai",
              content: `Error: ${error}`,
            };
            return updated;
          });
        },
        onDone: () => {
          setIsLoading(false);
          setIsStreaming(false);
        },
      }, sessionId ?? undefined);
    } catch {
      setMessages((prev) => {
        const updated = [...prev];
        updated[aiMessageIndex] = {
          role: "ai",
          content:
            "I encountered an error processing your question. Please try again.",
        };
        return updated;
      });
      setIsLoading(false);
      setIsStreaming(false);
    }
  }, [input, isLoading, messages.length, sessionId]);

  const handleNewSession = () => {
    setMessages([]);
    setSessionId(null);
    setCitations([]);
    setInput("");
  };

  const handleLoadSession = async (id: string) => {
    try {
      const session = await loadSession(id);
      setSessionId(session.id);
      setMessages(session.messages as ChatMessage[]);

      const lastAi = [...session.messages].reverse().find((m) => m.role === "ai");
      setCitations((lastAi?.citations as Citation[]) ?? []);
    } catch {
      // Session may have been deleted
    }
  };

  // Still checking auth status
  if (authenticated === null) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#0A1628]">
        <div className="text-center">
          <svg className="animate-spin h-8 w-8 text-[#06B6D4] mx-auto mb-3" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          <p className="text-[#94A3B8] text-sm">Loading TaxAssistant...</p>
        </div>
      </div>
    );
  }

  // Needs login
  if (!authenticated) {
    return <LoginScreen onAuthenticated={() => setAuthenticated(true)} />;
  }

  return (
    <div className="flex h-screen bg-[#0A1628]">
      <SessionPanel
        sessionId={sessionId}
        onNewSession={handleNewSession}
        onLoadSession={handleLoadSession}
      />

      <ChatPanel
        messages={messages}
        input={input}
        isLoading={isLoading}
        isStreaming={isStreaming}
        onInputChange={setInput}
        onSend={handleSend}
      />

      <CitationsPanel citations={citations} />

      <WernPanel sessionId={sessionId} />
    </div>
  );
}
