"""Dashboard summary endpoint."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.db import get_session
from app.services.analytics_service import dashboard_payload, query_user_rows
from app.utils.auth_utils import login_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/summary")
@login_required
def summary():
    attribution = (request.args.get("attribution") or "all").lower()
    platform = request.args.get("platform") or None
    campaign = request.args.get("campaign") or None

    session = get_session()
    try:
        rows = query_user_rows(
            session,
            g.user["id"],
            platform=platform,
            campaign=campaign,
            attribution=attribution,
        )
        payload = dashboard_payload(rows)
        return jsonify(payload)
    finally:
        session.close()
