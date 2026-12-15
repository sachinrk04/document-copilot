import uuid

import pytest
from pydantic import ValidationError

from app.chat.messages import ChatStreamRequest, UiMessage, extract_last_user_turn


def test_extract_last_user_text() -> None:
    messages = [
        UiMessage(id="1", role="user", parts=[{"type": "text", "text": "First"}]),
        UiMessage(id="2", role="assistant", parts=[{"type": "text", "text": "Hi"}]),
        UiMessage(id="3", role="user", parts=[{"type": "text", "text": "Second question"}]),
    ]
    text, parts = extract_last_user_turn(messages)
    assert text == "Second question"
    assert parts == [{"type": "text", "text": "Second question"}]


def test_extract_ignores_non_text_parts() -> None:
    messages = [
        UiMessage(
            id="1",
            role="user",
            parts=[
                {"type": "file", "url": "https://example.com"},
                {"type": "text", "text": "  real text  "},
            ],
        ),
    ]
    text, _ = extract_last_user_turn(messages)
    assert text == "real text"


def test_extract_rejects_empty_turn() -> None:
    messages = [
        UiMessage(id="1", role="assistant", parts=[{"type": "text", "text": "Hi"}]),
        UiMessage(id="2", role="user", parts=[{"type": "text", "text": "   "}]),
    ]
    with pytest.raises(ValueError, match="No user message"):
        extract_last_user_turn(messages)


def test_stream_request_requires_thread_id() -> None:
    with pytest.raises(ValidationError):
        ChatStreamRequest(messages=[])


def test_stream_request_accepts_thread_id_alias() -> None:
    thread_id = uuid.uuid4()
    req = ChatStreamRequest(threadId=thread_id, messages=[])
    assert req.thread_id == thread_id