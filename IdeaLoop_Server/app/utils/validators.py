"""Shared validation helpers."""

import re


def normalize_whitespace(value: str) -> str:
    """Collapse excessive whitespace and strip leading/trailing spaces."""
    return re.sub(r"\s+", " ", value).strip()


def validate_non_empty_text(value: str, field_name: str, min_length: int = 1) -> str:
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters long.")
    return cleaned
