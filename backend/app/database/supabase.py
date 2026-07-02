from __future__ import annotations

from supabase import Client, create_client

from app.config import settings


def get_anon_supabase_client() -> Client:
    return create_client(str(settings.supabase_url), settings.supabase_anon_key)


def get_service_role_supabase_client() -> Client:
    return create_client(str(settings.supabase_url), settings.supabase_service_role_key)


def get_user_scoped_supabase_client(
    access_token: str, refresh_token: str | None = None
) -> Client:
    client = get_anon_supabase_client()
    client.auth.set_session(access_token, refresh_token or "")
    return client
