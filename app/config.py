"""Application configuration loaded from environment variables.

Database / auth mode is decided here, once:

  USE_SQLITE=1   -> local SQLite + local JWT auth. Supabase settings and
                    DATABASE_URL are ignored (so tests / local dev can never
                    touch the shared Supabase database).
  USE_SQLITE=0   -> Supabase Auth + Supabase Postgres. SUPABASE_URL,
                    SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY and
                    DATABASE_URL are all required; startup fails loudly if not.
  (unset)        -> Supabase when SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY
                    are set, otherwise SQLite.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

_TRUE = ("1", "true", "yes", "on")
_FALSE = ("0", "false", "no", "off")


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _flag(name: str) -> bool:
    return _env(name).lower() in _TRUE


def _normalize_db_url(url: str) -> str:
    # SQLAlchemy 2.x only understands the "postgresql://" scheme.
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


def _resolve_use_sqlite(has_supabase_creds: bool) -> bool:
    raw = _env("USE_SQLITE").lower()
    if raw in _TRUE:
        return True
    if raw in _FALSE:
        return False
    return not has_supabase_creds


_SUPABASE_URL = _env("SUPABASE_URL").rstrip("/")
_SERVICE_KEY = _env("SUPABASE_SERVICE_ROLE_KEY")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")
    # Debug is opt-in only. (It used to be forced on whenever FLASK_ENV was
    # unset, because FLASK_ENV defaulted to "development".)
    DEBUG = _flag("FLASK_DEBUG")

    # CORS
    CORS_ORIGINS = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://127.0.0.1:8080,http://localhost:8080,"
            "http://127.0.0.1:5500,http://localhost:5500",
        ).split(",")
        if o.strip()
    ]

    # Supabase
    SUPABASE_URL = _SUPABASE_URL
    SUPABASE_ANON_KEY = _env("SUPABASE_ANON_KEY")  # publishable key (sb_publishable_...)
    SUPABASE_SERVICE_ROLE_KEY = _SERVICE_KEY  # secret key (sb_secret_...), server only
    DATABASE_URL = _normalize_db_url(_env("DATABASE_URL"))

    USE_SQLITE = _resolve_use_sqlite(bool(_SUPABASE_URL and _SERVICE_KEY))
    SQLITE_PATH = os.getenv(
        "SQLITE_PATH", str(BASE_DIR / "instance" / "authentic_reach.db")
    )

    JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "72"))
    JWT_ALGORITHM = "HS256"

    # Allowed domain values (match frontend)
    PLATFORMS = ("Instagram", "Facebook", "YouTube", "LinkedIn", "Other")
    CONTENT_TYPES = ("Image", "Video", "Reel", "Story", "Text", "Other")
    ENGAGEMENT_TYPES = ("Organic", "Paid")

    @classmethod
    def supabase_configured(cls) -> bool:
        """True only in Supabase mode (never when USE_SQLITE is on)."""
        return bool(
            not cls.USE_SQLITE
            and cls.SUPABASE_URL
            and cls.SUPABASE_ANON_KEY
            and cls.SUPABASE_SERVICE_ROLE_KEY
        )

    @classmethod
    def validate(cls) -> None:
        """Fail at startup with a clear message instead of at first request."""
        if cls.USE_SQLITE:
            return
        missing = [
            name
            for name, value in (
                ("SUPABASE_URL", cls.SUPABASE_URL),
                ("SUPABASE_ANON_KEY", cls.SUPABASE_ANON_KEY),
                ("SUPABASE_SERVICE_ROLE_KEY", cls.SUPABASE_SERVICE_ROLE_KEY),
                ("DATABASE_URL", cls.DATABASE_URL),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(
                "Supabase mode (USE_SQLITE=0) needs: " + ", ".join(missing) + ". "
                "Set them in .env, or set USE_SQLITE=1 for local development. "
                "DATABASE_URL is the Postgres Session-pooler URI from "
                "Supabase Dashboard -> Connect."
            )
        if "[" in cls.DATABASE_URL or "]" in cls.DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL still contains a [PLACEHOLDER]. Replace "
                "[YOUR-DB-PASSWORD] with the real database password "
                "(URL-encode special characters such as @ # / ?)."
            )
