"""
NEXUS Probabilistic Forecasting Engine

Implements structured forecasting with base rate identification,
reference class forecasting, factor decomposition, scenario planning,
and confidence intervals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Scenario:
    """A single forecast scenario."""

    name: str  # e.g. "Bull", "Base", "Bear", "Black Swan"
    probability: float  # 0.0 to 1.0
    description: str
    key_condition: str


@dataclass
class Forecast:
    """Complete probabilistic forecast for a question."""

    question: str
    base_rate: str = ""
    scenarios: List[Scenario] = field(default_factory=list)
    central_estimate: str = ""
    key_assumptions: List[str] = field(default_factory=list)
    update_triggers: List[str] = field(default_factory=list)


class Forecaster:
    """Generates structured probabilistic forecasts."""

    def __init__(self, search=None, llm=None) -> None:
        self.search = search
        self.llm = llm

    def forecast(self, question: str) -> Forecast:
        """Generate a probabilistic forecast for a forward-looking question."""
        # Gather background research
        research_data = self._gather_context(question)
        base_rate = self._identify_base_rate(question, research_data)
        scenarios = self._build_scenarios(question, research_data)
        assumptions = self._identify_assumptions(question, research_data)
        triggers = self._identify_triggers(question)

        # Build central estimate
        if scenarios:
            base_scenario = next((s for s in scenarios if s.name == "Base"), None)
            central = base_scenario.description if base_scenario else scenarios[0].description
        else:
            central = "Insufficient data for a central estimate."

        return Forecast(
            question=question,
            base_rate=base_rate,
            scenarios=scenarios,
            central_estimate=central,
            key_assumptions=assumptions,
            update_triggers=triggers,
        )

    def _gather_context(self, question: str) -> List[Dict[str, Any]]:
        """Search for relevant context for the forecast."""
        if not self.search:
            return []

        queries = [
            question,
            f"{question} prediction forecast",
            f"{question} historical trend data",
        ]
        results = []
        for query in queries:
            try:
                search_results = self.search.search(query, max_results=5)
                for r in search_results:
                    results.append({
                        "title": r.title,
                        "url": r.url,
                        "snippet": r.snippet,
                    })
            except Exception:
                continue
        return results

    def _identify_base_rate(
        self, question: str, research_data: List[Dict[str, Any]]
    ) -> str:
        """Identify historical base rate for similar events."""
        if self.llm:
            context = "\n".join(
                f"- {d.get('title', '')}: {d.get('snippet', '')[:200]}"
                for d in research_data[:5]
            )
            prompt = f"""Based on this research context, identify the historical base rate
for the question: "{question}"

Context:
{context}

Provide a brief base rate assessment (1-2 sentences). If no clear base rate exists, say so."""

            try:
                return self.llm.generate(prompt).strip()
            except Exception:
                pass

        return "Base rate data not available. Forecast relies on scenario analysis."

    def _build_scenarios(
        self, question: str, research_data: List[Dict[str, Any]]
    ) -> List[Scenario]:
        """Build 4 scenarios: Bull, Base, Bear, Black Swan."""
        if self.llm:
            context = "\n".join(
                f"- {d.get('title', '')}: {d.get('snippet', '')[:200]}"
                for d in research_data[:5]
            )
            prompt = f"""Create 4 forecast scenarios for: "{question}"

Research context:
{context}

Provide exactly 4 scenarios in this format:
SCENARIO: [name] | [probability 0-100] | [description] | [key condition]

Names must be: Bull, Base, Bear, Black Swan
Probabilities must sum to approximately 100."""

            try:
                response = self.llm.generate(prompt)
                scenarios = []
                for line in response.split("\n"):
                    if line.strip().startswith("SCENARIO:"):
                        parts = line.replace("SCENARIO:", "").split("|")
                        if len(parts) >= 4:
                            try:
                                prob = float(parts[1].strip().replace("%", "")) / 100.0
                            except ValueError:
                                prob = 0.25
                            scenarios.append(
                                Scenario(
                                    name=parts[0].strip(),
                                    probability=prob,
                                    description=parts[2].strip(),
                                    key_condition=parts[3].strip(),
                                )
                            )
                if scenarios:
                    return scenarios
            except Exception:
                pass

        # Default scenarios
        return [
            Scenario("Bull", 0.20, "Optimistic outcome - favorable conditions align", "Key enablers materialize"),
            Scenario("Base", 0.50, "Most likely outcome based on current trends", "Current trajectory continues"),
            Scenario("Bear", 0.25, "Pessimistic outcome - headwinds intensify", "Key risks materialize"),
            Scenario("Black Swan", 0.05, "Extreme unexpected outcome", "Unforeseen disruption occurs"),
        ]

    def _identify_assumptions(
        self, question: str, research_data: List[Dict[str, Any]]
    ) -> List[str]:
        """Identify key assumptions the forecast depends on."""
        if self.llm:
            prompt = f"""What are the 3-5 key assumptions that a forecast about "{question}" would depend on?
List each assumption on its own line starting with "- "."""
            try:
                response = self.llm.generate(prompt)
                assumptions = []
                for line in response.split("\n"):
                    line = line.strip()
                    if line.startswith("- ") or line.startswith("* "):
                        assumptions.append(line[2:].strip())
                return assumptions[:5] if assumptions else self._default_assumptions()
            except Exception:
                pass
        return self._default_assumptions()

    def _default_assumptions(self) -> List[str]:
        return [
            "Current market/environmental conditions persist",
            "No major regulatory changes occur",
            "Historical patterns remain somewhat predictive",
            "No black swan events disrupt the trajectory",
        ]

    def _identify_triggers(self, question: str) -> List[str]:
        """Identify events that would cause forecast revision."""
        if self.llm:
            prompt = f"""What events would trigger a revision of a forecast about "{question}"?
List 3-4 update triggers, each on its own line starting with "- "."""
            try:
                response = self.llm.generate(prompt)
                triggers = []
                for line in response.split("\n"):
                    line = line.strip()
                    if line.startswith("- ") or line.startswith("* "):
                        triggers.append(line[2:].strip())
                return triggers[:4] if triggers else self._default_triggers()
            except Exception:
                pass
        return self._default_triggers()

    def _default_triggers(self) -> List[str]:
        return [
            "Significant policy or regulatory change",
            "Major market disruption or new entrant",
            "New data contradicting key assumptions",
            "Unexpected technological breakthrough",
        ]
