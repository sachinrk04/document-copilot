"""Chat thread and message persistence via Supabase."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from supabase import AsyncClient


@dataclass(frozen=True, slots=True)
class ThreadRecord:
    id: uuid.UUID
    user_id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class StoredMessage:
    id: uuid.UUID
    thread_id: uuid.UUID
    sequence: int
    role: str
    content: str
    parts: list | dict | None


def _parse_datetime(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def _expect_row(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("expected a mapping row from Supabase")
    return value


def _expect_rows(value: object | None) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise TypeError("expected a list of rows from Supabase")
    return [_expect_row(row) for row in value]


def _parse_thread(row: dict[str, Any]) -> ThreadRecord:
    return ThreadRecord(
        id=uuid.UUID(row["id"]),
        user_id=uuid.UUID(row["user_id"]),
        title=row.get("title"),
        created_at=_parse_datetime(row["created_at"]),
        updated_at=_parse_datetime(row["updated_at"]),
    )


def _parse_message(row: dict[str, Any]) -> StoredMessage:
    return StoredMessage(
        id=uuid.UUID(row["id"]),
        thread_id=uuid.UUID(row["thread_id"]),
        sequence=int(row["sequence"]),
        role=row["role"],
        content=row["content"],
        parts=row.get("parts"),
    )


async def ensure_user(
    client: AsyncClient,
    *,
    user_id: uuid.UUID,
    email: str,
) -> None:
    await (
        client.table("users")
        .upsert({"id": str(user_id), "email": email}, on_conflict="id")
        .execute()
    )


async def list_threads(client: AsyncClient) -> list[ThreadRecord]:
    response = await (
        client.table("chat_threads")
        .select("id, user_id, title, created_at, updated_at")
        .order("updated_at", desc=True)
        .execute()
    )
    return [_parse_thread(row) for row in _expect_rows(response.data)]


async def create_thread(
    client: AsyncClient,
    *,
    user_id: uuid.UUID,
    email: str,
    title: str | None,
) -> ThreadRecord:
    await ensure_user(client, user_id=user_id, email=email)

    thread_id = uuid.uuid4()
    response = await (
        client.table("chat_threads")
        .insert(
            {
                "id": str(thread_id),
                "user_id": str(user_id),
                "title": title,
            }
        )
        .execute()
    )
    rows = _expect_rows(response.data)
    if not rows:
        fetch = await (
            client.table("chat_threads")
            .select("id, user_id, title, created_at, updated_at")
            .eq("id", str(thread_id))
            .single()
            .execute()
        )
        return _parse_thread(_expect_row(fetch.data))

    return _parse_thread(rows[0])


async def get_thread_user_scoped(
    client: AsyncClient,
    thread_id: uuid.UUID,
) -> ThreadRecord | None:
    response = await (
        client.table("chat_threads")
        .select("id, user_id, title, created_at, updated_at")
        .eq("id", str(thread_id))
        .maybe_single()
        .execute()
    )
    if response is None or response.data is None:
        return None
    return _parse_thread(_expect_row(response.data))


async def get_thread_owner_admin(
    admin_client: AsyncClient,
    thread_id: uuid.UUID,
) -> uuid.UUID | None:
    """Return thread owner id if the row exists, else None. No message content."""
    response = await (
        admin_client.table("chat_threads")
        .select("user_id")
        .eq("id", str(thread_id))
        .maybe_single()
        .execute()
    )
    if response is None or response.data is None:
        return None
    return uuid.UUID(str(_expect_row(response.data)["user_id"]))


async def load_messages(
    client: AsyncClient,
    thread_id: uuid.UUID,
) -> list[StoredMessage]:
    response = await (
        client.table("chat_messages")
        .select("id, thread_id, sequence, role, content, parts")
        .eq("thread_id", str(thread_id))
        .order("sequence")
        .execute()
    )
    return [_parse_message(row) for row in _expect_rows(response.data)]


async def _next_sequence(client: AsyncClient, thread_id: uuid.UUID) -> int:
    response = await (
        client.table("chat_messages")
        .select("sequence")
        .eq("thread_id", str(thread_id))
        .order("sequence", desc=True)
        .limit(1)
        .execute()
    )
    rows = _expect_rows(response.data)
    if not rows:
        return 0
    return int(rows[0]["sequence"]) + 1


def _title_from_first_message(user_text: str, *, max_len: int = 80) -> str:
    collapsed = " ".join(user_text.split())
    if len(collapsed) <= max_len:
        return collapsed
    return collapsed[: max_len - 1].rstrip() + "…"


async def append_turn(
    client: AsyncClient,
    *,
    thread_id: uuid.UUID,
    user_text: str,
    user_parts: list[dict[str, Any]],
    assistant_text: str,
    assistant_parts: list[dict[str, Any]],
    set_title_from_user: bool,
) -> None:
    sequence = await _next_sequence(client, thread_id)
    user_message_id = uuid.uuid4()
    assistant_message_id = uuid.uuid4()

    await (
        client.table("chat_messages")
        .insert(
            [
                {
                    "id": str(user_message_id),
                    "thread_id": str(thread_id),
                    "sequence": sequence,
                    "role": "user",
                    "content": user_text,
                    "parts": user_parts,
                },
                {
                    "id": str(assistant_message_id),
                    "thread_id": str(thread_id),
                    "sequence": sequence + 1,
                    "role": "assistant",
                    "content": assistant_text,
                    "parts": assistant_parts,
                },
            ]
        )
        .execute()
    )

    now = datetime.now(UTC).isoformat()
    await (
        client.table("chat_threads")
        .update({"updated_at": now})
        .eq("id", str(thread_id))
        .execute()
    )
    if set_title_from_user:
        await (
            client.table("chat_threads")
            .update({"title": _title_from_first_message(user_text)})
            .eq("id", str(thread_id))
            .is_("title", "null")
            .execute()
        )


async def thread_has_null_title(client: AsyncClient, thread_id: uuid.UUID) -> bool:
    response = await (
        client.table("chat_threads")
        .select("title")
        .eq("id", str(thread_id))
        .maybe_single()
        .execute()
    )
    if response is None or response.data is None:
        return False
    return _expect_row(response.data).get("title") is None