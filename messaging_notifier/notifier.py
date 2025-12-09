"""Messaging notifier core utilities.

This module contains helpers for working with message content that will
eventually be sent via chat integrations (e.g., Telegram).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import requests
from requests import RequestException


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


def chunk_text(text: str, max_len: int = 4000) -> list[str]:
    """Split ``text`` into chunks no longer than ``max_len`` characters.

    The splitter prefers to break on newline boundaries, then on spaces, and
    only falls back to a hard length cut when no separator is found within
    the allowed window.

    Parameters
    ----------
    text:
        The input text to chunk.
    max_len:
        Maximum length of each chunk; must be positive.

    Returns
    -------
    list[str]
        A list of chunks in original order. For inputs whose length is less
        than or equal to ``max_len``, the list contains a single element
        (the original text).
    """

    if max_len <= 0:
        raise ValueError("max_len must be positive")

    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    remaining = text

    while len(remaining) > max_len:
        break_pos = remaining.rfind("\n", 0, max_len + 1)
        if break_pos == -1:
            break_pos = remaining.rfind(" ", 0, max_len + 1)
        if break_pos <= 0:
            # No natural separator found; hard-cut exactly at max_len.
            end = max_len
        else:
            # Include the separator character in the chunk so that the
            # original text can be reconstructed by joining all chunks.
            end = break_pos + 1 if break_pos < len(remaining) else break_pos
        chunks.append(remaining[:end])
        remaining = remaining[end:]

    if remaining:
        chunks.append(remaining)

    return chunks


def send_telegram_message(text: str, token: str, chat_id: str) -> Dict[str, Any]:
    """Send a message using the Telegram Bot API ``sendMessage`` endpoint.

    Parameters
    ----------
    text:
        The message body to send.
    token:
        Telegram bot token.
    chat_id:
        Identifier of the target chat (user or group).

    Returns
    -------
    dict
        Parsed JSON response from the Telegram API when the request is
        successful and the ``ok`` flag is true.

    Raises
    ------
    RuntimeError
        If the HTTP response status is not 200, if the Telegram API returns
        ``ok: false``, or if a network error occurs.
    """

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    last_response_data: Dict[str, Any] | None = None

    for chunk in chunk_text(text):
        payload = {
            "chat_id": chat_id,
            "text": chunk,
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
        except RequestException as exc:
            raise RuntimeError(f"Error communicating with Telegram API: {exc}") from exc

        if response.status_code != 200:
            raise RuntimeError(
                f"Telegram API request failed with status {response.status_code}: {response.text}"
            )

        data: Dict[str, Any] = response.json()
        if not data.get("ok", False):
            description = data.get("description", "unknown error")
            raise RuntimeError(f"Telegram API responded with error: {description}")

        last_response_data = data

    # If text is empty, chunk_text will still return a single empty-string
    # chunk, so last_response_data will be set on the loop.
    return last_response_data or {}


__all__ = ["read_message_file", "chunk_text", "send_telegram_message"]
