"""Tests for the email validator CLI."""

import json
from pathlib import Path
from typing import List
from unittest.mock import MagicMock, patch

import pytest

from email_validator.cli import main
from email_validator.validator import EmailStatus


@patch("email_validator.cli.classify_email")
def test_cli_single_email_plain_output(mock_classify: MagicMock, capsys: pytest.CaptureFixture) -> None:
    mock_classify.return_value = EmailStatus.DOMAIN_VALID

    exit_code = main(["--email", "user@example.com"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "user@example.com -> domain_valid" in captured.out
    assert captured.err == ""
    mock_classify.assert_called_once_with("user@example.com")


@patch("email_validator.cli.classify_email")
def test_cli_file_input_plain_output(mock_classify: MagicMock, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    emails: List[str] = ["first@example.com", "second@example.com"]
    file_path = tmp_path / "emails.txt"
    file_path.write_text("\n".join(emails), encoding="utf-8")
    mock_classify.side_effect = [EmailStatus.DOMAIN_VALID, EmailStatus.INVALID_FORMAT]

    exit_code = main(["--file", str(file_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "first@example.com -> domain_valid" in captured.out
    assert "second@example.com -> invalid_format" in captured.out
    assert captured.err == ""
    assert mock_classify.call_count == 2


@patch("email_validator.cli.classify_email")
def test_cli_json_output(mock_classify: MagicMock, capsys: pytest.CaptureFixture) -> None:
    mock_classify.return_value = EmailStatus.DOMAIN_VALID

    exit_code = main(["--email", "user@example.com", "--json"])

    captured = capsys.readouterr()
    assert exit_code == 0
    data = json.loads(captured.out)
    assert data == [{"email": "user@example.com", "status": "domain_valid"}]
    assert captured.err == ""


def test_cli_missing_arguments_nonzero_exit(capsys: pytest.CaptureFixture) -> None:
    exit_code = main([])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "specify exactly one of --file or --email" in captured.err


def test_cli_missing_file_nonzero_exit(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    missing_path = tmp_path / "missing.txt"

    exit_code = main(["--file", str(missing_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "could not read input file" in captured.err


@patch("email_validator.cli.classify_email")
def test_cli_internal_error_nonzero_exit(mock_classify: MagicMock, capsys: pytest.CaptureFixture) -> None:
    mock_classify.side_effect = RuntimeError("boom")

    exit_code = main(["--email", "user@example.com"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Error: failed to classify email" in captured.err
    assert "boom" in captured.err
