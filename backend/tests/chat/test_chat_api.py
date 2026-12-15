from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from supabase_auth.types import User, UserResponse

from app.database.chats import StoredMessage, ThreadRecord
from app.main import app

USER_ID = UUID("11111111-1111-1111-1111-111111111111")
OTHER_USER_ID = UUID("22222222-2222-2222-2222-222222222222")
THREAD_ID = UUID("33333333-3333-3333-3333-333333333333")


def _now() -> datetime:
    return datetime(2026, 1, 1, tzinfo=UTC)


def _thread(*, title: str | None = None) -> ThreadRecord:
    return ThreadRecord(
        id=THREAD_ID,
        user_id=USER_ID,
        title=title,
        created_at=_now(),
        updated_at=_now(),
    )


def _patch_auth(monkeypatch) -> None:
    async def fake_anon_client() -> SimpleNamespace:
        user = User(
            id=str(USER_ID),
            email="analyst@driftwood.test",
            aud="authenticated",
            app_metadata={},
            user_metadata={},
            created_at=_now(),
        )
        get_user = AsyncMock(return_value=UserResponse(user=user))
        return SimpleNamespace(auth=SimpleNamespace(get_user=get_user))

    monkeypatch.setattr("app.auth.dependencies.get_anon_client", fake_anon_client)

    async def fake_user_client(_token: str) -> object:
        return object()

    monkeypatch.setattr("app.api.chat.create_user_client", fake_user_client)


def test_chat_routes_require_auth() -> None:
    with TestClient(app) as client:
        assert client.get("/chat/threads").status_code == 401
        assert client.post("/chat/threads", json={}).status_code == 401
        assert client.get(f"/chat/threads/{THREAD_ID}/messages").status_code == 401
        assert client.post("/chat/stream", json={"id": str(THREAD_ID), "messages": []}).status_code == 401


def test_list_and_create_threads(monkeypatch) -> None:
    _patch_auth(monkeypatch)
    created = _thread(title="New chat")
    monkeypatch.setattr(
        "app.api.chat.list_threads",
        AsyncMock(return_value=[created]),
    )
    monkeypatch.setattr(
        "app.api.chat.create_thread",
        AsyncMock(return_value=created),
    )

    headers = {"Authorization": "Bearer token"}
    with TestClient(app) as client:
        list_resp = client.get("/chat/threads", headers=headers)
        create_resp = client.post("/chat/threads", json={"title": "New chat"}, headers=headers)

    assert list_resp.status_code == 200
    assert list_resp.json()[0]["id"] == str(THREAD_ID)
    assert create_resp.status_code == 201


def test_messages_returns_history_in_order(monkeypatch) -> None:
    _patch_auth(monkeypatch)
    monkeypatch.setattr(
        "app.api.chat.get_thread_user_scoped",
        AsyncMock(return_value=_thread()),
    )
    monkeypatch.setattr("app.api.chat.get_thread_owner_admin", AsyncMock())
    messages = [
        StoredMessage(
            id=uuid4(),
            thread_id=THREAD_ID,
            sequence=0,
            role="user",
            content="Hello",
            parts=[{"type": "text", "text": "Hello"}],
        ),
        StoredMessage(
            id=uuid4(),
            thread_id=THREAD_ID,
            sequence=1,
            role="assistant",
            content="Hi",
            parts=[{"type": "text", "text": "Hi"}],
        ),
    ]
    monkeypatch.setattr("app.api.chat.load_messages", AsyncMock(return_value=messages))

    with TestClient(app) as client:
        response = client.get(
            f"/chat/threads/{THREAD_ID}/messages",
            headers={"Authorization": "Bearer token"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["role"] == "user"
    assert payload[1]["role"] == "assistant"


def test_messages_404_when_thread_missing(monkeypatch) -> None:
    _patch_auth(monkeypatch)
    monkeypatch.setattr("app.api.chat.get_thread_user_scoped", AsyncMock(return_value=None))
    monkeypatch.setattr("app.api.chat.get_thread_owner_admin", AsyncMock(return_value=None))

    with TestClient(app) as client:
        response = client.get(
            f"/chat/threads/{THREAD_ID}/messages",
            headers={"Authorization": "Bearer token"},
        )

    assert response.status_code == 404


def test_messages_403_when_thread_owned_by_other_user(monkeypatch) -> None:
    _patch_auth(monkeypatch)
    monkeypatch.setattr("app.api.chat.get_thread_user_scoped", AsyncMock(return_value=None))
    monkeypatch.setattr(
        "app.api.chat.get_thread_owner_admin",
        AsyncMock(return_value=OTHER_USER_ID),
    )

    with TestClient(app) as client:
        response = client.get(
            f"/chat/threads/{THREAD_ID}/messages",
            headers={"Authorization": "Bearer token"},
        )

    assert response.status_code == 403


def test_stream_persists_after_body(monkeypatch) -> None:
    _patch_auth(monkeypatch)
    append = AsyncMock()
    monkeypatch.setattr("app.api.chat.get_thread_user_scoped", AsyncMock(return_value=_thread()))
    monkeypatch.setattr("app.api.chat.thread_has_null_title", AsyncMock(return_value=True))
    monkeypatch.setattr("app.api.chat.append_turn", append)

    payload = {
        "id": str(THREAD_ID),
        "messages": [
            {
                "id": "user-1",
                "role": "user",
                "parts": [{"type": "text", "text": "What changed in revenue?"}],
            },
        ],
    }

    with TestClient(app) as client:
        response = client.post(
            "/chat/stream",
            json=payload,
            headers={"Authorization": "Bearer token"},
        )

    assert response.status_code == 200
    assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"
    assert "data: [DONE]" in response.text
    append.assert_awaited_once()