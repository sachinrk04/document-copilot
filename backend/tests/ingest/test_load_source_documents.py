import json
from datetime import date
from pathlib import Path

from app.database.documents import FilingManifestEntry, load_manifest_filings


def test_load_manifest_filings(tmp_path: Path) -> None:
    markdown_root = tmp_path / "markdown"
    markdown_root.mkdir()
    manifest_path = markdown_root / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "filings": [
                    {
                        "ticker": "AAPL",
                        "cik": "0000320193",
                        "form": "10-K",
                        "filing_date": "2025-10-31",
                        "report_date": "2025-09-27",
                        "accession_number": "0000320193-25-000079",
                        "primary_document": "aapl.htm",
                        "source_url": "https://example.com/aapl.htm",
                        "local_path": "2025/aapl.md",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    entries = load_manifest_filings(manifest_path, markdown_root)
    assert len(entries) == 1
    assert entries[0] == FilingManifestEntry(
        ticker="AAPL",
        cik="0000320193",
        form="10-K",
        filing_date=date(2025, 10, 31),
        report_date=date(2025, 9, 27),
        accession_number="0000320193-25-000079",
        primary_document="aapl.htm",
        source_url="https://example.com/aapl.htm",
        markdown_path=markdown_root / "2025" / "aapl.md",
    )