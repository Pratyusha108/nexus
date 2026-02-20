"""
NEXUS Intelligent Model Router

Routes tasks to the most appropriate LLM model based on:
- Task type classification (keyword-based heuristics)
- Configurable model routing table
- Fallback chains when the preferred model is unavailable
- Performance logging (model used, latency)
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from nexus.core.llm import OllamaLLM, LLMError, LLMModelNotFoundError

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Task type enumeration
# ---------------------------------------------------------------------------

class TaskType(str, Enum):
    """Enumeration of recognised task types for model routing."""

    SEARCH_QUERY = "SEARCH_QUERY"
    DEEP_REASONING = "DEEP_REASONING"
    DATA_ANALYSIS = "DATA_ANALYSIS"
    REPORT_WRITING = "REPORT_WRITING"
    CODE_EXECUTION = "CODE_EXECUTION"
    FACT_CHECK = "FACT_CHECK"
    TRANSLATION = "TRANSLATION"
    CLASSIFICATION = "CLASSIFICATION"
    SUMMARIZATION = "SUMMARIZATION"


# ---------------------------------------------------------------------------
# Routed response container
# ---------------------------------------------------------------------------

@dataclass
class RoutedResponse:
    """Container for the response produced by the router.

    Attributes
    ----------
    response:
        The generated text from the LLM.
    model_used:
        Name of the model that actually served the request.
    task_type:
        The classified task type.
    latency:
        Wall-clock time in seconds for the generation call.
    """

    response: str
    model_used: str
    task_type: TaskType
    latency: float = 0.0

    def __repr__(self) -> str:
        return (
            f"RoutedResponse(model={self.model_used!r}, "
            f"task={self.task_type.value}, latency={self.latency:.2f}s, "
            f"chars={len(self.response)})"
        )


# ---------------------------------------------------------------------------
# Keyword patterns for classification
# ---------------------------------------------------------------------------

_TASK_PATTERNS: Dict[TaskType, List[str]] = {
    TaskType.SEARCH_QUERY: [
        r"\bsearch\b",
        r"\bfind\b",
        r"\blook\s?up\b",
        r"\bquery\b",
        r"\bgoogle\b",
        r"\bwhat\s+is\b",
        r"\bwho\s+is\b",
        r"\bwhere\s+is\b",
        r"\bwhen\s+(?:did|was|is)\b",
    ],
    TaskType.DEEP_REASONING: [
        r"\banalyse\b",
        r"\banalyze\b",
        r"\breason\b",
        r"\bexplain\s+why\b",
        r"\bcompare\s+and\s+contrast\b",
        r"\bcritical\s+thinking\b",
        r"\bphilosoph",
        r"\bimplication",
        r"\bhypothes",
        r"\bprove\b",
        r"\bderive\b",
        r"\btheorem\b",
    ],
    TaskType.DATA_ANALYSIS: [
        r"\bdata\b",
        r"\bstatistic",
        r"\bcorrelat",
        r"\bregression\b",
        r"\bdataset\b",
        r"\bcsv\b",
        r"\bspreadsheet\b",
        r"\bchart\b",
        r"\bgraph\b",
        r"\bmetric",
        r"\btrend",
        r"\bvisuali[sz]",
    ],
    TaskType.REPORT_WRITING: [
        r"\breport\b",
        r"\bwrite\b",
        r"\bdraft\b",
        r"\bessay\b",
        r"\barticle\b",
        r"\bdocument\b",
        r"\bcompos",
        r"\bpaper\b",
        r"\bblog\s?post\b",
        r"\bnewsletter\b",
    ],
    TaskType.CODE_EXECUTION: [
        r"\bcode\b",
        r"\bprogram",
        r"\bscript\b",
        r"\bpython\b",
        r"\bjavascript\b",
        r"\bfunction\b",
        r"\bclass\b",
        r"\balgorithm\b",
        r"\bdebug\b",
        r"\bimplement\b",
        r"\brefactor\b",
        r"\bapi\b",
    ],
    TaskType.FACT_CHECK: [
        r"\bfact\s?check\b",
        r"\bverif",
        r"\btrue\s+or\s+false\b",
        r"\bis\s+it\s+true\b",
        r"\baccurac",
        r"\bclaim\b",
        r"\bmisinformation\b",
        r"\bdebunk\b",
    ],
    TaskType.TRANSLATION: [
        r"\btranslat",
        r"\bin\s+(?:spanish|french|german|chinese|japanese|korean|arabic|hindi|portuguese|russian|italian)\b",
        r"\bfrom\s+(?:english|spanish|french|german)\s+to\b",
        r"\blanguage\b.*\bconvert\b",
    ],
    TaskType.CLASSIFICATION: [
        r"\bclassif",
        r"\bcategori[sz]",
        r"\blabel\b",
        r"\bsort\s+(?:into|by)\b",
        r"\bgroup\b",
        r"\btag\b",
        r"\bsentiment\b",
        r"\btopic\s+model",
    ],
    TaskType.SUMMARIZATION: [
        r"\bsummari[sz]",
        r"\btl;?dr\b",
        r"\bbrief\b",
        r"\bcondense\b",
        r"\bdigest\b",
        r"\boverview\b",
        r"\bkey\s+points\b",
        r"\bhighlight",
        r"\brecap\b",
    ],
}

# Pre-compile all patterns
_COMPILED_PATTERNS: Dict[TaskType, List[re.Pattern[str]]] = {
    task: [re.compile(p, re.IGNORECASE) for p in patterns]
    for task, patterns in _TASK_PATTERNS.items()
}


# ---------------------------------------------------------------------------
# ModelRouter
# ---------------------------------------------------------------------------

class ModelRouter:
    """Routes tasks to the best available LLM model.

    The router uses keyword-based heuristics to classify the incoming task,
    looks up the preferred model tier in the routing table, resolves it to
    an actual model name, and falls back gracefully if the model is unavailable.

    Parameters
    ----------
    ollama_llm:
        An initialised ``OllamaLLM`` instance.
    config:
        A dict-like or Pydantic model containing ``model_map`` and
        ``fallback_model`` keys, plus access to the LLM config for
        resolving tier names to model names.
    """

    # Mapping from tier names to LLMConfig attribute names
    _TIER_TO_ATTR = {
        "fast": "fast_model",
        "primary": "primary_model",
        "reasoning": "reasoning_model",
    }

    def __init__(
        self,
        ollama_llm: OllamaLLM,
        config: Any,
    ) -> None:
        self.llm: OllamaLLM = ollama_llm
        self._config = config

        # Resolve the routing table from config
        if hasattr(config, "router") and hasattr(config.router, "model_map"):
            self._model_map: Dict[str, str] = dict(config.router.model_map)
            self._fallback_tier: str = config.router.fallback_model
        elif isinstance(config, dict):
            router_cfg = config.get("router", {})
            self._model_map = router_cfg.get("model_map", {})
            self._fallback_tier = router_cfg.get("fallback_model", "primary")
        else:
            self._model_map = {}
            self._fallback_tier = "primary"

        # Cache of available models (populated lazily)
        self._available_models: Optional[List[str]] = None

        # Performance history
        self._history: List[RoutedResponse] = []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_tier(self, tier: str) -> str:
        """Resolve a tier name (fast/primary/reasoning) to an actual model name."""
        attr = self._TIER_TO_ATTR.get(tier)
        if attr and hasattr(self._config, "llm"):
            return getattr(self._config.llm, attr, self.llm.default_model)
        return self.llm.default_model

    def _get_available_models(self) -> List[str]:
        """Fetch and cache the list of available models from Ollama."""
        if self._available_models is None:
            try:
                self._available_models = self.llm.list_models()
            except LLMError:
                self._available_models = []
                logger.warning("Could not fetch model list from Ollama.")
        return self._available_models

    def _is_model_available(self, model: str) -> bool:
        """Check whether *model* is available on the Ollama server."""
        available = self._get_available_models()
        if not available:
            # If we can't fetch the list, optimistically assume it's available
            return True
        # Ollama model names may include tags (e.g. "llama3:latest")
        for m in available:
            base = m.split(":")[0]
            if model == m or model == base:
                return True
        return False

    def _build_fallback_chain(self, preferred_tier: str) -> List[str]:
        """Build an ordered list of model names to try.

        The chain is: preferred tier -> fallback tier -> all other tiers.
        """
        tiers_ordered = [preferred_tier, self._fallback_tier]
        for tier in ["primary", "fast", "reasoning"]:
            if tier not in tiers_ordered:
                tiers_ordered.append(tier)
        # Resolve to actual model names, deduplicating
        seen: set[str] = set()
        chain: List[str] = []
        for tier in tiers_ordered:
            model = self._resolve_tier(tier)
            if model not in seen:
                seen.add(model)
                chain.append(model)
        return chain

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify_task(self, text: str) -> TaskType:
        """Classify the given text into a ``TaskType`` using keyword heuristics.

        Parameters
        ----------
        text:
            The task description or prompt to classify.

        Returns
        -------
        TaskType
            The best-matching task type. Defaults to ``REPORT_WRITING``
            if no strong signal is found.
        """
        scores: Dict[TaskType, int] = {task: 0 for task in TaskType}

        for task_type, patterns in _COMPILED_PATTERNS.items():
            for pattern in patterns:
                if pattern.search(text):
                    scores[task_type] += 1

        # Return the task type with the highest score
        best_task = max(scores, key=lambda t: scores[t])
        if scores[best_task] == 0:
            # No keywords matched; default to general-purpose
            logger.debug("No task keywords matched; defaulting to REPORT_WRITING")
            return TaskType.REPORT_WRITING

        logger.debug(
            "Classified task as %s (score=%d)", best_task.value, scores[best_task]
        )
        return best_task

    def get_best_model(self, task_type: TaskType) -> str:
        """Determine the best available model for *task_type*.

        Follows the fallback chain if the preferred model is not available.

        Parameters
        ----------
        task_type:
            The classified task type.

        Returns
        -------
        str
            The model name to use.
        """
        preferred_tier = self._model_map.get(task_type.value, self._fallback_tier)
        chain = self._build_fallback_chain(preferred_tier)

        for model in chain:
            if self._is_model_available(model):
                logger.debug(
                    "Best model for %s: %s", task_type.value, model
                )
                return model

        # Last resort: use whatever the LLM is configured with
        logger.warning(
            "No models from fallback chain available; using default %s",
            self.llm.default_model,
        )
        return self.llm.default_model

    def route(
        self,
        task: str,
        *,
        task_type: Optional[TaskType] = None,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> RoutedResponse:
        """Classify, route, and execute a task on the best model.

        Parameters
        ----------
        task:
            The prompt / task description to send to the LLM.
        task_type:
            If provided, skip automatic classification.
        system_prompt:
            Optional system prompt to include.
        temperature:
            Optional temperature override.

        Returns
        -------
        RoutedResponse
            Contains the generated text, model used, task type, and latency.
        """
        # 1. Classify
        if task_type is None:
            task_type = self.classify_task(task)

        # 2. Select model
        model = self.get_best_model(task_type)

        # 3. Generate with fallback
        start = time.perf_counter()
        response_text = ""
        model_used = model

        chain = self._build_fallback_chain(
            self._model_map.get(task_type.value, self._fallback_tier)
        )

        for candidate in chain:
            try:
                response_text = self.llm.generate(
                    task,
                    model=candidate,
                    system_prompt=system_prompt,
                    temperature=temperature,
                )
                model_used = candidate
                break
            except LLMModelNotFoundError:
                logger.warning("Model %s not found, trying next in chain", candidate)
                continue
            except LLMError as exc:
                logger.warning(
                    "Generation failed on %s: %s. Trying next model.", candidate, exc
                )
                continue

        elapsed = time.perf_counter() - start

        if not response_text:
            raise LLMError(
                f"All models in the fallback chain failed for task type "
                f"{task_type.value}. Chain tried: {chain}"
            )

        result = RoutedResponse(
            response=response_text,
            model_used=model_used,
            task_type=task_type,
            latency=elapsed,
        )

        # 4. Log performance
        self._history.append(result)
        logger.info(
            "Routed %s -> %s (%.2fs, %d chars)",
            task_type.value,
            model_used,
            elapsed,
            len(response_text),
        )

        return result

    def get_routing_stats(self) -> Dict[str, Any]:
        """Return aggregate statistics from the routing history.

        Returns
        -------
        dict
            Contains ``total_requests``, ``avg_latency``, ``model_usage``
            (count per model), and ``task_distribution`` (count per task type).
        """
        if not self._history:
            return {
                "total_requests": 0,
                "avg_latency": 0.0,
                "model_usage": {},
                "task_distribution": {},
            }

        total = len(self._history)
        avg_latency = sum(r.latency for r in self._history) / total

        model_usage: Dict[str, int] = {}
        task_dist: Dict[str, int] = {}
        for r in self._history:
            model_usage[r.model_used] = model_usage.get(r.model_used, 0) + 1
            task_dist[r.task_type.value] = task_dist.get(r.task_type.value, 0) + 1

        return {
            "total_requests": total,
            "avg_latency": round(avg_latency, 3),
            "model_usage": model_usage,
            "task_distribution": task_dist,
        }

    def invalidate_model_cache(self) -> None:
        """Clear the cached list of available models.

        Useful after pulling / removing models from Ollama.
        """
        self._available_models = None
        logger.debug("Model cache invalidated.")

    def __repr__(self) -> str:
        return (
            f"ModelRouter(default_model={self.llm.default_model!r}, "
            f"fallback_tier={self._fallback_tier!r})"
        )
