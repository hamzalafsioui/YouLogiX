from app.chatbot.schemas import ChatResponse


def to_chat_response(answer: str) -> ChatResponse:
    return ChatResponse(answer=answer)
