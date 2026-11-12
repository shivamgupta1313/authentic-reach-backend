"""CSV import helpers (records already parsed by frontend or raw upload)."""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.db import SocialMediaData
from app.utils.validators import validate_social_record


def import_records(session: Session, user_id: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate and insert records. Returns counts and row-level errors."""
    inserted = 0
    errors: list[dict[str, Any]] = []
    valid_models: list[SocialMediaData] = []

    for i, raw in enumerate(records):
        normalized, errs = validate_social_record(raw if isinstance(raw, dict) else {})
        if errs or not normalized:
            errors.append({"index": i, "errors": errs or ["invalid record"]})
            continue
        model = SocialMediaData(
            user_id=user_id,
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
        valid_models.append(model)

    for m in valid_models:
        session.add(m)
        inserted += 1

    if valid_models:
        session.commit()
        for m in valid_models:
            session.refresh(m)

    return {
        "imported": inserted,
        "failed": len(errors),
        "errors": errors[:50],
        "records": [m.to_dict() for m in valid_models[:20]],
        "message": f"Imported {inserted} records." if inserted else "No valid records imported.",
    }
