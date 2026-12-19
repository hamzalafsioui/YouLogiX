from collections.abc import Generator

import httpx
from fastapi import Depends

from app.chatbot.llm_client import LLMClient
from app.chatbot.service import ChatbotService
from app.core.config import Settings, get_settings


def get_llm_client(
    settings: Settings = Depends(get_settings),
) -> Generator[LLMClient, None, None]:
    timeout = httpx.Timeout(settings.llm_timeout_seconds, connect=5.0)
    with httpx.Client(timeout=timeout) as http:  # closed after the request
        yield LLMClient(http, settings)


def get_chatbot_service(
    llm_client: LLMClient = Depends(get_llm_client),
) -> ChatbotService:
    return ChatbotService(llm_client)
