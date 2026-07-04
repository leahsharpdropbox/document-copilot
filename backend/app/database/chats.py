from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.chat_message import ChatMessage
from app.database.chat_thread import ChatThread


class ThreadNotFoundError(Exception):
    pass


class ThreadForbiddenError(Exception):
    pass


async def list_threads(session: AsyncSession, user_id: int) -> list[ChatThread]:
    result = await session.execute(
        select(ChatThread)
        .where(ChatThread.user_id == user_id)
        .order_by(ChatThread.created_at.desc())
    )
    return list(result.scalars().all())


async def create_thread(
    session: AsyncSession,
    user_id: int,
    title: str = "New conversation",
) -> ChatThread:
    thread = ChatThread(user_id=user_id, title=title)
    session.add(thread)
    await session.flush()
    return thread


async def get_thread(session: AsyncSession, thread_id: int) -> ChatThread | None:
    result = await session.execute(
        select(ChatThread).where(ChatThread.id == thread_id)
    )
    return result.scalar_one_or_none()


def assert_thread_owner(thread: ChatThread, user_id: int) -> None:
    if thread.user_id != user_id:
        raise ThreadForbiddenError


async def require_thread(
    session: AsyncSession,
    thread_id: int,
    user_id: int,
) -> ChatThread:
    thread = await get_thread(session, thread_id)
    if thread is None:
        raise ThreadNotFoundError
    assert_thread_owner(thread, user_id)
    return thread


async def list_messages(session: AsyncSession, thread_id: int) -> list[ChatMessage]:
    result = await session.execute(
        select(ChatMessage)
        .where(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.created_at.asc())
    )
    return list(result.scalars().all())


async def append_message(
    session: AsyncSession,
    thread_id: int,
    sender: str,
    text: str,
) -> ChatMessage:
    message = ChatMessage(thread_id=thread_id, sender=sender, text=text)
    session.add(message)
    await session.flush()
    return message


async def update_thread_title(
    session: AsyncSession,
    thread: ChatThread,
    title: str,
) -> ChatThread:
    thread.title = title
    await session.flush()
    return thread
