"""Tests for MX lookup logic using dnspython."""

from unittest.mock import MagicMock, patch

import dns.exception
import dns.resolver
import pytest

from email_validator.validator import lookup_mx


@patch("email_validator.validator.dns.resolver.resolve")
def test_lookup_mx_returns_hostnames_on_success(mock_resolve: MagicMock) -> None:
    # Simulate dnspython MX answer objects with an ``exchange`` attribute.
    record1 = MagicMock()
    record1.exchange = "mx1.example.com."
    record2 = MagicMock()
    record2.exchange = "mx2.example.com."
    mock_resolve.return_value = [record1, record2]

    result = lookup_mx("example.com")

    assert result == ["mx1.example.com", "mx2.example.com"]
    mock_resolve.assert_called_once_with("example.com", "MX")


@patch("email_validator.validator.dns.resolver.resolve")
def test_lookup_mx_nxdomain_returns_none(mock_resolve: MagicMock) -> None:
    mock_resolve.side_effect = dns.resolver.NXDOMAIN

    assert lookup_mx("nonexistent.example") is None


@patch("email_validator.validator.dns.resolver.resolve")
def test_lookup_mx_noanswer_returns_empty_list(mock_resolve: MagicMock) -> None:
    mock_resolve.side_effect = dns.resolver.NoAnswer

    assert lookup_mx("no-mx.example") == []


@patch("email_validator.validator.dns.resolver.resolve")
def test_lookup_mx_nonameservers_returns_empty_list(mock_resolve: MagicMock) -> None:
    mock_resolve.side_effect = dns.resolver.NoNameservers

    assert lookup_mx("no-ns.example") == []


@patch("email_validator.validator.dns.resolver.resolve")
def test_lookup_mx_timeout_logs_warning_and_returns_empty(
        mock_resolve: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    mock_resolve.side_effect = dns.exception.Timeout

    with caplog.at_level("WARNING"):
        result = lookup_mx("slow.example")

    assert result == []
    assert "timed out" in caplog.text


def test_lookup_mx_empty_domain_returns_none() -> None:
    assert lookup_mx("   ") is None
