"""
NEXUS SearXNG Search Interface

Provides a clean wrapper around a self-hosted SearXNG instance with:
- Typed ``SearchResult`` objects
- Multi-query batch searching
- Specialised academic and news helpers
- Automatic deduplication by URL
- Per-instance rate limiting
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class SearchError(Exception):
    """Base exception for search-related errors."""


class SearchConnectionError(SearchError):
    """Raised when the SearXNG server cannot be reached."""


class SearchTimeoutError(SearchError):
    """Raised when a search request times out."""


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class SearchResult:
    """A single search result returned by SearXNG.

    Attributes
    ----------
    title:
        Title of the result page.
    url:
        Canonical URL of the result.
    snippet:
        Short text excerpt / description.
    engine:
        Name of the upstream search engine that returned this result.
    score:
        Relevance score assigned by SearXNG (higher is better).
    published_date:
        Publication date if available, else ``None``.
    """

    title: str
    url: str
    snippet: str = ""
    engine: str = ""
    score: float = 0.0
    published_date: Optional[datetime] = field(default=None)

    # Convenience helpers ---------------------------------------------------

    @property
    def domain(self) -> str:
        """Extract the domain from *url*."""
        from urllib.parse import urlparse

        return urlparse(self.url).netloc

    def __repr__(self) -> str:
        return f"SearchResult(title={self.title!r}, url={self.url!r}, score={self.score})"


# ---------------------------------------------------------------------------
# SearXNGSearch
# ---------------------------------------------------------------------------

class SearXNGSearch:
    """Client for querying a self-hosted SearXNG instance.

    Parameters
    ----------
    base_url:
        Root URL of the SearXNG server (e.g. ``http://localhost:8080``).
    default_engines:
        List of engine names to query when none are specified.
    max_results:
        Default maximum number of results to return per query.
    timeout:
        HTTP request timeout in seconds.
    rate_limit:
        Minimum seconds between consecutive requests to SearXNG.
    """

    # Pre-defined engine groups for convenience
    ACADEMIC_ENGINES: List[str] = [
        "google scholar",
        "semantic scholar",
        "crossref",
        "arxiv",
    ]
    NEWS_ENGINES: List[str] = [
        "google news",
        "bing news",
        "duckduckgo",
    ]

    def __init__(
        self,
        base_url: str = "http://localhost:8080",
        default_engines: Optional[List[str]] = None,
        max_results: int = 10,
        timeout: int = 30,
        rate_limit: float = 1.0,
    ) -> None:
        self.base_url: str = base_url.rstrip("/")
        self.default_engines: List[str] = default_engines or [
            "google",
            "duckduckgo",
            "brave",
        ]
        self.max_results: int = max_results
        self.timeout: int = timeout
        self.rate_limit: float = rate_limit

        self._last_request_time: float = 0.0
        self._client: httpx.Client = httpx.Client(
            timeout=httpx.Timeout(timeout=self.timeout),
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _enforce_rate_limit(self) -> None:
        """Sleep if necessary to honour the configured rate limit."""
        if self.rate_limit <= 0:
            return
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            wait = self.rate_limit - elapsed
            logger.debug("Rate-limiting: sleeping %.2fs", wait)
            time.sleep(wait)
        self._last_request_time = time.time()

    @staticmethod
    def _parse_date(raw: Optional[str]) -> Optional[datetime]:
        """Best-effort parse of a date string returned by SearXNG."""
        if not raw:
            return None
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(raw, fmt)
            except (ValueError, TypeError):
                continue
        return None

    @staticmethod
    def _deduplicate(results: List[SearchResult]) -> List[SearchResult]:
        """Remove duplicate results based on URL."""
        seen_urls: set[str] = set()
        unique: List[SearchResult] = []
        for result in results:
            normalised = result.url.rstrip("/").lower()
            if normalised not in seen_urls:
                seen_urls.add(normalised)
                unique.append(result)
        return unique

    def _raw_search(
        self,
        query: str,
        *,
        engines: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        language: Optional[str] = None,
        time_range: Optional[str] = None,
        pageno: int = 1,
    ) -> List[Dict[str, Any]]:
        """Execute a single search request and return the raw result list."""
        self._enforce_rate_limit()

        params: Dict[str, Any] = {
            "q": query,
            "format": "json",
            "pageno": pageno,
        }
        if engines:
            params["engines"] = ",".join(engines)
        elif self.default_engines:
            params["engines"] = ",".join(self.default_engines)
        if categories:
            params["categories"] = ",".join(categories)
        if language:
            params["language"] = language
        if time_range:
            params["time_range"] = time_range  # day, week, month, year

        url = f"{self.base_url}/search"
        try:
            response = self._client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("results", [])
        except httpx.ConnectError as exc:
            raise SearchConnectionError(
                f"Cannot connect to SearXNG at {self.base_url}. "
                "Is the server running?"
            ) from exc
        except httpx.TimeoutException as exc:
            raise SearchTimeoutError(
                f"SearXNG search timed out after {self.timeout}s."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise SearchError(
                f"SearXNG returned HTTP {exc.response.status_code}."
            ) from exc

    def _parse_results(
        self,
        raw_results: List[Dict[str, Any]],
        max_results: int,
    ) -> List[SearchResult]:
        """Convert raw SearXNG JSON results into ``SearchResult`` objects."""
        parsed: List[SearchResult] = []
        for item in raw_results:
            result = SearchResult(
                title=item.get("title", "").strip(),
                url=item.get("url", "").strip(),
                snippet=item.get("content", "").strip(),
                engine=item.get("engine", ""),
                score=float(item.get("score", 0.0)),
                published_date=self._parse_date(
                    item.get("publishedDate") or item.get("published_date")
                ),
            )
            if result.url:
                parsed.append(result)
        # Deduplicate, sort by score descending, and truncate
        parsed = self._deduplicate(parsed)
        parsed.sort(key=lambda r: r.score, reverse=True)
        return parsed[:max_results]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        *,
        engines: Optional[List[str]] = None,
        max_results: Optional[int] = None,
        categories: Optional[List[str]] = None,
        language: Optional[str] = None,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """Search the web via SearXNG.

        Parameters
        ----------
        query:
            The search query string.
        engines:
            Override the default engine list for this query.
        max_results:
            Override the default maximum result count.
        categories:
            SearXNG categories to restrict the search to.
        language:
            ISO language code (e.g. ``en``, ``de``).
        time_range:
            Time filter: ``day``, ``week``, ``month``, or ``year``.

        Returns
        -------
        List[SearchResult]
            Deduplicated, scored, and truncated results.
        """
        effective_max = max_results or self.max_results
        logger.info("Searching: %r  (max_results=%d)", query, effective_max)

        raw = self._raw_search(
            query,
            engines=engines,
            categories=categories,
            language=language,
            time_range=time_range,
        )
        results = self._parse_results(raw, effective_max)
        logger.info("Search returned %d results for %r", len(results), query)
        return results

    def multi_search(
        self,
        queries: List[str],
        *,
        engines: Optional[List[str]] = None,
        max_results: Optional[int] = None,
    ) -> Dict[str, List[SearchResult]]:
        """Run multiple searches sequentially, respecting rate limits.

        Parameters
        ----------
        queries:
            List of search query strings.
        engines:
            Engine override applied to every query.
        max_results:
            Result limit applied to every query.

        Returns
        -------
        Dict[str, List[SearchResult]]
            Mapping from each query to its results.
        """
        all_results: Dict[str, List[SearchResult]] = {}
        for query in queries:
            try:
                all_results[query] = self.search(
                    query, engines=engines, max_results=max_results
                )
            except SearchError as exc:
                logger.error("Search failed for %r: %s", query, exc)
                all_results[query] = []
        return all_results

    def academic_search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
    ) -> List[SearchResult]:
        """Search academic / scholarly sources.

        Uses Google Scholar and related engines.

        Parameters
        ----------
        query:
            Academic search query.
        max_results:
            Maximum results to return.

        Returns
        -------
        List[SearchResult]
        """
        return self.search(
            query,
            engines=self.ACADEMIC_ENGINES,
            max_results=max_results,
            categories=["science"],
        )

    def news_search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        time_range: Optional[str] = None,
    ) -> List[SearchResult]:
        """Search news sources.

        Parameters
        ----------
        query:
            News search query.
        max_results:
            Maximum results to return.
        time_range:
            Time filter (e.g. ``day``, ``week``).

        Returns
        -------
        List[SearchResult]
        """
        return self.search(
            query,
            engines=self.NEWS_ENGINES,
            max_results=max_results,
            categories=["news"],
            time_range=time_range or "week",
        )

    def is_available(self) -> bool:
        """Check whether the SearXNG server is reachable.

        Returns
        -------
        bool
            ``True`` if the server responds, ``False`` otherwise.
        """
        try:
            response = self._client.get(f"{self.base_url}/healthz")
            if response.status_code == 200:
                return True
            # Some SearXNG versions don't have /healthz; try root
            response = self._client.get(self.base_url)
            return response.status_code == 200
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> "SearXNGSearch":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return (
            f"SearXNGSearch(base_url={self.base_url!r}, "
            f"engines={self.default_engines!r})"
        )
