from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.database.chats import ThreadForbiddenError
from app.database.session import get_db_session
from app.database.users import User
from app.main import app


@pytest.fixture
def auth_client(monkeypatch):
    class DummyAuth:
        def get_user(self, token: str) -> SimpleNamespace:
            return SimpleNamespace(
                user=SimpleNamespace(id="user-123", email="user@example.com")
            )

    class DummyClient:
        auth = DummyAuth()

    import app.auth as auth_module

    monkeypatch.setattr(auth_module, "_get_client", lambda: DummyClient())
    return TestClient(app)


class DummySession:
    async def commit(self):
        return None


async def override_db_session():
    yield DummySession()


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    yield
    app.dependency_overrides.clear()


def test_get_thread_messages_forbidden(auth_client, monkeypatch) -> None:
    db_user = User(id=1, email="user@example.com")

    async def fake_get_or_create_user(session, email):
        return db_user

    async def fake_require_thread(session, thread_id, user_id):
        raise ThreadForbiddenError

    import app.api.chat as chat_api

    monkeypatch.setattr(chat_api, "get_or_create_user", fake_get_or_create_user)
    monkeypatch.setattr(chat_api, "require_thread", fake_require_thread)
    app.dependency_overrides[get_db_session] = override_db_session

    response = auth_client.get(
        "/chat/threads/5/messages",
        headers={"Authorization": "Bearer valid-token"},
    )

    assert response.status_code == 403


def test_post_chat_stream_returns_sse(auth_client, monkeypatch) -> None:
    db_user = User(id=1, email="user@example.com")
    persisted: list[tuple[str, str]] = []

    async def fake_get_or_create_user(session, email):
        return db_user

    async def fake_run_stub_turn(session, db_user, thread_id, ui_messages):
        return "hello", "This is a stubbed response. Document retrieval is not connected yet."

    async def fake_append_message(session, thread_id, sender, text):
        persisted.append((sender, text))
        return SimpleNamespace(id=1)

    import app.api.chat as chat_api

    monkeypatch.setattr(chat_api, "get_or_create_user", fake_get_or_create_user)
    monkeypatch.setattr(chat_api, "run_stub_turn", fake_run_stub_turn)
    monkeypatch.setattr(chat_api, "append_message", fake_append_message)
    app.dependency_overrides[get_db_session] = override_db_session

    class DummyPersistSession:
        async def commit(self):
            return None

    class DummySessionMaker:
        def __call__(self):
            return self

        async def __aenter__(self):
            return DummyPersistSession()

        async def __aexit__(self, exc_type, exc, tb):
            return None

    monkeypatch.setattr(chat_api, "get_sessionmaker", lambda: DummySessionMaker())

    with auth_client.stream(
        "POST",
        "/chat/stream",
        headers={"Authorization": "Bearer valid-token"},
        json={
            "threadId": 3,
            "messages": [
                {
                    "role": "user",
                    "parts": [{"type": "text", "text": "hello"}],
                }
            ],
        },
    ) as response:
        assert response.status_code == 200
        assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"
        body = "".join(response.iter_text())

    assert "text-delta" in body
    assert "data: [DONE]" in body
    assert ("user", "hello") in persisted
    assert any(sender == "assistant" for sender, _ in persisted)
