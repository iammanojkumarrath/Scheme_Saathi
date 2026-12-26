from functools import lru_cache
from typing import Any

from app.core.config import get_settings


@lru_cache
def get_supabase() -> Any | None:
    settings = get_settings()
    if not settings.supabase_configured:
        return None
    try:
        from supabase import create_client
        return create_client(settings.supabase_url, settings.supabase_anon_key or settings.supabase_publishable_key)
    except Exception:
        return None


def auth_client():
    client = get_supabase()
    if client is None:
        raise RuntimeError("Supabase Auth is not configured")
    return client


def get_user_client(access_token: str):
    settings = get_settings()
    if not settings.supabase_configured:
        return None
    from supabase import create_client
    client = create_client(settings.supabase_url, settings.supabase_anon_key or settings.supabase_publishable_key)
    client.postgrest.auth(access_token)
    return client
