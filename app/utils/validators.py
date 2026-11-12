"""Request validation for social media records."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.config import Config


def parse_date(value: Any):
    if value is None or value == "":
        return None, "date is required"
    if hasattr(value, "isoformat"):
        return value, None
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date(), None
        except ValueError:
            continue
    return None, "date must be YYYY-MM-DD"


def non_neg_int(value: Any, field: str) -> tuple[int | None, str | None]:
    try:
        n = int(float(value)) if value is not None and value != "" else 0
    except (TypeError, ValueError):
        return None, f"{field} must be a non-negative number"
    if n < 0:
        return None, f"{field} must be a non-negative number"
    return n, None


def non_neg_float(value: Any, field: str) -> tuple[float | None, str | None]:
    try:
        n = float(value) if value is not None and value != "" else 0.0
    except (TypeError, ValueError):
        return None, f"{field} must be a non-negative number"
    if n < 0:
        return None, f"{field} must be a non-negative number"
    return n, None


def validate_social_record(data: dict[str, Any], partial: bool = False) -> tuple[dict | None, list[str]]:
    """Validate a single social media payload. Returns (normalized_dict, errors)."""
    errors: list[str] = []
    out: dict[str, Any] = {}

    required = ["platform", "post_name", "date", "content_type", "engagement_type", "reach", "impressions"]
    if not partial:
        for k in required:
            if data.get(k) is None or (isinstance(data.get(k), str) and not str(data.get(k)).strip()):
                if k not in ("reach", "impressions"):
                    errors.append(f"{k} is required")

    platform = (data.get("platform") or "").strip()
    if platform and platform not in Config.PLATFORMS:
        errors.append(f"platform must be one of: {', '.join(Config.PLATFORMS)}")
    out["platform"] = platform

    out["post_name"] = (data.get("post_name") or "").strip()
    if not out["post_name"] and not partial:
        errors.append("post_name is required")

    out["campaign_name"] = (data.get("campaign_name") or "").strip()

    d, err = parse_date(data.get("date"))
    if err and not partial:
        errors.append(err)
    out["date"] = d

    content_type = (data.get("content_type") or "").strip()
    if content_type and content_type not in Config.CONTENT_TYPES:
        errors.append(f"content_type must be one of: {', '.join(Config.CONTENT_TYPES)}")
    out["content_type"] = content_type

    eng = (data.get("engagement_type") or "").strip()
    if eng and eng not in Config.ENGAGEMENT_TYPES:
        errors.append(f"engagement_type must be Organic or Paid")
    out["engagement_type"] = eng

    for field in ("reach", "impressions", "likes", "comments", "shares", "clicks", "conversions"):
        n, e = non_neg_int(data.get(field, 0), field)
        if e:
            errors.append(e)
        else:
            out[field] = n if n is not None else 0

    spend, e = non_neg_float(data.get("ad_spend", 0), "ad_spend")
    if e:
        errors.append(e)
    else:
        out["ad_spend"] = 0.0 if out.get("engagement_type") == "Organic" else (spend or 0.0)

    if out.get("engagement_type") == "Paid" and out.get("ad_spend", 0) < 0:
        errors.append("ad_spend must be non-negative for Paid records")

    if errors:
        return None, errors
    return out, []
