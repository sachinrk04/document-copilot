from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import TypedDict

_CELL_TAGS = frozenset({"td", "th"})
_MIN_NONEMPTY_CELLS = 4
_MIN_COLUMNS = 2
_MIN_DATA_ROWS = 2


@dataclass(frozen=True)
class SecTable:
    index: int
    caption: str | None
    rows: tuple[tuple[str, ...], ...]


class SecTableJson(TypedDict):
    index: int
    caption: str | None
    rows: list[list[str]]


def extract_sec_tables(html: str) -> list[SecTable]:
    parser = _SecTableParser()
    parser.feed(html)
    parser.close()

    tables: list[SecTable] = []
    for index, (caption, rows) in enumerate(parser.tables):
        normalized_rows = tuple(
            tuple(_normalize_cell(cell) for cell in row) for row in rows
        )
        if not _is_meaningful_table(normalized_rows):
            continue
        tables.append(
            SecTable(
                index=len(tables) + 1,
                caption=caption or None,
                rows=normalized_rows,
            )
        )
    return tables


def tables_to_json(tables: list[SecTable]) -> list[SecTableJson]:
    return [
        {
            "index": table.index,
            "caption": table.caption,
            "rows": [list(row) for row in table.rows],
        }
        for table in tables
    ]


def tables_to_markdown(tables: list[SecTable]) -> str:
    parts: list[str] = []
    for table in tables:
        title = table.caption or f"Table {table.index}"
        parts.append(f"## {title}\n")
        parts.append(_rows_to_markdown_table(table.rows))
        parts.append("")
    return "\n".join(parts).rstrip()


def _normalize_cell(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _is_meaningful_table(rows: tuple[tuple[str, ...], ...]) -> bool:
    if not rows:
        return False

    nonempty_cells = sum(1 for row in rows for cell in row if cell)
    if nonempty_cells < _MIN_NONEMPTY_CELLS:
        return False

    data_rows = [row for row in rows if any(cell for cell in row)]
    if len(data_rows) < _MIN_DATA_ROWS:
        return False

    max_columns = max(len(row) for row in data_rows)
    return max_columns >= _MIN_COLUMNS


def _rows_to_markdown_table(rows: tuple[tuple[str, ...], ...]) -> str:
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    padded = [list(row) + [""] * (width - len(row)) for row in rows]
    header = padded[0]
    separator = ["---"] * width
    body = padded[1:] if len(padded) > 1 else []

    lines = [
        "| " + " | ".join(_escape_markdown_cell(cell) for cell in header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(_escape_markdown_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def _escape_markdown_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


class _SecTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[tuple[str | None, list[list[str]]]] = []
        self._table_depth = 0
        self._current_table: list[list[str]] | None = None
        self._current_row: list[str] | None = None
        self._current_caption: str | None = None
        self._caption_depth = 0
        self._caption_parts: list[str] = []
        self._in_cell = False
        self._cell_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag == "table":
            self._table_depth += 1
            if self._table_depth == 1:
                self._current_table = []
                self._current_caption = None
            return

        if self._table_depth != 1 or self._current_table is None:
            return

        if tag == "caption":
            self._caption_depth += 1
            if self._caption_depth == 1:
                self._caption_parts = []
            return

        if tag == "tr":
            self._current_row = []
            return

        if tag in _CELL_TAGS and self._current_row is not None:
            self._in_cell = True
            self._cell_parts = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "caption" and self._caption_depth > 0:
            self._caption_depth -= 1
            if self._caption_depth == 0:
                caption = _normalize_cell("".join(self._caption_parts))
                self._current_caption = caption or None
            return

        if self._table_depth != 1 or self._current_table is None:
            if tag == "table" and self._table_depth > 0:
                self._table_depth -= 1
            return

        if tag in _CELL_TAGS and self._current_row is not None and self._in_cell:
            self._current_row.append(_normalize_cell("".join(self._cell_parts)))
            self._in_cell = False
            return

        if tag == "tr" and self._current_row is not None:
            if any(cell for cell in self._current_row):
                self._current_table.append(self._current_row)
            self._current_row = None
            return

        if tag == "table":
            self.tables.append((self._current_caption, self._current_table))
            self._current_table = None
            self._current_row = None
            self._current_caption = None
            self._table_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._caption_depth > 0:
            self._caption_parts.append(data)
        if self._in_cell:
            self._cell_parts.append(data)