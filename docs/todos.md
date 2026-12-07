# Document Copilot — implementation checklist

Work top to bottom. Later phases assume earlier ones are done.

**Build order (short answer):** Do **platform + backend schema/auth/API first**, scaffold the **frontend in parallel** once env vars exist, then ship a **thin vertical slice** (login → thread → stub stream → chat UI) before ingestion and RAG. The corpus and retrieval layer come next; the typed LLM agent and citation enforcement sit on top; polish and Railway deploy last.

| Phase | Goal | Satisfies (brief) |
| ----- | ---- | ----------------- |
| 0–1 | Accounts, repo, Supabase | Hosting constraint, Driftwood login |
| 2–4 | Schema, auth, API shell | “Logged in”, “own past conversations” |
| 5–6 | Vertical slice chat | Browser tool analysts can click through |
| 7–9 | Corpus + hybrid retrieval | Questions over 10-K sample corpus |
| 10–12 | Grounded answers + citations | Trust: cite, show passage, refuse hallucination |
| 13–14 | UX polish + deploy | Pilot on small cloud footprint |
| 15 | Pilot gate | Definition of done (5 analysts, 3 hrs/week) |

References: [architecture.md](architecture.md) · [client-brief.md](client-brief.md) · [supabase-setup](guides/supabase-setup.md) · [backend-setup](guides/backend-setup.md) · [frontend-setup](guides/frontend-setup.md)

---

## Phase 0 — Prerequisites

- [ ] Install Python 3.12+, uv, Node 20+, pnpm (see [README](../README.md))
- [ ] OpenAI API key ready (needed from Phase 7 onward)
- [ ] Clone/repo conventions read: root [AGENTS.md](../AGENTS.md), [backend/AGENTS.md](../backend/AGENTS.md), [frontend/AGENTS.md](../frontend/AGENTS.md)

---

## Phase 1 — Supabase (blocks everything else)

- [ ] Create Supabase project ([supabase-setup](guides/supabase-setup.md))
- [ ] Save project URL, anon key, service role key, **direct** DB URL (not pooler)
- [ ] Configure email auth only; dev-friendly confirm-email setting documented for local
- [ ] Do **not** hand-create app tables in the dashboard — schema is Alembic-owned

---

## Phase 2 — Backend foundation

- [ ] Init FastAPI app per [backend-setup](guides/backend-setup.md) (`uv sync`, deps, `app/main.py`, health route)
- [ ] `app/config.py` — single settings source; fail fast on missing required env
- [ ] Copy `backend/.env.example` → `.env` with Supabase + OpenAI + `DATABASE_URL` + `ALLOWED_ORIGINS`
- [ ] Structured logging (`structlog`), CORS for local Vite origin
- [ ] `app/database/supabase.py` — service-role client factory (backend only)

---

## Phase 3 — Schema (Alembic)

- [ ] Init Alembic; wire `env.py` to SQLAlchemy metadata + `DATABASE_URL`
- [ ] SQLAlchemy models: `profiles`, `chat_threads`, `chat_messages`, `message_citations`, `source_documents`, `document_chunks`
- [ ] Initial migration with explicit SQL where autogenerate is weak:
  - [ ] `vector` extension
  - [ ] `embedding vector(1536)` (or match chosen model dims)
  - [ ] generated `tsvector` + GIN on chunks
  - [ ] HNSW index on embeddings
  - [ ] RLS policies scoped to `auth.uid()` / owner `user_id`
- [ ] `uv run alembic upgrade head` against linked Supabase
- [ ] `profiles` row creation on first login (trigger or backend upsert — pick one, document it)

---

## Phase 4 — Auth (backend + frontend shell)

**Backend**

- [ ] `app/auth/dependencies.py` — verify `Authorization: Bearer` via Supabase Auth; `get_current_user`
- [ ] Reject unauthenticated requests before retrieval/LLM on all protected routes

**Frontend**

- [ ] Init Vite + React + TS per [frontend-setup](guides/frontend-setup.md) (Router, Tailwind, shadcn)
- [ ] `src/lib/env.ts`, `src/lib/supabase.ts`
- [ ] Sign-in / sign-up pages (email only)
- [ ] Protected app layout; session persisted via `@supabase/supabase-js`
- [ ] Copy `frontend/.env.example` → `.env.local`

**Checkpoint:** Analyst can sign in in the browser; backend `GET /health` works; token verification works on a test protected route.

---

## Phase 5 — Chat persistence API (no LLM yet)

- [ ] `app/database/chats.py` — create/list threads, list messages, user-scoped reads/writes
- [ ] REST routes: create thread, list threads, get thread + messages (names per your API design)
- [ ] `src/lib/http.ts` + `src/lib/api.ts` — bearer injection, typed errors, timeouts
- [ ] Frontend: thread list + select thread; load message history from FastAPI

**Checkpoint:** Logged-in user sees empty thread list, creates a thread, sees it after refresh.

---

## Phase 6 — Vertical slice: streaming stub + chat UI

**Backend**

- [ ] `POST /chat/stream` — accepts AI SDK-shaped body (`threadId`, `messages`)
- [ ] `app/chat/streaming.py` — emit AI SDK–compatible stream events
- [ ] Stub assistant: fixed text or echo — **no OpenAI** yet
- [ ] Persist user + assistant messages after stream completes

