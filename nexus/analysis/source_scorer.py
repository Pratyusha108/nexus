"""
NEXUS Source Reliability Scoring Engine

Scores every source on a 1-10 scale across 6 weighted factors:
publisher authority, author expertise, evidence basis, recency,
corroboration, and bias transparency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse


@dataclass
class SourceScore:
    """Reliability assessment for a single source."""

    url: str
    title: str
    overall_score: float = 0.0
    publisher_authority: float = 5.0
    author_expertise: float = 5.0
    evidence_basis: float = 5.0
    recency: float = 5.0
    corroboration: float = 5.0
    bias_transparency: float = 5.0

    def __post_init__(self) -> None:
        if self.overall_score == 0.0:
            self.overall_score = self._compute_overall()

    def _compute_overall(self) -> float:
        """Weighted average of all factors."""
        weights = {
            "publisher_authority": 0.25,
            "author_expertise": 0.15,
            "evidence_basis": 0.20,
            "recency": 0.15,
            "corroboration": 0.15,
            "bias_transparency": 0.10,
        }
        total = (
            self.publisher_authority * weights["publisher_authority"]
            + self.author_expertise * weights["author_expertise"]
            + self.evidence_basis * weights["evidence_basis"]
            + self.recency * weights["recency"]
            + self.corroboration * weights["corroboration"]
            + self.bias_transparency * weights["bias_transparency"]
        )
        return round(min(10.0, max(1.0, total)), 1)


# Domain reputation tiers
DOMAIN_TIERS: dict[str, float] = {}

_TIER1_DOMAINS = [
    "gov", "edu", "mil",
    "nature.com", "science.org", "sciencedirect.com",
    "reuters.com", "apnews.com", "who.int",
    "nih.gov", "cdc.gov", "fda.gov", "sec.gov",
    "pubmed.ncbi.nlm.nih.gov", "scholar.google.com",
    "courtlistener.com", "supremecourt.gov",
]
_TIER2_DOMAINS = [
    "nytimes.com", "washingtonpost.com", "bbc.com", "bbc.co.uk",
    "theguardian.com", "economist.com", "ft.com",
    "wsj.com", "bloomberg.com", "cnbc.com",
    "nejm.org", "thelancet.com", "bmj.com",
    "ieee.org", "acm.org", "springer.com",
]
_TIER3_DOMAINS = [
    "techcrunch.com", "wired.com", "arstechnica.com",
    "theverge.com", "mit.edu", "stanford.edu",
    "hbr.org", "foreignaffairs.com", "brookings.edu",
    "pewresearch.org", "rand.org", "nber.org",
]
_TIER4_DOMAINS = [
    "medium.com", "substack.com", "wordpress.com", "blogspot.com",
    "reddit.com", "quora.com", "twitter.com", "x.com",
    "youtube.com", "tiktok.com", "facebook.com",
]

for _d in _TIER1_DOMAINS:
    DOMAIN_TIERS[_d] = 9.0
for _d in _TIER2_DOMAINS:
    DOMAIN_TIERS[_d] = 7.5
for _d in _TIER3_DOMAINS:
    DOMAIN_TIERS[_d] = 6.5
for _d in _TIER4_DOMAINS:
    DOMAIN_TIERS[_d] = 3.5


class SourceScorer:
    """Scores source reliability using domain reputation and content heuristics."""

    def __init__(self, llm=None) -> None:
        self.llm = llm

    def score(
        self,
        url: str,
        title: str,
        snippet: str = "",
        published_date: Optional[str] = None,
    ) -> SourceScore:
        """Score a source on reliability."""
        publisher = self._score_publisher(url, title)
        evidence = self._score_evidence(snippet)
        recency = self._score_recency(published_date)
        author = self._score_author(snippet, title)
        corroboration = 5.0  # Default; needs multi-source context
        bias = self._score_bias(snippet)

        score = SourceScore(
            url=url,
            title=title,
            publisher_authority=publisher,
            author_expertise=author,
            evidence_basis=evidence,
            recency=recency,
            corroboration=corroboration,
            bias_transparency=bias,
        )
        score.overall_score = score._compute_overall()
        return score

    def _score_publisher(self, url: str, title: str) -> float:
        """Score publisher authority based on domain tier."""
        parsed = urlparse(url)
        domain = parsed.netloc.lower().lstrip("www.")
        tld = domain.split(".")[-1] if "." in domain else ""

        # Check exact domain match
        if domain in DOMAIN_TIERS:
            return DOMAIN_TIERS[domain]

        # Check TLD-based tiers
        if tld in DOMAIN_TIERS:
            return DOMAIN_TIERS[tld]

        # Check if domain ends with a known domain
        for known_domain, tier_score in DOMAIN_TIERS.items():
            if domain.endswith(known_domain):
                return tier_score

        # Unknown domain
        return 4.0

    def _score_recency(self, published_date: Optional[str]) -> float:
        """Score based on publication date freshness."""
        if not published_date:
            return 5.0  # Unknown date, neutral score

        try:
            pub_dt = datetime.fromisoformat(published_date.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return 5.0

        now = datetime.now(timezone.utc)
        if pub_dt.tzinfo is None:
            pub_dt = pub_dt.replace(tzinfo=timezone.utc)

        age_days = (now - pub_dt).days
        if age_days < 7:
            return 10.0
        elif age_days < 30:
            return 8.5
        elif age_days < 90:
            return 7.0
        elif age_days < 365:
            return 6.0
        elif age_days < 730:
            return 4.5
        else:
            return 3.5

    def _score_evidence(self, snippet: str) -> float:
        """Score evidence basis from snippet content."""
        if not snippet:
            return 4.0

        text_lower = snippet.lower()
        evidence_markers = [
            "study", "research", "data", "according to", "found that",
            "evidence", "analysis", "report", "survey", "peer-reviewed",
            "published in", "journal", "doi:", "et al", "meta-analysis",
            "percent", "%", "statistic", "figure", "table",
        ]
        score = 4.0
        for marker in evidence_markers:
            if marker in text_lower:
                score += 0.4

        return min(10.0, score)

    def _score_author(self, snippet: str, title: str) -> float:
        """Rough heuristic for author expertise signals."""
        if not snippet:
            return 5.0

        text_lower = (snippet + " " + title).lower()
        expert_markers = [
            "dr.", "professor", "ph.d", "researcher", "expert",
            "analyst", "scientist", "md", "chief", "director",
        ]
        score = 5.0
        for marker in expert_markers:
            if marker in text_lower:
                score += 0.8

        return min(10.0, score)

    def _score_bias(self, snippet: str) -> float:
        """Score bias transparency from snippet."""
        if not snippet:
            return 5.0

        text_lower = snippet.lower()
        transparency_markers = [
            "disclosure", "conflict of interest", "funded by",
            "sponsored", "limitation", "caveat", "however",
            "on the other hand", "critics say", "opponents argue",
        ]
        score = 5.0
        for marker in transparency_markers:
            if marker in text_lower:
                score += 0.6

        return min(10.0, score)
