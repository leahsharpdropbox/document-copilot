from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.chat.messages import extract_latest_user_text, title_from_first_message
from app.chat.schemas import UIMessage
from app.chat.streaming import STUB_REPLY
from app.database.chats import require_thread, update_thread_title
from app.database.users import User


async def run_stub_turn(
    session: AsyncSession,
    db_user: User,
    thread_id: int,
    ui_messages: list[UIMessage],
) -> tuple[str, str]:
    thread = await require_thread(session, thread_id, db_user.id)
    user_text = extract_latest_user_text(ui_messages)

    if thread.title == "New conversation" and user_text:
        await update_thread_title(
            session,
            thread,
            title_from_first_message(user_text),
        )

    return user_text, STUB_REPLY
