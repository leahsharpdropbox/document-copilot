from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser, get_current_user
from app.chat.messages import db_message_to_ui
from app.chat.orchestrator import run_stub_turn
from app.chat.schemas import (
    ChatStreamRequest,
    CreateThreadRequest,
    ThreadResponse,
    thread_to_response,
)
from app.chat.streaming import STREAM_HEADERS, stream_stub_reply
from app.database.chats import (
    ThreadForbiddenError,
    ThreadNotFoundError,
    append_message,
    create_thread,
    list_messages,
    list_threads,
    require_thread,
)
from app.database.session import get_db_session, get_sessionmaker
from app.database.user_repo import get_or_create_user

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/threads", response_model=list[ThreadResponse])
async def get_threads(
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ThreadResponse]:
    db_user = await get_or_create_user(session, user.email)
    threads = await list_threads(session, db_user.id)
    await session.commit()
    return [thread_to_response(thread) for thread in threads]


@router.post("/threads", response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
async def post_thread(
    body: CreateThreadRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ThreadResponse:
    db_user = await get_or_create_user(session, user.email)
    thread = await create_thread(
        session,
        db_user.id,
        title=body.title or "New conversation",
    )
    await session.commit()
    return thread_to_response(thread)


@router.get("/threads/{thread_id}/messages")
async def get_thread_messages(
    thread_id: int,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict]:
    db_user = await get_or_create_user(session, user.email)
    try:
        await require_thread(session, thread_id, db_user.id)
    except ThreadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found") from exc
    except ThreadForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden") from exc

    messages = await list_messages(session, thread_id)
    await session.commit()
    return [db_message_to_ui(message) for message in messages]


@router.post("/stream")
async def post_chat_stream(
    body: ChatStreamRequest,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    db_user = await get_or_create_user(session, user.email)

    try:
        user_text, assistant_text = await run_stub_turn(
            session,
            db_user,
            body.threadId,
            body.messages,
        )
    except ThreadNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found") from exc
    except ThreadForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden") from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    await session.commit()

    async def stream_and_persist():
        async for chunk in stream_stub_reply(assistant_text):
            yield chunk

        async with get_sessionmaker()() as persist_session:
            await append_message(persist_session, body.threadId, "user", user_text)
            await append_message(persist_session, body.threadId, "assistant", assistant_text)
            await persist_session.commit()

    return StreamingResponse(
        stream_and_persist(),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )
