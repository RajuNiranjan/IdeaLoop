"""Shared validation and input sanitization helpers."""

import re

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_whitespace(value: str) -> str:
    """Collapse excessive whitespace and strip leading/trailing spaces."""
    sanitized = _CONTROL_CHARS_RE.sub("", value)
    return re.sub(r"\s+", " ", sanitized).strip()


def sanitize_plain_text(value: str) -> str:
    """Strip null bytes and non-printable ASCII control characters while preserving newlines."""
    return _CONTROL_CHARS_RE.sub("", value).strip()


def validate_non_empty_text(value: str, field_name: str, min_length: int = 1) -> str:
    cleaned = sanitize_plain_text(value)
    if len(cleaned) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters long.")
    return cleaned


def validate_safe_http_url(value: str) -> str:
    """Ensure user-supplied URLs use http(s) only, blocking javascript:/data: XSS schemes."""
    cleaned = sanitize_plain_text(value)
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if not (lowered.startswith("https://") or lowered.startswith("http://")):
        raise ValueError("URL must start with https:// or http://")
    return cleaned
