from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class Citation(BaseModel):
    source: str
    page: int | None = None
    excerpt: str
    category: str | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    session_id: str


class IngestRequest(BaseModel):
    data_path: str = "./data_bank/nigerian_tax_data"


class IngestResponse(BaseModel):
    status: str
    documents_processed: int
    chunks_created: int


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    pinecone_index: str


class SessionSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str


class MessageOut(BaseModel):
    role: str
    content: str
    citations: list[Citation] | None = None


class SessionDetail(BaseModel):
    id: str
    title: str
    messages: list[MessageOut]
