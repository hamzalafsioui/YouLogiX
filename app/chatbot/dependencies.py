from collections.abc import Generator
from urllib.parse import urlparse

import httpx
from fastapi import Depends

from app.chatbot.llm_client import LLMClient
from app.chatbot.service import ChatbotService
from app.core.config import Settings, get_settings


def get_llm_client(
    settings: Settings = Depends(get_settings),
) -> Generator[LLMClient, None, None]:
    timeout = httpx.Timeout(settings.llm_timeout_seconds, connect=5.0)
    host = urlparse(settings.llm_api_url).hostname or ""
    trust_env = host not in {"localhost", "127.0.0.1", "::1"}
    with httpx.Client(timeout=timeout, trust_env=trust_env) as http:  # closed after the request
        yield LLMClient(http, settings)


def get_chatbot_service(
    llm_client: LLMClient = Depends(get_llm_client),
) -> ChatbotService:
    return ChatbotService(llm_client)
