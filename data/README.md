# Data

Local data artifacts for development live here.

- `downloads/` holds raw source files fetched from SEC EDGAR, grouped by year.
- `markdown/` holds Docling exports of those filings (same year layout + `manifest.json`).
- Downloaded and converted payloads are gitignored because the corpus can get large.
- Fetch a sample corpus with `uv run data/download.py`
- Convert HTML filings to Markdown with `uv run data/convert_to_markdown.py` (Docling + normalized SEC tables; skips existing `.md` by default).
- Load Markdown into Supabase `source_documents` from `backend/`: `uv run python ingest/load_source_documents.py`
- Chunk, embed, and store `document_chunks` from `backend/`: `uv run python ingest/chunk_and_embed.py` (defaults to a 1-filing / 1-chunk smoke test; set `LIMIT_FILINGS` and `LIMIT_CHUNKS` to `None` for the full corpus)
