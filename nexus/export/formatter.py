"""
NEXUS Output Formatter

Reformats research results into multiple output formats:
briefing, technical, email, slides, thread, abstract, zettel, json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


class OutputFormatter:
    """Multi-format output reformatter for research results."""

    def __init__(self, template_dir: Optional[str] = None) -> None:
        if template_dir:
            self.template_dir = Path(template_dir)
        else:
            self.template_dir = Path(__file__).parent / "templates"

    def reformat(self, research_result: Any, format_type: str = "briefing") -> str:
        """Reformat a research result into the specified format."""
        # Normalize the research result to a dict
        if hasattr(research_result, "__dict__"):
            data = self._result_to_dict(research_result)
        elif isinstance(research_result, dict):
            data = research_result
        else:
            data = {"findings": str(research_result), "query": "", "sources": []}

        formatters = {
            "briefing": self._format_briefing,
            "technical": self._format_technical,
            "email": self._format_email,
            "slides": self._format_slides,
            "thread": self._format_thread,
            "abstract": self._format_abstract,
            "zettel": self._format_zettel,
            "json": self._format_json,
        }

        formatter = formatters.get(format_type, self._format_briefing)
        return formatter(data)

    def _result_to_dict(self, result: Any) -> Dict[str, Any]:
        """Convert a ResearchResult to a dict."""
        return {
            "query": getattr(result, "query", ""),
            "findings": getattr(result, "findings", ""),
            "sources": getattr(result, "sources", []),
            "confidence": getattr(result, "confidence", "MEDIUM"),
            "contradictions": getattr(result, "contradictions", []),
            "duration": getattr(result, "duration", 0),
            "depth_level": getattr(result, "depth_level", 2),
        }

    def _format_briefing(self, data: Dict) -> str:
        findings = data.get("findings", "No findings available.")
        query = data.get("query", "Research")
        confidence = data.get("confidence", "MEDIUM")

        # Extract first paragraph as BLUF
        paragraphs = [p.strip() for p in findings.split("\n\n") if p.strip()]
        bluf = paragraphs[0] if paragraphs else findings[:300]
        key_points = paragraphs[1:4] if len(paragraphs) > 1 else []

        lines = [
            f"# Executive Briefing: {query}",
            "",
            f"**BOTTOM LINE**: {bluf}",
            "",
            f"**Confidence**: {confidence}",
            "",
        ]
        if key_points:
            lines.append("**Key Findings:**")
            for point in key_points:
                lines.append(f"- {point[:200]}")
        lines.append(f"\n**Sources**: {len(data.get('sources', []))} consulted")
        return "\n".join(lines)

    def _format_technical(self, data: Dict) -> str:
        return f"""# Technical Research Report

## Query
{data.get('query', 'N/A')}

## Methodology
- Depth Level: {data.get('depth_level', 'N/A')}
- Sources Consulted: {len(data.get('sources', []))}
- Duration: {data.get('duration', 0):.1f}s

## Findings
{data.get('findings', 'No findings.')}

## Sources
{self._format_source_list(data.get('sources', []))}

## Confidence Assessment
{data.get('confidence', 'MEDIUM')}
"""

    def _format_email(self, data: Dict) -> str:
        query = data.get("query", "Research Results")
        findings = data.get("findings", "")
        paragraphs = [p.strip() for p in findings.split("\n\n") if p.strip()]

        return f"""**Subject: Research Summary — {query}**

Hi,

I've completed research on "{query}". Here's a summary of what I found:

{paragraphs[0] if paragraphs else findings[:500]}

**Key takeaway**: {paragraphs[1] if len(paragraphs) > 1 else 'See attached for details.'}

**Recommended next steps**: Further investigation may be warranted in areas where confidence is below HIGH. The full report with {len(data.get('sources', []))} sources is attached.

Best regards
"""

    def _format_slides(self, data: Dict) -> str:
        findings = data.get("findings", "")
        paragraphs = [p.strip() for p in findings.split("\n\n") if p.strip()]

        lines = [
            f"# Slide 1: Title\n**{data.get('query', 'Research')}**\n",
            f"# Slide 2: Key Question\n{data.get('query', '')}\n",
        ]
        for i, para in enumerate(paragraphs[:4], 3):
            lines.append(f"# Slide {i}: Finding\n{para[:300]}\n")
        lines.append(f"# Slide {len(paragraphs)+3}: Sources & Confidence\n"
                     f"- {len(data.get('sources', []))} sources consulted\n"
                     f"- Confidence: {data.get('confidence', 'MEDIUM')}\n")
        lines.append(f"# Final Slide: Next Steps\n- Areas for further research\n- Action items")
        return "\n".join(lines)

    def _format_thread(self, data: Dict) -> str:
        findings = data.get("findings", "")
        sentences = [s.strip() for s in findings.replace("\n", " ").split(". ") if s.strip()]

        lines = [f"1/ Research thread on: {data.get('query', 'Topic')}\n"]
        for i, sentence in enumerate(sentences[:8], 2):
            text = sentence[:270] + ("..." if len(sentence) > 270 else "")
            lines.append(f"{i}/ {text}\n")
        lines.append(f"{len(sentences[:8])+2}/ Full research with {len(data.get('sources', []))} "
                     f"sources available. Confidence: {data.get('confidence', 'MEDIUM')}")
        return "\n".join(lines)

    def _format_abstract(self, data: Dict) -> str:
        findings = data.get("findings", "")[:800]
        return f"""## Abstract

**Background**: This research investigates: {data.get('query', 'the topic')}.

**Methods**: Multi-source search and synthesis using {len(data.get('sources', []))} sources at depth level {data.get('depth_level', 2)}.

**Results**: {findings[:400]}

**Conclusion**: Confidence level: {data.get('confidence', 'MEDIUM')}. Further research may be needed to address remaining uncertainties.

**Keywords**: research, analysis, {data.get('query', '')[:50]}
"""

    def _format_zettel(self, data: Dict) -> str:
        query = data.get("query", "Research Note")
        return f"""---
title: {query}
date: {data.get('date', 'today')}
tags: [research, nexus]
confidence: {data.get('confidence', 'MEDIUM')}
sources: {len(data.get('sources', []))}
---

# {query}

{data.get('findings', '')[:2000]}

## Sources
{self._format_source_list(data.get('sources', []))}

## Related Notes
- [[]]

## Open Questions
-
"""

    def _format_json(self, data: Dict) -> str:
        return json.dumps(data, indent=2, default=str)

    def _format_source_list(self, sources: list) -> str:
        lines = []
        for s in sources[:20]:
            if isinstance(s, dict):
                lines.append(f"- [{s.get('title', 'Source')}]({s.get('url', '')})")
            else:
                lines.append(f"- {s}")
        return "\n".join(lines) if lines else "No sources available."
