"""
NEXUS Research Pipeline

Implements the full 7-phase research methodology:
Phase 0: Internal reasoning chain
Phase 1: Query decomposition
Phase 2: Multi-source search
Phase 3: Cross-validation
Phase 4: Synthesis
Phase 5: Output formatting
Phase 6: Adversarial self-critique
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ResearchResult:
    """Complete output of a research pipeline run."""

    query: str
    findings: str = ""
    sources: List[Dict[str, Any]] = field(default_factory=list)
    confidence: str = "MEDIUM"
    contradictions: List[Dict[str, Any]] = field(default_factory=list)
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    duration: float = 0.0
    depth_level: int = 2


@dataclass
class ResearchPlan:
    """Plan generated during query decomposition."""

    sub_questions: List[str] = field(default_factory=list)
    search_strategy: str = ""
    estimated_depth: int = 2
    estimated_sources: int = 10


class Researcher:
    """Orchestrates the 7-phase research pipeline."""

    DEPTH_MAP = {
        "quick": 1, "scan": 1,
        "explore": 2, "standard": 2,
        "investigate": 3, "deep": 3,
        "exhaustive": 4, "chain": 4,
    }

    def __init__(
        self,
        llm=None,
        search=None,
        scraper=None,
        router=None,
        knowledge_base=None,
    ) -> None:
        self.llm = llm
        self.search = search
        self.scraper = scraper
        self.router = router
        self.knowledge_base = knowledge_base

    def research(
        self,
        query: str,
        depth_level: Optional[int] = None,
        persona: Optional[str] = None,
    ) -> ResearchResult:
        """Execute the full research pipeline."""
        start_time = time.time()
        audit_trail: List[Dict[str, Any]] = []

        # Determine depth
        depth = depth_level or self._detect_depth(query)
        query_type = self._detect_query_type(query)

        audit_trail.append({
            "phase": "setup",
            "depth": depth,
            "query_type": query_type,
            "timestamp": time.time(),
        })

        # Phase 0: Internal reasoning
        reasoning = self._phase0_reasoning(query, persona)
        audit_trail.append({"phase": 0, "reasoning": reasoning[:500], "timestamp": time.time()})

        # Phase 1: Query decomposition
        plan = self._phase1_decompose(query, depth)
        audit_trail.append({"phase": 1, "plan": plan.sub_questions, "timestamp": time.time()})

        # Phase 2: Multi-source search
        raw_results = self._phase2_search(plan, depth)
        audit_trail.append({"phase": 2, "results_count": len(raw_results), "timestamp": time.time()})

        # Phase 3: Cross-validation
        validated = self._phase3_validate(raw_results)
        audit_trail.append({"phase": 3, "validated_count": len(validated), "timestamp": time.time()})

        # Phase 4: Synthesis
        synthesis = self._phase4_synthesize(query, validated, persona)
        audit_trail.append({"phase": 4, "synthesis_length": len(synthesis), "timestamp": time.time()})

        # Phase 5: Output formatting
        findings = self._phase5_format(query, synthesis, query_type)
        audit_trail.append({"phase": 5, "timestamp": time.time()})

        # Phase 6: Self-critique (only for depth >= 3)
        contradictions = []
        if depth >= 3:
            critique = self._phase6_critique(query, findings, validated)
            if critique:
                findings += f"\n\n## Self-Critique\n{critique}"
            audit_trail.append({"phase": 6, "critique": critique[:300] if critique else "", "timestamp": time.time()})

        # Build sources list
        sources = [
            {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("snippet", "")}
            for r in validated
        ]

        # Determine confidence
        confidence = "HIGH" if len(validated) >= 5 else ("MEDIUM" if len(validated) >= 2 else "LOW")

        duration = time.time() - start_time

        return ResearchResult(
            query=query,
            findings=findings,
            sources=sources,
            confidence=confidence,
            contradictions=contradictions,
            audit_trail=audit_trail,
            metadata={"query_type": query_type, "persona": persona, "reasoning": reasoning[:300]},
            duration=duration,
            depth_level=depth,
        )

    def _detect_depth(self, query: str) -> int:
        """Auto-detect appropriate research depth."""
        words = query.lower().split()
        word_count = len(words)

        # Short simple questions -> Level 1
        if word_count < 8 and any(w in words for w in ["what", "who", "when", "where", "define"]):
            return 1

        # Moderate complexity -> Level 2
        if word_count < 15:
            return 2

        # Complex or analytical -> Level 3
        depth_triggers = ["why", "how", "should", "compare", "analyze", "evaluate", "comprehensive"]
        if any(w in words for w in depth_triggers):
            return 3

        # Very complex -> Level 4
        if word_count > 25 or any(w in words for w in ["exhaustive", "thorough", "everything"]):
            return 4

        return 2

    def _detect_query_type(self, query: str) -> str:
        """Detect the type of research query."""
        q = query.lower()
        if any(w in q for w in ["compare", "vs", "versus", "difference between"]):
            return "comparative"
        if any(w in q for w in ["trend", "evolution", "history", "timeline"]):
            return "trend"
        if any(w in q for w in ["investigate", "osint", "due diligence", "background"]):
            return "investigative"
        if any(w in q for w in ["paper", "study", "research", "academic", "literature"]):
            return "academic"
        if any(w in q for w in ["what is", "define", "who is", "when did"]):
            return "factual"
        return "analytical"

    def _phase0_reasoning(self, query: str, persona: Optional[str]) -> str:
        """Phase 0: Internal reasoning chain."""
        if not self.llm:
            return f"Analyzing query: {query}"

        prompt = f"""Before researching, think step by step about this query:
"{query}"

