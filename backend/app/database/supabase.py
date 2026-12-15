"""Supabase client construction for server-side database and auth access."""

from supabase import AsyncClient, acreate_client
from supabase.lib.client_options import AsyncClientOptions

from app.config import settings

_service_role_client: AsyncClient | None = None
_anon_client: AsyncClient | None = None


def _server_client_options(
    *,
    access_token: str | None = None,
) -> AsyncClientOptions:
    headers: dict[str, str] = {}
    if access_token is not None:
        headers["Authorization"] = f"Bearer {access_token}"

    return AsyncClientOptions(
        headers=headers,
        auto_refresh_token=False,
        persist_session=False,
    )


def _normalize_access_token(access_token: str) -> str:
    token = access_token.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    if not token:
        raise ValueError("access_token is required")
    return token


async def get_service_role_client() -> AsyncClient:
    """Return a shared client that bypasses RLS — backend-only privileged access."""
    global _service_role_client

    if _service_role_client is None:
        _service_role_client = await acreate_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
            options=_server_client_options(),
        )

    return _service_role_client


async def get_anon_client() -> AsyncClient:
    """Return a shared anon-key client for Auth lookups (no user JWT on the client)."""
    global _anon_client

    if _anon_client is None:
        _anon_client = await acreate_client(
            settings.supabase_url,
            settings.supabase_anon_key,
            options=_server_client_options(),
        )

    return _anon_client


async def create_user_client(access_token: str) -> AsyncClient:
    """Return a request-scoped client that enforces RLS for the authenticated user."""
    token = _normalize_access_token(access_token)
    client = await acreate_client(
        settings.supabase_url,
        settings.supabase_anon_key,
        options=_server_client_options(access_token=token),
    )
    client.postgrest.auth(token)
    return client
