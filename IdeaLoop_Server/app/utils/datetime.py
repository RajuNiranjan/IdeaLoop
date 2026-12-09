"""Timezone-aware UTC datetime utilities."""

from datetime import UTC, datetime, timedelta


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize a datetime to timezone-aware UTC (handles naive DB dialects cleanly)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def add_minutes(dt: datetime, minutes: int) -> datetime:
    return dt + timedelta(minutes=minutes)


def add_days(dt: datetime, days: int) -> datetime:
    return dt + timedelta(days=days)
