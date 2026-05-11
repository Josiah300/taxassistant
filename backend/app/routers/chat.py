import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.auth import require_api_key
from app.config import settings
from app.db import create_session, save_message
from app.models.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["chat"], dependencies=[Depends(require_api_key)])


def _get_agent():
    from rag_engine import TaxAgent

    return TaxAgent(
        llm_provider=settings.llm_provider,
        gemini_api_key=settings.gemini_api_key,
        openai_api_key=settings.openai_api_key,
        pinecone_api_key=settings.pinecone_api_key,
        pinecone_index=settings.pinecone_index,
        tavily_api_key=settings.tavily_api_key if settings.tavily_api_key else None,
        enable_web_search=settings.enable_web_search,
    )


def _make_title(message: str) -> str:
    """Create a short session title from the first user message."""
    title = message.strip().replace("\n", " ")
    if len(title) > 60:
        title = title[:57] + "..."
    return title


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint — sends query to the agentic RAG pipeline."""
    session_id = request.session_id or str(uuid.uuid4())

    try:
        # Ensure session exists
        create_session(session_id, _make_title(request.message))

        # Save user message
        save_message(session_id, "user", request.message)

        agent = _get_agent()
        result = await agent.query(request.message)

        # Save AI response
        save_message(session_id, "ai", result["answer"], result["citations"])

        return ChatResponse(
            answer=result["answer"],
            citations=result["citations"],
            session_id=session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Streaming chat endpoint — sends answer tokens via SSE, then citations."""
    session_id = request.session_id or str(uuid.uuid4())

    # Ensure session exists and save user message before streaming begins
    create_session(session_id, _make_title(request.message))
    save_message(session_id, "user", request.message)

    async def event_stream():
        full_answer = ""
        all_citations = []

        try:
            agent = _get_agent()
            async for event in agent.query_stream(request.message):
                if event["type"] == "token":
                    full_answer += event["content"]
                    data = json.dumps({"type": "token", "content": event["content"]})
                    yield f"data: {data}\n\n"
                elif event["type"] == "citations":
                    all_citations = event["citations"]
                    data = json.dumps({
                        "type": "citations",
                        "citations": event["citations"],
                        "session_id": session_id,
                    })
                    yield f"data: {data}\n\n"

            # Save AI response after streaming completes
            save_message(session_id, "ai", full_answer, all_citations)

            yield "data: [DONE]\n\n"
        except Exception as e:
            error = json.dumps({"type": "error", "content": str(e)})
            yield f"data: {error}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
