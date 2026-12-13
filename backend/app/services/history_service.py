"""Filtering and CSV export of a user's scans."""

from __future__ import annotations

import csv
import io
from collections.abc import Mapping
from datetime import date, datetime, time, timedelta

from sqlalchemy import Select, select

from app.models import Scan
from app.utils.errors import ApiError
from app.utils.time import iso

SORTS = {
    "created_at": Scan.created_at.asc(),
    "-created_at": Scan.created_at.desc(),
    "probability": Scan.probability.asc(),
    "-probability": Scan.probability.desc(),
    "url": Scan.normalised_url.asc(),
    "-url": Scan.normalised_url.desc(),
}
MAX_EXPORT_ROWS = 10_000


def _date(args: Mapping[str, str], name: str) -> date | None:
    raw = args.get(name)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ApiError("VALIDATION_ERROR", f"{name} must be a date (YYYY-MM-DD).", 422) from exc


def history_query(user_id: int, args: Mapping[str, str]) -> Select[tuple[Scan]]:
    query = select(Scan).where(Scan.user_id == user_id)

    if risk := args.get("risk"):
        if risk not in ("low", "medium", "high"):
            raise ApiError("VALIDATION_ERROR", "risk must be low, medium or high.", 422)
        query = query.where(Scan.risk_level == risk)
    if search := args.get("q", "").strip()[:200]:
        query = query.where(Scan.normalised_url.icontains(search, autoescape=True))
    if start := _date(args, "from"):
        query = query.where(Scan.created_at >= datetime.combine(start, time.min))
    if end := _date(args, "to"):
        query = query.where(Scan.created_at < datetime.combine(end, time.min) + timedelta(days=1))

    sort = args.get("sort") or "-created_at"
    if sort not in SORTS:
        raise ApiError("VALIDATION_ERROR", "Unknown sort order.", 422)
    return query.order_by(SORTS[sort], Scan.id.desc())


def summary(scan: Scan) -> dict[str, object]:
    return {
        "id": scan.id,
        "url": scan.url,
        "normalised_url": scan.normalised_url,
        "risk_level": scan.risk_level,
        "probability": scan.probability,
        "created_at": iso(scan.created_at),
    }


def _safe_cell(value: str) -> str:
    """Stop spreadsheet programs from running a cell as a formula."""
    return f"'{value}" if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def to_csv(scans: list[Scan]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["scanned_at", "url", "risk_level", "probability"])
    for scan in scans:
        writer.writerow(
            [iso(scan.created_at), _safe_cell(scan.url), scan.risk_level, scan.probability]
        )
    return buffer.getvalue()
