"""Built-in Sentiment Analysis Plugin for NEXUS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from nexus.plugins.base import PluginInterface


POSITIVE_WORDS = {
    "good", "great", "excellent", "amazing", "wonderful", "fantastic",
    "positive", "success", "benefit", "improve", "growth", "innovation",
    "breakthrough", "achievement", "progress", "advantage", "gain",
    "profitable", "strong", "robust", "optimistic", "thriving",
}

NEGATIVE_WORDS = {
    "bad", "terrible", "awful", "poor", "negative", "failure", "decline",
    "loss", "problem", "risk", "danger", "crisis", "threat", "weakness",
    "concern", "controversy", "scandal", "lawsuit", "crash", "collapse",
    "pessimistic", "struggling", "downturn", "recession",
}


class SentimentPlugin(PluginInterface):
    """Keyword-based sentiment analysis of text."""

    @property
    def name(self) -> str:
        return "sentiment"

    @property
    def description(self) -> str:
        return "Analyze sentiment of text using keyword-based approach"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def plugin_type(self) -> str:
        return "analysis"

    @property
    def triggers(self) -> List[str]:
        return ["/sentiment"]

    def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """Analyze sentiment of the input text."""
        text = str(input_data).lower()
        words = text.split()

        pos_found = [w for w in words if w.strip(".,!?;:") in POSITIVE_WORDS]
        neg_found = [w for w in words if w.strip(".,!?;:") in NEGATIVE_WORDS]

        pos_count = len(pos_found)
        neg_count = len(neg_found)
        total = pos_count + neg_count

        if total == 0:
            sentiment = "neutral"
            confidence = 0.5
        elif pos_count > neg_count:
            sentiment = "positive"
            confidence = pos_count / total
        elif neg_count > pos_count:
            sentiment = "negative"
            confidence = neg_count / total
        else:
            sentiment = "mixed"
            confidence = 0.5

        # Use LLM for more nuanced analysis if available
        llm = context.get("llm") if context else None
        llm_analysis = ""
        if llm and len(text) > 50:
            try:
                prompt = f'Briefly analyze the sentiment of this text (1-2 sentences):\n"{text[:500]}"'
                llm_analysis = llm.generate(prompt)
            except Exception:
                pass

        return {
            "sentiment": sentiment,
            "confidence": round(confidence, 2),
            "positive_keywords": pos_found[:10],
            "negative_keywords": neg_found[:10],
            "positive_count": pos_count,
            "negative_count": neg_count,
            "llm_analysis": llm_analysis,
        }
