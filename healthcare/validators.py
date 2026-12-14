"""Shared input normalization and validation helpers across domain serializers."""

import re

from rest_framework import serializers

PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s()]{7,20}$")


def validate_clean_name(value: str, label: str = "Name", min_length: int = 2) -> str:
    """Strip surrounding whitespace and ensure a meaningful name length."""
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise serializers.ValidationError(
            f"{label} must be at least {min_length} characters long."
        )
    return cleaned


def normalize_optional_email(value: str | None) -> str | None:
    """Convert blank email inputs to None (to prevent unique constraint collisions on '') and lowercase."""
    if value is None:
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def normalize_optional_unique_str(value: str | None) -> str | None:
    """Convert blank optional unique strings to None and strip whitespace."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def validate_phone_number(value: str | None) -> str:
    """Validate optional phone numbers when non-empty."""
    if value is None:
        return ""
    cleaned = value.strip()
    if not cleaned:
        return ""
    digits = re.sub(r"\D", "", cleaned)
    if not PHONE_PATTERN.match(cleaned) or not (7 <= len(digits) <= 15):
        raise serializers.ValidationError(
            "Enter a valid phone number containing 7 to 15 digits."
        )
    return cleaned
