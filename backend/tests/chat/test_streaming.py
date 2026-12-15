import asyncio
import uuid

from app.chat.streaming import STUB_ASSISTANT_TEXT, stream_stub_assistant


async def _collect(gen):
    chunks: list[str] = []
    async for chunk in gen:
        chunks.append(chunk)
    return "".join(chunks)


def test_stub_stream_emits_deltas_finish_and_done() -> None:
    async def run() -> tuple[str, dict[str, bool]]:
        persisted: dict[str, bool] = {"called": False}

        async def persist() -> None:
            persisted["called"] = True

        body = await _collect(
            stream_stub_assistant(
                assistant_message_id=uuid.uuid4(),
                persist=persist,
                delay_seconds=0,
            ),
        )
        return body, persisted

    body, persisted = asyncio.run(run())

    assert '"type":"text-delta"' in body.replace(" ", "")
    assert STUB_ASSISTANT_TEXT.split()[0] in body
    assert '"type":"finish"' in body.replace(" ", "")
    assert "data: [DONE]" in body
    assert persisted["called"] is True


def test_stub_stream_emits_error_when_persist_fails() -> None:
    async def run() -> str:
        async def persist() -> None:
            raise RuntimeError("db down")

        return await _collect(
            stream_stub_assistant(
                assistant_message_id=uuid.uuid4(),
                persist=persist,
                delay_seconds=0,
            ),
        )

    body = asyncio.run(run())

    assert '"type":"error"' in body.replace(" ", "")
    assert "db down" in body
    assert '"type":"finish"' not in body.replace(" ", "")