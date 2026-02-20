"""
NEXUS Research Session Manager

Manages research sessions with start, save, resume, branch, merge, and export.
Sessions are persisted as JSON files.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ResearchSession:
    """A research session tracking state across multiple queries."""

    id: str = ""
    name: str = ""
    started_at: str = ""
    queries: List[str] = field(default_factory=list)
    findings: List[Dict[str, Any]] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    status: str = "active"  # active, paused, completed

    def __post_init__(self) -> None:
        if not self.id:
            self.id = uuid.uuid4().hex[:8]
        if not self.started_at:
            self.started_at = datetime.now(timezone.utc).isoformat()

    def add_query(self, query: str) -> None:
        self.queries.append(query)

    def add_finding(self, finding: Dict[str, Any]) -> None:
        self.findings.append(finding)

    def add_source(self, source: str) -> None:
        if source not in self.sources:
            self.sources.append(source)

    def add_question(self, question: str) -> None:
        if question not in self.open_questions:
            self.open_questions.append(question)


class SessionManager:
    """Manages research sessions with file-based persistence."""

    def __init__(self, sessions_dir: str = "./nexus_sessions") -> None:
        self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.current_session: Optional[ResearchSession] = None

    def start(self, name: str) -> ResearchSession:
        """Start a new named research session."""
        session = ResearchSession(name=name)
        self.current_session = session
        self.save(session)
        return session

    def save(self, session: Optional[ResearchSession] = None) -> None:
        """Save a session to disk."""
        session = session or self.current_session
        if not session:
            return

        filepath = self.sessions_dir / f"{session.id}.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(asdict(session), f, indent=2, default=str)

    def resume(self, session_id: str) -> ResearchSession:
        """Resume a previously saved session."""
        filepath = self.sessions_dir / f"{session_id}.json"
        if not filepath.exists():
            raise FileNotFoundError(f"Session {session_id} not found.")

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        session = ResearchSession(**data)
        session.status = "active"
        self.current_session = session
        return session

    def branch(self, session: ResearchSession, new_name: str) -> ResearchSession:
        """Fork a session into a new line of inquiry."""
        branched = ResearchSession(
            name=new_name,
            queries=list(session.queries),
            findings=list(session.findings),
            sources=list(session.sources),
            open_questions=list(session.open_questions),
        )
        self.save(branched)
        return branched

    def merge(
        self,
        session1: ResearchSession,
        session2: ResearchSession,
        merged_name: str,
    ) -> ResearchSession:
        """Combine findings from two sessions."""
        merged = ResearchSession(name=merged_name)
        merged.queries = list(set(session1.queries + session2.queries))
        merged.findings = session1.findings + session2.findings
        merged.sources = list(set(session1.sources + session2.sources))
        merged.open_questions = list(
            set(session1.open_questions + session2.open_questions)
        )
        self.save(merged)
        return merged

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all saved sessions."""
        sessions = []
        for filepath in self.sessions_dir.glob("*.json"):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                sessions.append({
                    "id": data.get("id", filepath.stem),
                    "name": data.get("name", "Unnamed"),
                    "started_at": data.get("started_at", ""),
                    "status": data.get("status", "unknown"),
                    "queries_count": len(data.get("queries", [])),
                    "findings_count": len(data.get("findings", [])),
                    "sources_count": len(data.get("sources", [])),
                })
            except (json.JSONDecodeError, KeyError):
                continue
        return sorted(sessions, key=lambda s: s.get("started_at", ""), reverse=True)

    def export(self, session: ResearchSession, format: str = "markdown") -> str:
        """Export a session as a formatted document."""
        if format == "json":
            return json.dumps(asdict(session), indent=2, default=str)

        # Markdown format
        lines = [
            f"# Research Session: {session.name}",
            f"**ID**: {session.id}",
            f"**Started**: {session.started_at}",
            f"**Status**: {session.status}",
            f"**Queries**: {len(session.queries)}",
            f"**Sources**: {len(session.sources)}",
            "",
            "## Queries",
        ]
        for i, q in enumerate(session.queries, 1):
            lines.append(f"{i}. {q}")

        lines.append("\n## Findings")
        for i, f in enumerate(session.findings, 1):
            if isinstance(f, dict):
                lines.append(f"### Finding {i}")
                for k, v in f.items():
                    lines.append(f"- **{k}**: {v}")
            else:
                lines.append(f"{i}. {f}")

        if session.sources:
            lines.append("\n## Sources")
            for s in session.sources:
                lines.append(f"- {s}")

        if session.open_questions:
            lines.append("\n## Open Questions")
            for q in session.open_questions:
                lines.append(f"- {q}")

        return "\n".join(lines)

    def delete_session(self, session_id: str) -> bool:
        """Delete a session file."""
        filepath = self.sessions_dir / f"{session_id}.json"
        if filepath.exists():
            filepath.unlink()
            return True
        return False
