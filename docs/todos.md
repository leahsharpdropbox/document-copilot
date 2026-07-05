# **Phase 1 — Backend Scaffold & Database**

> **Goal:** A running FastAPI service with a migrated Supabase schema.

---

- ☐ **Initialize backend dependencies and project layout** _(backend-setup)_

- ☐ `app/config.py`
  - Settings module
  - Fail fast on missing environment variables

- ☐ `app/main.py`
  - FastAPI app
  - CORS configuration
  - Health check endpoint (`GET /health`)

- ☐ SQLAlchemy models in `app/database/models.py`
  - `users`
  - `source_documents`
  - `document_chunks`
    - Embedding column
    - Generated `tsvector`

  - `chat_threads`
  - `chat_messages`
  - `message_citations`

---

- ☐ Alembic initialization + first migration
  - Create extension if not exists: `vector`
  - `vector(1536)` embedding column
  - Generated `tsvector` column on `document_chunks`
  - HNSW index (vector search)
  - GIN index (full-text search)
  - RLS policies (users can only see their own chats)

---

- ☐ Run migration

```bash
uv run alembic upgrade head
```

---

- ☐ `app/database/supabase.py`
  - User-scoped and service-role clients

---

- ☐ Verify

```bash
uv run uvicorn app.main:app --reload
```

Health check returns **HTTP 200**.

## Phase 2 — Auth (full stack)

Goal: analysts can sign in with email; backend rejects unauthenticated requests.

### Backend

- [ ] `app/auth/dependencies.py` — verify `Authorization: Bearer <supabase_jwt>`, expose `get_current_user`
- [ ] Reject missing/expired tokens with `401` before any chat or retrieval work

### Frontend

- [ ] Scaffold Vite + React + TypeScript + Tailwind + shadcn (**frontend-setup**)(guides/frontend-setup.md)
- [ ] `src/lib/env.ts` — validate `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
- [ ] `src/lib/supabase.ts` — browser Supabase client
- [ ] `src/lib/http.ts` + `src/lib/api.ts` — fetch wrapper with automatic bearer token
- [ ] Sign-in / sign-up pages (email only, no SSO)
- [ ] Protected routes — redirect unauthenticated users to login
- [ ] Verify: sign up, sign in, token reaches backend on a test authenticated endpoint

# Phase 3 — Chat shell (vertical slice, stubbed)

Goal: end-to-end chat UI streaming from FastAPI, no real retrieval yet.

## Backend

- [ ] Chat thread CRUD: list threads, create thread, load message history
- [ ] `POST /chat/stream` — accepts AI SDK message format, streams a stubbed assistant reply
- [ ] Persist user + assistant messages to `chat_messages` after stream completes
- [ ] `403` when user accesses another user's thread

## Frontend

- [ ] React Router: login, chat list, chat thread routes
- [ ] AI SDK chat primitives pointed at `POST /chat/stream` with Supabase bearer token
- [ ] Thread sidebar (past conversations)
- [ ] Basic message list + input + streaming indicator
- [ ] Verify: create thread, send message, see streamed stub response, reload and see history

# Phase 4 — Ingestion pipeline

Goal: SEC filings in the corpus are parsed, chunked, embedded, and stored in Supabase.

- [ ] `ingest/` scripts (or CLI entrypoint) for one-off corpus loading
- [ ] HTML → normalized Markdown extraction (preserve page/section metadata)
- [ ] Chunking strategy (size + overlap; store chunk index, page, section, ticker, filing type, year)
- [ ] Write `source_documents` rows with filing metadata from `manifest.json`
- [ ] Write `document_chunks` rows with text + metadata
- [ ] OpenAI embedding generation → store `vector(1536)` per chunk
- [ ] Generated `tsvector` populated for full-text search
- [ ] Idempotent re-run (skip already-ingested documents)
- [ ] Unit tests: chunking logic, metadata extraction
- [ ] Run ingestion on full sample corpus (25 filings × 5 companies)
- [ ] Verify: chunks exist in Supabase; spot-check a known passage (e.g. Apple revenue mix table)
