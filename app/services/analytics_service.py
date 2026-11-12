"""Metric aggregation for dashboard, analytics, and reports."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any, Iterable, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SocialMediaData, engagement_value


def _safe_div(num: float, den: float) -> Optional[float]:
    if den is None or den == 0:
        return None
    return num / den


def query_user_rows(
    session: Session,
    user_id: str,
    *,
    platform: Optional[str] = None,
    campaign: Optional[str] = None,
    engagement_type: Optional[str] = None,
    attribution: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> list[SocialMediaData]:
    q = select(SocialMediaData).where(SocialMediaData.user_id == user_id)
    if platform:
        q = q.where(SocialMediaData.platform == platform)
    if campaign:
        q = q.where(SocialMediaData.campaign_name == campaign)
    # attribution: all | organic | paid  (dashboard)
    if attribution and attribution.lower() in ("organic", "paid"):
        eng = "Organic" if attribution.lower() == "organic" else "Paid"
        q = q.where(SocialMediaData.engagement_type == eng)
    elif engagement_type in ("Organic", "Paid"):
        q = q.where(SocialMediaData.engagement_type == engagement_type)
    if date_from:
        q = q.where(SocialMediaData.date >= date_from)
    if date_to:
        q = q.where(SocialMediaData.date <= date_to)
    q = q.order_by(SocialMediaData.date.desc())
    return list(session.scalars(q).all())


def summarize(rows: Iterable[SocialMediaData]) -> dict[str, Any]:
    rows = list(rows)
    total = lambda key: sum(int(getattr(r, key) or 0) for r in rows)
    reach = total("reach")
    eng = sum(engagement_value(r) for r in rows)
    clicks = total("clicks")
    conversions = total("conversions")
    ad_spend = sum(float(r.ad_spend or 0) for r in rows)
    return {
        "total_reach": reach,
        "total_impressions": total("impressions"),
        "total_engagement": eng,
        "total_clicks": clicks,
        "total_conversions": conversions,
        "total_ad_spend": round(ad_spend, 2),
        "engagement_rate": round((eng / reach) * 100, 4) if reach else None,
        "cost_per_click": round(ad_spend / clicks, 4) if clicks else None,
        "conversion_rate": round((conversions / clicks) * 100, 4) if clicks else None,
        "post_count": len(rows),
        "is_demo": False,
    }


def organic_vs_paid(rows: list[SocialMediaData]) -> dict[str, Any]:
    org = [r for r in rows if r.engagement_type == "Organic"]
    paid = [r for r in rows if r.engagement_type == "Paid"]

    def series(subset: list[SocialMediaData]) -> list[int | float]:
        return [
            sum(int(r.reach or 0) for r in subset),
            sum(int(r.impressions or 0) for r in subset),
            sum(engagement_value(r) for r in subset),
            sum(int(r.clicks or 0) for r in subset),
            sum(int(r.conversions or 0) for r in subset),
        ]

    return {
        "labels": ["Reach", "Impressions", "Engagement", "Clicks", "Conversions"],
        "organic": series(org),
        "paid": series(paid),
    }


def platform_distribution(rows: list[SocialMediaData]) -> dict[str, Any]:
    m: dict[str, int] = defaultdict(int)
    for r in rows:
        m[r.platform] += int(r.reach or 0)
    labels = list(m.keys())
    return {"labels": labels, "values": [m[k] for k in labels]}


def trends_by_month(rows: list[SocialMediaData]) -> dict[str, Any]:
    """Aggregate engagement by YYYY-MM for organic and paid."""
    org_map: dict[str, int] = defaultdict(int)
    paid_map: dict[str, int] = defaultdict(int)
    keys: set[str] = set()
    for r in rows:
        if not r.date:
            continue
        key = r.date.strftime("%Y-%m")
        keys.add(key)
        eng = engagement_value(r)
        if r.engagement_type == "Organic":
            org_map[key] += eng
        else:
            paid_map[key] += eng
    labels = sorted(keys)
    return {
        "labels": labels,
        "organic": [org_map[k] for k in labels],
        "paid": [paid_map[k] for k in labels],
    }


def top_posts(rows: list[SocialMediaData], n: int = 5) -> list[dict[str, Any]]:
    enriched = []
    for r in rows:
        eng = engagement_value(r)
        reach = int(r.reach or 0)
        d = r.to_dict()
        d["engagement"] = eng
        d["eng_rate"] = round((eng / reach) * 100, 4) if reach else 0
        enriched.append(d)
    enriched.sort(key=lambda x: x["engagement"], reverse=True)
    return enriched[:n]


def campaign_rankings(rows: list[SocialMediaData]) -> list[dict[str, Any]]:
    camps: dict[str, dict[str, Any]] = {}
    for r in rows:
        name = r.campaign_name or "Uncategorized"
        if name not in camps:
            camps[name] = {"name": name, "reach": 0, "engagement": 0, "spend": 0.0}
        camps[name]["reach"] += int(r.reach or 0)
        camps[name]["engagement"] += engagement_value(r)
        camps[name]["spend"] += float(r.ad_spend or 0)
    ranked = sorted(camps.values(), key=lambda c: c["reach"], reverse=True)
    for c in ranked:
        c["spend"] = round(c["spend"], 2)
    return ranked


def dashboard_payload(rows: list[SocialMediaData]) -> dict[str, Any]:
    return {
        "summary": summarize(rows),
        "organic_vs_paid": organic_vs_paid(rows),
        "platform_distribution": platform_distribution(rows),
        "trends": trends_by_month(rows),
        "top_posts": top_posts(rows, 5),
        "is_demo": False,
    }


def analytics_payload(rows: list[SocialMediaData]) -> dict[str, Any]:
    org = [r for r in rows if r.engagement_type == "Organic"]
    paid = [r for r in rows if r.engagement_type == "Paid"]
    return {
        "overview": summarize(rows),
        "organic": summarize(org),
        "paid": summarize(paid),
        "organic_vs_paid": organic_vs_paid(rows),
        "best_organic_posts": top_posts(org, 5),
        "campaign_rankings": campaign_rankings(rows),
        "is_demo": False,
    }
