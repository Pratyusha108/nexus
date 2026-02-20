"""
NEXUS Main Orchestrator Agent

Serves as the central coordination point for all NEXUS capabilities.
Initialises and wires together the LLM, search, scraper, and router
components. Provides high-level methods for research, command execution,
and system status inspection.

This is a skeleton/scaffold -- the full research pipeline will be built
in a subsequent phase.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from nexus.config import NexusConfig, get_config
from nexus.core.llm import OllamaLLM, LLMError
from nexus.core.search import SearXNGSearch, SearchError, SearchResult
from nexus.core.scraper import WebScraper, ScraperError, PageContent
from nexus.core.router import ModelRouter, TaskType, RoutedResponse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Research depth presets
# ---------------------------------------------------------------------------

_DEPTH_PRESETS: Dict[str, Dict[str, Any]] = {
    "quick": {
        "max_search_queries": 2,
        "max_sources": 5,
        "max_pages_per_source": 1,
        "synthesize": False,
        "description": "Fast surface-level lookup with minimal source consultation.",
    },
    "standard": {
        "max_search_queries": 5,
        "max_sources": 10,
        "max_pages_per_source": 3,
        "synthesize": True,
        "description": "Balanced depth suitable for most research tasks.",
    },
    "deep": {
        "max_search_queries": 10,
        "max_sources": 20,
        "max_pages_per_source": 5,
        "synthesize": True,
        "description": "Thorough multi-source investigation with cross-referencing.",
    },
}


# ---------------------------------------------------------------------------
# Persona definitions (research style modifiers)
# ---------------------------------------------------------------------------

_PERSONAS: Dict[str, str] = {
    "analyst": (
        "You are a meticulous research analyst. Focus on data, evidence, "
        "and verifiable facts. Present findings in a structured, objective manner."
    ),
    "journalist": (
        "You are an investigative journalist. Seek multiple perspectives, "
        "question assumptions, and present a balanced narrative."
    ),
    "academic": (
        "You are an academic researcher. Prioritise peer-reviewed sources, "
        "cite your references, and maintain scholarly rigour."
    ),
    "strategist": (
        "You are a strategic advisor. Focus on actionable insights, "
        "risk assessment, and recommendations for decision-making."
    ),
    "default": (
        "You are NEXUS, an autonomous research intelligence agent. "
        "Provide thorough, accurate, and well-structured research findings."
    ),
}


# ---------------------------------------------------------------------------
# NexusAgent
# ---------------------------------------------------------------------------

class NexusAgent:
    """Central orchestrator that wires together all NEXUS components.

    Parameters
    ----------
    config:
        A ``NexusConfig`` instance. If ``None``, one will be created from
        defaults and environment variables.
    """

    def __init__(self, config: Optional[NexusConfig] = None) -> None:
        self.config: NexusConfig = config or get_config()
        self._started_at: datetime = datetime.now(timezone.utc)

        # ------- Initialise components ------- #

        # LLM
        self.llm: OllamaLLM = OllamaLLM(
            base_url=self.config.llm.base_url,
            default_model=self.config.llm.primary_model,
            temperature=self.config.llm.temperature,
            max_context=self.config.llm.max_context,
            timeout=self.config.llm.timeout,
            max_retries=self.config.llm.max_retries,
        )

        # Search
        self.search: SearXNGSearch = SearXNGSearch(
            base_url=self.config.search.url,
            default_engines=self.config.search.default_engines,
            max_results=self.config.search.max_results,
            timeout=self.config.search.timeout,
            rate_limit=self.config.search.rate_limit,
        )

        # Scraper
        self.scraper: WebScraper = WebScraper(
            method=self.config.scraping.method,
            jina_url=self.config.scraping.jina_url,
            max_length=self.config.scraping.max_length,
            timeout=self.config.scraping.timeout,
        )

        # Router
        self.router: ModelRouter = ModelRouter(
            ollama_llm=self.llm,
            config=self.config,
        )

        logger.info("NexusAgent initialised at %s", self._started_at.isoformat())

    # ------------------------------------------------------------------
    # Research (placeholder -- full pipeline in Part 3)
    # ------------------------------------------------------------------

    def research(
        self,
        query: str,
        *,
        depth: str = "auto",
        persona: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Execute a research task.

        This is currently a scaffold that demonstrates component wiring.
        The full multi-step research pipeline (search -> scrape -> analyse
        -> synthesise -> report) will be implemented in Phase 3.

        Parameters
        ----------
        query:
            The research question or topic.
        depth:
            Research depth: ``'quick'``, ``'standard'``, ``'deep'``, or
            ``'auto'`` (lets the agent decide based on query complexity).
        persona:
            Optional research persona to adopt (e.g. ``'analyst'``,
            ``'journalist'``, ``'academic'``, ``'strategist'``).

        Returns
        -------
        dict
            A result dictionary containing keys:
            ``query``, ``depth``, ``persona``, ``search_results``,
            ``sources``, ``analysis``, ``answer``, ``metadata``.
        """
        # Resolve depth
        if depth == "auto":
            depth = self._auto_depth(query)
        preset = _DEPTH_PRESETS.get(depth, _DEPTH_PRESETS["standard"])

        # Resolve persona system prompt
        persona_key = persona or "default"
        system_prompt = _PERSONAS.get(persona_key, _PERSONAS["default"])

        logger.info(
            "Research started: query=%r depth=%s persona=%s",
            query,
            depth,
            persona_key,
        )

        # --- Step 1: Search --- #
        search_results: List[SearchResult] = []
        try:
            search_results = self.search.search(
                query, max_results=preset["max_sources"]
            )
        except SearchError as exc:
            logger.error("Search failed: %s", exc)

        # --- Step 2: Scrape top results --- #
        urls_to_fetch = [r.url for r in search_results[: preset["max_pages_per_source"]]]
        pages: List[PageContent] = []
        if urls_to_fetch:
            try:
                pages = self.scraper.fetch_multiple(urls_to_fetch)
            except ScraperError as exc:
                logger.error("Scraping failed: %s", exc)

        # --- Step 3: Generate answer via router --- #
        context_snippets = []
        for page in pages:
            snippet = page.text[:2000]
            context_snippets.append(f"Source: {page.url}\n{snippet}")

        context_block = "\n\n---\n\n".join(context_snippets) if context_snippets else ""
        prompt = self._build_research_prompt(query, context_block)

        answer = ""
        model_used = ""
        try:
            routed = self.router.route(
                prompt,
                task_type=TaskType.REPORT_WRITING,
                system_prompt=system_prompt,
            )
            answer = routed.response
            model_used = routed.model_used
        except LLMError as exc:
            logger.error("LLM generation failed: %s", exc)
            answer = f"[Research generation failed: {exc}]"

        return {
            "query": query,
            "depth": depth,
            "persona": persona_key,
            "search_results": [
                {"title": r.title, "url": r.url, "snippet": r.snippet}
                for r in search_results
            ],
            "sources": [
                {"url": p.url, "title": p.title, "words": p.word_count}
                for p in pages
            ],
            "analysis": {
                "total_search_results": len(search_results),
                "pages_fetched": len(pages),
                "total_words_scraped": sum(p.word_count for p in pages),
            },
            "answer": answer,
            "metadata": {
                "model_used": model_used,
                "depth_preset": preset,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

    # ------------------------------------------------------------------
    # Command execution (placeholder)
    # ------------------------------------------------------------------

    def execute_command(self, command: str, args: str = "") -> str:
        """Execute a named command.

        This is a placeholder for the command dispatch system. Future
        commands will include ``/research``, ``/monitor``, ``/export``,
        ``/config``, etc.

        Parameters
        ----------
        command:
            The command name (without leading slash).
        args:
            Raw argument string.

        Returns
        -------
        str
            Human-readable result of the command execution.
        """
        command = command.strip().lower().lstrip("/")
        logger.info("Executing command: %s args=%r", command, args)

        dispatch = {
            "status": lambda: self._format_status(),
            "models": lambda: self._list_models_text(),
            "research": lambda: str(self.research(args)),
            "help": lambda: self._help_text(),
        }

        handler = dispatch.get(command)
        if handler is None:
            return (
                f"Unknown command: '{command}'. "
                f"Available commands: {', '.join(sorted(dispatch.keys()))}"
            )

        try:
            return handler()
        except Exception as exc:
            logger.exception("Command '%s' failed", command)
            return f"Command '{command}' failed: {exc}"

    # ------------------------------------------------------------------
    # Status / health
    # ------------------------------------------------------------------

    def get_status(self) -> Dict[str, Any]:
        """Check the availability and health of all components.

        Returns
        -------
        dict
            Status information for each component plus general metadata.
        """
        ollama_ok = self.llm.is_available()
        searxng_ok = self.search.is_available()

        available_models: List[str] = []
        if ollama_ok:
            try:
                available_models = self.llm.list_models()
            except LLMError:
                pass

        uptime_seconds = (
            datetime.now(timezone.utc) - self._started_at
        ).total_seconds()

        routing_stats = self.router.get_routing_stats()

        return {
            "agent": {
                "version": "0.1.0",
                "started_at": self._started_at.isoformat(),
                "uptime_seconds": round(uptime_seconds, 1),
            },
            "ollama": {
                "available": ollama_ok,
                "url": self.config.llm.base_url,
                "primary_model": self.config.llm.primary_model,
                "models_installed": available_models,
            },
            "searxng": {
                "available": searxng_ok,
                "url": self.config.search.url,
                "default_engines": self.config.search.default_engines,
            },
            "scraper": {
                "method": self.config.scraping.method,
                "max_length": self.config.scraping.max_length,
            },
            "router": routing_stats,
            "config": {
                "research_depth": self.config.research.default_depth,
                "privacy_opsec": self.config.privacy.opsec_mode,
                "no_telemetry": self.config.privacy.no_telemetry,
            },
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _auto_depth(self, query: str) -> str:
        """Heuristically determine research depth from the query.

        Simple queries get ``'quick'``, complex ones get ``'deep'``.
        """
        word_count = len(query.split())
        has_complex_markers = any(
            kw in query.lower()
            for kw in [
                "compare",
                "analyse",
                "analyze",
                "comprehensive",
                "detailed",
                "thorough",
                "in-depth",
                "all aspects",
                "pros and cons",
                "history of",
                "evolution of",
            ]
        )
        if has_complex_markers or word_count > 20:
            return "deep"
        elif word_count > 8:
            return "standard"
        else:
            return "quick"

    @staticmethod
    def _build_research_prompt(query: str, context: str) -> str:
        """Construct the final prompt sent to the LLM for synthesis."""
        if context:
            return (
                f"Based on the following research sources, provide a comprehensive "
                f"answer to the query.\n\n"
                f"## Query\n{query}\n\n"
                f"## Sources\n{context}\n\n"
                f"## Instructions\n"
                f"Synthesise the information from the sources above into a "
                f"well-structured, accurate response. Cite sources where relevant. "
                f"If the sources are insufficient, state what is missing."
            )
        return (
            f"Answer the following query to the best of your knowledge. "
            f"Be thorough and accurate.\n\n"
            f"## Query\n{query}"
        )

    def _format_status(self) -> str:
        """Format the status dict as a human-readable string."""
        status = self.get_status()
        lines = [
            "=== NEXUS Agent Status ===",
            f"Version:         {status['agent']['version']}",
            f"Uptime:          {status['agent']['uptime_seconds']}s",
            "",
            f"Ollama:          {'ONLINE' if status['ollama']['available'] else 'OFFLINE'}",
            f"  URL:           {status['ollama']['url']}",
            f"  Primary model: {status['ollama']['primary_model']}",
            f"  Models:        {', '.join(status['ollama']['models_installed']) or 'none'}",
            "",
            f"SearXNG:         {'ONLINE' if status['searxng']['available'] else 'OFFLINE'}",
            f"  URL:           {status['searxng']['url']}",
            "",
            f"Router requests: {status['router']['total_requests']}",
            f"Avg latency:     {status['router']['avg_latency']}s",
        ]
        return "\n".join(lines)

    def _list_models_text(self) -> str:
        """Return a formatted list of available Ollama models."""
        try:
            models = self.llm.list_models()
            if not models:
                return "No models installed. Pull one with: ollama pull llama3"
            return "Available models:\n" + "\n".join(f"  - {m}" for m in models)
        except LLMError as exc:
            return f"Could not list models: {exc}"

    @staticmethod
    def _help_text() -> str:
        """Return help text listing available commands."""
        return (
            "NEXUS Commands:\n"
            "  /status   - Show system status and component health\n"
            "  /models   - List available Ollama models\n"
            "  /research <query> - Execute a research task\n"
            "  /help     - Show this help message\n"
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def shutdown(self) -> None:
        """Gracefully shut down all components."""
        logger.info("Shutting down NexusAgent...")
        self.llm.close()
        self.search.close()
        self.scraper.close()
        logger.info("NexusAgent shut down.")

    def __enter__(self) -> "NexusAgent":
        return self

    def __exit__(self, *args: Any) -> None:
        self.shutdown()

    def __repr__(self) -> str:
        return (
            f"NexusAgent(llm={self.llm!r}, search={self.search!r}, "
            f"scraper={self.scraper!r})"
        )
