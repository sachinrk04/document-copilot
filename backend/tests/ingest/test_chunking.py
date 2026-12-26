from datetime import date

from ingest.chunking import (
    EMBEDDING_MAX_TOKENS,
    chunk_markdown_filing,
    extract_page_markers,
    page_at_offset,
    strip_normalized_tables,
)

SAMPLE_MARKDOWN = """
# Item 1. Business

Apple Inc. | 2021 Form 10-K | 1

The Company designs smartphones.

Apple Inc. | 2021 Form 10-K | 2

## Products and Services Performance

The following table shows net sales by category for 2021, 2020 and 2019 (dollars in millions):

| iPhone | 191,973 | 137,781 | 142,381 |
| Total net sales | 365,817 | 274,515 | 260,174 |

# Normalized Tables

## Table 1

| iPhone | 191,973 |
"""


def test_strip_normalized_tables() -> None:
    body = strip_normalized_tables(SAMPLE_MARKDOWN)
    assert "# Normalized Tables" not in body
    assert "191,973" in body
    assert body.strip().endswith("| Total net sales | 365,817 | 274,515 | 260,174 |")


def test_extract_page_markers_from_apple_and_standalone_lines() -> None:
    markdown = "Apple Inc. | 2021 Form 10-K | 20\n\n23\n\n[Table of Contents](#toc)\n"
    markers = extract_page_markers(markdown)
    pages = [page for _, page in markers]
    assert 20 in pages
    assert 23 in pages
    apple_offset = markdown.index("Form 10-K | 20")
    assert page_at_offset(markers, apple_offset) == 20
    assert page_at_offset(markers, markdown.index("23")) == 23


def test_chunk_markdown_filing_respects_token_cap_and_metadata() -> None:
    chunks = chunk_markdown_filing(
        SAMPLE_MARKDOWN,
        ticker="AAPL",
        form="10-K",
        filing_date=date(2021, 10, 29),
        report_date=date(2021, 9, 25),
        accession_number="0000320193-21-000105",
        embedding_model="text-embedding-3-small",
        max_tokens=512,
    )
    assert chunks
    joined = "\n".join(chunk.content for chunk in chunks)
    assert "191,973" in joined
    assert "# Normalized Tables" not in joined
    for chunk in chunks:
        assert chunk.token_count <= 512
        assert chunk.token_count <= EMBEDDING_MAX_TOKENS
        assert chunk.metadata["ticker"] == "AAPL"
        assert chunk.metadata["year"] == 2021
        assert chunk.metadata["chunker"] == "hybrid"
        assert chunk.metadata["company"] == "Apple Inc."
        assert chunk.metadata["hierarchical_chunk_count"] >= 1
    pages = {chunk.metadata["page"] for chunk in chunks}
    assert 1 in pages or 2 in pages
    assert all(chunk.content.strip() for chunk in chunks)
    revenue_chunks = [chunk for chunk in chunks if "191,973" in chunk.content]
    assert revenue_chunks
    assert revenue_chunks[0].metadata["page"] == 2
