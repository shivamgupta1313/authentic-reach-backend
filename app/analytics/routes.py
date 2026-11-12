"""Analytics aggregation endpoint."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.db import get_session
from app.services.analytics_service import analytics_payload, query_user_rows
from app.utils.auth_utils import login_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("")
@login_required
def analytics():
    platform = request.args.get("platform") or None
    campaign = request.args.get("campaign") or None
    engagement_type = request.args.get("engagement_type") or None

    session = get_session()
    try:
        rows = query_user_rows(
            session,
            g.user["id"],
            platform=platform,
            campaign=campaign,
            engagement_type=engagement_type,
        )
        return jsonify(analytics_payload(rows))
    finally:
        session.close()
