from __future__ import annotations

from app.chat.schemas import MessagePart, MessageResponse, UIMessage
from app.database.chat_message import ChatMessage


def extract_text_from_ui_message(message: UIMessage) -> str:
    return message.resolved_text()


def extract_latest_user_text(messages: list[UIMessage]) -> str:
    for message in reversed(messages):
        if message.role == "user":
            text = extract_text_from_ui_message(message)
            if text:
                return text
    raise ValueError("No user message found in request")


def db_message_to_ui(message: ChatMessage) -> dict:
    return {
        "id": str(message.id),
        "role": message.sender,
        "parts": [{"type": "text", "text": message.text}],
    }


def db_message_to_response(message: ChatMessage) -> MessageResponse:
    return MessageResponse(
        id=str(message.id),
        role=message.sender,  # type: ignore[arg-type]
        parts=[MessagePart(type="text", text=message.text)],
        created_at=message.created_at,
    )


def title_from_first_message(text: str, max_length: int = 80) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[: max_length - 1].rstrip() + "…"
