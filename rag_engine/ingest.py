import os
import time
from pathlib import Path

from rag_engine.chunking import chunk_document
from rag_engine.config import SUPPORTED_EXTENSIONS
from rag_engine.embeddings import get_embeddings
from rag_engine.vectorstore import TaxVectorStore


def run_ingestion(
    data_path: str,
    pinecone_api_key: str,
    pinecone_index: str,
    llm_provider: str = "gemini",
    gemini_api_key: str = "",
    openai_api_key: str = "",
) -> dict:
    """Ingest all tax documents from data_path into Pinecone.

    Returns:
        dict with keys: status, documents_processed, chunks_created
    """
    embeddings = get_embeddings(
        provider=llm_provider,
        gemini_api_key=gemini_api_key,
        openai_api_key=openai_api_key,
    )

    store = TaxVectorStore(
        pinecone_api_key=pinecone_api_key,
        index_name=pinecone_index,
        embeddings=embeddings,
    )

    documents_processed = 0
    chunks_created = 0

    print(f"Starting ingestion from: {data_path}")

    for root, _dirs, files in os.walk(data_path):
        for filename in files:
            file_path = os.path.join(root, filename)
            ext = Path(filename).suffix.lower()

            if ext not in SUPPORTED_EXTENSIONS:
                continue

            # Derive category metadata from folder structure
            rel_path = os.path.relpath(root, data_path)
            parts = rel_path.replace("\\", "/").split("/")
            category = parts[0] if parts[0] != "." else "uncategorized"
            sub_category = parts[1] if len(parts) > 1 else ""

            print(f"Processing: [{category}/{sub_category}] {filename}")

            try:
                # Delete old vectors for this document (idempotent re-ingestion)
                doc_prefix = filename.replace(" ", "_")[:50]
                store.delete_by_prefix(doc_prefix)

                # Chunk the document
                chunks = chunk_document(file_path)
                if not chunks:
                    print(f"  Skipped (no extractable text): {filename}")
                    continue

                # Embed and upsert in batches
                batch_size = 50
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i : i + batch_size]
                    texts = [c["text"] for c in batch]
                    vectors = embeddings.embed_documents(texts)

                    upsert_data = []
                    for j, (chunk, vector) in enumerate(zip(batch, vectors)):
                        vec_id = f"{doc_prefix}-c{i + j}"
                        metadata = {
                            "text": chunk["text"],
                            "law_name": filename,
                            "category": category,
                            "sub_category": sub_category,
                            "page": chunk["page"],
                            "chunk_index": chunk["chunk_index"],
                            "section_header": chunk["section_header"],
                            "regime": "2026",
                        }
                        upsert_data.append((vec_id, vector, metadata))

                    store._index.upsert(vectors=upsert_data)
                    chunks_created += len(batch)

                documents_processed += 1
                time.sleep(0.2)  # Rate limiting

            except Exception as e:
                print(f"  Error processing {filename}: {e}")

    print(f"\nIngestion complete: {documents_processed} documents, {chunks_created} chunks")

    return {
        "status": "completed",
        "documents_processed": documents_processed,
        "chunks_created": chunks_created,
    }


if __name__ == "__main__":
    import sys
    from dotenv import load_dotenv

    load_dotenv()

    data_path = os.getenv("DATA_PATH", "./data_bank/nigerian_tax_data")
    if len(sys.argv) > 1:
        data_path = sys.argv[1]

    result = run_ingestion(
        data_path=data_path,
        pinecone_api_key=os.getenv("PINECONE_API_KEY", ""),
        pinecone_index=os.getenv("PINECONE_INDEX", "taxprov1"),
        llm_provider=os.getenv("LLM_PROVIDER", "gemini"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
    )
    print(result)
