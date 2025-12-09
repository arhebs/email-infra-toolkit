"""Tests for the messaging notifier CLI."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from messaging_notifier.cli import main


@patch("messaging_notifier.cli.send_telegram_message")
def test_cli_success_send_with_env_and_file(mock_send: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                            capsys: pytest.CaptureFixture) -> None:
    file_path = tmp_path / "message.txt"
    file_path.write_text("Hello, world!", encoding="utf-8")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "CHAT_ID")

    exit_code = main(["--file", str(file_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Message sent successfully." in captured.out
    assert captured.err == ""
    mock_send.assert_called_once_with("Hello, world!", token="TOKEN", chat_id="CHAT_ID")


@patch("messaging_notifier.cli.send_telegram_message")
def test_cli_dry_run_prints_message_without_sending(mock_send: MagicMock, tmp_path: Path,
                                                    monkeypatch: pytest.MonkeyPatch,
                                                    capsys: pytest.CaptureFixture) -> None:
    file_path = tmp_path / "message.txt"
    file_path.write_text("Dry run message", encoding="utf-8")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "CHAT_ID")

    exit_code = main(["--file", str(file_path), "--dry-run"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Dry run message" in captured.out
    assert captured.err == ""
    mock_send.assert_not_called()


def test_cli_missing_env_vars_nonzero_exit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                           capsys: pytest.CaptureFixture) -> None:
    file_path = tmp_path / "message.txt"
    file_path.write_text("Hello", encoding="utf-8")

    # Ensure env vars are not set.
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)

    exit_code = main(["--file", str(file_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Missing required environment variables" in captured.err


def test_cli_file_not_found_nonzero_exit(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture,
                                         tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.txt"

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "CHAT_ID")

    exit_code = main(["--file", str(missing_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Message file not found" in captured.err


@patch("messaging_notifier.cli.send_telegram_message")
def test_cli_api_error_nonzero_exit(mock_send: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                    capsys: pytest.CaptureFixture) -> None:
    file_path = tmp_path / "message.txt"
    file_path.write_text("Hello", encoding="utf-8")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "CHAT_ID")
    mock_send.side_effect = RuntimeError("API error")

    exit_code = main(["--file", str(file_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Error: API error" in captured.err


@patch("messaging_notifier.cli.send_telegram_message")
def test_cli_empty_file_skips_send_and_succeeds(mock_send: MagicMock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                capsys: pytest.CaptureFixture) -> None:
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "CHAT_ID")

    exit_code = main(["--file", str(file_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Message file is empty; nothing to send." in captured.out
    assert captured.err == ""
    mock_send.assert_not_called()
