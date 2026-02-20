"""Built-in Patent Search Plugin for NEXUS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from nexus.plugins.base import PluginInterface


class PatentSearchPlugin(PluginInterface):
    """Searches for patents using web search with patent-specific queries."""

    @property
    def name(self) -> str:
        return "patent_search"

    @property
    def description(self) -> str:
        return "Search patent databases for relevant patents and IP filings"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def plugin_type(self) -> str:
        return "search"

    @property
    def triggers(self) -> List[str]:
        return ["/patent", "/patents"]

    def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """Search for patents related to the input query."""
        query = str(input_data)
        search = context.get("search") if context else None

        patent_queries = [
            f"patent {query} site:patents.google.com",
            f"patent application {query}",
            f"{query} patent filing",
        ]

        results = []
        if search:
            for pq in patent_queries:
                try:
                    search_results = search.search(pq, max_results=5)
                    for r in search_results:
                        results.append({
                            "title": r.title,
                            "url": r.url,
                            "snippet": r.snippet,
                            "query_used": pq,
                        })
                except Exception:
                    continue

        return {
            "query": query,
            "patent_results": results,
            "total_found": len(results),
        }
