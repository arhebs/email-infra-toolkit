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
    payload = {
        "chat_id": chat_id,
        "text": text,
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

    return data


__all__ = ["read_message_file", "send_telegram_message"]

