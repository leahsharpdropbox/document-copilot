---
name: Phase 3 Chat Shell
overview: "Implement a stubbed end-to-end chat vertical slice: FastAPI thread CRUD + AI SDK-compatible streaming, persisted to existing SQLAlchemy models; React chat UI with sidebar, message list, and streaming via Vercel AI SDK pointed at the backend."
todos:
  - id: backend-session
    content: Add async SQLAlchemy session.py + get_or_create_user by email
    status: pending
  - id: backend-chats-repo
    content: Add database/chats.py CRUD + ownership checks
    status: pending
  - id: backend-chat-modules
    content: Add chat/schemas.py, messages.py, streaming.py, orchestrator.py
    status: pending
  - id: backend-api-routes
    content: Add api/chat.py routes (threads CRUD + POST /chat/stream) and register in main.py
    status: pending
  - id: backend-tests
    content: Add unit tests for message conversion, 403 ownership, stream endpoint
    status: pending
  - id: frontend-deps
    content: Install ai + @ai-sdk/react; add chat-types.ts and api.ts thread methods
    status: pending
  - id: frontend-routing
    content: Add ProtectedRoute, ChatLayout, /chat routes; replace HomePage landing
    status: pending
  - id: frontend-chat-ui
    content: Build ThreadSidebar, MessageList, ChatInput, StreamingIndicator + useChat wiring
    status: pending
  - id: verify-e2e
    content: "Manual verify: create thread, stream stub, reload history, 403 case"
    status: pending
isProject: false
---

# Phase 3 — Chat Shell (Stubbed Vertical Slice)

## Current state

**Already done (Phases 1–2):**

- Backend boots with CORS, health, JWT auth ([`backend/app/main.py`](backend/app/main.py), [`backend/app/auth/__init__.py`](backend/app/auth/__init__.py))
- SQLAlchemy models + Alembic migrations for `users`, `chat_threads`, `chat_messages`, `message_citations` with user-scoped RLS ([`backend/app/database/chat_thread.py`](backend/app/database/chat_thread.py), [`backend/app/database/chat_message.py`](backend/app/database/chat_message.py))
- Frontend auth stack: env, supabase, http, api, login/signup pages ([`frontend/src/lib/*`](frontend/src/lib))

**Gaps blocking Phase 3:**

- No SQLAlchemy session layer (models exist but nothing reads/writes them at runtime)
- No user provisioning: Supabase JWT returns UUID `id` + email, but `users.id` is an integer FK — must resolve by **email**
- No chat API routes, persistence helpers, or streaming code
- No AI SDK packages or chat UI on frontend
- [`HomePage`](frontend/src/pages/HomePage.tsx) is still a `/me` smoke test, not chat

```mermaid
sequenceDiagram
    participant Browser
    participant FastAPI
    participant Postgres

    Browser->>FastAPI: GET /chat/threads (Bearer JWT)
    FastAPI->>FastAPI: verify JWT, resolve User by email
    FastAPI->>Postgres: SELECT chat_threads WHERE user_id = ?
    FastAPI-->>Browser: thread list JSON

    Browser->>FastAPI: POST /chat/stream {threadId, messages}
    FastAPI->>FastAPI: 403 if thread owned by another user
    FastAPI-->>Browser: SSE UI message stream (stub deltas)
    FastAPI->>Postgres: INSERT user + assistant messages
    Browser->>FastAPI: GET /chat/threads/{id}/messages
    FastAPI-->>Browser: persisted history
```

---

## Backend plan

### 1. Database access layer (new)

Add [`backend/app/database/session.py`](backend/app/database/session.py):

- Async SQLAlchemy engine from `settings.database_url` (`postgresql+psycopg://…`)
- `async_sessionmaker` + FastAPI dependency `get_db_session` (yield/close pattern)
- No new runtime dependency — `psycopg` + SQLAlchemy already in [`pyproject.toml`](backend/pyproject.toml)

Add [`backend/app/database/users.py`](backend/app/database/users.py) helper (or small function in new `users_repo.py`):

- `get_or_create_user(session, email) -> User` — lookup by email, insert if missing (required before creating threads)

Add [`backend/app/database/chats.py`](backend/app/database/chats.py) (per [`docs/architecture.md`](docs/architecture.md)):

- `list_threads(session, user_id) -> list[ChatThread]` — order by `created_at DESC`
- `create_thread(session, user_id, title="New conversation") -> ChatThread`
- `get_thread(session, thread_id) -> ChatThread | None`
- `list_messages(session, thread_id) -> list[ChatMessage]` — order by `created_at ASC`
- `append_message(session, thread_id, sender, text) -> ChatMessage`
- `assert_thread_owner(thread, user_id) -> None` — raises domain error mapped to **403**

