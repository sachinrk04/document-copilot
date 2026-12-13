from app.database_url import normalize_database_url


def test_password_with_at_is_encoded_and_host_preserved() -> None:
    raw = (
        "postgresql://postgres.project:mypass@0402"
        "@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
    )
    normalized = normalize_database_url(raw)
    assert "postgres.project:mypass%400402@aws-0-ap-south-1.pooler.supabase.com:5432/postgres" in normalized
    assert normalized.startswith("postgresql+psycopg://")


def test_already_encoded_password_is_unchanged_except_driver() -> None:
    raw = "postgresql://postgres:secret%40word@db.example.com:5432/postgres"
    normalized = normalize_database_url(raw)
    assert normalized == (
        "postgresql+psycopg://postgres:secret%40word@db.example.com:5432/postgres"
    )