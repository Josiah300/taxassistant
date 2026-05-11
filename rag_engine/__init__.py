from typing import AsyncIterator

from rag_engine.agent import build_agent_graph, build_streaming_chain
from rag_engine.llm import get_llm


class TaxAgent:
    """High-level interface to the Nigerian Tax agentic RAG system."""

    def __init__(
        self,
        llm_provider: str = "gemini",
        gemini_api_key: str = "",
        openai_api_key: str = "",
        pinecone_api_key: str = "",
        pinecone_index: str = "taxprov1",
        tavily_api_key: str = None,
        enable_web_search: bool = False,
    ):
        self._provider = llm_provider
        self._gemini_key = gemini_api_key
        self._openai_key = openai_api_key
        self._pinecone_key = pinecone_api_key
        self._pinecone_index = pinecone_index
        self._tavily_key = tavily_api_key
        self._enable_web_search = enable_web_search

        self._graph = build_agent_graph(
            llm_provider=llm_provider,
            gemini_api_key=gemini_api_key,
            openai_api_key=openai_api_key,
            pinecone_api_key=pinecone_api_key,
            pinecone_index=pinecone_index,
            tavily_api_key=tavily_api_key,
            enable_web_search=enable_web_search,
        )

    async def query(self, question: str) -> dict:
        """Run a tax question through the agentic RAG pipeline.

        Returns:
            dict with keys: answer (str), citations (list[dict])
        """
        initial_state = {
            "query": question,
            "analysis": {},
            "search_queries": [],
            "retrieved_docs": [],
            "web_results": [],
            "retrieval_round": 0,
            "answer": "",
            "citations": [],
        }

        result = await self._graph.ainvoke(initial_state)

        return {
            "answer": result["answer"],
            "citations": result["citations"],
        }

    async def query_stream(self, question: str) -> AsyncIterator[dict]:
        """Stream answer tokens, then emit citations at the end.

        Yields:
            dicts: {"type": "token", "content": "..."} or
                   {"type": "citations", "citations": [...]}
        """
        # First run retrieval (non-streamed) to get context + citations
        initial_state = {
            "query": question,
            "analysis": {},
            "search_queries": [],
            "retrieved_docs": [],
            "web_results": [],
            "retrieval_round": 0,
            "answer": "",
            "citations": [],
        }

        # Run graph up to generate_answer to get retrieved docs
        result = await self._graph.ainvoke(initial_state)
        citations = result["citations"]

        # Combine vector DB docs and web results for streaming
        all_docs = result["retrieved_docs"] + result.get("web_results", [])

        # Now stream the generation using the same context
        llm = get_llm(self._provider, self._gemini_key, self._openai_key)
        chain = build_streaming_chain(llm, all_docs, question)

        async for chunk in chain:
            if chunk:
                yield {"type": "token", "content": chunk}

        yield {"type": "citations", "citations": citations}
