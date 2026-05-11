from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.schemas import IngestRequest, IngestResponse

router = APIRouter(prefix="/api", tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(request: IngestRequest):
    """Trigger re-ingestion of tax documents into Pinecone."""
    from rag_engine.ingest import run_ingestion

    try:
        result = run_ingestion(
            data_path=request.data_path,
            pinecone_api_key=settings.pinecone_api_key,
            pinecone_index=settings.pinecone_index,
            llm_provider=settings.llm_provider,
            gemini_api_key=settings.gemini_api_key,
            openai_api_key=settings.openai_api_key,
        )
        return IngestResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