**Ownership rule:** if thread exists but `thread.user_id != db_user.id` → **403**; if thread missing → **404** (per architecture error table).

### 2. Pydantic schemas (new)

Add [`backend/app/chat/schemas.py`](backend/app/chat/schemas.py):

| Schema                | Purpose                                                                  |
| --------------------- | ------------------------------------------------------------------------ |
| `ThreadResponse`      | `{ id: int, title: str, created_at: ISO }`                               |
| `CreateThreadRequest` | `{ title?: str }`                                                        |
| `MessageResponse`     | `{ id, role, content, created_at }` — wire format for frontend           |
| `ChatStreamRequest`   | `{ threadId: int, messages: list[UIMessage] }` — AI SDK UI message shape |

Use existing DB columns as-is: `sender` = `"user" | "assistant"`, `text` = plain string. No schema migration needed for Phase 3.

### 3. Message conversion (new)

Add [`backend/app/chat/messages.py`](backend/app/chat/messages.py):

- `ui_messages_to_db(messages) -> str` — extract latest user text from AI SDK `messages` payload (last message with `role: "user"`, read `parts` where `type === "text"`)
- `db_message_to_ui(msg: ChatMessage) -> dict` — map to AI SDK initial message shape: `{ id: str(msg.id), role: sender, parts: [{ type: "text", text }] }`
- Unit-test these conversions (pure functions, no DB)

### 4. Stub streaming (new)

Add [`backend/app/chat/streaming.py`](backend/app/chat/streaming.py):

- `async def stream_stub_reply(text: str) -> AsyncIterator[str]` — emits **AI SDK UI Message Stream** (SSE) events manually in Python (no Node `streamText`):
  - Response headers: `Content-Type: text/event-stream`, `x-vercel-ai-ui-message-stream: v1`, `Cache-Control: no-cache`
  - Event sequence: `start` → `text-start` → `text-delta` (chunked) → `text-end` → `finish` → `[DONE]`
  - Stub text: e.g. `"This is a stubbed response. Document retrieval is not connected yet."`
- Keep chunks small (word or sentence splits) so the streaming indicator is visible

**Do not** wire PydanticAI or OpenAI in Phase 3 — stub only, per [`docs/todos.md`](docs/todos.md).

### 5. Turn orchestration (new)

Add [`backend/app/chat/orchestrator.py`](backend/app/chat/orchestrator.py):

- `run_stub_turn(session, db_user, thread_id, ui_messages) -> stub_text`
  1. Load thread; enforce ownership (403/404)
  2. Extract user text from incoming messages
  3. Return stub reply string (persistence happens after stream in route handler)

### 6. API routes (new)

Add [`backend/app/api/chat.py`](backend/app/api/chat.py) and register in [`backend/app/main.py`](backend/app/main.py):

| Method | Path                                 | Auth     | Behavior                                                                              |
| ------ | ------------------------------------ | -------- | ------------------------------------------------------------------------------------- |
| `GET`  | `/chat/threads`                      | required | List current user's threads                                                           |
| `POST` | `/chat/threads`                      | required | Create thread, return `ThreadResponse`                                                |
| `GET`  | `/chat/threads/{thread_id}/messages` | required | Load history as UI messages; 403/404 on bad access                                    |
| `POST` | `/chat/stream`                       | required | Validate body, enforce ownership, stream stub SSE, then persist user + assistant rows |

**Stream route flow:**

1. `get_current_user` + `get_or_create_user`
2. Validate `ChatStreamRequest`
3. Ownership check
4. Return `StreamingResponse(stream_stub_reply(...))`
5. In a `try/finally` or post-stream callback: `append_message(user)`, `append_message(assistant)`
6. Optionally update thread title from first user message if title is still `"New conversation"`

Wire auth via existing `Depends(get_current_user)` on all routes.

### 7. Backend tests (new)

Add [`backend/tests/chat/test_messages.py`](backend/tests/chat/test_messages.py) — conversion round-trips.

Add [`backend/tests/chat/test_ownership.py`](backend/tests/chat/test_ownership.py) — mock session/repo; assert 403 when `thread.user_id != caller`.

Add [`backend/tests/api/test_chat_stream.py`](backend/tests/api/test_chat_stream.py) — TestClient with mocked DB + auth; assert SSE headers, event types, and that persistence helper is called after stream.

Mark any live-DB tests `@pytest.mark.integration`.

---

## Frontend plan

### 1. Dependencies (new)

