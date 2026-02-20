"""
NEXUS Configuration Loader

Provides a structured configuration system using Pydantic models.
Configuration is loaded from YAML files with environment variable overrides.
Every setting has sensible defaults so NEXUS works out of the box.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Nested configuration models
# ---------------------------------------------------------------------------

class LLMConfig(BaseModel):
    """Configuration for the local LLM backend (Ollama)."""

    provider: str = Field(
        default="ollama",
        description="LLM provider name. Currently only 'ollama' is supported.",
    )
    base_url: str = Field(
        default="http://localhost:11434",
        description="Base URL of the Ollama API server.",
    )
    primary_model: str = Field(
        default="llama3",
        description="Default model used for general-purpose tasks.",
    )
    fast_model: str = Field(
        default="llama3",
        description="Smaller / faster model for lightweight tasks.",
    )
    reasoning_model: str = Field(
        default="llama3",
        description="Model optimised for deep reasoning and analysis.",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for generation.",
    )
    max_context: int = Field(
        default=8192,
        gt=0,
        description="Maximum context window size in tokens.",
    )
    timeout: int = Field(
        default=120,
        gt=0,
        description="HTTP request timeout in seconds.",
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        description="Maximum number of retry attempts on transient failures.",
    )


class SearchConfig(BaseModel):
    """Configuration for the SearXNG meta-search engine."""

    url: str = Field(
        default="http://localhost:8080",
        description="Base URL of the SearXNG instance.",
    )
    default_engines: List[str] = Field(
        default_factory=lambda: ["google", "duckduckgo", "brave"],
        description="Search engines enabled by default.",
    )
    max_results: int = Field(
        default=10,
        gt=0,
        description="Maximum results to return per query.",
    )
    timeout: int = Field(
        default=30,
        gt=0,
        description="HTTP request timeout in seconds.",
    )
    rate_limit: float = Field(
        default=1.0,
        ge=0.0,
        description="Minimum seconds between consecutive search requests.",
    )


class ScrapingConfig(BaseModel):
    """Configuration for web page scraping / content extraction."""

    method: str = Field(
        default="jina",
        description="Primary scraping method: 'jina' or 'beautifulsoup'.",
    )
    jina_url: str = Field(
        default="https://r.jina.ai",
        description="Base URL for the Jina Reader API.",
    )
    max_length: int = Field(
        default=50000,
        gt=0,
        description="Maximum character length of extracted content.",
    )
    timeout: int = Field(
        default=30,
        gt=0,
        description="HTTP request timeout in seconds.",
    )
    respect_robots_txt: bool = Field(
        default=True,
        description="Whether to respect robots.txt directives.",
    )


class KnowledgeBaseConfig(BaseModel):
    """Configuration for the local vector knowledge base."""

    persist_dir: str = Field(
        default="./data/knowledge_base",
        description="Directory where the vector store is persisted.",
    )
    collection_name: str = Field(
        default="nexus_research",
        description="Name of the default ChromaDB collection.",
    )


class ResearchConfig(BaseModel):
    """Configuration for the research pipeline."""

    default_depth: str = Field(
        default="standard",
        description="Default research depth: 'quick', 'standard', or 'deep'.",
    )
    max_sources: int = Field(
        default=20,
        gt=0,
        description="Maximum number of sources to consult per research task.",
    )
    max_pages_per_source: int = Field(
        default=5,
        gt=0,
        description="Maximum pages to scrape from a single domain.",
    )
    enable_multi_language: bool = Field(
        default=False,
        description="Whether to search and synthesise across multiple languages.",
    )


class AlertConfig(BaseModel):
    """Configuration for topic monitoring and alerts."""

    check_interval: int = Field(
        default=3600,
        gt=0,
        description="Interval in seconds between alert checks.",
    )
    notification_methods: List[str] = Field(
        default_factory=lambda: ["console"],
        description="Notification channels: 'console', 'webhook', 'email'.",
    )


class RouterConfig(BaseModel):
    """Configuration for the intelligent model router."""

    model_map: Dict[str, str] = Field(
        default_factory=lambda: {
            "SEARCH_QUERY": "fast",
            "DEEP_REASONING": "reasoning",
            "DATA_ANALYSIS": "reasoning",
            "REPORT_WRITING": "primary",
            "CODE_EXECUTION": "primary",
            "FACT_CHECK": "reasoning",
            "TRANSLATION": "fast",
            "CLASSIFICATION": "fast",
            "SUMMARIZATION": "primary",
        },
        description=(
            "Mapping from TaskType name to model tier "
            "('fast', 'primary', 'reasoning')."
        ),
    )
    fallback_model: str = Field(
        default="primary",
        description="Fallback model tier when the preferred tier is unavailable.",
    )


class OutputConfig(BaseModel):
    """Configuration for report / output generation."""

    default_format: str = Field(
        default="markdown",
        description="Default output format: 'markdown', 'html', 'json', or 'pdf'.",
    )
    save_dir: str = Field(
        default="./output",
        description="Directory where generated reports are saved.",
    )


class PrivacyConfig(BaseModel):
    """Privacy and operational-security settings."""

    opsec_mode: bool = Field(
        default=False,
        description=(
            "When True, all traffic is forced through local services only "
            "and external API calls are blocked."
        ),
    )
    no_telemetry: bool = Field(
        default=True,
        description="Disable all telemetry and usage reporting.",
    )


# ---------------------------------------------------------------------------
# Root configuration model
# ---------------------------------------------------------------------------

class NexusConfig(BaseModel):
    """Top-level NEXUS configuration aggregating all sub-configs."""

    llm: LLMConfig = Field(default_factory=LLMConfig)
    search: SearchConfig = Field(default_factory=SearchConfig)
    scraping: ScrapingConfig = Field(default_factory=ScrapingConfig)
    knowledge_base: KnowledgeBaseConfig = Field(default_factory=KnowledgeBaseConfig)
    research: ResearchConfig = Field(default_factory=ResearchConfig)
    alert: AlertConfig = Field(default_factory=AlertConfig)
    router: RouterConfig = Field(default_factory=RouterConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    privacy: PrivacyConfig = Field(default_factory=PrivacyConfig)


# ---------------------------------------------------------------------------
# Environment variable override helpers
# ---------------------------------------------------------------------------

_ENV_PREFIX = "NEXUS_"


def _apply_env_overrides(data: Dict[str, Any]) -> Dict[str, Any]:
    """Apply environment variable overrides on top of the loaded config dict.

    Environment variables follow the pattern ``NEXUS_<SECTION>_<KEY>`` (upper-case).
    For example ``NEXUS_LLM_BASE_URL`` overrides ``llm.base_url``.

    Only leaf values are overridden; nested dicts/lists are not merged from env.
    """
    for env_key, env_value in os.environ.items():
        if not env_key.startswith(_ENV_PREFIX):
            continue
        parts = env_key[len(_ENV_PREFIX):].lower().split("_", 1)
        if len(parts) != 2:
            continue
        section, key = parts
        if section in data and isinstance(data[section], dict):
            # Attempt type coercion for booleans and integers
            if env_value.lower() in ("true", "1", "yes"):
                data[section][key] = True
            elif env_value.lower() in ("false", "0", "no"):
                data[section][key] = False
            else:
                try:
                    data[section][key] = int(env_value)
                except ValueError:
                    try:
                        data[section][key] = float(env_value)
                    except ValueError:
                        data[section][key] = env_value
    return data


def _load_yaml(path: Path) -> Dict[str, Any]:
    """Load a YAML file and return its contents as a dictionary."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return raw if isinstance(raw, dict) else {}


