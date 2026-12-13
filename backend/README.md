# Backend (FastAPI)

Python API for Document Copilot. Deeper setup notes: [../docs/guides/backend-setup.md](../docs/guides/backend-setup.md).

## First time

```bash
cd backend
cp .env.example .env   # fill in Supabase, DATABASE_URL, OpenAI
uv sync
```

## Run (dev)

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Health check: `GET http://localhost:8000/health`

## Migrations

When SQLAlchemy models change, use the **direct** Supabase database URL in `DATABASE_URL` (not the transaction pooler). URL-encode special characters in the password (e.g. `@` → `%40`).

```bash
cd backend
uv run alembic revision --autogenerate -m "describe change"
# review the migration file
uv run alembic upgrade head # It is use for migration
```

Initial schema lives in `alembic/versions/5060cbed3df0_initial_schema.py` (extension, tables, HNSW/GIN indexes, RLS). Run `upgrade head` only when you are ready to apply it to Supabase.

## Tests & lint

```bash
cd backend
uv run pytest -m "not integration"
uv run ruff check .
```

## Config

Env vars are loaded via `app.config.settings` (`backend/.env`). Do not call `os.getenv` in application code.