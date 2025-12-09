"""Tests for the run_validation_and_notify helper logic."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from email_validator.validator import EmailStatus
from scripts.run_validation_and_notify import build_validation_summary


@patch("scripts.run_validation_and_notify.classify_email")
def test_build_validation_summary_counts_statuses(mock_classify: MagicMock) -> None:
    emails = ["one@example.com", "two@example.com", "three@example.com"]

    # DOMAIN_VALID, INVALID_FORMAT, DOMAIN_NOT_FOUND
    mock_classify.side_effect = [
        EmailStatus.DOMAIN_VALID,
        EmailStatus.INVALID_FORMAT,
        EmailStatus.DOMAIN_NOT_FOUND,
    ]

    counts, message = build_validation_summary(emails, Path("dummy.txt"))

    assert counts[EmailStatus.DOMAIN_VALID] == 1
    assert counts[EmailStatus.INVALID_FORMAT] == 1
    assert counts[EmailStatus.DOMAIN_NOT_FOUND] == 1
    assert "Total emails: 3" in message
    # Ensure all status lines appear in the message.
    for status in EmailStatus:
        assert status.value in message
