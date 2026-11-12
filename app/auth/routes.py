"""Auth routes: register, login, logout — Supabase Auth or local JWT."""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy import select

from app.config import Config
from app.db import Profile, UserLocal, get_session
from app.utils.auth_utils import (
    create_local_token,
    hash_password,
    login_required,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _ensure_profile(session, user_id: str, email: str, full_name: str) -> Profile:
    profile = session.get(Profile, user_id)
    if profile is None:
        profile = Profile(id=user_id, email=email, full_name=full_name or "")
        session.add(profile)
        session.commit()
        session.refresh(profile)
    return profile


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not full_name or not email or not password:
        return jsonify({"error": "ValidationError", "message": "full_name, email, and password are required."}), 400
    if len(password) < 8:
        return jsonify({"error": "ValidationError", "message": "Password must be at least 8 characters."}), 400
    if "@" not in email:
        return jsonify({"error": "ValidationError", "message": "Invalid email address."}), 400

    # Supabase Auth path
    if Config.supabase_configured():
        try:
            from app.extensions import get_supabase_client

            client = get_supabase_client()
            res = client.auth.sign_up(
                {
                    "email": email,
                    "password": password,
                    "options": {"data": {"full_name": full_name}},
                }
            )
            user = getattr(res, "user", None)
            if not user:
                return jsonify({"error": "AuthError", "message": "Registration failed."}), 400
            uid = str(getattr(user, "id", None) or user.get("id"))
            session = get_session()
            try:
                _ensure_profile(session, uid, email, full_name)
            finally:
                session.close()
            return jsonify({
                "message": "Account created. Please log in.",
                "user": {"id": uid, "email": email, "full_name": full_name},
            }), 201
        except Exception as exc:
            msg = str(exc)
            if "already" in msg.lower() or "exists" in msg.lower():
                return jsonify({"error": "Conflict", "message": "Email already registered."}), 409
            return jsonify({"error": "AuthError", "message": msg or "Registration failed."}), 400

    # Local SQLite path
    session = get_session()
    try:
        existing = session.scalar(select(UserLocal).where(UserLocal.email == email))
        if existing:
            return jsonify({"error": "Conflict", "message": "Email already registered."}), 409
        user = UserLocal(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
        )
        session.add(user)
        session.flush()
        _ensure_profile(session, user.id, email, full_name)
        session.commit()
        return jsonify({
            "message": "Account created. Please log in.",
            "user": {"id": user.id, "email": email, "full_name": full_name},
        }), 201
    finally:
        session.close()


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "ValidationError", "message": "Email and password are required."}), 400

    if Config.supabase_configured():
        try:
            from app.extensions import get_supabase_client

            client = get_supabase_client()
            res = client.auth.sign_in_with_password({"email": email, "password": password})
            session_obj = getattr(res, "session", None)
            user = getattr(res, "user", None)
            if not session_obj or not user:
                return jsonify({"error": "AuthError", "message": "Invalid email or password."}), 401
            token = getattr(session_obj, "access_token", None) or (
                session_obj.get("access_token") if isinstance(session_obj, dict) else None
            )
            uid = str(getattr(user, "id", None) or user.get("id"))
            meta = getattr(user, "user_metadata", None) or user.get("user_metadata") or {}
            full_name = meta.get("full_name") or meta.get("name") or ""
            db = get_session()
            try:
                profile = _ensure_profile(db, uid, email, full_name)
                full_name = profile.full_name or full_name
            finally:
                db.close()
            return jsonify({
                "token": token,
                "access_token": token,
                "user": {"id": uid, "email": email, "full_name": full_name},
            })
        except Exception as exc:
            msg = str(exc)
            if "Invalid" in msg or "invalid" in msg or "credentials" in msg.lower():
                return jsonify({"error": "AuthError", "message": "Invalid email or password."}), 401
            return jsonify({"error": "AuthError", "message": msg or "Login failed."}), 401

    # Local
    session = get_session()
    try:
        user = session.scalar(select(UserLocal).where(UserLocal.email == email))
        if not user or not verify_password(user.password_hash, password):
            return jsonify({"error": "AuthError", "message": "Invalid email or password."}), 401
        token = create_local_token(user.id, user.email, user.full_name)
        return jsonify({
            "token": token,
            "access_token": token,
            "user": {"id": user.id, "email": user.email, "full_name": user.full_name},
        })
    finally:
        session.close()


@auth_bp.post("/logout")
@login_required
def logout():
    # Stateless JWT: client discards token. Optionally call Supabase sign_out.
    if Config.supabase_configured():
        try:
            from app.extensions import get_supabase_client
            from app.utils.auth_utils import extract_bearer_token

            token = extract_bearer_token()
            client = get_supabase_client()
            if client and token:
                client.auth.admin  # no-op; client-side token discard is primary
        except Exception:
            pass
    return jsonify({"message": "Logged out successfully."})
