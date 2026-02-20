"""
NEXUS Contradiction Detection Engine

Actively hunts for contradictions across sources and classifies them
into 5 types: factual, statistical, framing, temporal, expert_vs_popular.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class Contradiction:
    """A detected contradiction between two sources."""

    type: str  # factual, statistical, framing, temporal, expert_vs_popular
    claim_a: str
    claim_b: str
    source_a: str
    source_b: str
    analysis: str = ""
    resolution_confidence: str = "LOW"


CONTRADICTION_TYPES = [
    "factual",
    "statistical",
    "framing",
    "temporal",
    "expert_vs_popular",
]


class ContradictionDetector:
    """Detects and classifies contradictions across research findings."""

    def __init__(self, llm=None) -> None:
        self.llm = llm

    def detect(
        self,
        findings: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
    ) -> List[Contradiction]:
        """Detect contradictions across findings from multiple sources.

        Parameters
        ----------
        findings:
            List of dicts with at minimum ``claim`` and ``source`` keys.
        sources:
            List of source dicts for reference.

        Returns
        -------
        List[Contradiction]
        """
        if len(findings) < 2:
            return []

        if self.llm:
            return self._llm_detect(findings)
        return self._heuristic_detect(findings)

    def _heuristic_detect(
        self, findings: List[Dict[str, Any]]
    ) -> List[Contradiction]:
        """Use keyword heuristics to find potential contradictions."""
        contradictions: List[Contradiction] = []
        negation_pairs = [
            ("increase", "decrease"),
            ("rise", "fall"),
            ("growth", "decline"),
            ("positive", "negative"),
            ("supports", "contradicts"),
            ("confirmed", "denied"),
            ("safe", "dangerous"),
            ("effective", "ineffective"),
            ("more", "less"),
            ("higher", "lower"),
            ("benefit", "harm"),
            ("success", "failure"),
        ]

        for i in range(len(findings)):
            for j in range(i + 1, len(findings)):
                claim_a = findings[i].get("claim", findings[i].get("snippet", "")).lower()
                claim_b = findings[j].get("claim", findings[j].get("snippet", "")).lower()
                source_a = findings[i].get("source", findings[i].get("url", "unknown"))
                source_b = findings[j].get("source", findings[j].get("url", "unknown"))

                for word_a, word_b in negation_pairs:
                    if (word_a in claim_a and word_b in claim_b) or (
                        word_b in claim_a and word_a in claim_b
                    ):
                        c_type = self._classify_type(claim_a, claim_b)
                        contradictions.append(
                            Contradiction(
                                type=c_type,
                                claim_a=findings[i].get("claim", claim_a[:200]),
                                claim_b=findings[j].get("claim", claim_b[:200]),
                                source_a=source_a,
                                source_b=source_b,
                                analysis=f"Opposing terms detected: '{word_a}' vs '{word_b}'",
                                resolution_confidence="LOW",
                            )
                        )
                        break  # One contradiction per pair

        return contradictions

    def _classify_type(self, claim_a: str, claim_b: str) -> str:
        """Classify contradiction type based on content analysis."""
        combined = (claim_a + " " + claim_b).lower()

        # Statistical: contains numbers or percentages
        import re
        if re.search(r'\d+\.?\d*\s*%', combined) or re.search(r'\d{2,}', combined):
            return "statistical"

        # Temporal: time-related words
        temporal_words = ["previously", "formerly", "now", "currently", "used to", "changed"]
        if any(w in combined for w in temporal_words):
            return "temporal"

        # Expert vs popular: mentions experts or consensus
        expert_words = ["experts", "scientists", "researchers", "studies show", "popular belief"]
        if any(w in combined for w in expert_words):
            return "expert_vs_popular"

        # Framing: same facts, different spin
        framing_words = ["perspective", "viewpoint", "framing", "narrative", "interpretation"]
        if any(w in combined for w in framing_words):
            return "framing"

        return "factual"

    def _llm_detect(self, findings: List[Dict[str, Any]]) -> List[Contradiction]:
        """Use LLM for nuanced contradiction detection."""
        prompt = "Analyze these research findings for contradictions:\n\n"
        for i, f in enumerate(findings[:10]):
            claim = f.get("claim", f.get("snippet", ""))[:300]
            source = f.get("source", f.get("url", "unknown"))
            prompt += f"[{i+1}] ({source}): {claim}\n"

        prompt += """
List any contradictions in this format (one per line):
CONTRADICTION: [type] | [finding #A] vs [finding #B] | [brief analysis]
Types: factual, statistical, framing, temporal, expert_vs_popular

If no contradictions found, respond with: NO_CONTRADICTIONS"""

        try:
            response = self.llm.generate(prompt)
            if "NO_CONTRADICTIONS" in response:
                return []

            contradictions = []
            for line in response.split("\n"):
                if line.strip().startswith("CONTRADICTION:"):
                    parts = line.split("|")
                    if len(parts) >= 3:
                        c_type = parts[0].replace("CONTRADICTION:", "").strip().lower()
                        if c_type not in CONTRADICTION_TYPES:
                            c_type = "factual"
                        contradictions.append(
                            Contradiction(
                                type=c_type,
                                claim_a=parts[1].strip(),
                                claim_b="",
                                source_a="",
                                source_b="",
                                analysis=parts[2].strip() if len(parts) > 2 else "",
                                resolution_confidence="MEDIUM",
                            )
                        )
            return contradictions
        except Exception:
            return self._heuristic_detect(findings)
