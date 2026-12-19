from typing import Any

from fastapi import APIRouter, Depends

from app.chatbot.dependencies import get_chatbot_service
from app.chatbot.mapper import to_chat_response
from app.chatbot.schemas import ChatRequest, ChatResponse
from app.chatbot.service import ChatbotService
from app.core.exceptions import ErrorResponse

CHATBOT_RESPONSES: dict[int | str, dict[str, Any]] = {
    502: {"model": ErrorResponse, "description": "LLM upstream service error"},
    503: {"model": ErrorResponse, "description": "Chatbot is not configured"},
    504: {"model": ErrorResponse, "description": "LLM request timed out"},
}

router = APIRouter(prefix="/chatbot", tags=["Chatbot"], responses=CHATBOT_RESPONSES)


@router.post(
    "/ask",
    response_model=ChatResponse,
    summary="Ask the support chatbot a question",
)
def ask(
    payload: ChatRequest, service: ChatbotService = Depends(get_chatbot_service)
) -> ChatResponse:
    return to_chat_response(service.ask(payload))
