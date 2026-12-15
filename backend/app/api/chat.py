"""Chat threads and stub streaming."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from supabase import AsyncClient

from app.auth.dependencies import CurrentUser, get_access_token, get_current_user
from app.chat.messages import (
    ChatStreamRequest,
    CreateThreadRequest,
    ThreadResponse,
    UiMessageResponse,
    assistant_text_parts,
    extract_last_user_turn,
    stored_message_to_ui,
    thread_to_response,
)
from app.chat.streaming import STUB_ASSISTANT_TEXT, stream_stub_assistant
from app.database.chats import (
    append_turn,
    create_thread,
    get_thread_owner_admin,
    get_thread_user_scoped,
    list_threads,
    load_messages,
    thread_has_null_title,
)
from app.database.supabase import create_user_client, get_service_role_client

router = APIRouter(prefix="/chat", tags=["chat"])


async def get_user_db_client(
    access_token: Annotated[str, Depends(get_access_token)],
) -> AsyncClient:
    return await create_user_client(access_token)


async def require_owned_thread(
    thread_id: uuid.UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    user_client: Annotated[AsyncClient, Depends(get_user_db_client)],
) -> uuid.UUID:
    owned = await get_thread_user_scoped(user_client, thread_id)
    if owned is not None:
        return thread_id

    admin = await get_service_role_client()
    owner_id = await get_thread_owner_admin(admin, thread_id)
    if owner_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
    if owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    return thread_id


@router.get("/threads")
async def get_threads(
    user_client: Annotated[AsyncClient, Depends(get_user_db_client)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> list[ThreadResponse]:
    _ = user
    threads = await list_threads(user_client)
    return [thread_to_response(thread) for thread in threads]


@router.post("/threads", status_code=status.HTTP_201_CREATED)
async def post_thread(
    body: CreateThreadRequest,
    user_client: Annotated[AsyncClient, Depends(get_user_db_client)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> ThreadResponse:
    thread = await create_thread(
        user_client,
        user_id=user.id,
        email=user.email,
        title=body.title,
    )
    return thread_to_response(thread)


@router.get("/threads/{thread_id}/messages")
async def get_thread_messages(
    thread_id: Annotated[uuid.UUID, Depends(require_owned_thread)],
    user_client: Annotated[AsyncClient, Depends(get_user_db_client)],
) -> list[UiMessageResponse]:
    messages = await load_messages(user_client, thread_id)
    return [stored_message_to_ui(message) for message in messages]


@router.post("/stream")
async def post_chat_stream(
    body: ChatStreamRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    user_client: Annotated[AsyncClient, Depends(get_user_db_client)],
) -> StreamingResponse:
    thread_id = body.thread_id
    await require_owned_thread(thread_id, user, user_client)

    try:
        user_text, user_parts = extract_last_user_turn(body.messages)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    assistant_message_id = uuid.uuid4()
    need_title = await thread_has_null_title(user_client, thread_id)

    async def persist() -> None:
        await append_turn(
            user_client,
            thread_id=thread_id,
            user_text=user_text,
            user_parts=user_parts,
            assistant_text=STUB_ASSISTANT_TEXT,
            assistant_parts=assistant_text_parts(STUB_ASSISTANT_TEXT),
            set_title_from_user=need_title,
        )

    return StreamingResponse(
        stream_stub_assistant(
            assistant_message_id=assistant_message_id,
            persist=persist,
            delay_seconds=0,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "x-vercel-ai-ui-message-stream": "v1",
        },
    )