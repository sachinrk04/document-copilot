from urllib.parse import quote, unquote


def normalize_database_url(url: str) -> str:
    """Rebuild a Postgres URL so passwords may contain unencoded reserved characters."""
    scheme_marker = "://"
    if scheme_marker not in url:
        return ensure_psycopg_driver(url)

    scheme, remainder = url.split(scheme_marker, 1)
    at_index = remainder.rfind("@")
    if at_index == -1:
        return ensure_psycopg_driver(url)

    userinfo = remainder[:at_index]
    location = remainder[at_index + 1 :]

    colon_index = userinfo.find(":")
    if colon_index == -1:
        return ensure_psycopg_driver(url)

    username = userinfo[:colon_index]
    password = unquote(userinfo[colon_index + 1 :])
    encoded_password = quote(password, safe="")

    rebuilt = f"{scheme}{scheme_marker}{username}:{encoded_password}@{location}"
    return ensure_psycopg_driver(rebuilt)


def ensure_psycopg_driver(url: str) -> str:
    if url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    return url