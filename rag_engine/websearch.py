"""Web search integration for finding recent tax developments."""

from typing import Optional
from tavily import TavilyClient


class TaxWebSearch:
    """Web search for Nigerian tax information using Tavily API."""

    def __init__(self, api_key: str):
        """Initialize with Tavily API key."""
        if not api_key:
            raise ValueError("Tavily API key is required for web search")
        self.client = TavilyClient(api_key=api_key)

    def search(
        self,
        query: str,
        max_results: int = 5,
        include_domains: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        Search the web for tax information.

        Args:
            query: Search query
            max_results: Maximum number of results to return
            include_domains: List of domains to prioritize (e.g., ["nrs.gov.ng", "jrb.gov.ng"])

        Returns:
            List of search results with title, url, content, and score
        """
        # Default to Nigerian tax authority domains
        if include_domains is None:
            include_domains = [
                "nrs.gov.ng",
                "firs.gov.ng",  # Old FIRS domain (might still have content)
                "jrb.gov.ng",
                "pwc.com/ng",
                "kpmg.com/ng",
                "deloitte.com/ng",
                "ey.com/ng",
            ]

        try:
            response = self.client.search(
                query=query,
                max_results=max_results,
                include_domains=include_domains,
                search_depth="advanced",
            )

            results = []
            for result in response.get("results", []):
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score", 0.0),
                    "published_date": result.get("published_date"),
                })

            return results

        except Exception as e:
            print(f"Web search error: {e}")
            return []

    def search_recent_developments(self, topic: str) -> list[dict]:
        """
        Search for recent developments on a specific tax topic.

        Args:
            topic: Tax topic (e.g., "Nigeria Tax Act 2025", "CIT amendments")

        Returns:
            List of recent search results
        """
        query = f"{topic} Nigeria tax 2026 recent updates"
        return self.search(query, max_results=5)

    def search_authority_guidance(self, topic: str) -> list[dict]:
        """
        Search specifically for NRS/JRB guidance on a topic.

        Args:
            topic: Tax topic

        Returns:
            List of official guidance documents
        """
        query = f"{topic} site:nrs.gov.ng OR site:jrb.gov.ng"
        return self.search(query, max_results=3, include_domains=["nrs.gov.ng", "jrb.gov.ng"])


def should_trigger_web_search(query: str, retrieved_docs: list[dict], enabled: bool = False) -> bool:
    """
    Determine if web search should be triggered based on query and retrieved docs.

    Args:
        query: User's tax query
        retrieved_docs: Documents retrieved from vector database
        enabled: Whether web search is enabled in config

    Returns:
        True if web search should be used
    """
    # First check: is web search enabled at all?
    if not enabled:
        return False

    query_lower = query.lower()

    # Trigger keywords that indicate need for recent information (more conservative)
    recent_keywords = [
        "latest", "recent", "new", "2026", "2027",  # Year-specific
        "announcement", "circular", "notice",  # Official releases
        "breaking", "just released", "newly",  # Explicit recency
    ]

    # Check if query explicitly asks for recent information
    has_recent_keyword = any(keyword in query_lower for keyword in recent_keywords)

    # Only trigger if explicitly asking for recent info (removed insufficient_results trigger)
    # This is more conservative to minimize credit usage
    return has_recent_keyword
