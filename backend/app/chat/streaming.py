"""AI SDK-compatible SSE streaming for stub assistant replies."""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable

STUB_ASSISTANT_TEXT = (
    "Document Copilot stub: retrieval and the LLM agent are not connected yet."
)

TEXT_PART_ID = "text-1"


def sse_line(payload: dict[str, object] | str) -> str:
    body = payload if isinstance(payload, str) else json.dumps(payload, separators=(",", ":"))
    return f"data: {body}\n\n"


def _stub_deltas() -> list[str]:
    words = STUB_ASSISTANT_TEXT.split(" ")
    chunks: list[str] = []
    for index, word in enumerate(words):
        prefix = "" if index == 0 else " "
        chunks.append(f"{prefix}{word}")
    return chunks


async def stream_stub_assistant(
    *,
    assistant_message_id: uuid.UUID,
    persist: Callable[[], Awaitable[None]],
    delay_seconds: float = 0.02,
) -> AsyncIterator[str]:
    yield sse_line({"type": "start", "messageId": str(assistant_message_id)})
    yield sse_line({"type": "text-start", "id": TEXT_PART_ID})

    for delta in _stub_deltas():
        yield sse_line({"type": "text-delta", "id": TEXT_PART_ID, "delta": delta})
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)

    yield sse_line({"type": "text-end", "id": TEXT_PART_ID})

    try:
        await persist()
    except Exception as exc:  # noqa: BLE001 — persistence is an external boundary
        yield sse_line({"type": "error", "errorText": str(exc)})
        return

    yield sse_line({"type": "finish"})
    yield sse_line("[DONE]")