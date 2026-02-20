"""
NEXUS Web Scraper / Content Fetcher

Fetches and extracts readable text from web pages using:
- **Primary**: Jina Reader API (clean markdown output)
- **Fallback**: requests + BeautifulSoup HTML text extraction

All fetched content is truncated to a configurable maximum length
and returned as structured ``PageContent`` objects.
"""

from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, List, Optional

import httpx

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class ScraperError(Exception):
    """Base exception for scraping-related errors."""


class ScraperConnectionError(ScraperError):
    """Raised when a target URL cannot be reached."""


class ScraperTimeoutError(ScraperError):
    """Raised when a fetch request times out."""


class ScraperContentError(ScraperError):
    """Raised when no usable content could be extracted from a page."""


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class PageContent:
    """Extracted content from a single web page.

    Attributes
    ----------
    url:
        The original URL that was fetched.
    title:
        Page title (best-effort extraction).
    text:
        Cleaned, readable text content.
    word_count:
        Number of whitespace-delimited words in *text*.
    fetched_at:
        UTC timestamp of when the page was retrieved.
    """

    url: str
    title: str = ""
    text: str = ""
    word_count: int = 0
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        """Compute word count after initialisation."""
        if self.text and self.word_count == 0:
            self.word_count = len(self.text.split())

    @property
    def preview(self) -> str:
        """Return the first 200 characters of the text."""
        return self.text[:200] + ("..." if len(self.text) > 200 else "")

    def __repr__(self) -> str:
        return (
            f"PageContent(url={self.url!r}, title={self.title!r}, "
            f"words={self.word_count})"
        )


# ---------------------------------------------------------------------------
# HTML text extraction (fallback)
# ---------------------------------------------------------------------------

def _extract_text_beautifulsoup(html: str) -> tuple[str, str]:
    """Extract title and readable text from raw HTML using BeautifulSoup.

    Parameters
    ----------
    html:
        Raw HTML string.

    Returns
    -------
    tuple[str, str]
        A ``(title, text)`` tuple.
    """
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise ScraperError(
            "beautifulsoup4 is required for fallback scraping. "
            "Install it with: pip install beautifulsoup4"
        )

    soup = BeautifulSoup(html, "html.parser")

    # Extract title
    title = ""
    title_tag = soup.find("title")
    if title_tag and title_tag.string:
        title = title_tag.string.strip()

    # Remove non-content elements
    for tag_name in [
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "aside",
        "noscript",
        "iframe",
        "svg",
        "form",
    ]:
        for element in soup.find_all(tag_name):
            element.decompose()

    # Prefer article / main content areas
    content_area = soup.find("article") or soup.find("main") or soup.find("body")
    if content_area is None:
        content_area = soup

    # Get text, collapse whitespace
    raw_text = content_area.get_text(separator="\n", strip=True)
    # Collapse multiple blank lines into one
    cleaned = re.sub(r"\n{3,}", "\n\n", raw_text)
    # Collapse multiple spaces into one
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)

    return title, cleaned.strip()


# ---------------------------------------------------------------------------
# WebScraper
# ---------------------------------------------------------------------------

