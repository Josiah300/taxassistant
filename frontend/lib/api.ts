import { ChatResponse, Citation } from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// --- Auth helpers ---

const AUTH_KEY = "taxassistant_api_key";

export function getStoredApiKey(): string {
  if (typeof window === "undefined") return "";
  return localStorage.getItem(AUTH_KEY) || "";
}

export function setStoredApiKey(key: string): void {
  localStorage.setItem(AUTH_KEY, key);
}

export function clearStoredApiKey(): void {
  localStorage.removeItem(AUTH_KEY);
}

function authHeaders(): Record<string, string> {
  const key = getStoredApiKey();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (key) {
    headers["Authorization"] = `Bearer ${key}`;
  }
  return headers;
}

export async function verifyApiKey(key: string): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/api/auth/verify`, {
      headers: { Authorization: `Bearer ${key}` },
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function isAuthRequired(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/api/auth/verify`);
    return res.status === 401;
  } catch {
    return false;
  }
}

// --- Chat APIs ---

export async function askTaxQuestion(
  message: string,
  sessionId?: string
): Promise<ChatResponse> {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

export interface StreamCallbacks {
  onToken: (token: string) => void;
  onCitations: (citations: Citation[], sessionId: string) => void;
  onError: (error: string) => void;
  onDone: () => void;
}

export async function askTaxQuestionStream(
  message: string,
  callbacks: StreamCallbacks,
  sessionId?: string
): Promise<void> {
  const res = await fetch(`${API_URL}/api/chat/stream`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  const reader = res.body?.getReader();
  if (!reader) throw new Error("No response body");

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || !trimmed.startsWith("data: ")) continue;

      const payload = trimmed.slice(6);
      if (payload === "[DONE]") {
        callbacks.onDone();
        return;
      }

      try {
        const event = JSON.parse(payload);
        if (event.type === "token") {
          callbacks.onToken(event.content);
        } else if (event.type === "citations") {
          callbacks.onCitations(event.citations, event.session_id);
        } else if (event.type === "error") {
          callbacks.onError(event.content);
        }
      } catch {
        // skip malformed JSON lines
      }
    }
  }

  callbacks.onDone();
}

// --- Session APIs ---

export interface SessionSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface SessionMessage {
  role: "user" | "ai";
  content: string;
  citations?: Citation[];
}

export interface SessionDetail {
  id: string;
  title: string;
  messages: SessionMessage[];
}

export async function listSessions(): Promise<SessionSummary[]> {
  const res = await fetch(`${API_URL}/api/sessions`, { headers: authHeaders() });
  if (!res.ok) return [];
  return res.json();
}

export async function loadSession(sessionId: string): Promise<SessionDetail> {
  const res = await fetch(`${API_URL}/api/sessions/${sessionId}`, {
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to load session");
  return res.json();
}

export async function deleteSession(sessionId: string): Promise<void> {
  await fetch(`${API_URL}/api/sessions/${sessionId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
}

export async function exportSessionMarkdown(sessionId: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/sessions/${sessionId}/export/markdown`, {
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to export session");

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `taxassistant_${sessionId.slice(0, 8)}_${new Date().toISOString().slice(0, 10)}.md`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

export async function exportSessionPDF(sessionId: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/sessions/${sessionId}/export/pdf`, {
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to export session");

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `taxassistant_${sessionId.slice(0, 8)}_${new Date().toISOString().slice(0, 10)}.pdf`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

export async function checkHealth(): Promise<{
  status: string;
  llm_provider: string;
  pinecone_index: string;
}> {
  const res = await fetch(`${API_URL}/api/health`);
  return res.json();
}

// --- WERN APIs ---

export interface WernAnalysis {
  expense_description: string;
  wholly: {
    argument: string;
    supporting_facts: string[];
  };
  exclusively: {
    argument: string;
    supporting_facts: string[];
  };
  reasonably: {
    argument: string;
    supporting_facts: string[];
  };
  necessarily: {
    argument: string;
    supporting_facts: string[];
  };
  legal_basis: string;
  risk_assessment: string;
  recommendations: string[];
}

export interface WernResponse {
  is_applicable: boolean;
  analysis: WernAnalysis | null;
}

export async function analyzeWernSession(sessionId: string): Promise<WernResponse> {
  const res = await fetch(`${API_URL}/api/wern/analyze`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ session_id: sessionId, query: "" }),
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "WERN analysis failed" }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

export async function exportWernDocument(
  sessionId: string,
  format: "markdown" | "pdf"
): Promise<void> {
  const res = await fetch(`${API_URL}/api/wern/${sessionId}/export/${format}`, {
    headers: authHeaders(),
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "WERN export failed" }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  const ext = format === "pdf" ? "pdf" : "md";
  a.href = url;
  a.download = `wern_argument_${sessionId.slice(0, 8)}_${new Date().toISOString().slice(0, 10)}.${ext}`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}
