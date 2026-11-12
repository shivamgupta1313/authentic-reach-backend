"""Report data endpoint (CSV/PDF generation remains client-side)."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.db import get_session
from app.services.analytics_service import (
    organic_vs_paid,
    query_user_rows,
    summarize,
)
from app.utils.auth_utils import login_required

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.get("")
@login_required
def reports():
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
        return jsonify({
            "summary": summarize(rows),
            "organic_vs_paid": organic_vs_paid(rows),
            "records": [r.to_dict() for r in rows],
            "count": len(rows),
            "is_demo": False,
        })
    finally:
        session.close()
