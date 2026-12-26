from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Protocol
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database.models.document_chunks import DocumentChunk
from app.database.models.source_documents import SourceDocument


class ChunkInsert(Protocol):
    chunk_index: int
    content: str
    token_count: int
    metadata: dict


@dataclass(frozen=True, slots=True)
class FilingManifestEntry:
    ticker: str
    cik: str
    form: str
    filing_date: date
    report_date: date
    accession_number: str
    primary_document: str
    source_url: str
    markdown_path: Path


@dataclass(frozen=True, slots=True)
class UpsertResult:
    accession_number: str
    action: str
    source_document_id: str


def load_manifest_filings(manifest_path: Path, markdown_root: Path) -> list[FilingManifestEntry]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    filings = manifest.get("filings", [])
    if not filings:
        raise ValueError(f"No filings listed in {manifest_path}")

    entries: list[FilingManifestEntry] = []
    for item in filings:
        markdown_relative = item.get("local_path")
        if not markdown_relative:
            raise ValueError(f"Filing entry missing local_path: {item!r}")
        entries.append(
            FilingManifestEntry(
                ticker=item["ticker"],
                cik=item["cik"],
                form=item["form"],
                filing_date=date.fromisoformat(item["filing_date"]),
                report_date=date.fromisoformat(item["report_date"]),
                accession_number=item["accession_number"],
                primary_document=item["primary_document"],
                source_url=item["source_url"],
                markdown_path=markdown_root / markdown_relative,
            )
        )
    return entries


def upsert_source_document(
    session: Session,
    entry: FilingManifestEntry,
    markdown_content: str,
    *,
    skip_existing: bool,
) -> UpsertResult:
    existing = session.scalar(
        select(SourceDocument).where(
            SourceDocument.accession_number == entry.accession_number
        )
    )
    if existing is not None:
        if skip_existing:
            return UpsertResult(
                accession_number=entry.accession_number,
                action="skipped",
                source_document_id=str(existing.id),
            )
        existing.ticker = entry.ticker
        existing.cik = entry.cik
        existing.form = entry.form
        existing.filing_date = entry.filing_date
        existing.report_date = entry.report_date
        existing.primary_document = entry.primary_document
        existing.source_url = entry.source_url
        existing.markdown_content = markdown_content
        existing.updated_at = datetime.now(UTC)
        session.flush()
        return UpsertResult(
            accession_number=entry.accession_number,
            action="updated",
            source_document_id=str(existing.id),
        )

    document = SourceDocument(
        ticker=entry.ticker,
        cik=entry.cik,
        form=entry.form,
        filing_date=entry.filing_date,
        report_date=entry.report_date,
        accession_number=entry.accession_number,
        primary_document=entry.primary_document,
        source_url=entry.source_url,
        markdown_content=markdown_content,
    )
    session.add(document)
    session.flush()
    return UpsertResult(
        accession_number=entry.accession_number,
        action="inserted",
        source_document_id=str(document.id),
    )


def ingest_manifest_to_source_documents(
    manifest_path: Path,
    markdown_root: Path,
    session: Session,
    *,
    skip_existing: bool,
) -> list[UpsertResult]:
    results: list[UpsertResult] = []
    for entry in load_manifest_filings(manifest_path, markdown_root):
        if not entry.markdown_path.is_file():
            raise FileNotFoundError(f"Missing markdown file: {entry.markdown_path}")
        markdown_content = entry.markdown_path.read_text(encoding="utf-8")
        results.append(
            upsert_source_document(
                session,
                entry,
                markdown_content,
                skip_existing=skip_existing,
            )
        )
    return results


def get_source_document_by_accession(
    session: Session,
    accession_number: str,
) -> SourceDocument | None:
    return session.scalar(
        select(SourceDocument).where(SourceDocument.accession_number == accession_number)
    )


def source_document_has_chunks(session: Session, source_document_id: UUID) -> bool:
    existing = session.scalar(
        select(DocumentChunk.id)
        .where(DocumentChunk.source_document_id == source_document_id)
        .limit(1)
    )
    return existing is not None


def replace_document_chunks(
    session: Session,
    source_document_id: UUID,
    chunks: list[ChunkInsert],
    embeddings: list[list[float]],
) -> int:
    if len(chunks) != len(embeddings):
        raise ValueError("Chunk count must match embedding count")

    session.execute(
        delete(DocumentChunk).where(DocumentChunk.source_document_id == source_document_id)
    )
    for chunk, embedding in zip(chunks, embeddings, strict=True):
        session.add(
            DocumentChunk(
                source_document_id=source_document_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                token_count=chunk.token_count,
                embedding=embedding,
                chunk_metadata=chunk.metadata,
            )
        )
    session.flush()
    return len(chunks)