"""
NEXUS Logical Fallacy Detection Engine

Scans text for 12 common logical fallacies using pattern matching
and optionally LLM-powered analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Fallacy:
    """A detected logical fallacy."""

    type: str
    quote: str
    explanation: str
    impact: str
    severity: str  # LOW, MEDIUM, HIGH


FALLACY_PATTERNS: Dict[str, Dict[str, any]] = {
    "ad_hominem": {
        "keywords": ["stupid", "idiot", "incompetent", "can't be trusted", "biased person",
                      "what would they know", "consider the source"],
        "description": "Attacking the person instead of the argument",
        "severity": "MEDIUM",
    },
    "appeal_to_authority": {
        "keywords": ["experts say", "scientists agree", "studies show", "everyone knows",
                      "according to experts", "the authority on", "famous for saying"],
        "description": "Using authority as evidence without supporting data",
        "severity": "LOW",
    },
    "cherry_picking": {
        "keywords": ["only looking at", "ignoring", "selectively", "handpicked",
                      "conveniently omit", "fails to mention", "cherry-pick"],
        "description": "Selecting data that supports a conclusion while ignoring contradicting data",
        "severity": "HIGH",
    },
    "correlation_causation": {
        "keywords": ["therefore causes", "leads to", "results in", "because of this",
                      "is responsible for", "directly linked", "proven to cause"],
        "description": "Assuming correlation implies causation",
        "severity": "HIGH",
    },
    "survivorship_bias": {
        "keywords": ["successful companies all", "winners always", "if they can do it",
                      "the secret of successful", "top performers all", "every billionaire"],
        "description": "Only looking at successes while ignoring failures",
        "severity": "MEDIUM",
    },
    "false_dichotomy": {
        "keywords": ["either...or", "you're either", "only two options", "there's no middle",
                      "if not...then", "the only choice", "binary choice"],
        "description": "Presenting only two options when more exist",
        "severity": "MEDIUM",
    },
    "straw_man": {
        "keywords": ["so you're saying", "what they really mean", "in other words",
                      "basically arguing that", "taken to its logical conclusion"],
        "description": "Misrepresenting an argument to make it easier to attack",
        "severity": "HIGH",
    },
    "anchoring": {
        "keywords": ["originally priced at", "compared to", "was previously",
                      "starting from", "as high as", "up to"],
        "description": "Over-relying on the first piece of information encountered",
        "severity": "LOW",
    },
    "bandwagon": {
        "keywords": ["everyone is doing", "millions agree", "popular opinion",
                      "most people think", "widely believed", "growing consensus",
                      "trending", "viral"],
        "description": "Claiming popularity equals truth",
        "severity": "MEDIUM",
    },
    "slippery_slope": {
        "keywords": ["will inevitably", "will lead to", "next thing you know",
                      "where does it end", "opens the door to", "slippery slope",
                      "before you know it"],
        "description": "Claiming one event will inevitably lead to extreme consequences",
        "severity": "MEDIUM",
    },
    "texas_sharpshooter": {
        "keywords": ["pattern shows", "data reveals", "trend indicates",
                      "clearly demonstrates", "proves that"],
        "description": "Finding patterns in random data after the fact",
        "severity": "HIGH",
    },
    "ecological_fallacy": {
        "keywords": ["on average", "the typical", "as a group", "in general",
                      "the average person", "most people in"],
        "description": "Assuming group-level trends apply to individuals",
        "severity": "MEDIUM",
    },
}


class FallacyDetector:
    """Detects logical fallacies in text using pattern matching and LLM analysis."""

    def __init__(self, llm=None) -> None:
        self.llm = llm

    def detect(self, text: str, source_info: str = "") -> List[Fallacy]:
        """Scan text for logical fallacies.

        Parameters
        ----------
        text:
            The text to analyze.
        source_info:
            Optional source context for better analysis.

        Returns
        -------
        List[Fallacy]
        """
        if not text:
            return []

        if self.llm:
            return self._llm_detect(text, source_info)
        return self._pattern_detect(text)

    def _pattern_detect(self, text: str) -> List[Fallacy]:
        """Keyword-based fallacy detection."""
        fallacies: List[Fallacy] = []
        text_lower = text.lower()
        sentences = text.replace(".", ".\n").replace("!", "!\n").replace("?", "?\n").split("\n")

        for fallacy_type, info in FALLACY_PATTERNS.items():
            for keyword in info["keywords"]:
                if keyword.lower() in text_lower:
                    # Find the sentence containing the keyword
                    quote = ""
                    for sentence in sentences:
                        if keyword.lower() in sentence.lower():
                            quote = sentence.strip()[:300]
                            break

                    fallacies.append(
                        Fallacy(
                            type=fallacy_type,
                            quote=quote or keyword,
                            explanation=info["description"],
                            impact=f"May affect reliability of claims in this source.",
                            severity=info["severity"],
                        )
                    )
                    break  # One detection per fallacy type

        return fallacies

    def _llm_detect(self, text: str, source_info: str) -> List[Fallacy]:
        """Use LLM for nuanced fallacy detection."""
        prompt = f"""Analyze the following text for logical fallacies.

Text to analyze:
\"\"\"{text[:2000]}\"\"\"

Source context: {source_info or 'Not provided'}

Check for these fallacy types: ad_hominem, appeal_to_authority, cherry_picking,
correlation_causation, survivorship_bias, false_dichotomy, straw_man, anchoring,
bandwagon, slippery_slope, texas_sharpshooter, ecological_fallacy

For each fallacy found, respond in this format:
FALLACY: [type] | [quote from text] | [explanation] | [severity: LOW/MEDIUM/HIGH]

If no fallacies found, respond: NO_FALLACIES"""

        try:
            response = self.llm.generate(prompt)
            if "NO_FALLACIES" in response:
                return []

            fallacies = []
            for line in response.split("\n"):
                if line.strip().startswith("FALLACY:"):
                    parts = line.replace("FALLACY:", "").split("|")
                    if len(parts) >= 3:
                        severity = "MEDIUM"
                        if len(parts) >= 4:
                            s = parts[3].strip().upper()
                            if s in ("LOW", "MEDIUM", "HIGH"):
                                severity = s
                        fallacies.append(
                            Fallacy(
                                type=parts[0].strip().lower().replace(" ", "_"),
                                quote=parts[1].strip()[:300],
                                explanation=parts[2].strip(),
                                impact="May affect source reliability.",
                                severity=severity,
                            )
                        )
            return fallacies
        except Exception:
            return self._pattern_detect(text)
