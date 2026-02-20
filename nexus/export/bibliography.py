"""
NEXUS Bibliography Generator

Generates citations in APA, MLA, Chicago, IEEE, Harvard, BibTeX, and RIS formats.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class BibliographyGenerator:
    """Generates formatted bibliographies from source lists."""

    def __init__(self) -> None:
        self._format_map = {
            "apa": self._format_apa,
            "mla": self._format_mla,
            "chicago": self._format_chicago,
            "ieee": self._format_ieee,
            "harvard": self._format_harvard,
            "bibtex": self._format_bibtex,
            "ris": self._format_ris,
        }

    def generate(self, sources: List[Any], format: str = "apa") -> str:
        """Generate a formatted bibliography from a list of sources."""
        formatter = self._format_map.get(format.lower(), self._format_apa)
        entries = []

        for i, source in enumerate(sources):
            meta = self._extract_metadata(source)
            entries.append(formatter(meta, index=i + 1))

        header = f"## Bibliography ({format.upper()} Format)\n\n"
        return header + "\n\n".join(entries)

    def _extract_metadata(self, source: Any) -> Dict[str, str]:
        """Extract citation metadata from a source dict or string."""
        if isinstance(source, dict):
            url = source.get("url", "")
            title = source.get("title", "Unknown Title")
            author = source.get("author", self._guess_author(url))
            date = source.get("date", source.get("published_date", "n.d."))
            publisher = source.get("publisher", self._guess_publisher(url))
            doi = source.get("doi", "")
        elif isinstance(source, str):
            url = source if source.startswith("http") else ""
            title = source if not url else self._guess_publisher(url)
            author = self._guess_author(url)
            date = "n.d."
            publisher = self._guess_publisher(url)
            doi = ""
        else:
            url = str(source)
            title = "Unknown"
            author = "Unknown"
            date = "n.d."
            publisher = "Unknown"
            doi = ""

        return {
            "url": url,
            "title": title,
            "author": author,
            "date": date,
            "publisher": publisher,
            "doi": doi,
            "access_date": datetime.now().strftime("%Y-%m-%d"),
        }

    def _guess_author(self, url: str) -> str:
        """Guess author/organization from URL."""
        if not url:
            return "Unknown"
        domain = urlparse(url).netloc.lower().replace("www.", "")
        org_map = {
            "reuters.com": "Reuters",
            "bbc.com": "BBC",
            "nytimes.com": "The New York Times",
            "washingtonpost.com": "The Washington Post",
            "nature.com": "Nature",
            "science.org": "Science",
            "nih.gov": "National Institutes of Health",
            "who.int": "World Health Organization",
            "cdc.gov": "Centers for Disease Control",
        }
        return org_map.get(domain, domain.split(".")[0].title())

    def _guess_publisher(self, url: str) -> str:
        """Guess publisher from URL domain."""
        if not url:
            return "Unknown"
        domain = urlparse(url).netloc.lower().replace("www.", "")
        return domain

    def _format_apa(self, meta: Dict[str, str], index: int = 0) -> str:
        """APA 7th edition format."""
        author = meta["author"]
        date = meta["date"] if meta["date"] != "n.d." else "n.d."
        title = meta["title"]
        url = meta["url"]
        return f"{author}. ({date}). {title}. Retrieved from {url}" if url else f"{author}. ({date}). {title}."

    def _format_mla(self, meta: Dict[str, str], index: int = 0) -> str:
        """MLA 9th edition format."""
        author = meta["author"]
        title = meta["title"]
        publisher = meta["publisher"]
        date = meta["date"]
        url = meta["url"]
        access = meta["access_date"]
        return f'{author}. "{title}." *{publisher}*, {date}. {url}. Accessed {access}.'

    def _format_chicago(self, meta: Dict[str, str], index: int = 0) -> str:
        """Chicago style format."""
        author = meta["author"]
        title = meta["title"]
        publisher = meta["publisher"]
        date = meta["date"]
        url = meta["url"]
        return f'{author}. "{title}." {publisher}, {date}. {url}.'

    def _format_ieee(self, meta: Dict[str, str], index: int = 1) -> str:
        """IEEE format."""
        author = meta["author"]
        title = meta["title"]
        publisher = meta["publisher"]
        date = meta["date"]
        url = meta["url"]
        return f'[{index}] {author}, "{title}," {publisher}, {date}. [Online]. Available: {url}'

    def _format_harvard(self, meta: Dict[str, str], index: int = 0) -> str:
        """Harvard format."""
        author = meta["author"]
        date = meta["date"]
        title = meta["title"]
        url = meta["url"]
        access = meta["access_date"]
        return f"{author} ({date}) '{title}'. Available at: {url} (Accessed: {access})."

    def _format_bibtex(self, meta: Dict[str, str], index: int = 1) -> str:
        """BibTeX format."""
        key = re.sub(r'[^a-zA-Z0-9]', '', meta["author"][:10]) + str(meta["date"][:4] if meta["date"] != "n.d." else "nd")
        return f"""@misc{{{key},
  author = {{{meta["author"]}}},
  title = {{{meta["title"]}}},
  year = {{{meta["date"][:4] if meta["date"] != "n.d." else "n.d."}}},
  url = {{{meta["url"]}}},
  note = {{Accessed: {meta["access_date"]}}}
}}"""

    def _format_ris(self, meta: Dict[str, str], index: int = 0) -> str:
        """RIS format."""
        return f"""TY  - ELEC
AU  - {meta["author"]}
TI  - {meta["title"]}
PY  - {meta["date"][:4] if meta["date"] != "n.d." else ""}
UR  - {meta["url"]}
PB  - {meta["publisher"]}
Y2  - {meta["access_date"]}
ER  - """
