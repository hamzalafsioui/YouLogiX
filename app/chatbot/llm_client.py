import logging
import time
from typing import Any

import httpx

from app.core.config import Settings
from app.core.exceptions import (
    ExternalServiceError,
    ExternalServiceTimeout,
    ServiceUnavailableException,
)

logger = logging.getLogger(__name__)

TIMEOUT_MESSAGE = (
    "The assistant is taking too long to respond. Please try again in a moment "
    "or contact YouExpress support."
)
UNAVAILABLE_MESSAGE = (
    "The assistant is temporarily unavailable. Please try again later "
    "or contact YouExpress support."
)


def _extract_answer(data: Any) -> str:
    """Supports the OpenAI format (choices) and the Ollama format (message)."""
    try:
        if "choices" in data:
            content = data["choices"][0]["message"]["content"]
        else:
            content = data["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ExternalServiceError(UNAVAILABLE_MESSAGE) from exc
    if not isinstance(content, str) or not content.strip():
        raise ExternalServiceError(UNAVAILABLE_MESSAGE)
    return content.strip()


class LLMClient:
    """Thin wrapper around a deployed LLM exposed through a REST API."""

    def __init__(self, http: httpx.Client, settings: Settings) -> None:
        self.http = http
        self.settings = settings

    def chat(self, messages: list[dict[str, str]]) -> str:
        if not self.settings.llm_api_url:
            raise ServiceUnavailableException("Chatbot is not configured.")

        headers = {"Content-Type": "application/json"}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"
        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_tokens,
            "stream": False,
        }

        started = time.perf_counter()
        try:
            response = self.http.post(
                self.settings.llm_api_url, json=payload, headers=headers
            )
            response.raise_for_status()
            data = response.json()
        except httpx.TimeoutException as exc:  # must come before RequestError
            logger.error("LLM timeout after %.1fs", time.perf_counter() - started)
            raise ExternalServiceTimeout(TIMEOUT_MESSAGE) from exc
        except httpx.HTTPStatusError as exc:
            logger.error(
                "LLM returned HTTP %s: %s",
                exc.response.status_code,
                exc.response.text[:300],
            )
            raise ExternalServiceError(UNAVAILABLE_MESSAGE) from exc
        except httpx.RequestError as exc:
            logger.error("LLM unreachable: %s", exc.__class__.__name__)
            raise ExternalServiceError(UNAVAILABLE_MESSAGE) from exc
        except ValueError as exc:  # body is not valid JSON
            logger.error("LLM returned non-JSON body")
            raise ExternalServiceError(UNAVAILABLE_MESSAGE) from exc

        logger.info("LLM OK in %.0f ms", (time.perf_counter() - started) * 1000)
        return _extract_answer(data)
