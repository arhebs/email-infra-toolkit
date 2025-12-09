"""Tests for email parsing and normalization helpers."""

import pytest

from email_validator.validator import normalize_email, parse_email


@pytest.mark.parametrize(
    "raw,expected_local,expected_domain",
    [
        ("user@example.com", "user", "example.com"),
        ("USER@Example.COM", "USER", "example.com"),
        ("  user@example.com  ", "user", "example.com"),
    ],
)
def test_parse_email_valid_addresses(raw: str, expected_local: str, expected_domain: str) -> None:
    local, domain = parse_email(raw)
    assert local == expected_local
    assert domain == expected_domain


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "no-at-symbol",
        "user@@example.com",
        "@example.com",
        "user@",
        "@",
        "user example@example.com",
        "user@exa mple.com",
    ],
)
def test_parse_email_invalid_formats(raw: str) -> None:
    assert parse_email(raw) is None


def test_normalize_email_trims_and_lowercases_domain() -> None:
    assert normalize_email("  USER@Example.COM  ") == "USER@example.com"


def test_normalize_email_invalid_returns_stripped_original() -> None:
    assert normalize_email("not-an-email") == "not-an-email"
