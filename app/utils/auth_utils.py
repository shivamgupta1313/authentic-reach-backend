"""Authentication helpers: JWT (local mode) and Supabase token validation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable, Optional

import jwt
from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.config import Config


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def create_local_token(user_id: str, email: str, full_name: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "full_name": full_name,
        "mode": "local",
        "exp": datetime.now(timezone.utc) + timedelta(hours=Config.JWT_EXPIRE_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)


def decode_local_token(token: str) -> Optional[dict[str, Any]]:
    try:
        return jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def extract_bearer_token() -> Optional[str]:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return None


def resolve_user_from_token(token: str) -> Optional[dict[str, Any]]:
    """
    Returns { id, email, full_name } or None.
    Supports:
      1) Local JWT (mode=local)
      2) Supabase access token (validated via Supabase Auth get_user)
    """
    # Local JWTs are accepted only in local (SQLite) mode. In Supabase mode they
    # must be rejected: otherwise anyone who knows/guesses SECRET_KEY could mint
    # a token for any user id.
    if Config.USE_SQLITE:
        payload = decode_local_token(token)
        if payload and payload.get("mode") == "local":
            return {
                "id": payload["sub"],
                "email": payload.get("email", ""),
                "full_name": payload.get("full_name", ""),
            }

    # Supabase JWT
    if Config.supabase_configured():
        try:
            from app.extensions import get_supabase_client

            client = get_supabase_client()
            if client is None:
                return None
            # supabase-py: auth.get_user(jwt)
            res = client.auth.get_user(token)
            user = getattr(res, "user", None) or (res.get("user") if isinstance(res, dict) else None)
            if not user:
                return None
            uid = getattr(user, "id", None) or user.get("id")
            email = getattr(user, "email", None) or user.get("email") or ""
            meta = getattr(user, "user_metadata", None) or user.get("user_metadata") or {}
            full_name = meta.get("full_name") or meta.get("name") or ""
            return {"id": str(uid), "email": email, "full_name": full_name}
        except Exception:
            return None

    return None


def login_required(fn: Callable):
    """Flask decorator: requires valid Bearer token; sets g.user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return jsonify({"error": "Unauthorized", "message": "Missing authentication token."}), 401
        user = resolve_user_from_token(token)
        if not user:
            return jsonify({"error": "Unauthorized", "message": "Invalid or expired token."}), 401
        g.user = user
        return fn(*args, **kwargs)

    return wrapper
