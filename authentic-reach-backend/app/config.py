"""Application configuration loaded from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1" or FLASK_ENV == "development"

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
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    DATABASE_URL = os.getenv("DATABASE_URL", "")

    # Local SQLite fallback when Supabase is not configured
    USE_SQLITE = os.getenv("USE_SQLITE", "1") == "1" or not SUPABASE_URL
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
        return bool(cls.SUPABASE_URL and cls.SUPABASE_SERVICE_ROLE_KEY)
