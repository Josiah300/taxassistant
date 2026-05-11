from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import require_api_key
from app.config import settings
from app.db import init_db
from app.models.schemas import HealthResponse
from app.routers import chat, ingest, sessions, wern


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="TaxAssistant API",
    description="Agentic RAG-powered Nigerian tax advisory system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(ingest.router)
app.include_router(sessions.router)
app.include_router(wern.router)


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        llm_provider=settings.llm_provider,
        pinecone_index=settings.pinecone_index,
    )


@app.get("/api/auth/verify", dependencies=[Depends(require_api_key)])
async def verify_auth():
    """Verify that the provided API key is valid."""
    return {"authenticated": True}
