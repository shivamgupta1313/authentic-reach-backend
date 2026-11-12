"""CRUD + CSV import for social media performance data."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from app.db import SocialMediaData, get_session
from app.services.csv_service import import_records
from app.utils.auth_utils import login_required
from app.utils.validators import validate_social_record

social_data_bp = Blueprint("social_data", __name__, url_prefix="/api/social-data")


@social_data_bp.get("")
@login_required
def list_data():
    platform = request.args.get("platform") or None
    campaign = request.args.get("campaign") or None
    engagement_type = request.args.get("engagement_type") or None
    limit = min(int(request.args.get("limit") or 100), 500)

    session = get_session()
    try:
        q = select(SocialMediaData).where(SocialMediaData.user_id == g.user["id"])
        if platform:
            q = q.where(SocialMediaData.platform == platform)
        if campaign:
            q = q.where(SocialMediaData.campaign_name == campaign)
        if engagement_type in ("Organic", "Paid"):
            q = q.where(SocialMediaData.engagement_type == engagement_type)
        q = q.order_by(SocialMediaData.date.desc()).limit(limit)
        rows = list(session.scalars(q).all())
        return jsonify({"records": [r.to_dict() for r in rows], "count": len(rows)})
    finally:
        session.close()


@social_data_bp.post("")
@login_required
def create_data():
    data = request.get_json(silent=True) or {}
    normalized, errors = validate_social_record(data)
    if errors or not normalized:
        return jsonify({"error": "ValidationError", "message": "; ".join(errors or ["Invalid data"])}), 400

    session = get_session()
    try:
        row = SocialMediaData(
            user_id=g.user["id"],
            platform=normalized["platform"],
            post_name=normalized["post_name"],
            campaign_name=normalized.get("campaign_name") or "",
            date=normalized["date"],
            content_type=normalized["content_type"],
            engagement_type=normalized["engagement_type"],
            reach=normalized["reach"],
            impressions=normalized["impressions"],
            likes=normalized["likes"],
            comments=normalized["comments"],
            shares=normalized["shares"],
            clicks=normalized["clicks"],
            conversions=normalized["conversions"],
            ad_spend=normalized["ad_spend"],
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return jsonify({"message": "Data saved successfully.", "record": row.to_dict()}), 201
    finally:
        session.close()


@social_data_bp.post("/import-csv")
@login_required
def import_csv():
    body = request.get_json(silent=True) or {}
    records = body.get("records")
    if not isinstance(records, list):
        return jsonify({"error": "ValidationError", "message": "Body must include a records array."}), 400
    if len(records) == 0:
        return jsonify({"error": "ValidationError", "message": "No records to import."}), 400
    if len(records) > 5000:
        return jsonify({"error": "ValidationError", "message": "Maximum 5000 records per import."}), 400

    session = get_session()
    try:
        result = import_records(session, g.user["id"], records)
        status = 200 if result["imported"] else 400
        return jsonify(result), status
    finally:
        session.close()
