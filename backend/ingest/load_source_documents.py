"""Load converted markdown filings from data/markdown into source_documents."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from app.database.documents import ingest_manifest_to_source_documents
from app.database.session import SessionLocal

# Params: edit these, then run `uv run python ingest/load_source_documents.py` from backend/
REPO_ROOT = Path(__file__).resolve().parents[2]
MARKDOWN_DIR = REPO_ROOT / "data" / "markdown"
MANIFEST_PATH = MARKDOWN_DIR / "manifest.json"
SKIP_EXISTING = True


def main() -> None:
    if not MANIFEST_PATH.is_file():
        raise SystemExit(
            f"Missing {MANIFEST_PATH}. Run `uv run data/convert_to_markdown.py` first."
        )

    with SessionLocal() as session:
        results = ingest_manifest_to_source_documents(
            MANIFEST_PATH,
            MARKDOWN_DIR,
            session,
            skip_existing=SKIP_EXISTING,
        )
        session.commit()

    counts = Counter(result.action for result in results)
    print(
        f"Ingested {len(results)} filing(s) into source_documents "
        f"(inserted={counts['inserted']}, updated={counts['updated']}, "
        f"skipped={counts['skipped']})"
    )


if __name__ == "__main__":
    main()