Add via pnpm (respect `.npmrc` 7-day minimum release age — pick a version published >7 days ago):

- `ai` — `DefaultChatTransport`, UI message types, stream protocol client
- `@ai-sdk/react` — `useChat`

Justify in commit: implements AI SDK streaming protocol + chat state machine; not feasible to replicate in <30 lines.

### 2. API client extensions

Extend [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) with typed methods:

```ts
listThreads(): Promise<Thread[]>
createThread(title?: string): Promise<Thread>
getThreadMessages(threadId: number): Promise<UIMessage[]>
```

Reuse existing `fetchWithAuth` from [`frontend/src/lib/http.ts`](frontend/src/lib/http.ts). Streaming stays in `useChat` transport, not `api.ts`.

Add shared types in [`frontend/src/lib/chat-types.ts`](frontend/src/lib/chat-types.ts) (`Thread`, etc.).

### 3. Routing

Update [`frontend/src/App.tsx`](frontend/src/App.tsx):

| Path                | Component                             | Notes     |
| ------------------- | ------------------------------------- | --------- |
| `/login`, `/signup` | existing                              | unchanged |
| `/`                 | redirect → `/chat`                    |           |
| `/chat`             | `ChatLayout` + empty/new thread state | protected |
| `/chat/:threadId`   | `ChatLayout` + active thread          | protected |

Add [`frontend/src/components/ProtectedRoute.tsx`](frontend/src/components/ProtectedRoute.tsx) — session check, redirect to `/login` (extract pattern from `HomePage`).

Remove or replace [`frontend/src/pages/HomePage.tsx`](frontend/src/pages/HomePage.tsx) — no longer needed as landing page.

### 4. Chat layout + components (new)

```
frontend/src/
├── pages/chat/
│   └── ChatPage.tsx          # reads :threadId param, wires useChat
├── components/chat/
│   ├── ChatLayout.tsx        # sidebar + outlet/main column
│   ├── ThreadSidebar.tsx     # thread list, "New chat" button, active highlight
│   ├── MessageList.tsx       # renders messages[] from useChat
│   ├── ChatInput.tsx         # textarea + submit; disabled while streaming
│   └── StreamingIndicator.tsx # visible when status === "streaming" or "submitted"
```

**`ChatLayout`:**

- On mount: `api.listThreads()` into local state
- "New chat" → `api.createThread()` → navigate to `/chat/{id}`
- Sidebar lists threads; click navigates

**`ChatPage` + `useChat`:**

```ts
const { messages, sendMessage, status, error } = useChat({
  id: String(threadId),
  messages: initialMessages, // loaded via api.getThreadMessages
  transport: new DefaultChatTransport({
    api: `${env.VITE_API_BASE_URL}/chat/stream`,
    headers: async () => ({
      Authorization: `Bearer ${(await getSession())?.access_token}`,
    }),
    body: { threadId: Number(threadId) },
  }),
});
```

- Load `initialMessages` on `threadId` change (before/alongside `useChat` init — use `useChat({ messages: initial })` pattern)
- After first message in a new thread, refresh sidebar thread list (title may update)

**UI:** Tailwind + existing shadcn `Button`/`Input`. Add shadcn `ScrollArea` or `Textarea` via `pnpm dlx shadcn@latest add scroll-area textarea` if needed for polish — keep scope minimal.

**Error display:** render `ApiError` / `useChat` error with friendly text; preserve `isNetworkError` distinction from http client.

### 5. Auth redirect tweak

After login/signup success, navigate to `/chat` instead of `/`.

---

## Verification checklist (manual)

1. Sign in with email
2. Land on `/chat`, click "New chat" → URL becomes `/chat/{id}`
3. Send a message → see incremental stub streaming + indicator
4. Reload page → prior user + assistant messages appear
5. Open second thread in sidebar → separate history
6. (Backend test) Access another user's `thread_id` → **403**

Also run:

- `uv run pytest -m "not integration"` (backend)
- `pnpm tsc -b && pnpm lint` (frontend)

---

## Explicitly out of scope (Phase 3)

- PydanticAI agent, retrieval, citations, grounding ([`backend/app/assistant/`](backend/app/assistant/), [`backend/app/retrieval/`](backend/app/retrieval/) — later phases)
- OpenAI calls
- Thread delete/rename, message editing
- Frontend test runner (per [`frontend/AGENTS.md`](frontend/AGENTS.md))
- Schema changes (integer IDs, `sender`/`text` columns are sufficient for stub)

---

## Suggested implementation order

Backend session + user provisioning first (unblocks all routes), then thread CRUD, then stream stub + persistence, then frontend routes/components, then end-to-end manual verify.
