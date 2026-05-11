import json
from typing import AsyncIterator, TypedDict, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

from rag_engine.config import DEFAULT_TOP_K, MAX_RETRIEVAL_ROUNDS
from rag_engine.embeddings import get_embeddings
from rag_engine.llm import get_llm
from rag_engine.prompts import (
    SYSTEM_PROMPT,
    QUERY_ANALYSIS_PROMPT,
    RAG_GENERATION_PROMPT,
    RESULT_EVALUATION_PROMPT,
)
from rag_engine.vectorstore import TaxVectorStore
from rag_engine.websearch import TaxWebSearch, should_trigger_web_search


class AgentState(TypedDict):
    query: str
    analysis: dict
    search_queries: list[str]
    retrieved_docs: list[dict]
    web_results: list[dict]
    retrieval_round: int
    answer: str
    citations: list[dict]


def _parse_json_response(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown code blocks."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def build_agent_graph(
    llm_provider: str,
    gemini_api_key: str,
    openai_api_key: str,
    pinecone_api_key: str,
    pinecone_index: str,
    tavily_api_key: Optional[str] = None,
    enable_web_search: bool = False,
) -> StateGraph:
    """Build the LangGraph agentic RAG graph."""

    llm = get_llm(llm_provider, gemini_api_key, openai_api_key)
    embeddings = get_embeddings(llm_provider, gemini_api_key, openai_api_key)
    store = TaxVectorStore(pinecone_api_key, pinecone_index, embeddings)

    # Initialize web search if enabled and API key provided
    web_search = None
    web_search_enabled = enable_web_search and tavily_api_key
    if web_search_enabled:
        try:
            web_search = TaxWebSearch(tavily_api_key)
        except Exception as e:
            print(f"Web search disabled: {e}")
            web_search_enabled = False

    # --- Node: Analyze Query ---
    def analyze_query(state: AgentState) -> AgentState:
        prompt = QUERY_ANALYSIS_PROMPT.format(query=state["query"])
        response = llm.invoke([HumanMessage(content=prompt)])
        analysis = _parse_json_response(response.content)

        search_queries = analysis.get("search_queries", [state["query"]])
        if not search_queries:
            search_queries = [state["query"]]

        return {
            **state,
            "analysis": analysis,
            "search_queries": search_queries,
            "retrieval_round": 0,
        }

    # --- Node: Retrieve Documents ---
    def retrieve(state: AgentState) -> AgentState:
        all_docs = list(state.get("retrieved_docs", []))
        seen_texts = {d["text"][:100] for d in all_docs}

        # Build filters from analysis
        filters = {}
        analysis = state.get("analysis", {})
        source_cats = analysis.get("source_categories", [])
        if len(source_cats) == 1:
            filters["category"] = source_cats[0]

        jurisdiction = analysis.get("jurisdiction", "")
        if jurisdiction and jurisdiction not in ("federal", "general"):
            filters["sub_category"] = jurisdiction

        for search_query in state["search_queries"]:
            results = store.similarity_search(
                query=search_query,
                top_k=DEFAULT_TOP_K,
                filters=filters if filters else None,
            )
            for doc in results:
                if doc["text"][:100] not in seen_texts:
                    all_docs.append(doc)
                    seen_texts.add(doc["text"][:100])

        return {
            **state,
            "retrieved_docs": all_docs,
            "retrieval_round": state.get("retrieval_round", 0) + 1,
        }

    # --- Node: Evaluate Results ---
    def evaluate_results(state: AgentState) -> AgentState:
        if state["retrieval_round"] >= MAX_RETRIEVAL_ROUNDS:
            return state

        docs = state["retrieved_docs"]
        if not docs:
            return {
                **state,
                "search_queries": [state["query"]],
            }

        doc_summary = "\n".join(
            f"- [{d['source']}] (score: {d.get('score', 'N/A')}): {d['text'][:200]}..."
            for d in docs[:5]
        )

        prompt = RESULT_EVALUATION_PROMPT.format(
            query=state["query"],
            doc_summary=doc_summary,
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        evaluation = _parse_json_response(response.content)

        if not evaluation.get("sufficient", True):
            additional = evaluation.get("additional_queries", [])
            if additional:
                return {**state, "search_queries": additional}

        return state

    # --- Node: Web Search ---
    def web_search_node(state: AgentState) -> AgentState:
        """Search the web for recent tax developments if enabled and needed."""
        if not web_search:
            return {**state, "web_results": []}

        # Check if web search should be triggered (passing enabled flag)
        if not should_trigger_web_search(state["query"], state["retrieved_docs"], enabled=web_search_enabled):
            return {**state, "web_results": []}

        # Perform web search
        query = state["query"]
        results = web_search.search_recent_developments(query)

        # Convert web results to doc format
        web_docs = []
        for i, result in enumerate(results):
            web_docs.append({
                "source": f"Web: {result['title']}",
                "url": result["url"],
                "text": result["content"],
                "page": None,
                "category": "web_search",
                "score": result["score"],
                "published_date": result.get("published_date"),
            })

        return {**state, "web_results": web_docs}

    # --- Node: Generate Answer ---
    def generate_answer(state: AgentState) -> AgentState:
        docs = state["retrieved_docs"]
        web_results = state.get("web_results", [])

        # Combine vector DB docs and web results
        all_docs = docs + web_results

        if not all_docs:
            return {
                **state,
                "answer": "I could not find relevant provisions in the tax law database to answer your question. Please try rephrasing or providing more specific details about the tax type and jurisdiction.",
                "citations": [],
            }

        # Separate vector DB and web sources in context
        context_parts = []

        if docs:
            context_parts.append("### PRIMARY SOURCES (From Tax Law Database):\n")
            for i, d in enumerate(docs):
                context_parts.append(
                    f"SOURCE [{i + 1}]: {d['source']} (Page {d.get('page', 'N/A')})\n"
                    f"Section: {d.get('section_header', 'N/A')}\n"
                    f"Category: {d.get('category', 'N/A')}\n"
                    f"CONTENT: {d['text']}\n\n---\n"
                )

        if web_results:
            context_parts.append("\n### WEB SOURCES (Recent Developments):\n")
            for i, w in enumerate(web_results):
                context_parts.append(
                    f"WEB SOURCE [{i + 1}]: {w['source']}\n"
                    f"URL: {w.get('url', 'N/A')}\n"
                    f"Published: {w.get('published_date', 'N/A')}\n"
                    f"CONTENT: {w['text']}\n\n---\n"
                )

        context = "\n".join(context_parts)

        prompt = RAG_GENERATION_PROMPT.format(
            context=context,
            query=state["query"],
        )
        response = llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        # Build citations from both vector DB and web results
        citations = []

        # Add vector DB citations
        for d in docs:
            citations.append({
                "source": d["source"],
                "page": d.get("page"),
                "excerpt": d["text"][:300],
                "category": d.get("category", ""),
            })

        # Add web citations
        for w in web_results:
            citations.append({
                "source": w["source"],
                "page": None,
                "excerpt": w["text"][:300],
                "category": "web_search",
                "url": w.get("url"),
                "published_date": w.get("published_date"),
            })

        return {
            **state,
            "answer": response.content,
            "citations": citations,
        }

    # --- Conditional edge: should we retrieve again? ---
    def should_retrieve_again(state: AgentState) -> str:
        if state["retrieval_round"] >= MAX_RETRIEVAL_ROUNDS:
            return "web_search"
        if not state["retrieved_docs"]:
            return "retrieve"
        # Check if evaluate changed the search queries
        analysis = state.get("analysis", {})
        original_queries = analysis.get("search_queries", [])
        current_queries = state.get("search_queries", [])
        if current_queries != original_queries and state["retrieval_round"] < MAX_RETRIEVAL_ROUNDS:
            return "retrieve"
        return "web_search"

    # --- Build the graph ---
    graph = StateGraph(AgentState)

    graph.add_node("analyze_query", analyze_query)
    graph.add_node("retrieve", retrieve)
    graph.add_node("evaluate_results", evaluate_results)
    graph.add_node("web_search", web_search_node)
    graph.add_node("generate_answer", generate_answer)

    graph.set_entry_point("analyze_query")
    graph.add_edge("analyze_query", "retrieve")
    graph.add_edge("retrieve", "evaluate_results")
    graph.add_conditional_edges(
        "evaluate_results",
        should_retrieve_again,
        {"retrieve": "retrieve", "web_search": "web_search"},
    )
    graph.add_edge("web_search", "generate_answer")
    graph.add_edge("generate_answer", END)

    return graph.compile()


async def build_streaming_chain(
    llm: BaseChatModel,
    retrieved_docs: list[dict],
    query: str,
) -> AsyncIterator[str]:
    """Stream LLM generation tokens for a given set of retrieved docs."""
    if not retrieved_docs:
        yield "I could not find relevant provisions to answer your question."
        return

    context = "\n\n---\n\n".join(
        f"SOURCE [{i + 1}]: {d['source']} (Page {d.get('page', 'N/A')})\n"
        f"Section: {d.get('section_header', 'N/A')}\n"
        f"Category: {d.get('category', 'N/A')}\n"
        f"CONTENT: {d['text']}"
        for i, d in enumerate(retrieved_docs)
    )

    prompt = RAG_GENERATION_PROMPT.format(context=context, query=query)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
