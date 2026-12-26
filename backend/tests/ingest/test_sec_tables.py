from ingest.sec_tables import extract_sec_tables, tables_to_json, tables_to_markdown


def test_extract_sec_tables_skips_layout_tables() -> None:
    html = """
    <html><body>
      <table><tr><td></td><td></td></tr></table>
      <table>
        <caption>Revenue</caption>
        <tr><th>Year</th><th>USD</th></tr>
        <tr><td>2023</td><td>100</td></tr>
        <tr><td>2024</td><td>120</td></tr>
      </table>
    </body></html>
    """
    tables = extract_sec_tables(html)
    assert len(tables) == 1
    assert tables[0].caption == "Revenue"
    assert tables[0].rows[0] == ("Year", "USD")


def test_tables_to_markdown_and_json() -> None:
    html = """
    <table>
      <tr><th>A</th><th>B</th></tr>
      <tr><td>1</td><td>2</td></tr>
      <tr><td>3</td><td>4</td></tr>
    </table>
  """
    tables = extract_sec_tables(html)
    markdown = tables_to_markdown(tables)
    assert "## Table 1" in markdown
    assert "| A | B |" in markdown
    payload = tables_to_json(tables)
    assert payload[0]["rows"][1] == ["1", "2"]