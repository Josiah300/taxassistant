from pinecone import Pinecone
from langchain_core.embeddings import Embeddings


class TaxVectorStore:
    """Wrapper around Pinecone for Nigerian tax law retrieval."""

    def __init__(self, pinecone_api_key: str, index_name: str, embeddings: Embeddings):
        self._pc = Pinecone(api_key=pinecone_api_key)
        self._index = self._pc.Index(index_name)
        self._embeddings = embeddings

    def similarity_search(
        self,
        query: str,
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[dict]:
        """Search for similar documents in Pinecone.

        Args:
            query: The search query text.
            top_k: Number of results to return.
            filters: Optional Pinecone metadata filters
                     e.g. {"category": "primary_laws"} or {"sub_category": "circulars"}.

        Returns:
            List of dicts with keys: text, source, page, category, sub_category, score.
        """
        query_embedding = self._embeddings.embed_query(query)

        query_params = {
            "vector": query_embedding,
            "top_k": top_k,
            "include_metadata": True,
        }
        if filters:
            query_params["filter"] = filters

        response = self._index.query(**query_params)

        results = []
        for match in response.matches:
            meta = match.metadata or {}
            text = str(meta.get("text", ""))
            if not text.strip():
                continue
            results.append({
                "text": text,
                "source": meta.get("law_name", "Nigerian Tax Law"),
                "page": meta.get("page", None),
                "category": meta.get("category", ""),
                "sub_category": meta.get("sub_category", ""),
                "section_header": meta.get("section_header", ""),
                "score": match.score,
            })

        return results

    def delete_by_prefix(self, prefix: str):
        """Delete all vectors whose ID starts with the given prefix."""
        # List and delete in batches
        for ids in self._index.list(prefix=prefix):
            if ids:
                self._index.delete(ids=ids)