class WebScraper:
    """Fetches and extracts readable text from web pages.

    Parameters
    ----------
    method:
        Primary fetching method: ``'jina'`` or ``'beautifulsoup'``.
    jina_url:
        Base URL for the Jina Reader API.
    max_length:
        Maximum character length of returned content (text is truncated).
    timeout:
        HTTP request timeout in seconds.
    """

    def __init__(
        self,
        method: str = "jina",
        jina_url: str = "https://r.jina.ai",
        max_length: int = 50_000,
        timeout: int = 30,
    ) -> None:
        self.method: str = method.lower()
        self.jina_url: str = jina_url.rstrip("/")
        self.max_length: int = max_length
        self.timeout: int = timeout

        self._client: httpx.Client = httpx.Client(
            timeout=httpx.Timeout(timeout=self.timeout),
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (compatible; NexusResearchBot/1.0; "
                    "+https://github.com/nexus-research)"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )

    # ------------------------------------------------------------------
    # Internal fetch methods
    # ------------------------------------------------------------------

    def _fetch_jina(self, url: str) -> PageContent:
        """Fetch content using the Jina Reader API.

        The Jina Reader converts a web page to clean Markdown by
        sending a GET to ``https://r.jina.ai/{url}``.
        """
        reader_url = f"{self.jina_url}/{url}"
        logger.debug("Jina fetch: %s", reader_url)

        try:
            response = self._client.get(
                reader_url,
                headers={"Accept": "text/plain"},
            )
            response.raise_for_status()
            text = response.text.strip()
        except httpx.ConnectError as exc:
            raise ScraperConnectionError(
                f"Could not connect to Jina Reader for {url}"
            ) from exc
        except httpx.TimeoutException as exc:
            raise ScraperTimeoutError(
                f"Jina Reader timed out for {url}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise ScraperError(
                f"Jina Reader returned HTTP {exc.response.status_code} for {url}"
            ) from exc

        if not text:
            raise ScraperContentError(f"Jina Reader returned empty content for {url}")

        # Try to extract a title from the first markdown heading
        title = ""
        for line in text.split("\n"):
            stripped = line.strip()
            if stripped.startswith("# "):
                title = stripped[2:].strip()
                break

        text = self._truncate(text)

        return PageContent(
            url=url,
            title=title,
            text=text,
        )

    def _fetch_beautifulsoup(self, url: str) -> PageContent:
        """Fetch content using requests + BeautifulSoup."""
        logger.debug("BS4 fetch: %s", url)

        try:
            response = self._client.get(url)
            response.raise_for_status()
            html = response.text
        except httpx.ConnectError as exc:
            raise ScraperConnectionError(
                f"Could not connect to {url}"
            ) from exc
        except httpx.TimeoutException as exc:
            raise ScraperTimeoutError(
                f"Request timed out for {url}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise ScraperError(
                f"HTTP {exc.response.status_code} fetching {url}"
            ) from exc

        title, text = self.extract_text(html)

        if not text:
            raise ScraperContentError(f"No readable content found at {url}")

        text = self._truncate(text)

        return PageContent(
            url=url,
            title=title,
            text=text,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fetch(self, url: str) -> PageContent:
        """Fetch and extract content from a single URL.

        Uses the configured primary method (Jina or BeautifulSoup) and
        falls back to BeautifulSoup if Jina fails.

        Parameters
        ----------
        url:
            The web page URL to fetch.

        Returns
        -------
        PageContent
            Structured page content with text, title, and metadata.

        Raises
        ------
        ScraperError
            If both primary and fallback methods fail.
        """
        # Normalise URL
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        primary_exc: Optional[Exception] = None

        if self.method == "jina":
            try:
                return self._fetch_jina(url)
            except ScraperError as exc:
                primary_exc = exc
                logger.warning(
                    "Jina fetch failed for %s, falling back to BS4: %s",
                    url,
                    exc,
                )
            # Fallback
            try:
                return self._fetch_beautifulsoup(url)
            except ScraperError as exc:
                raise ScraperError(
                    f"All fetch methods failed for {url}. "
                    f"Jina: {primary_exc} | BS4: {exc}"
                ) from exc
        else:
            # Primary is beautifulsoup
            try:
                return self._fetch_beautifulsoup(url)
            except ScraperError as exc:
                # Try jina as fallback
                logger.warning(
                    "BS4 fetch failed for %s, falling back to Jina: %s",
                    url,
                    exc,
                )
                primary_exc = exc
            try:
                return self._fetch_jina(url)
            except ScraperError as exc:
                raise ScraperError(
                    f"All fetch methods failed for {url}. "
                    f"BS4: {primary_exc} | Jina: {exc}"
                ) from exc

    def fetch_multiple(
        self,
        urls: List[str],
        *,
        max_workers: int = 4,
    ) -> List[PageContent]:
        """Fetch content from multiple URLs concurrently.

        Parameters
        ----------
        urls:
            List of URLs to fetch.
        max_workers:
            Maximum number of parallel fetch threads.

        Returns
        -------
        List[PageContent]
            Successfully fetched pages (failures are logged and skipped).
        """
        results: List[PageContent] = []

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_to_url = {pool.submit(self.fetch, url): url for url in urls}
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    page = future.result()
                    results.append(page)
                    logger.info(
                        "Fetched %s (%d words)", url, page.word_count
                    )
                except ScraperError as exc:
                    logger.error("Failed to fetch %s: %s", url, exc)

        return results

    @staticmethod
    def extract_text(html: str) -> tuple[str, str]:
        """Extract title and readable text from raw HTML.

        This is the public static method that can be used independently
        of the fetch pipeline.

        Parameters
        ----------
        html:
            Raw HTML content.

        Returns
        -------
        tuple[str, str]
            ``(title, cleaned_text)`` tuple.
        """
        return _extract_text_beautifulsoup(html)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _truncate(self, text: str) -> str:
        """Truncate text to ``self.max_length`` characters."""
        if len(text) <= self.max_length:
            return text
        # Try to truncate at a sentence boundary
        truncated = text[: self.max_length]
        last_period = truncated.rfind(".")
        if last_period > self.max_length * 0.8:
            return truncated[: last_period + 1]
        return truncated + "\n\n[Content truncated]"

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> "WebScraper":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return (
            f"WebScraper(method={self.method!r}, "
            f"max_length={self.max_length})"
        )
