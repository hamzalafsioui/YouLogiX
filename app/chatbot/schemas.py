from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=1000)
]


class ChatMessage(BaseModel):
    # "system" is deliberately not allowed: a client cannot inject instructions.
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)


class ChatRequest(BaseModel):
    question: Question = Field(examples=["What does the 'en_stock' status mean?"])
    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=10,
        description="Recent conversation messages (optional, max 10)",
    )


class ChatResponse(BaseModel):
    answer: str
