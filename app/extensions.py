"""Shared extensions and clients (lazy init)."""
from flask_cors import CORS

cors = CORS()

_supabase_client = None
_supabase_admin = None


def _make_client(url: str, key: str, label: str):
    from supabase import create_client

    try:
        return create_client(url, key)
    except Exception as exc:
        if "invalid api key" in str(exc).lower():
            # supabase-py <= 2.15.x validates keys against a JWT regex, which
            # rejects the newer sb_publishable_ / sb_secret_ key format.
            raise RuntimeError(
                f"The installed supabase package rejected the {label} key. "
                "sb_publishable_/sb_secret_ keys need supabase>=2.16.0: "
                "pip install -U 'supabase>=2.16.0'"
            ) from exc
        raise


def get_supabase_client():
    """Anon-key client for Auth sign-in / sign-up."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client
    from app.config import Config

    if not Config.supabase_configured():
        return None
    _supabase_client = _make_client(
        Config.SUPABASE_URL, Config.SUPABASE_ANON_KEY, "publishable"
    )
    return _supabase_client


def get_supabase_admin():
    """Service-role client for privileged DB operations."""
    global _supabase_admin
    if _supabase_admin is not None:
        return _supabase_admin
    from app.config import Config

    if not Config.supabase_configured():
        return None
    _supabase_admin = _make_client(
        Config.SUPABASE_URL, Config.SUPABASE_SERVICE_ROLE_KEY, "secret"
    )
    return _supabase_admin
