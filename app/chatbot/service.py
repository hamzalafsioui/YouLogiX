import logging

from app.chatbot.llm_client import LLMClient
from app.chatbot.prompts import SYSTEM_PROMPT
from app.chatbot.schemas import ChatRequest

logger = logging.getLogger(__name__)


class ChatbotService:
    def __init__(self, llm_client: LLMClient) -> None:
        self.llm_client = llm_client

    def ask(self, request: ChatRequest) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *({"role": m.role, "content": m.content} for m in request.history),
            {"role": "user", "content": request.question},
        ]
        # Question content is intentionally omitted from logs for privacy.
        logger.info(
            "Chatbot question received (%s chars, %s history messages)",
            len(request.question),
            len(request.history),
        )
        return self.llm_client.chat(messages)
