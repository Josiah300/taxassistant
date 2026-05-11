# TaxAssistant

TaxAssistant is an AI-powered Nigerian tax research and advisory assistant. It combines a FastAPI backend, a Next.js frontend, a LangGraph-based RAG engine, Pinecone vector search, and a local corpus of Nigerian tax documents.

The system is designed to answer Nigerian tax questions with cited source excerpts, preserve chat sessions, export conversations, and build WERN deductibility arguments for expense-related queries.

## Project Structure

```text
.
|-- backend/                 # FastAPI app, auth, SQLite chat history, API routers
|-- frontend/                # Next.js 15 + React 19 chat UI
|-- rag_engine/              # LangGraph RAG pipeline, ingestion, LLM, embeddings, Pinecone wrapper
|-- data_bank/               # Nigerian tax source documents used for ingestion
|-- testing/                 # Manual/reference test documents
|-- docker-compose.yml       # Backend + frontend containers
|-- .env.example             # Required environment variables
`-- start_backend.bat        # Windows helper for backend dev server
```

## Core Components

- **Backend:** FastAPI application in `backend/app/main.py`.
- **Frontend:** Next.js app in `frontend/app/page.tsx`.
- **RAG engine:** `rag_engine.TaxAgent`, exposed from `rag_engine/__init__.py`.
- **Vector store:** Pinecone, wrapped by `rag_engine/vectorstore.py`.
- **Document ingestion:** `rag_engine/ingest.py`.
- **Chat history:** SQLite database at `backend/chat_history.db`.
- **Authentication:** Optional Bearer token auth controlled by `API_KEY`.

## Features

- Streaming and non-streaming tax chat endpoints.
- Citation panel with retrieved legal references.
- Session history with load/delete support.
- Conversation export to Markdown and PDF.
- WERN argument builder for deductibility questions.
- Optional Tavily web search for recent Nigerian tax developments.
- Docker Compose setup for backend and frontend.

## Environment Variables

Create a `.env` file in the project root. Start from:

```powershell
Copy-Item .env.example .env
```

Important variables:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=
OPENAI_API_KEY=

PINECONE_API_KEY=
PINECONE_INDEX=taxprov1

TAVILY_API_KEY=
ENABLE_WEB_SEARCH=false

FRONTEND_URL=http://localhost:3000
DATA_PATH=./data_bank/nigerian_tax_data

API_KEY=
```

`LLM_PROVIDER` supports `gemini` or `openai`.

If `API_KEY` is empty, protected endpoints are open. If it is set, frontend users must enter the same key, which is sent as a Bearer token.

## Local Development

### Backend

From the repository root:

```powershell
cd backend
python -m venv ..\venv
..\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "C:\Users\Administrator\tax-architect"
uvicorn app.main:app --reload --port 8000
```

There is also a Windows helper:

```powershell
.\start_backend.bat
```

Backend health check:

```text
GET http://localhost:8000/api/health
```

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

```text
http://localhost:3000
```

By default the frontend calls:

```text
http://localhost:8000
```

You can override this with `NEXT_PUBLIC_API_URL`.

## Docker

Run both services:

```powershell
docker compose up --build
```

Services:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:3000`

The backend container mounts `./data_bank` read-only at `/app/data_bank`.

## Ingesting Documents

The corpus lives under:

```text
data_bank/nigerian_tax_data
```

Supported source formats are PDF and DOCX.

Run ingestion from the project root after configuring `.env`:

```powershell
cd backend
$env:PYTHONPATH = "C:\Users\Administrator\tax-architect"
python -m rag_engine.ingest
```

You can also trigger ingestion through the API:

```text
POST /api/ingest
```

Request body:

```json
{
  "data_path": "./data_bank/nigerian_tax_data"
}
```

Ingestion chunks documents, embeds them with the selected provider, and upserts them into the configured Pinecone index.

## Main API Endpoints

```text
GET    /api/health
GET    /api/auth/verify
POST   /api/chat
POST   /api/chat/stream
POST   /api/ingest
GET    /api/sessions
GET    /api/sessions/{session_id}
DELETE /api/sessions/{session_id}
GET    /api/sessions/{session_id}/export/markdown
GET    /api/sessions/{session_id}/export/pdf
POST   /api/wern/analyze
GET    /api/wern/{session_id}/export/markdown
GET    /api/wern/{session_id}/export/pdf
```

## RAG Flow

The agent pipeline in `rag_engine/agent.py`:

1. Analyzes the user query.
2. Generates search queries and metadata filters.
3. Retrieves relevant chunks from Pinecone.
4. Evaluates whether another retrieval round is needed.
5. Optionally performs Tavily web search when enabled and the query asks for recent information.
6. Generates an answer using retrieved context.
7. Returns citations from vector and web sources.

## Data Corpus

The current corpus includes:

- Nigerian primary tax laws, including 2025 tax reform documents.
- State revenue administration laws.
- FIRS/NRS circulars and public notices.
- Third-party opinions and analysis documents.

The folder structure is used as metadata during ingestion:

```text
category/sub_category/file
```

For example:

```text
interpretive_docs/circulars/example.pdf
```

## Current Notes

- `frontend/components/WernPanel.tsx` uses the shared API helper and respects `NEXT_PUBLIC_API_URL`.
- Local SQLite runtime files such as `backend/chat_history.db-shm` and `backend/chat_history.db-wal` should not be committed.
- The repo currently has many uncommitted/new files, including the data corpus.

## Useful Files

- `DESIGN_SYSTEM.md` - frontend visual design reference.
- `OPTION_C_FEATURES.md` - feature planning notes.
- `taxassistant_complete_system_prompt.md` - legacy/main assistant prompt reference.
- `original_system_prompt_full.txt` - earlier prompt reference.
- `testing/Tax Query Audit.docx` - manual audit/testing reference.
