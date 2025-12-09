"""Core email parsing and status models.

This module provides basic utilities for working with email addresses:

- ``EmailStatus``: canonical classification outcomes used throughout the toolkit.
- ``parse_email``: lightweight parser that extracts local part and domain.
- ``normalize_email``: helper to produce a normalized email string.
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Tuple

import dns.exception
import dns.resolver

logger = logging.getLogger(__name__)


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


def lookup_mx(domain: str) -> list[str] | None:
    """Resolve MX records for ``domain``.

    Returns
    -------
    list[str] | None
        - A list of MX hostnames (without the trailing dot) on success.
        - An empty list when the domain exists but has no usable MX records
          or when the DNS server returns ``NoAnswer`` / ``NoNameservers``.
        - ``None`` when the domain does not exist (``NXDOMAIN``) or the input
          domain is empty/whitespace.

    Notes
    -----
    DNS timeouts are treated as a transient failure: a warning is logged and
    an empty list is returned so callers can decide how to classify the
    condition (e.g. as ``mx_missing_or_invalid``).
    """

    stripped = domain.strip().lower()
    if not stripped:
        return None

    try:
        answers = dns.resolver.resolve(stripped, "MX")
    except dns.resolver.NXDOMAIN:
        return None
    except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        return []
    except dns.exception.Timeout:
        logger.warning("DNS lookup for MX records timed out for domain %s", stripped)
        return []

    hosts: list[str] = []
    for rdata in answers:
        # dnspython MX records expose an ``exchange`` attribute which is a
        # DNS name; convert to string and strip the trailing dot.
        host = str(rdata.exchange).rstrip(".")
        hosts.append(host)
    return hosts


__all__ = ["EmailStatus", "parse_email", "normalize_email", "lookup_mx"]
