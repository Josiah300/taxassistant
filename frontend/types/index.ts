export interface Citation {
  source: string;
  page: number | null;
  excerpt: string;
  category: string | null;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  session_id: string;
}

export interface ChatMessage {
  role: "user" | "ai";
  content: string;
  citations?: Citation[];
}
