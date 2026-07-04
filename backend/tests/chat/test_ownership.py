from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.database.chat_thread import ChatThread
from app.database.chats import ThreadForbiddenError, assert_thread_owner


def test_assert_thread_owner_allows_owner() -> None:
    thread = ChatThread(
        id=1,
        user_id=10,
        title="Test",
        created_at=datetime.now(timezone.utc),
    )
    assert_thread_owner(thread, 10)


def test_assert_thread_owner_rejects_other_user() -> None:
    thread = ChatThread(
        id=1,
        user_id=10,
        title="Test",
        created_at=datetime.now(timezone.utc),
    )
    with pytest.raises(ThreadForbiddenError):
        assert_thread_owner(thread, 99)
