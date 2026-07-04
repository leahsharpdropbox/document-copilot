from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator

STUB_REPLY = (
    "This is a stubbed response. Document retrieval is not connected yet."
)

STREAM_HEADERS = {
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "x-vercel-ai-ui-message-stream": "v1",
}


def _sse_event(payload: dict) -> str:
    return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n"


async def stream_stub_reply(text: str = STUB_REPLY) -> AsyncIterator[str]:
    message_id = f"msg_{uuid.uuid4().hex}"
    text_id = f"text_{uuid.uuid4().hex}"

    yield _sse_event({"type": "start", "messageId": message_id})
    yield _sse_event({"type": "text-start", "id": text_id})

    words = text.split(" ")
    for index, word in enumerate(words):
        delta = word if index == 0 else f" {word}"
        yield _sse_event({"type": "text-delta", "id": text_id, "delta": delta})
        await asyncio.sleep(0.03)

    yield _sse_event({"type": "text-end", "id": text_id})
    yield _sse_event({"type": "finish"})
    yield "data: [DONE]\n\n"
