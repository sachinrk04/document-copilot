"""Chunk markdown filings, embed them, and write document_chunks."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from sqlalchemy import select

from app.config import settings
from app.database.documents import (
    get_source_document_by_accession,
    load_manifest_filings,
    replace_document_chunks,
    source_document_has_chunks,
)
from app.database.models.document_chunks import DocumentChunk
from app.database.session import SessionLocal
from ingest.chunking import chunk_markdown_filing
from ingest.embeddings import embed_texts

# Params: edit these, then run `uv run python ingest/chunk_and_embed.py` from backend/
REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"
CHUNK_MAX_TOKENS = 512
SKIP_EXISTING = True
LIMIT_FILINGS = 1
LIMIT_CHUNKS = 1


def main() -> None:
    if not MANIFEST_PATH.is_file():
        raise SystemExit(
            f"Missing {MANIFEST_PATH}. Run `uv run data/convert_to_markdown.py` first."
        )

    filings = load_manifest_filings(MANIFEST_PATH, MARKDOWN_DIR)
    if LIMIT_FILINGS is not None:
        filings = filings[:LIMIT_FILINGS]

    counts: Counter[str] = Counter()
    with SessionLocal() as session:
        for entry in filings:
            if not entry.markdown_path.is_file():
                raise FileNotFoundError(f"Missing markdown file: {entry.markdown_path}")

            document = get_source_document_by_accession(session, entry.accession_number)
            if document is None:
                raise SystemExit(
                    f"Missing source_documents row for {entry.accession_number}. "
                    "Run `uv run python ingest/load_source_documents.py` first."
                )

            if SKIP_EXISTING and source_document_has_chunks(session, document.id):
                counts["skipped"] += 1
                print(f"Skipping existing chunks for {entry.ticker} {entry.accession_number}")
                continue

            markdown = entry.markdown_path.read_text(encoding="utf-8")
            chunks = chunk_markdown_filing(
                markdown,
                ticker=entry.ticker,
                form=entry.form,
                filing_date=entry.filing_date,
                report_date=entry.report_date,
                accession_number=entry.accession_number,
                embedding_model=settings.openai_embedding_model,
                max_tokens=CHUNK_MAX_TOKENS,
            )
            if LIMIT_CHUNKS is not None:
                chunks = chunks[:LIMIT_CHUNKS]
            if not chunks:
                raise RuntimeError(f"No chunks produced for {entry.accession_number}")

            print(
                f"Embedding {len(chunks)} chunk(s) for {entry.ticker} "
                f"{entry.accession_number}..."
            )
            embeddings = embed_texts([chunk.content for chunk in chunks])
            replace_document_chunks(session, document.id, chunks, embeddings)
            session.commit()
            counts["inserted"] += 1

            stored = session.scalar(
                select(DocumentChunk)
                .where(DocumentChunk.source_document_id == document.id)
                .order_by(DocumentChunk.chunk_index)
            )
            if stored is None:
                raise RuntimeError("Chunk insert succeeded but read-back returned no row")
            embedding_dims = len(stored.embedding or [])
            print(
                f"Stored chunk_index={stored.chunk_index} tokens={stored.token_count} "
                f"dims={embedding_dims} search_vector={'yes' if stored.search_vector is not None else 'no'} "
                f"section={stored.chunk_metadata.get('section')!r} "
                f"page={stored.chunk_metadata.get('page')!r}"
            )

    print(
        f"Chunk ingest complete "
        f"(inserted={counts['inserted']}, skipped={counts['skipped']})"
    )


if __name__ == "__main__":
    main()