**Frontend**

- [ ] `useChat` + `DefaultChatTransport` → `${VITE_API_BASE_URL}/chat/stream` with Supabase headers
- [ ] Basic message list + input; streaming status and errors

**Checkpoint:** End-to-end chat in browser with fake assistant; messages survive reload.

---

## Phase 7 — Corpus download & ingestion

- [ ] Run `uv run data/download.py` with valid SEC `USER_AGENT`; sample manifest under `data/downloads/`
- [ ] Ingestion CLI or job module: parse filings → normalized Markdown → `source_documents`
- [ ] Chunking policy (size, overlap, metadata: ticker, filing type, date, section/page hints)
- [ ] Embed chunks (OpenAI) → `document_chunks.embedding`
- [ ] Populate `search_vector` / FTS fields per migration design
- [ ] Idempotent re-run (don’t duplicate documents/chunks on second ingest)

**Checkpoint:** DB has embedded chunks for the pilot tickers (AAPL, MSFT, NVDA, AMZN, GOOGL); spot-check one chunk in SQL.

---

## Phase 8 — Retrieval (no LLM)

- [ ] `retrieval/queries.py` — pgvector top-k + Postgres FTS top-k
- [ ] `retrieval/fusion.py` — Reciprocal Rank Fusion in Python
- [ ] `retrieval/retriever.py` — query → ranked `SourcePassage` list (+ optional neighbor chunks)
- [ ] Unit tests with fixed embeddings or mocked DB rows

**Checkpoint:** Given a test query, retriever returns sensible passages for a known filing phrase.

---

## Phase 9 — Wire retrieval into chat turn (optional pre-agent)

- [ ] Orchestrator retrieves passages before generation (even if answer is still stub/template)
- [ ] Log or return retrieved passage IDs in dev for debugging

---

## Phase 10 — PydanticAI grounded assistant

- [ ] `assistant/deps.py`, `outputs.py` (`GroundedAnswer`, `Citation`, `SourcePassage`)
- [ ] `assistant/agent.py` + `instructions.md` (product contract from [architecture.md](architecture.md))
- [ ] Bounded tools: e.g. `search_filings`, `read_chunk`, `read_surrounding_chunks` — no free-form SQL
- [ ] `chat/orchestrator.py` — one turn: retrieve → agent → stream → persist
- [ ] Replace stub stream with real token deltas + citation parts in stream

**Checkpoint:** Real answers from corpus for a simple single-filing question (manual test).

---

## Phase 11 — Grounding & citation enforcement

- [ ] `grounding/validator.py` — citations ⊆ retrieved passages; fail closed on violation
- [ ] `message_citations` persisted with assistant messages
- [ ] Stream + API errors for grounding failures (no polished uncited answer)
- [ ] Backend tests: retrieval fixtures, citation mapping, refusal when evidence missing

**Brief alignment:** “Never invent facts”, “always cite”, controlled refusal (e.g. Q10-style margin inference).

---

## Phase 12 — Citation UX (frontend)

- [ ] Render inline citation markers on assistant messages
- [ ] Source panel: company, filing, date, page/section, excerpt
- [ ] Empty states (no threads, no corpus match)
- [ ] Friendly errors: 401, 403, network/CORS vs API errors

**Checkpoint:** Analyst can verify a claim against the shown excerpt without leaving the app.

---

## Phase 13 — Production hardening

- [ ] Rate limiting / payload limits on chat endpoint (reasonable defaults)
- [ ] Confirm email policy for production auth
- [ ] README “Running locally” filled in (both services + env tables)
- [ ] Smoke test all [client brief example questions](client-brief.md) — note gaps in corpus vs product

---

## Phase 14 — Railway deploy

- [ ] Backend service: Uvicorn, env vars, `ALLOWED_ORIGINS` = frontend URL
- [ ] Frontend service: Vite build, `VITE_*` pointing at production API + Supabase
- [ ] Run Alembic against production DB once per release (document process)
- [ ] Post-deploy: sign-in, new thread, streamed answer with citation on production

---

## Phase 15 — Pilot definition of done

From [client-brief.md](client-brief.md):

- [ ] Recruit 5 senior analysts for one-week pilot
- [ ] Each can ask plain-English questions over curated 10-K sample
- [ ] Answers cite filing + page; passages inspectable
- [ ] No investment advice / stock picks in product behavior
- [ ] Success metric: **≥ 3 hours saved per analyst per week** → firm-wide rollout

---

## Suggested weekly focus (solo dev)

| Week | Focus |
| ---- | ----- |
| 1 | Phases 0–4 (Supabase, backend shell, schema, auth, frontend login) |
| 2 | Phases 5–6 (threads + streaming vertical slice) |
| 3 | Phase 7 (ingest pilot corpus) |
| 4 | Phases 8–11 (retrieval, agent, grounding) |
| 5 | Phases 12–14 (citation UI, hardening, deploy) |
| 6 | Phase 15 (pilot + iterate on failed example questions) |

You can overlap **frontend shell (Phase 4)** with **backend schema (Phase 3)** after Supabase exists; do not build chat UI beyond stubs until **Phase 5–6** APIs exist.