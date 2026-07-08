# **Phase 1 — Backend Scaffold & Database**



> **Goal:** A running FastAPI service with a migrated Supabase schema.



---



- ☑ **Initialize backend dependencies and project layout** _(backend-setup)_



- ☑ `app/config.py`

  - Settings module

  - Fail fast on missing environment variables



- ☑ `app/main.py`

  - FastAPI app

  - CORS configuration

  - Health check endpoint (`GET /health`)



- ☑ SQLAlchemy models in `app/database/models.py`

  - `users`

  - `source_documents`

  - `document_chunks`

    - Embedding column

    - Generated `tsvector`



  - `chat_threads`

  - `chat_messages`

  - `message_citations`



---



- ☑ Alembic initialization + first migration

  - Create extension if not exists: `vector`

  - `vector(1536)` embedding column

  - Generated `tsvector` column on `document_chunks`

  - HNSW index (vector search)

  - GIN index (full-text search)

  - RLS policies (users can only see their own chats)



---



- ☑ Run migration



```bash

uv run alembic upgrade head

```



---



- ☑ `app/database/supabase.py`

  - User-scoped and service-role clients



---



- ☑ Verify



```bash

uv run uvicorn app.main:app --reload

```



Health check returns **HTTP 200**.



## Phase 2 — Auth (full stack)



Goal: analysts can sign in with email; backend rejects unauthenticated requests.



### Backend



- [x] `app/auth/` — verify `Authorization: Bearer <supabase_jwt>`, expose `get_current_user` (`app/auth/__init__.py`)

- [x] Reject missing/expired tokens with `401` before any chat or retrieval work



### Frontend



- [x] Scaffold Vite + React + TypeScript + Tailwind + shadcn (**frontend-setup**)(guides/frontend-setup.md)

- [x] `src/lib/env.ts` — validate `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`

- [x] `src/lib/supabase.ts` — browser Supabase client

- [x] `src/lib/http.ts` + `src/lib/api.ts` — fetch wrapper with automatic bearer token

- [x] Sign-in / sign-up pages (email only, no SSO)

- [x] Protected routes — redirect unauthenticated users to login

- [x] Verify: sign up, sign in, token reaches backend on a test authenticated endpoint (`GET /me`, `tests/test_auth_dependencies.py`)



# Phase 3 — Chat shell (vertical slice, stubbed)



Goal: end-to-end chat UI streaming from FastAPI, no real retrieval yet.



## Backend



- [x] Chat thread CRUD: list threads, create thread, load message history

- [x] `POST /chat/stream` — accepts AI SDK message format, streams a stubbed assistant reply

- [x] Persist user + assistant messages to `chat_messages` after stream completes

- [x] `403` when user accesses another user's thread



## Frontend



- [x] React Router: login, chat list, chat thread routes

- [x] AI SDK chat primitives pointed at `POST /chat/stream` with Supabase bearer token

- [x] Thread sidebar (past conversations)

- [x] Basic message list + input + streaming indicator

- [x] Verify: create thread, send message, see streamed stub response, reload and see history (`tests/api/test_chat_stream.py`)



# Phase 4 — Ingestion pipeline



Goal: SEC filings in the corpus are parsed, chunked, embedded, and stored in Supabase.



- [x] `ingest/` scripts (or CLI entrypoint) for one-off corpus loading

- [x] HTML → normalized Markdown extraction (preserve page/section metadata)

- [x] Chunking strategy (size + overlap; store chunk index, page, section, ticker, filing type, year)

- [x] Write `source_documents` rows with filing metadata from `manifest.json`

- [x] Write `document_chunks` rows with text + metadata

- [ ] Gemini embedding generation → store `vector(1536)` per chunk (370/14,464; free tier 1,000 req/day — re-run `--embed-only`)

- [x] Generated `tsvector` populated for full-text search

- [x] Idempotent re-run (skip already-ingested documents; `--embed-only`, `--rechunk`)

- [x] Unit tests: chunking logic (+ Gemini embed wiring)

- [x] Run ingestion on full sample corpus (25 filings × 5 companies)

- [x] Verify: chunks exist in Supabase (14,464 rows)

- [ ] Spot-check a known passage (e.g. Apple revenue mix table)


## Phase 5 – Retrieval

Goal: a user question returns ranked, relevant source passages.

- [ ] `retrieval/queries.py` — pgvector semantic search over `document_chunks`
- [ ] `retrieval/queries.py` — Postgres full-text search over `search_vector`
- [ ] `retrieval/fusion.py` — Reciprocal Rank Fusion in Python
- [ ] `retrieval/retriever.py` — query → fused ranked passages + neighbor chunks
- [ ] Unit tests: fusion ranking, query assembly (mock DB)
- [ ] Integration test (optional, `@pytest.mark.integration`): real query against ingested corpus
- [ ] Verify: test queries from [`client-brief`](client-brief.md) return relevant chunks (manual or scripted)

---