from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

from fastapi.testclient import TestClient
from supabase_auth.errors import AuthApiError
from supabase_auth.types import User, UserResponse

from app.main import app

USER_ID = UUID("11111111-1111-1111-1111-111111111111")


def _supabase_user(*, email: str | None = "analyst@driftwood.test") -> User:
    return User(
        id=str(USER_ID),
        email=email,
        aud="authenticated",
        app_metadata={},
        user_metadata={},
        created_at=datetime.now(UTC),
    )


def _patch_get_user(monkeypatch, get_user: AsyncMock) -> None:
    async def fake_anon_client() -> SimpleNamespace:
        return SimpleNamespace(auth=SimpleNamespace(get_user=get_user))

    monkeypatch.setattr(
        "app.auth.dependencies.get_anon_client",
        fake_anon_client,
    )


def test_me_returns_verified_user(monkeypatch) -> None:
    get_user = AsyncMock(return_value=UserResponse(user=_supabase_user()))
    _patch_get_user(monkeypatch, get_user)

    with TestClient(app) as client:
        response = client.get("/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 200
    assert response.json() == {
        "id": str(USER_ID),
        "email": "analyst@driftwood.test",
    }
    get_user.assert_awaited_once_with(jwt="valid-token")


def test_me_rejects_missing_token() -> None:
    with TestClient(app) as client:
        response = client.get("/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_me_rejects_user_without_email(monkeypatch) -> None:
    get_user = AsyncMock(return_value=UserResponse(user=_supabase_user(email=None)))
    _patch_get_user(monkeypatch, get_user)

    with TestClient(app) as client:
        response = client.get("/me", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_me_rejects_invalid_token(monkeypatch) -> None:
    get_user = AsyncMock(
        side_effect=AuthApiError("invalid JWT", 401, "bad_jwt"),
    )
    _patch_get_user(monkeypatch, get_user)

    with TestClient(app) as client:
        response = client.get("/me", headers={"Authorization": "Bearer expired"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"
