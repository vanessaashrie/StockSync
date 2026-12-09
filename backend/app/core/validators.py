"""Shared input validation and normalization helpers."""

import re

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_phone_number(raw: str) -> str:
    """Normalize Indian and international phone numbers to E.164-like +<digits> format."""
    cleaned = re.sub(r"[\s\-().]", "", raw.strip())
    if not cleaned:
        raise ValueError("Phone number is required.")

    if cleaned.startswith("+"):
        digits = cleaned[1:]
        if not digits.isdigit() or not (10 <= len(digits) <= 15):
            raise ValueError(
                "Enter a valid phone number with 10 to 15 digits (e.g. +919876543210)."
            )
        return f"+{digits}"

    if not cleaned.isdigit():
        raise ValueError("Phone number may only contain digits, spaces, hyphens, or a leading '+'.")

    if len(cleaned) == 10:
        return f"+91{cleaned}"
    if len(cleaned) == 11 and cleaned.startswith("0"):
        return f"+91{cleaned[1:]}"
    if len(cleaned) == 12 and cleaned.startswith("91"):
        return f"+{cleaned}"
    if 10 <= len(cleaned) <= 15:
        return f"+{cleaned}"

    raise ValueError(
        "Enter a valid 10-digit mobile number or international number with country code."
    )


def validate_optional_email(raw: str | None) -> str | None:
    """Trim, lowercase, and validate an optional email address."""
    if raw is None:
        return None
    cleaned = raw.strip().lower()
    if not cleaned:
        return None
    if not _EMAIL_RE.match(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned
