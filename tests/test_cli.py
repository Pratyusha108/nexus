"""Tests for the NEXUS CLI."""

import pytest
from click.testing import CliRunner
from nexus.cli import cli


class TestCLI:
    def setup_method(self):
        self.runner = CliRunner()

    def test_version_command(self):
        result = self.runner.invoke(cli, ["version"])
        assert result.exit_code == 0
        assert "4.0.0" in result.output

    def test_help_command(self):
        result = self.runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "NEXUS" in result.output

    def test_config_show(self):
        result = self.runner.invoke(cli, ["config", "show"])
        assert result.exit_code == 0
        assert "LLM" in result.output or "Provider" in result.output or "ollama" in result.output

    def test_config_validate(self):
        result = self.runner.invoke(cli, ["config", "validate"])
        assert result.exit_code == 0

    def test_status_command(self):
        result = self.runner.invoke(cli, ["status"])
        # Status will fail to connect but should not crash
        assert result.exit_code == 0

    def test_session_list(self):
        result = self.runner.invoke(cli, ["session", "list"])
        assert result.exit_code == 0

    def test_memory_status(self):
        result = self.runner.invoke(cli, ["memory", "status"])
        assert result.exit_code == 0

    def test_feeds_list(self):
        result = self.runner.invoke(cli, ["feeds", "list"])
        assert result.exit_code == 0

    def test_alerts_list(self):
        result = self.runner.invoke(cli, ["alerts", "list"])
        assert result.exit_code == 0

    def test_benchmark_command(self):
        result = self.runner.invoke(cli, ["benchmark"])
        assert result.exit_code == 0

    def test_research_command_structure(self):
        # Just test that the command is registered
        result = self.runner.invoke(cli, ["research", "--help"])
        assert result.exit_code == 0
        assert "query" in result.output.lower() or "QUERY" in result.output
