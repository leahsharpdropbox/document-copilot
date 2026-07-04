from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ThreadResponse(BaseModel):
    id: int
    title: str
    created_at: datetime


class CreateThreadRequest(BaseModel):
    title: str | None = None


class MessagePart(BaseModel):
    type: Literal["text"]
    text: str


class UIMessage(BaseModel):
    id: str | None = None
    role: Literal["user", "assistant", "system"]
    parts: list[MessagePart] = Field(default_factory=list)
    content: str | None = None

    model_config = {"extra": "allow"}

    def resolved_text(self) -> str:
        if self.parts:
            return "".join(part.text for part in self.parts if part.type == "text")
        return self.content or ""


class MessageResponse(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    parts: list[MessagePart]
    created_at: datetime


class ChatStreamRequest(BaseModel):
    threadId: int
    messages: list[UIMessage]
    id: str | None = None

    model_config = {"extra": "allow"}


def thread_to_response(thread) -> ThreadResponse:
    return ThreadResponse(
        id=thread.id,
        title=thread.title,
        created_at=thread.created_at,
    )
