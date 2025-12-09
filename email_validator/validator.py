"""Core email parsing and status models.

This module provides basic utilities for working with email addresses:

- ``EmailStatus``: canonical classification outcomes used throughout the toolkit.
- ``parse_email``: lightweight parser that extracts local part and domain.
- ``normalize_email``: helper to produce a normalized email string.
"""

from __future__ import annotations

from enum import Enum
from typing import Tuple


class EmailStatus(str, Enum):
    """Canonical statuses for email validation results.

    The string values are stable, machine-readable identifiers that are used
    by the CLI and any downstream tooling.
    """

    INVALID_FORMAT = "invalid_format"
    DOMAIN_NOT_FOUND = "domain_not_found"
    MX_MISSING_OR_INVALID = "mx_missing_or_invalid"
    DOMAIN_VALID = "domain_valid"


def parse_email(email: str) -> Tuple[str, str] | None:
    """Parse an email address into ``(local_part, domain)``.

    The parsing here is intentionally conservative and focused on the needs of
    domain/MX validation rather than full RFC compliance.

    Rules:
    - Leading and trailing whitespace is ignored.
    - The address must contain exactly one ``"@"`` character.
    - Both local part and domain must be non-empty and contain no whitespace.
    - The returned domain is lowercased for consistent downstream use.

    Returns ``None`` when the format is considered invalid.
    """

    stripped = email.strip()
    if not stripped:
        return None
    if stripped.count("@") != 1:
        return None

    local_part, domain = stripped.split("@", 1)
    if not local_part or not domain:
        return None

    # Reject any whitespace within the address parts.
    if any(ch.isspace() for ch in local_part) or any(ch.isspace() for ch in domain):
        return None

    return local_part, domain.lower()


def normalize_email(email: str) -> str:
    """Return a normalized representation of ``email``.

    Current normalization strategy:
    - Strip leading/trailing whitespace.
    - If the address parses successfully, lower-case the domain while
      preserving the local part exactly as provided.
    - If parsing fails, return the stripped original string unchanged.
    """

    stripped = email.strip()
    parsed = parse_email(stripped)
    if parsed is None:
        return stripped

    local_part, domain = parsed
    return f"{local_part}@{domain}"


__all__ = ["EmailStatus", "parse_email", "normalize_email"]

