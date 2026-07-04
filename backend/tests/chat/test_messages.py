from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.chat.messages import (
    db_message_to_ui,
    extract_latest_user_text,
    title_from_first_message,
)
from app.chat.schemas import MessagePart, UIMessage
from app.database.chat_message import ChatMessage


def test_extract_latest_user_text_from_parts() -> None:
    messages = [
        UIMessage(
            role="user",
            parts=[MessagePart(type="text", text="Hello")],
        )
    ]
    assert extract_latest_user_text(messages) == "Hello"


def test_extract_latest_user_text_uses_last_user_message() -> None:
    messages = [
        UIMessage(role="user", parts=[MessagePart(type="text", text="First")]),
        UIMessage(role="assistant", parts=[MessagePart(type="text", text="Reply")]),
        UIMessage(role="user", parts=[MessagePart(type="text", text="Second")]),
    ]
    assert extract_latest_user_text(messages) == "Second"


def test_db_message_to_ui() -> None:
    message = ChatMessage(
        id=7,
        thread_id=1,
        sender="assistant",
        text="Stub reply",
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    ui = db_message_to_ui(message)
    assert ui == {
        "id": "7",
        "role": "assistant",
        "parts": [{"type": "text", "text": "Stub reply"}],
    }


def test_title_from_first_message_truncates() -> None:
    long_text = "word " * 30
    title = title_from_first_message(long_text, max_length=20)
    assert len(title) <= 20
    assert title.endswith("…")


def test_extract_latest_user_text_raises_without_user_message() -> None:
    messages = [
        UIMessage(role="assistant", parts=[MessagePart(type="text", text="Only assistant")])
    ]
    with pytest.raises(ValueError, match="No user message"):
        extract_latest_user_text(messages)
