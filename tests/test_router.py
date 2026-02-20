"""Tests for the intelligent model router."""

import pytest
from unittest.mock import MagicMock
from nexus.core.router import ModelRouter, TaskType


class TestModelRouter:
    def setup_method(self):
        self.mock_llm = MagicMock()
        self.mock_llm.generate.return_value = "test response"
        self.mock_llm.list_models.return_value = ["qwen2.5:72b", "llama3"]
        self.mock_llm.default_model = "qwen2.5:72b"
        self.router = ModelRouter(self.mock_llm, config=None)

    def test_classify_search_query(self):
        result = self.router.classify_task("search for latest AI news")
        assert isinstance(result, TaskType)

    def test_classify_deep_reasoning(self):
        result = self.router.classify_task("analyze why quantum computing matters for cryptography and what are the implications")
        assert isinstance(result, TaskType)

    def test_route_returns_response(self):
        result = self.router.route("What is the capital of France?")
        assert result.response == "test response"
        assert result.model_used is not None
        assert result.latency >= 0

    def test_route_with_explicit_task_type(self):
        result = self.router.route("test task", task_type=TaskType.SUMMARIZATION)
        assert result.task_type == TaskType.SUMMARIZATION

    def test_get_best_model(self):
        model = self.router.get_best_model(TaskType.SEARCH_QUERY)
        assert isinstance(model, str)

    def test_task_type_enum_values(self):
        assert TaskType.SEARCH_QUERY is not None
        assert TaskType.DEEP_REASONING is not None
        assert TaskType.DATA_ANALYSIS is not None
        assert TaskType.REPORT_WRITING is not None
