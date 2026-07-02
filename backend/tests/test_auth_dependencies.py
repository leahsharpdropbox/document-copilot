from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app


def test_missing_token_returns_401() -> None:
    with TestClient(app) as client:
        response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing authorization header"


def test_valid_token_returns_user(monkeypatch) -> None:
    class DummyAuth:
        def get_user(self, token: str) -> SimpleNamespace:
            assert token == "valid-token"
            return SimpleNamespace(
                user=SimpleNamespace(id="user-123", email="user@example.com")
            )

    class DummyClient:
        auth = DummyAuth()

    import app.auth as auth_module

    monkeypatch.setattr(auth_module, "_get_client", lambda: DummyClient())

    with TestClient(app) as client:
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer valid-token"},
        )

    assert response.status_code == 200
    assert response.json()["id"] == "user-123"


def test_expired_token_returns_401(monkeypatch) -> None:
    class DummyAuth:
        def get_user(self, token: str) -> None:
            raise RuntimeError("expired")

    class DummyClient:
        auth = DummyAuth()

    import app.auth as auth_module

    monkeypatch.setattr(auth_module, "_get_client", lambda: DummyClient())

    with TestClient(app) as client:
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer expired-token"},
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"