Consider:
1. What is the user actually asking? (Surface vs deeper intent)
2. What assumptions am I making?
3. What would a domain expert prioritize?
4. What are potential pitfalls in researching this?
5. What is my optimal research strategy?

Provide a brief internal reasoning chain (3-5 sentences)."""

        if persona:
            prompt += f"\n\nYou are approaching this as a {persona}."

        try:
            return self.llm.generate(prompt)
        except Exception:
            return f"Preparing to research: {query}"

    def _phase1_decompose(self, query: str, depth: int) -> ResearchPlan:
        """Phase 1: Decompose query into sub-questions."""
        if not self.llm or depth <= 1:
            return ResearchPlan(
                sub_questions=[query],
                search_strategy="direct",
                estimated_depth=depth,
                estimated_sources=3 * depth,
            )

        prompt = f"""Decompose this research query into {min(depth + 1, 5)} specific sub-questions:
"{query}"

List each sub-question on its own line starting with "- ".
Then on a new line write "STRATEGY: " followed by a brief search strategy."""

        try:
            response = self.llm.generate(prompt)
            sub_questions = []
            strategy = "multi-angle search"

            for line in response.split("\n"):
                line = line.strip()
                if line.startswith("- ") or line.startswith("* "):
                    sub_questions.append(line[2:].strip())
                elif line.upper().startswith("STRATEGY:"):
                    strategy = line.split(":", 1)[1].strip()

            return ResearchPlan(
                sub_questions=sub_questions or [query],
                search_strategy=strategy,
                estimated_depth=depth,
                estimated_sources=len(sub_questions) * 3,
            )
        except Exception:
            return ResearchPlan(sub_questions=[query], estimated_depth=depth)

    def _phase2_search(self, plan: ResearchPlan, depth: int) -> List[Dict[str, Any]]:
        """Phase 2: Execute multi-source search."""
        if not self.search:
            return []

        all_results: List[Dict[str, Any]] = []
        max_per_question = max(3, depth * 2)

        for question in plan.sub_questions:
            try:
                results = self.search.search(question, max_results=max_per_question)
                for r in results:
                    all_results.append({
                        "title": r.title,
                        "url": r.url,
                        "snippet": r.snippet,
                        "engine": r.engine,
                        "score": r.score,
                        "sub_question": question,
                    })
            except Exception as exc:
                logger.warning("Search failed for '%s': %s", question, exc)

        # Deduplicate by URL
        seen_urls = set()
        unique = []
        for r in all_results:
            url = r.get("url", "").rstrip("/").lower()
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique.append(r)

        return unique

    def _phase3_validate(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Phase 3: Cross-validate findings across sources."""
        # For now, keep all results but could add scoring/filtering
        return results

    def _phase4_synthesize(
        self,
        query: str,
        results: List[Dict[str, Any]],
        persona: Optional[str],
    ) -> str:
        """Phase 4: LLM-powered synthesis of findings."""
        if not self.llm:
            # Fallback: just concatenate snippets
            lines = [f"Research findings for: {query}\n"]
            for r in results[:10]:
                lines.append(f"- **{r.get('title', 'Unknown')}**: {r.get('snippet', '')}")
            return "\n".join(lines)

        context = ""
        for r in results[:15]:
            context += f"Source: {r.get('title', 'Unknown')} ({r.get('url', '')})\n"
            context += f"{r.get('snippet', '')}\n\n"

        prompt = f"""Synthesize the following search results into a comprehensive research response.

Query: "{query}"

Search Results:
{context}

Provide:
1. A clear, well-structured answer to the query
2. Key findings with inline citations [Source Title](URL)
3. Any contradictions or uncertainties noted
4. A confidence assessment (HIGH/MEDIUM/LOW)

Be thorough but concise. Distinguish between facts, analysis, and speculation."""

        if persona:
            prompt += f"\n\nApproach this as a {persona} would."

        try:
            return self.llm.generate(prompt)
        except Exception:
            lines = [f"# Research: {query}\n"]
            for r in results[:10]:
                lines.append(f"- [{r.get('title', '')}]({r.get('url', '')}): {r.get('snippet', '')}")
            return "\n".join(lines)

    def _phase5_format(self, query: str, synthesis: str, query_type: str) -> str:
        """Phase 5: Format output based on query type."""
        if query_type == "factual":
            return f"## Answer\n\n{synthesis}"
        elif query_type == "comparative":
            return f"## Comparative Analysis: {query}\n\n{synthesis}"
        elif query_type == "trend":
            return f"## Trend Analysis: {query}\n\n{synthesis}"
        elif query_type == "investigative":
            return f"## Investigation: {query}\n\n{synthesis}"
        elif query_type == "academic":
            return f"## Literature Review: {query}\n\n{synthesis}"
        else:
            return f"## Research: {query}\n\n{synthesis}"

    def _phase6_critique(
        self,
        query: str,
        findings: str,
        sources: List[Dict[str, Any]],
    ) -> str:
        """Phase 6: Adversarial self-critique."""
        if not self.llm:
            return ""

        prompt = f"""Critically evaluate this research output:

Query: "{query}"

Research Output:
{findings[:3000]}

Number of sources consulted: {len(sources)}

Check for:
1. Completeness: Did it address all aspects of the query?
2. Steel Man: What would a critic say? Was their strongest argument addressed?
3. Source Diversity: Are sources too homogeneous?
4. Blind Spots: What relevant dimensions were NOT covered?
5. "So What?": Is this actually useful?

Provide a brief critique (3-5 sentences) noting any gaps or improvements needed."""

        try:
            return self.llm.generate(prompt)
        except Exception:
            return ""
