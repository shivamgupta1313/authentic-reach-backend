"""User profile GET/PUT."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from app.db import Profile, UserLocal, get_session
from app.utils.auth_utils import login_required

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")


@profile_bp.get("")
@login_required
def get_profile():
    session = get_session()
    try:
        profile = session.get(Profile, g.user["id"])
        if not profile:
            return jsonify({
                "id": g.user["id"],
                "email": g.user.get("email", ""),
                "full_name": g.user.get("full_name", ""),
                "notify_email": True,
            })
        return jsonify({
            "id": profile.id,
            "email": profile.email,
            "full_name": profile.full_name,
            "notify_email": bool(profile.notify_email),
        })
    finally:
        session.close()


@profile_bp.put("")
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    notify_email = data.get("notify_email")

    if not full_name:
        return jsonify({"error": "ValidationError", "message": "full_name is required."}), 400
    if not email or "@" not in email:
        return jsonify({"error": "ValidationError", "message": "Valid email is required."}), 400

    session = get_session()
    try:
        profile = session.get(Profile, g.user["id"])
        if not profile:
            profile = Profile(id=g.user["id"], email=email, full_name=full_name)
            session.add(profile)
        else:
            # Email uniqueness
            if email != profile.email:
                clash = session.scalar(select(Profile).where(Profile.email == email))
                if clash and clash.id != profile.id:
                    return jsonify({"error": "Conflict", "message": "Email already in use."}), 409
            profile.full_name = full_name
            profile.email = email
            if notify_email is not None:
                profile.notify_email = bool(notify_email)

        # Keep local user table in sync when present
        local = session.get(UserLocal, g.user["id"])
        if local:
            local.full_name = full_name
            local.email = email

        session.commit()
        session.refresh(profile)
        return jsonify({
            "message": "Profile updated.",
            "user": {
                "id": profile.id,
                "email": profile.email,
                "full_name": profile.full_name,
                "notify_email": bool(profile.notify_email),
            },
        })
    finally:
        session.close()
