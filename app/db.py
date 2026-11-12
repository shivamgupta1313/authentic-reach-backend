"""SQLAlchemy engine and models for profiles + social_media_data.

Works with SQLite (local) or PostgreSQL (Supabase DATABASE_URL / direct URI).
When using Supabase Auth, user ids are UUIDs from auth.users; profiles table
stores display fields. RLS policies should be applied in Supabase SQL editor
for production; this app still scopes queries by user_id in application code.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
    event,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import Config


class Base(DeclarativeBase):
    pass


class UserLocal(Base):
    """Local auth users (SQLite / non-Supabase mode only)."""

    __tablename__ = "users_local"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Profile(Base):
    """User profile (mirrors auth identity for both modes)."""

    __tablename__ = "profiles"

    id = Column(String(36), primary_key=True)  # same as auth user id
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False, default="")
    notify_email = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SocialMediaData(Base):
    """Per-user social media performance records."""

    __tablename__ = "social_media_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), nullable=False, index=True)
    platform = Column(String(50), nullable=False)
    post_name = Column(String(500), nullable=False)
    campaign_name = Column(String(255), nullable=True, default="")
    date = Column(Date, nullable=False)
    content_type = Column(String(50), nullable=False)
    engagement_type = Column(String(20), nullable=False)  # Organic | Paid
    reach = Column(Integer, nullable=False, default=0)
    impressions = Column(Integer, nullable=False, default=0)
    likes = Column(Integer, nullable=False, default=0)
    comments = Column(Integer, nullable=False, default=0)
    shares = Column(Integer, nullable=False, default=0)
    clicks = Column(Integer, nullable=False, default=0)
    conversions = Column(Integer, nullable=False, default=0)
    ad_spend = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "platform": self.platform,
            "post_name": self.post_name,
            "campaign_name": self.campaign_name or "",
            "date": self.date.isoformat() if self.date else None,
            "content_type": self.content_type,
            "engagement_type": self.engagement_type,
            "reach": int(self.reach or 0),
            "impressions": int(self.impressions or 0),
            "likes": int(self.likes or 0),
            "comments": int(self.comments or 0),
            "shares": int(self.shares or 0),
            "clicks": int(self.clicks or 0),
            "conversions": int(self.conversions or 0),
            "ad_spend": float(self.ad_spend or 0),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


_engine = None
_SessionLocal: Optional[sessionmaker] = None


def get_database_url() -> str:
    # SQLite mode ignores DATABASE_URL on purpose: running locally or running
    # the tests must never be able to write into the shared Supabase database.
    if Config.USE_SQLITE:
        path = Path(Config.SQLITE_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path}"
    Config.validate()  # raises a clear error if DATABASE_URL etc. are missing
    return Config.DATABASE_URL


_REQUIRED_PG_TABLES = ("profiles", "social_media_data")


def _check_postgres_schema(engine) -> None:
    """Postgres schema is owned by migrations/001_schema.sql, not create_all().

    create_all() would create the tables without Row Level Security, leaving
    them readable through the public Supabase API with just the publishable key.
    """
    from sqlalchemy import inspect

    existing = set(inspect(engine).get_table_names(schema="public"))
    missing = [t for t in _REQUIRED_PG_TABLES if t not in existing]
    if missing:
        raise RuntimeError(
            "Supabase database is missing table(s): " + ", ".join(missing) + ". "
            "Run migrations/001_schema.sql in the Supabase SQL editor first."
        )


def init_db() -> None:
    global _engine, _SessionLocal
    url = get_database_url()
    is_sqlite = url.startswith("sqlite")
    if is_sqlite:
        _engine = create_engine(
            url, echo=False, future=True, connect_args={"check_same_thread": False}
        )

        @event.listens_for(_engine, "connect")
        def _fk(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:
        # pool_pre_ping: Supabase's pooler closes idle connections.
        _engine = create_engine(url, echo=False, future=True, pool_pre_ping=True)

    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    if is_sqlite:
        Base.metadata.create_all(_engine)
    else:
        _check_postgres_schema(_engine)


def get_session() -> Session:
    if _SessionLocal is None:
        init_db()
    return _SessionLocal()


def engagement_value(row: SocialMediaData) -> int:
    return int(row.likes or 0) + int(row.comments or 0) + int(row.shares or 0)
