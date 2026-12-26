"""Chunk Docling Markdown filings with HierarchicalChunker and HybridChunker."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

import tiktoken
from docling.chunking import HierarchicalChunker, HybridChunker
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker.doc_chunk import DocChunk
from docling_core.transforms.chunker.hierarchical_chunker import (
    ChunkingDocSerializer,
    ChunkingSerializerProvider,
)
from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
from docling_core.transforms.serializer.markdown import (
    MarkdownParams,
    MarkdownTableSerializer,
)
from docling_core.types.doc.base import ImageRefMode
from docling_core.types.doc.document import DoclingDocument

EMBEDDING_MAX_TOKENS = 8191
COMPANY_BY_TICKER = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
    "AMZN": "Amazon.com, Inc.",
    "GOOGL": "Alphabet Inc.",
}

_NORMALIZED_TABLES_MARKER = "\n# Normalized Tables\n"
_APPLE_PAGE_RE = re.compile(r"Form 10-K \| (\d+)\s*$", re.MULTILINE)
_STANDALONE_PAGE_RE = re.compile(r"^\s*(\d{1,3})\.?\s*$", re.MULTILINE)
_WHITESPACE_RE = re.compile(r"\s+")
_TABLE_SYNTAX_RE = re.compile(r"[|:\-]+")
_HAS_CONTENT_RE = re.compile(r"[A-Za-z0-9]")


@dataclass(frozen=True, slots=True)
class FilingChunk:
    chunk_index: int
    content: str
    token_count: int
    metadata: dict


class MarkdownTableSerializerProvider(ChunkingSerializerProvider):
    def get_serializer(self, doc: DoclingDocument) -> ChunkingDocSerializer:
        return ChunkingDocSerializer(
            doc=doc,
            table_serializer=MarkdownTableSerializer(),
            params=MarkdownParams(
                compact_tables=True,
                image_mode=ImageRefMode.PLACEHOLDER,
                image_placeholder="",
                escape_underscores=False,
                escape_html=False,
            ),
        )


def strip_normalized_tables(markdown: str) -> str:
    if markdown.startswith("# Normalized Tables\n"):
        return ""
    if _NORMALIZED_TABLES_MARKER in markdown:
        return markdown.split(_NORMALIZED_TABLES_MARKER, 1)[0]
    return markdown


def build_openai_tokenizer(model: str, max_tokens: int) -> OpenAITokenizer:
    return OpenAITokenizer(
        tokenizer=tiktoken.encoding_for_model(model),
        max_tokens=max_tokens,
    )


def convert_markdown_to_docling(markdown: str) -> DoclingDocument:
    converter = DocumentConverter()
    result = converter.convert_string(markdown, format=InputFormat.MD, name="filing.md")
    return result.document


def extract_page_markers(markdown: str) -> list[tuple[int, int]]:
    markers: dict[int, int] = {}
    for match in _APPLE_PAGE_RE.finditer(markdown):
        markers[match.start()] = int(match.group(1))
    for match in _STANDALONE_PAGE_RE.finditer(markdown):
        markers.setdefault(match.start(), int(match.group(1)))
    return sorted(markers.items())


def page_at_offset(markers: list[tuple[int, int]], offset: int) -> int | None:
    page = None
    for start, marker_page in markers:
        if start <= offset:
            page = marker_page
        else:
            break
    return page


def locate_chunk_offset(markdown: str, chunk_text: str, cursor: int) -> int:
    snippet = _search_snippet(chunk_text)
    if not snippet:
        return cursor
    found = markdown.find(snippet, cursor)
    if found >= 0:
        return found
    found = markdown.find(snippet)
    return found if found >= 0 else cursor


def chunk_markdown_filing(
    markdown: str,
    *,
    ticker: str,
    form: str,
    filing_date: date,
    report_date: date,
    accession_number: str,
    embedding_model: str,
    max_tokens: int,
) -> list[FilingChunk]:
    body = strip_normalized_tables(markdown)
    document = convert_markdown_to_docling(body)
    serializer_provider = MarkdownTableSerializerProvider()
    hierarchical_chunker = HierarchicalChunker(serializer_provider=serializer_provider)
    hierarchical_count = sum(1 for _ in hierarchical_chunker.chunk(dl_doc=document))

    tokenizer = build_openai_tokenizer(embedding_model, max_tokens)
    hybrid_chunker = HybridChunker(
        tokenizer=tokenizer,
        merge_peers=True,
        repeat_table_header=True,
        serializer_provider=serializer_provider,
    )

    markers = extract_page_markers(body)
    cursor = 0
    chunks: list[FilingChunk] = []
    for index, raw_chunk in enumerate(hybrid_chunker.chunk(dl_doc=document)):
        if not isinstance(raw_chunk, DocChunk):
            raise TypeError(f"Expected DocChunk, got {type(raw_chunk)!r}")
        content = hybrid_chunker.contextualize(chunk=raw_chunk).strip()
        if not content or not _HAS_CONTENT_RE.search(content):
            continue
        token_count = tokenizer.count_tokens(content)
        if token_count > EMBEDDING_MAX_TOKENS:
            raise ValueError(
                f"Chunk {index} has {token_count} tokens, "
                f"above {embedding_model} limit {EMBEDDING_MAX_TOKENS}"
            )
        if token_count > max_tokens:
            raise ValueError(
                f"Chunk {index} has {token_count} tokens, above chunk cap {max_tokens}"
            )

        offset = locate_chunk_offset(body, raw_chunk.text, cursor)
        cursor = max(cursor, offset)
        headings = list(raw_chunk.meta.headings or [])
        chunks.append(
            FilingChunk(
                chunk_index=len(chunks),
                content=content,
                token_count=token_count,
                metadata={
                    "ticker": ticker,
                    "company": COMPANY_BY_TICKER.get(ticker),
                    "filing_type": form,
                    "filing_date": filing_date.isoformat(),
                    "year": report_date.year,
                    "accession_number": accession_number,
                    "page": page_at_offset(markers, offset),
                    "section": headings[-1] if headings else None,
                    "headings": headings,
                    "chunker": "hybrid",
                    "hierarchical_chunk_count": hierarchical_count,
                },
            )
        )
    return chunks


def _search_snippet(text: str) -> str:
    cleaned = _TABLE_SYNTAX_RE.sub(" ", text)
    collapsed = _WHITESPACE_RE.sub(" ", cleaned).strip()
    if len(collapsed) < 24:
        return collapsed
    return collapsed[:80]
