"""
NEXUS Knowledge Base

Persistent vector-based research memory using ChromaDB.
Stores, retrieves, and cross-references past research findings.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class KnowledgeEntry:
    """A single entry in the knowledge base."""

    id: str
    topic: str
    findings: str
    sources: List[str] = field(default_factory=list)
    confidence: str = "MEDIUM"
    tags: List[str] = field(default_factory=list)
    related_topics: List[str] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    date_researched: str = ""


class KnowledgeBase:
    """ChromaDB-backed persistent research knowledge base."""

    def __init__(
        self,
        persist_dir: str = "./nexus_knowledge_base",
        collection_name: str = "research_entries",
    ) -> None:
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self._collection = None
        self._client = None
        self._init_db()

    def _init_db(self) -> None:
        """Initialize ChromaDB connection."""
        try:
            import chromadb

            self._client = chromadb.PersistentClient(path=self.persist_dir)
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                "Knowledge base loaded: %d entries", self._collection.count()
            )
        except ImportError:
            logger.warning(
                "ChromaDB not installed. Knowledge base will operate in memory-only mode."
            )
            self._entries: Dict[str, Dict[str, Any]] = {}
        except Exception as exc:
            logger.warning("ChromaDB init failed: %s. Using in-memory fallback.", exc)
            self._entries: Dict[str, Dict[str, Any]] = {}

    @property
    def _using_chromadb(self) -> bool:
        return self._collection is not None

    def store(
        self,
        topic: str,
        findings: str,
        sources: Optional[List[str]] = None,
        confidence: str = "MEDIUM",
        tags: Optional[List[str]] = None,
        related_topics: Optional[List[str]] = None,
        open_questions: Optional[List[str]] = None,
    ) -> str:
        """Store a research finding in the knowledge base."""
        entry_id = hashlib.md5(
            f"{topic}_{datetime.now(timezone.utc).isoformat()}".encode()
        ).hexdigest()[:12]

        metadata = {
            "topic": topic,
            "date_researched": datetime.now(timezone.utc).isoformat(),
            "confidence": confidence,
            "tags": json.dumps(tags or []),
            "related_topics": json.dumps(related_topics or []),
            "open_questions": json.dumps(open_questions or []),
            "sources": json.dumps(sources or []),
            "source_count": len(sources or []),
        }

        if self._using_chromadb:
            self._collection.add(
                documents=[findings],
                metadatas=[metadata],
                ids=[entry_id],
            )
        else:
            self._entries[entry_id] = {
                "document": findings,
                "metadata": metadata,
            }

        logger.info("Stored research entry: %s (%s)", entry_id, topic)
        return entry_id

    def recall(self, query: str, n_results: int = 5) -> List[KnowledgeEntry]:
        """Search past research for relevant findings."""
        if self._using_chromadb:
            count = self._collection.count()
            if count == 0:
                return []
            results = self._collection.query(
                query_texts=[query],
                n_results=min(n_results, count),
            )
            return self._parse_chromadb_results(results)
        else:
            # In-memory fallback: simple substring search
            entries = []
            for eid, data in self._entries.items():
                if query.lower() in data["document"].lower() or query.lower() in data["metadata"].get("topic", "").lower():
                    entries.append(self._dict_to_entry(eid, data))
            return entries[:n_results]

    def find_stale(self, days_threshold: int = 30) -> List[KnowledgeEntry]:
        """Find research entries older than the threshold."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days_threshold)).isoformat()
        entries: List[KnowledgeEntry] = []

        if self._using_chromadb:
            all_data = self._collection.get()
            for i, meta in enumerate(all_data["metadatas"]):
                if meta.get("date_researched", "") < cutoff:
                    entries.append(
                        KnowledgeEntry(
                            id=all_data["ids"][i],
                            topic=meta.get("topic", "Unknown"),
                            findings=all_data["documents"][i][:500],
                            date_researched=meta.get("date_researched", ""),
                            confidence=meta.get("confidence", "MEDIUM"),
                            sources=json.loads(meta.get("sources", "[]")),
                            tags=json.loads(meta.get("tags", "[]")),
                        )
                    )
        else:
            for eid, data in self._entries.items():
                if data["metadata"].get("date_researched", "") < cutoff:
                    entries.append(self._dict_to_entry(eid, data))

        return entries

    def get_knowledge_map(self) -> Dict[str, Any]:
        """Get an overview of all stored research topics and their connections."""
        topic_map: Dict[str, Any] = {}

        if self._using_chromadb:
            all_data = self._collection.get()
            metadatas = all_data["metadatas"]
        else:
            metadatas = [d["metadata"] for d in self._entries.values()]

        for meta in metadatas:
            topic = meta.get("topic", "Unknown")
            related = json.loads(meta.get("related_topics", "[]"))
            tags = json.loads(meta.get("tags", "[]"))

            if topic not in topic_map:
                topic_map[topic] = {
                    "research_count": 0,
                    "latest_date": "",
                    "related_topics": [],
                    "tags": [],
                }
            topic_map[topic]["research_count"] += 1
            topic_map[topic]["latest_date"] = max(
                topic_map[topic]["latest_date"],
                meta.get("date_researched", ""),
            )
            for r in related:
                if r not in topic_map[topic]["related_topics"]:
                    topic_map[topic]["related_topics"].append(r)
            for t in tags:
                if t not in topic_map[topic]["tags"]:
                    topic_map[topic]["tags"].append(t)

        return topic_map

    def stats(self) -> Dict[str, Any]:
        """Get knowledge base statistics."""
        if self._using_chromadb:
            all_data = self._collection.get()
            total = len(all_data["ids"])
            topics = set(m.get("topic", "") for m in all_data["metadatas"])
        else:
            total = len(self._entries)
            topics = set(d["metadata"].get("topic", "") for d in self._entries.values())

        return {
            "total_entries": total,
            "unique_topics": len(topics),
            "topics": sorted(topics)[:20],
            "backend": "chromadb" if self._using_chromadb else "in-memory",
        }

    def delete(self, entry_id: str) -> bool:
        """Delete an entry by ID."""
        try:
            if self._using_chromadb:
                existing = self._collection.get(ids=[entry_id])
                if not existing["ids"]:
                    return False
                self._collection.delete(ids=[entry_id])
            else:
                if entry_id in self._entries:
                    del self._entries[entry_id]
                else:
                    return False
            return True
        except Exception:
            return False

    def export_all(self, format: str = "json") -> str:
        """Export the entire knowledge base."""
        if self._using_chromadb:
            all_data = self._collection.get()
            entries = []
            for i in range(len(all_data["ids"])):
                entries.append({
                    "id": all_data["ids"][i],
                    "findings": all_data["documents"][i],
                    **all_data["metadatas"][i],
                })
        else:
            entries = []
            for eid, data in self._entries.items():
                entries.append({
                    "id": eid,
                    "findings": data["document"],
                    **data["metadata"],
                })

        if format == "json":
            return json.dumps(entries, indent=2)
        else:
            # Markdown format
            lines = ["# NEXUS Knowledge Base Export\n"]
            for entry in entries:
                lines.append(f"## {entry.get('topic', 'Unknown')}")
                lines.append(f"**Date**: {entry.get('date_researched', 'N/A')}")
                lines.append(f"**Confidence**: {entry.get('confidence', 'N/A')}")
                lines.append(f"\n{entry.get('findings', '')}\n")
                lines.append("---\n")
            return "\n".join(lines)

    def _parse_chromadb_results(self, results: Dict) -> List[KnowledgeEntry]:
        """Convert ChromaDB query results to KnowledgeEntry list."""
        entries = []
        for i in range(len(results["ids"][0])):
            meta = results["metadatas"][0][i]
            entries.append(
                KnowledgeEntry(
                    id=results["ids"][0][i],
                    topic=meta.get("topic", ""),
                    findings=results["documents"][0][i],
                    sources=json.loads(meta.get("sources", "[]")),
                    confidence=meta.get("confidence", "MEDIUM"),
                    tags=json.loads(meta.get("tags", "[]")),
                    related_topics=json.loads(meta.get("related_topics", "[]")),
                    open_questions=json.loads(meta.get("open_questions", "[]")),
                    date_researched=meta.get("date_researched", ""),
                )
            )
        return entries

    def _dict_to_entry(self, eid: str, data: Dict) -> KnowledgeEntry:
        meta = data["metadata"]
        return KnowledgeEntry(
            id=eid,
            topic=meta.get("topic", ""),
            findings=data["document"],
            sources=json.loads(meta.get("sources", "[]")),
            confidence=meta.get("confidence", "MEDIUM"),
            tags=json.loads(meta.get("tags", "[]")),
            related_topics=json.loads(meta.get("related_topics", "[]")),
            open_questions=json.loads(meta.get("open_questions", "[]")),
            date_researched=meta.get("date_researched", ""),
        )
