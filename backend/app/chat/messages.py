"""AI SDK UI message shapes and conversions."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.database.chats import StoredMessage

if TYPE_CHECKING:
    from app.database.chats import ThreadRecord


class UiMessage(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    parts: list[dict[str, Any]] = Field(default_factory=list)


class ChatStreamRequest(BaseModel):
    id: uuid.UUID | None = None
    threadId: uuid.UUID | None = None
    messages: list[UiMessage]

    @model_validator(mode="after")
    def require_thread_id(self) -> ChatStreamRequest:
        if self.id is None and self.threadId is None:
            raise ValueError("id or threadId is required")
        return self

    @property
    def thread_id(self) -> uuid.UUID:
        return self.id if self.id is not None else self.threadId  # type: ignore[return-value]


class CreateThreadRequest(BaseModel):
    title: str | None = None


class ThreadResponse(BaseModel):
    id: uuid.UUID
    title: str | None
    created_at: str
    updated_at: str


class UiMessageResponse(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    parts: list[dict[str, Any]]


def thread_to_response(thread: ThreadRecord) -> ThreadResponse:
    return ThreadResponse(
        id=thread.id,
        title=thread.title,
        created_at=thread.created_at.isoformat(),
        updated_at=thread.updated_at.isoformat(),
    )


def extract_last_user_turn(messages: list[UiMessage]) -> tuple[str, list[dict[str, Any]]]:
    for message in reversed(messages):
        if message.role != "user":
            continue
        text = _text_from_parts(message.parts)
        if text:
            return text, message.parts
    raise ValueError("No user message with text in request")


def _text_from_parts(parts: list[dict[str, Any]]) -> str:
    chunks: list[str] = []
    for part in parts:
        if part.get("type") != "text":
            continue
        text = part.get("text")
        if isinstance(text, str) and text.strip():
            chunks.append(text)
    return "".join(chunks).strip()


def stored_message_to_ui(message: StoredMessage) -> UiMessageResponse:
    if message.parts is not None:
        parts = message.parts if isinstance(message.parts, list) else [message.parts]
    else:
        parts = [{"type": "text", "text": message.content}]
    return UiMessageResponse(
        id=str(message.id),
        role=message.role,  # type: ignore[arg-type]
        parts=parts,
    )


def assistant_text_parts(text: str) -> list[dict[str, Any]]:
    return [{"type": "text", "text": text}]