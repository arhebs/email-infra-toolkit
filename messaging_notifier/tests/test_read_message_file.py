"""Tests for the read_message_file helper."""

from pathlib import Path

import pytest

from messaging_notifier.notifier import read_message_file


def test_read_message_file_normal_file(tmp_path: Path) -> None:
    file_path = tmp_path / "message.txt"
    file_path.write_text("Hello\nWorld\n", encoding="utf-8")

    content = read_message_file(file_path)

    # Trailing newline is stripped, but internal newlines are preserved.
    assert content == "Hello\nWorld"


def test_read_message_file_missing_file_raises(tmp_path: Path) -> None:
    missing_path = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError):
        read_message_file(missing_path)


def test_read_message_file_empty_file(tmp_path: Path) -> None:
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")

    content = read_message_file(file_path)

    # Empty file should simply return an empty string.
    assert content == ""

