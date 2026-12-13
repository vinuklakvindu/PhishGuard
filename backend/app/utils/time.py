"""Timestamps are stored as naive UTC and sent to clients with a Z suffix."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def iso(value: datetime | None) -> str | None:
    return f"{value.isoformat()}Z" if value else None
