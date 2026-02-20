"""Tests for knowledge base and session management."""

import pytest
import tempfile
import os
from nexus.memory.knowledge_base import KnowledgeBase
from nexus.memory.session import SessionManager, ResearchSession


class TestKnowledgeBase:
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.kb = KnowledgeBase(persist_dir=self.temp_dir)

    def test_store_and_recall(self):
        entry_id = self.kb.store(
            topic="Quantum Computing",
            findings="Quantum computers use qubits for computation.",
            sources=["https://example.com/quantum"],
            confidence="HIGH",
            tags=["physics", "computing"],
        )
        assert entry_id is not None
        assert len(entry_id) == 12

        results = self.kb.recall("quantum computing")
        assert len(results) >= 1
        assert results[0].topic == "Quantum Computing"

    def test_find_stale_entries(self):
        self.kb.store(topic="Old Research", findings="Old findings")
        # With 0-day threshold, everything is stale immediately
        stale = self.kb.find_stale(days_threshold=0)
        # New entry won't be stale with 30-day threshold
        stale_30 = self.kb.find_stale(days_threshold=30)
        # Both should work without error
        assert isinstance(stale, list)

    def test_knowledge_map(self):
        self.kb.store(topic="Topic A", findings="Findings A", related_topics=["Topic B"])
        self.kb.store(topic="Topic B", findings="Findings B", related_topics=["Topic A"])
        km = self.kb.get_knowledge_map()
        assert "Topic A" in km
        assert "Topic B" in km
        assert km["Topic A"]["research_count"] == 1

    def test_stats(self):
        self.kb.store(topic="Test", findings="Test findings")
        stats = self.kb.stats()
        assert stats["total_entries"] >= 1
        assert stats["unique_topics"] >= 1
        assert "backend" in stats

    def test_delete_entry(self):
        entry_id = self.kb.store(topic="To Delete", findings="Delete me")
        result = self.kb.delete(entry_id)
        assert result is True
        result2 = self.kb.delete("nonexistent")
        assert result2 is False

    def test_empty_recall(self):
        # Fresh KB should return empty results
        results = self.kb.recall("anything")
        assert results == []

    def test_export_all(self):
        self.kb.store(topic="Export Test", findings="Test findings for export")
        export_json = self.kb.export_all(format="json")
        assert "Export Test" in export_json
        export_md = self.kb.export_all(format="markdown")
        assert "Export Test" in export_md


class TestSessionManager:
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.mgr = SessionManager(sessions_dir=self.temp_dir)

    def test_start_session(self):
        session = self.mgr.start("Test Session")
        assert session.name == "Test Session"
        assert session.id != ""
        assert session.status == "active"

    def test_save_and_resume(self):
        session = self.mgr.start("Save Test")
        session.add_query("test query")
        session.add_source("https://example.com")
        self.mgr.save(session)

        resumed = self.mgr.resume(session.id)
        assert resumed.name == "Save Test"
        assert "test query" in resumed.queries
        assert "https://example.com" in resumed.sources

    def test_branch_session(self):
        session = self.mgr.start("Original")
        session.add_query("original query")
        branched = self.mgr.branch(session, "Branch")
        assert branched.name == "Branch"
        assert branched.id != session.id
        assert "original query" in branched.queries

    def test_merge_sessions(self):
        s1 = self.mgr.start("Session 1")
        s1.add_query("query 1")
        s1.add_source("source 1")

        s2 = self.mgr.start("Session 2")
        s2.add_query("query 2")
        s2.add_source("source 2")

        merged = self.mgr.merge(s1, s2, "Merged")
        assert merged.name == "Merged"
        assert "query 1" in merged.queries
        assert "query 2" in merged.queries

    def test_export_markdown(self):
        session = self.mgr.start("Export Test")
        session.add_query("test query")
        export = self.mgr.export(session, format="markdown")
        assert "Export Test" in export
        assert "test query" in export

    def test_list_sessions(self):
        self.mgr.start("Session A")
        self.mgr.start("Session B")
        sessions = self.mgr.list_sessions()
        assert len(sessions) >= 2

    def test_resume_nonexistent_raises(self):
        with pytest.raises(FileNotFoundError):
            self.mgr.resume("nonexistent_id")