# ---------------------------------------------------------------------------
# Public factory function
# ---------------------------------------------------------------------------

_DEFAULT_CONFIG_FILENAMES = [
    "nexus_config.yaml",
    "nexus_config.yml",
    "config.yaml",
    "config.yml",
]


def get_config(config_path: Optional[str] = None) -> NexusConfig:
    """Create a ``NexusConfig`` instance.

    Resolution order:
    1. Explicit *config_path* (if provided).
    2. ``NEXUS_CONFIG_PATH`` environment variable.
    3. Well-known filenames in the current working directory.
    4. Pure defaults (no file needed).

    Environment variables of the form ``NEXUS_<SECTION>_<KEY>`` override
    any value loaded from the file or defaults.

    Parameters
    ----------
    config_path:
        Optional path to a YAML configuration file.

    Returns
    -------
    NexusConfig
        Fully resolved configuration object.
    """
    data: Dict[str, Any] = {}

    # Determine which file to load
    resolved_path: Optional[Path] = None
    if config_path:
        resolved_path = Path(config_path)
    elif os.environ.get("NEXUS_CONFIG_PATH"):
        resolved_path = Path(os.environ["NEXUS_CONFIG_PATH"])
    else:
        for name in _DEFAULT_CONFIG_FILENAMES:
            candidate = Path.cwd() / name
            if candidate.is_file():
                resolved_path = candidate
                break

    if resolved_path and resolved_path.is_file():
        data = _load_yaml(resolved_path)

    # Apply environment variable overrides
    data = _apply_env_overrides(data)

    return NexusConfig(**data)
