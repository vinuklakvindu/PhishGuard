"""Aggregations for the user dashboard and the admin overview."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, time, timedelta
from typing import Any

from sqlalchemy import func, select

from app.extensions import db
from app.ml.features import FEATURE_INFO
from app.models import Feedback, Scan, ScanFeature, User
from app.utils.time import iso, utcnow

LEVELS = ("low", "medium", "high")
DAYS = 30


def _by_risk(user_id: int | None) -> dict[str, int]:
    query = select(Scan.risk_level, func.count(Scan.id)).group_by(Scan.risk_level)
    if user_id is not None:
        query = query.where(Scan.user_id == user_id)
    counts = {level: count for level, count in db.session.execute(query)}
    return {level: counts.get(level, 0) for level in LEVELS}


def _over_time(user_id: int | None) -> list[dict[str, Any]]:
    first = utcnow().date() - timedelta(days=DAYS - 1)
    query = select(Scan.created_at, Scan.risk_level).where(
        Scan.created_at >= datetime.combine(first, time.min)
    )
    if user_id is not None:
        query = query.where(Scan.user_id == user_id)
    days = {
        first + timedelta(days=i): {"total": 0, "low": 0, "medium": 0, "high": 0}
        for i in range(DAYS)
    }
    for created_at, level in db.session.execute(query):
        if bucket := days.get(created_at.date()):
            bucket["total"] += 1
            bucket[level] += 1
    return [{"date": day.isoformat(), **counts} for day, counts in days.items()]


def user_stats(user_id: int) -> dict[str, Any]:
    signs: Counter[str] = Counter()
    query = select(ScanFeature.warning_signs).join(Scan).where(Scan.user_id == user_id)
    for warnings in db.session.scalars(query):
        signs.update(w["feature"] for w in warnings)
    by_risk = _by_risk(user_id)
    last = db.session.scalar(select(func.max(Scan.created_at)).where(Scan.user_id == user_id))
    return {
        "total": sum(by_risk.values()),
        "by_risk": by_risk,
        "last_scan_at": iso(last),
        "over_time": _over_time(user_id),
        "top_warning_signs": [
            {"feature": key, "name": FEATURE_INFO[key].name, "count": count}
            for key, count in signs.most_common(6)
            if key in FEATURE_INFO
        ],
    }


def admin_overview() -> dict[str, Any]:
    by_risk = _by_risk(None)
    total_feedback = db.session.scalar(select(func.count(Feedback.id))) or 0
    wrong = db.session.scalar(select(func.count(Feedback.id)).where(~Feedback.is_correct)) or 0
    return {
        "total_users": db.session.scalar(select(func.count(User.id))) or 0,
        "total_scans": sum(by_risk.values()),
        "risk_distribution": by_risk,
        "feedback_total": total_feedback,
        "feedback_disagreement_rate": round(wrong / total_feedback, 4) if total_feedback else 0.0,
        "over_time": _over_time(None),
    }
