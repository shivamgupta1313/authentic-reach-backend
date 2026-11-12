"""Shared extensions and clients (lazy init)."""
from flask_cors import CORS

cors = CORS()

_supabase_client = None
_supabase_admin = None


def get_supabase_client():
    """Anon-key client for Auth sign-in / sign-up."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client
    from app.config import Config

    if not Config.supabase_configured():
        return None
    from supabase import create_client

    _supabase_client = create_client(Config.SUPABASE_URL, Config.SUPABASE_ANON_KEY)
    return _supabase_client


def get_supabase_admin():
    """Service-role client for privileged DB operations."""
    global _supabase_admin
    if _supabase_admin is not None:
        return _supabase_admin
    from app.config import Config

    if not Config.supabase_configured():
        return None
    from supabase import create_client

    _supabase_admin = create_client(
        Config.SUPABASE_URL, Config.SUPABASE_SERVICE_ROLE_KEY
    )
    return _supabase_admin
