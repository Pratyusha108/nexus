"""
NEXUS Core Engine Modules

Contains the foundational components:
- llm: Ollama LLM interface
- search: SearXNG search interface
- scraper: Web page content fetcher
- router: Intelligent model routing
- agent: Main orchestrator
"""

from nexus.core.llm import OllamaLLM
from nexus.core.search import SearXNGSearch, SearchResult
from nexus.core.scraper import WebScraper, PageContent
from nexus.core.router import ModelRouter, TaskType, RoutedResponse
from nexus.core.agent import NexusAgent

__all__ = [
    "OllamaLLM",
    "SearXNGSearch",
    "SearchResult",
    "WebScraper",
    "PageContent",
    "ModelRouter",
    "TaskType",
    "RoutedResponse",
    "NexusAgent",
]
