"""Messaging notifier core utilities.

This module contains helpers for working with message content that will
eventually be sent via chat integrations (e.g., Telegram).
"""

from __future__ import annotations

from pathlib import Path


def read_message_file(path: Path) -> str:
    """Read a UTF-8 text file into a single string.

    Leading whitespace is preserved, while trailing whitespace is stripped
    from the end of the content. This keeps the message tidy when sent to a
    chat service but does not alter the core body text.

    Parameters
    ----------
    path:
        Path to the message file.

    Returns
    -------
    str
        The file contents with trailing whitespace removed.

    Raises
    ------
    FileNotFoundError
        If the file does not exist.
    OSError
        If an error occurs while reading the file.
    """

    content = path.read_text(encoding="utf-8")
    return content.rstrip()


__all__ = ["read_message_file"]

