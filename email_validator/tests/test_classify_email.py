"""Tests for high-level email classification."""

from unittest.mock import MagicMock, patch

import pytest

from email_validator.validator import EmailStatus, classify_email


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "no-at-symbol",
        "user@@example.com",
        "@example.com",
        "user@",
    ],
)
def test_classify_email_invalid_format(raw: str) -> None:
    assert classify_email(raw) is EmailStatus.INVALID_FORMAT


@patch("email_validator.validator.lookup_mx")
def test_classify_email_domain_not_found(mock_lookup_mx: MagicMock) -> None:
    mock_lookup_mx.return_value = None

    status = classify_email("user@nonexistent.example")

    assert status is EmailStatus.DOMAIN_NOT_FOUND
    mock_lookup_mx.assert_called_once_with("nonexistent.example")


@patch("email_validator.validator.lookup_mx")
def test_classify_email_mx_missing_or_invalid(mock_lookup_mx: MagicMock) -> None:
    mock_lookup_mx.return_value = []

    status = classify_email("user@no-mx.example")

    assert status is EmailStatus.MX_MISSING_OR_INVALID
    mock_lookup_mx.assert_called_once_with("no-mx.example")


@patch("email_validator.validator.lookup_mx")
def test_classify_email_domain_valid(mock_lookup_mx: MagicMock) -> None:
    mock_lookup_mx.return_value = ["mx1.example.com"]

    status = classify_email("user@example.com")

    assert status is EmailStatus.DOMAIN_VALID
    mock_lookup_mx.assert_called_once_with("example.com")

