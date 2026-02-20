"""
NEXUS Ollama LLM Interface

Provides a robust, async-ready wrapper around the Ollama HTTP API with:
- Synchronous generate / chat helpers
- Streaming support with user-supplied callbacks
- Automatic retries with exponential back-off
- Rough token-count estimation
- Custom exception hierarchy
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class LLMError(Exception):
    """Base exception for all LLM-related errors."""


class LLMConnectionError(LLMError):
    """Raised when the Ollama server cannot be reached."""


class LLMTimeoutError(LLMError):
    """Raised when a request to Ollama times out."""


class LLMModelNotFoundError(LLMError):
    """Raised when the requested model is not available locally."""


class LLMGenerationError(LLMError):
    """Raised when the model fails to generate a response."""


# ---------------------------------------------------------------------------
# Token estimation utility
# ---------------------------------------------------------------------------

def estimate_tokens(text: str) -> int:
    """Return a rough token count for *text*.

    Uses the common heuristic of ~4 characters per token for English text.
    This is intentionally approximate; for precise counts use a tokeniser.
    """
    if not text:
        return 0
    return max(1, len(text) // 4)


# ---------------------------------------------------------------------------
# OllamaLLM
# ---------------------------------------------------------------------------

class OllamaLLM:
    """Synchronous client for the Ollama REST API.

    Parameters
    ----------
    base_url:
        Root URL of the Ollama server (e.g. ``http://localhost:11434``).
    default_model:
        Model name to use when none is explicitly supplied.
    temperature:
        Default sampling temperature.
    max_context:
        Maximum context window size (passed as ``num_ctx`` to Ollama).
    timeout:
        HTTP request timeout in seconds.
    max_retries:
        Number of retry attempts on transient failures.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_model: str = "llama3",
        temperature: float = 0.7,
        max_context: int = 8192,
        timeout: int = 120,
        max_retries: int = 3,
    ) -> None:
        self.base_url: str = base_url.rstrip("/")
        self.default_model: str = default_model
        self.temperature: float = temperature
        self.max_context: int = max_context
        self.timeout: int = timeout
        self.max_retries: int = max_retries

        self._client: httpx.Client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout=self.timeout),
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _request_with_retries(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> httpx.Response:
        """Execute an HTTP request with exponential back-off retries.

        Parameters
        ----------
        method:
            HTTP method (``GET`` or ``POST``).
        path:
            API path relative to *base_url*.
        json:
            Optional JSON body for POST requests.
        stream:
            Whether to open a streaming response.

        Returns
        -------
        httpx.Response

        Raises
        ------
        LLMConnectionError
            If all retry attempts fail due to connection issues.
        LLMTimeoutError
            If all retry attempts fail due to timeouts.
        LLMError
            For any other unexpected HTTP error.
        """
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                if stream:
                    # For streaming we need to use the client's stream context
                    # but we return the response object for the caller to iterate.
                    req = self._client.build_request(method, path, json=json)
                    response = self._client.send(req, stream=True)
                else:
                    response = self._client.request(method, path, json=json)

                if response.status_code == 404:
                    model_name = (json or {}).get("model", "unknown")
                    raise LLMModelNotFoundError(
                        f"Model '{model_name}' not found on the Ollama server. "
                        "Pull it with `ollama pull <model>`."
                    )

                response.raise_for_status()
                return response

            except LLMModelNotFoundError:
                raise  # Don't retry model-not-found
            except httpx.ConnectError as exc:
                last_exc = exc
                logger.warning(
                    "Ollama connection failed (attempt %d/%d): %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
            except httpx.TimeoutException as exc:
                last_exc = exc
                logger.warning(
                    "Ollama request timed out (attempt %d/%d): %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                logger.warning(
                    "Ollama HTTP error %s (attempt %d/%d)",
                    exc.response.status_code,
                    attempt,
                    self.max_retries,
                )

            if attempt < self.max_retries:
                backoff = 2 ** (attempt - 1)
                logger.info("Retrying in %ds ...", backoff)
                time.sleep(backoff)

        # All retries exhausted
        if isinstance(last_exc, httpx.ConnectError):
            raise LLMConnectionError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Is the server running?"
            ) from last_exc
        if isinstance(last_exc, httpx.TimeoutException):
            raise LLMTimeoutError(
                f"Request to Ollama timed out after {self.timeout}s "
                f"({self.max_retries} attempts)."
            ) from last_exc
        raise LLMError(
            f"Ollama request failed after {self.max_retries} attempts: {last_exc}"
        ) from last_exc

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        stream: bool = False,
        stream_callback: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Generate a completion for *prompt*.

        Parameters
        ----------
        prompt:
            The user prompt to send.
        model:
            Model override; defaults to ``self.default_model``.
        system_prompt:
            Optional system-level instruction.
        temperature:
            Sampling temperature override.
        stream:
            If ``True``, the response is streamed token-by-token.
        stream_callback:
            Called with each text chunk when *stream* is ``True``.

        Returns
        -------
        str
            The complete generated text.
        """
        model = model or self.default_model
        temp = temperature if temperature is not None else self.temperature

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temp,
                "num_ctx": self.max_context,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        logger.debug(
            "generate  model=%s  prompt_tokens~%d  stream=%s",
            model,
            estimate_tokens(prompt),
            stream,
        )

        if stream:
            return self._stream_generate(payload, stream_callback)

        response = self._request_with_retries("POST", "/api/generate", json=payload)
        data = response.json()
        text: str = data.get("response", "")
        if not text:
            raise LLMGenerationError("Ollama returned an empty response.")
        logger.debug("generate  response_tokens~%d", estimate_tokens(text))
        return text

    def _stream_generate(
        self,
        payload: Dict[str, Any],
        callback: Optional[Callable[[str], None]],
    ) -> str:
        """Internal streaming generate helper."""
        import json as _json

        response = self._request_with_retries(
            "POST", "/api/generate", json=payload, stream=True
        )
        collected: List[str] = []
        try:
            for line in response.iter_lines():
                if not line:
                    continue
                chunk = _json.loads(line)
                token = chunk.get("response", "")
                if token:
                    collected.append(token)
                    if callback:
                        callback(token)
                if chunk.get("done"):
                    break
        finally:
            response.close()

        full_text = "".join(collected)
        if not full_text:
            raise LLMGenerationError("Streaming produced no output.")
        return full_text

    def chat(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Send a multi-turn chat conversation to Ollama.

        Parameters
        ----------
        messages:
            List of ``{"role": "user"|"assistant"|"system", "content": "..."}``
            dicts representing the conversation history.
        model:
            Model override.
        system_prompt:
            If provided, a system message is prepended to the conversation.
        temperature:
            Sampling temperature override.

        Returns
        -------
        str
            The assistant's reply.
        """
        model = model or self.default_model
        temp = temperature if temperature is not None else self.temperature

        chat_messages: List[Dict[str, str]] = []
        if system_prompt:
            chat_messages.append({"role": "system", "content": system_prompt})
        chat_messages.extend(messages)

        payload: Dict[str, Any] = {
            "model": model,
            "messages": chat_messages,
            "stream": False,
            "options": {
                "temperature": temp,
                "num_ctx": self.max_context,
            },
        }

        logger.debug("chat  model=%s  turns=%d", model, len(chat_messages))
        response = self._request_with_retries("POST", "/api/chat", json=payload)
        data = response.json()
        text: str = data.get("message", {}).get("content", "")
        if not text:
            raise LLMGenerationError("Ollama chat returned an empty response.")
        return text

    def list_models(self) -> List[str]:
        """Return a list of model names available on the Ollama server.

        Returns
        -------
        List[str]
            Sorted list of model name strings (e.g. ``['llama3', 'mistral']``).
        """
        response = self._request_with_retries("GET", "/api/tags")
        data = response.json()
        models: List[str] = []
        for entry in data.get("models", []):
            name = entry.get("name", "")
            if name:
                models.append(name)
        return sorted(models)

    def is_available(self) -> bool:
        """Check whether the Ollama server is reachable.

        Returns
        -------
        bool
            ``True`` if the server responds, ``False`` otherwise.
        """
        try:
            resp = self._client.get("/")
            return resp.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False

    def get_model_info(self, model: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve metadata for a specific model.

        Parameters
        ----------
        model:
            Model name. Defaults to ``self.default_model``.

        Returns
        -------
        dict
            Raw JSON metadata returned by Ollama's ``/api/show`` endpoint.
        """
        model = model or self.default_model
        response = self._request_with_retries(
            "POST", "/api/show", json={"name": model}
        )
        return response.json()

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> "OllamaLLM":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return (
            f"OllamaLLM(base_url={self.base_url!r}, "
            f"default_model={self.default_model!r})"
        )
