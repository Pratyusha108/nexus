"""
NEXUS Hypothesis Testing Framework

Applies the scientific method to any claim by actively searching for both
confirming and disconfirming evidence, then weighing the balance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


VERDICTS = [
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "INCONCLUSIVE",
    "PARTIALLY_REFUTED",
    "REFUTED",
    "IT_DEPENDS",
]


@dataclass
class HypothesisResult:
    """Result of testing a hypothesis against available evidence."""

    hypothesis: str
    evidence_for: List[Dict[str, Any]] = field(default_factory=list)
    evidence_against: List[Dict[str, Any]] = field(default_factory=list)
    verdict: str = "INCONCLUSIVE"
    confidence: str = "LOW"
    reasoning: str = ""


class HypothesisTester:
    """Tests claims by searching for confirming and disconfirming evidence."""

    def __init__(self, search=None, llm=None, source_scorer=None) -> None:
        self.search = search
        self.llm = llm
        self.source_scorer = source_scorer

    def test(self, claim: str) -> HypothesisResult:
        """Test a hypothesis by searching for evidence on both sides."""
        evidence_for = self._search_confirming(claim)
        evidence_against = self._search_disconfirming(claim)

        verdict, confidence, reasoning = self._weigh_evidence(
            claim, evidence_for, evidence_against
        )

        return HypothesisResult(
            hypothesis=claim,
            evidence_for=evidence_for,
            evidence_against=evidence_against,
            verdict=verdict,
            confidence=confidence,
            reasoning=reasoning,
        )

    def _search_confirming(self, claim: str) -> List[Dict[str, Any]]:
        """Search for evidence supporting the claim."""
        if not self.search:
            return []

        queries = [
            f"{claim} evidence",
            f"{claim} research confirms",
            f"{claim} study supports",
        ]
        evidence = []
        for query in queries:
            try:
                results = self.search.search(query, max_results=5)
                for r in results:
                    entry = {
                        "title": r.title,
                        "url": r.url,
                        "snippet": r.snippet,
                        "direction": "supporting",
                    }
                    if self.source_scorer:
                        score = self.source_scorer.score(r.url, r.title, r.snippet)
                        entry["reliability"] = score.overall_score
                    evidence.append(entry)
            except Exception:
                continue
        return evidence

    def _search_disconfirming(self, claim: str) -> List[Dict[str, Any]]:
        """Search for evidence against the claim."""
        if not self.search:
            return []

        queries = [
            f"{claim} criticism",
            f"{claim} evidence against",
            f"{claim} debunked",
            f"{claim} limitations problems",
        ]
        evidence = []
        for query in queries:
            try:
                results = self.search.search(query, max_results=5)
                for r in results:
                    entry = {
                        "title": r.title,
                        "url": r.url,
                        "snippet": r.snippet,
                        "direction": "opposing",
                    }
                    if self.source_scorer:
                        score = self.source_scorer.score(r.url, r.title, r.snippet)
                        entry["reliability"] = score.overall_score
                    evidence.append(entry)
            except Exception:
                continue
        return evidence

    def _weigh_evidence(
        self,
        claim: str,
        evidence_for: List[Dict[str, Any]],
        evidence_against: List[Dict[str, Any]],
    ) -> tuple[str, str, str]:
        """Weigh evidence balance and determine verdict."""
        # If we have an LLM, use it for nuanced analysis
        if self.llm and (evidence_for or evidence_against):
            return self._llm_weigh(claim, evidence_for, evidence_against)

        # Fallback: count-based heuristic
        for_count = len(evidence_for)
        against_count = len(evidence_against)
        total = for_count + against_count

        if total == 0:
            return "INCONCLUSIVE", "LOW", "No evidence found for or against this claim."

        ratio = for_count / total if total > 0 else 0.5

        if ratio >= 0.8:
            verdict = "SUPPORTED"
            confidence = "HIGH" if total >= 6 else "MEDIUM"
        elif ratio >= 0.6:
            verdict = "PARTIALLY_SUPPORTED"
            confidence = "MEDIUM"
        elif ratio >= 0.4:
            verdict = "INCONCLUSIVE"
            confidence = "LOW"
        elif ratio >= 0.2:
            verdict = "PARTIALLY_REFUTED"
            confidence = "MEDIUM"
        else:
            verdict = "REFUTED"
            confidence = "HIGH" if total >= 6 else "MEDIUM"

        reasoning = (
            f"Found {for_count} supporting and {against_count} opposing pieces of evidence. "
            f"Evidence ratio: {ratio:.0%} supporting."
        )
        return verdict, confidence, reasoning

    def _llm_weigh(
        self,
        claim: str,
        evidence_for: List[Dict[str, Any]],
        evidence_against: List[Dict[str, Any]],
    ) -> tuple[str, str, str]:
        """Use LLM for nuanced evidence weighing."""
        prompt = f"""Evaluate this hypothesis based on the evidence provided.

Hypothesis: {claim}

Evidence FOR ({len(evidence_for)} items):
"""
        for e in evidence_for[:5]:
            prompt += f"- {e.get('title', 'Unknown')}: {e.get('snippet', '')[:200]}\n"

        prompt += f"\nEvidence AGAINST ({len(evidence_against)} items):\n"
        for e in evidence_against[:5]:
            prompt += f"- {e.get('title', 'Unknown')}: {e.get('snippet', '')[:200]}\n"

        prompt += """
Provide your assessment in this exact format:
VERDICT: [SUPPORTED|PARTIALLY_SUPPORTED|INCONCLUSIVE|PARTIALLY_REFUTED|REFUTED|IT_DEPENDS]
CONFIDENCE: [HIGH|MEDIUM|LOW]
REASONING: [Your analysis in 2-3 sentences]"""

        try:
            response = self.llm.generate(prompt)
            verdict = "INCONCLUSIVE"
            confidence = "LOW"
            reasoning = response

            for line in response.split("\n"):
                line = line.strip()
                if line.startswith("VERDICT:"):
                    v = line.split(":", 1)[1].strip().upper()
                    if v in VERDICTS:
                        verdict = v
                elif line.startswith("CONFIDENCE:"):
                    c = line.split(":", 1)[1].strip().upper()
                    if c in ("HIGH", "MEDIUM", "LOW"):
                        confidence = c
                elif line.startswith("REASONING:"):
                    reasoning = line.split(":", 1)[1].strip()

            return verdict, confidence, reasoning
        except Exception:
            return self._weigh_evidence.__wrapped__(self, claim, evidence_for, evidence_against)  # type: ignore
