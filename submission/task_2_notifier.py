"""Standalone Telegram notifier for the Polza test task.

Sends the contents of a text file to a Telegram chat via a Bot.
Handles messages longer than 4096 characters by chunking them.
Includes rate-limiting protection between chunks.

Usage:
    export TELEGRAM_BOT_TOKEN="123:ABC..."
    export TELEGRAM_CHAT_ID="987654321"
    python submission/task_2_notifier.py path/to/message.txt

Options:
    --dry-run   Print what would be sent without actually calling the API.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List

try:
    import requests
    from requests import RequestException
except ImportError:
    # Define placeholders so static analyzers know the names exist; the
    # process exits immediately afterwards so they are never used.
    requests = None  # type: ignore[assignment]
    RequestException = Exception  # type: ignore[assignment]
    sys.stderr.write("Error: 'requests' module not found.\n")
    sys.stderr.write("Please run: pip install requests\n")
    sys.exit(1)


def read_message_file(path: Path) -> str:
    """Read message content from a file, handling errors."""
    if not path.exists():
        raise FileNotFoundError(f"Message file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


def chunk_text(text: str, max_len: int = 4000) -> List[str]:
    """Split text into chunks that fit within Telegram's limit (4096 chars).

    Using 4000 to be safe.
    """
    if len(text) <= max_len:
        return [text]

    chunks: List[str] = []
    for i in range(0, len(text), max_len):
        chunks.append(text[i: i + max_len])
    return chunks


def send_telegram_message(text: str, token: str, chat_id: str) -> Dict[str, Any]:
    """Send a message using the Telegram Bot API `sendMessage` endpoint.

    Splits long messages and respects basic rate limiting.
    """
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    last_response_data: Dict[str, Any] | None = None

    chunks = chunk_text(text)
    total_chunks = len(chunks)

    for i, chunk in enumerate(chunks):
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            # parse_mode is intentionally omitted to avoid Markdown errors
            # with log files containing underscores or special chars.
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

        # Rate Limiting: Sleep between chunks to avoid hitting 429 Too Many Requests
        # if the file is large.
        if i < total_chunks - 1:
            time.sleep(1)

    return last_response_data or {}


def main(argv: Iterable[str] | None = None) -> int:
    """CLI entry point for the standalone Telegram notifier."""

    parser = argparse.ArgumentParser(description="Send text file content to Telegram.")
    parser.add_argument("file", type=Path, help="Path to the message text file.")
    parser.add_argument("--dry-run", action="store_true", help="Print message instead of sending.")

    args = parser.parse_args(list(argv) if argv is not None else None)

    # 1. Read File
    try:
        text = read_message_file(args.file)
        if not text:
            print(f"Warning: File '{args.file}' is empty. Nothing to send.")
            return 0
    except Exception as e:
        sys.stderr.write(f"Error reading file: {e}\n")
        return 1

    # 2. Configure Credentials
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if args.dry_run:
        print(f"--- DRY RUN (Target Chat ID: {chat_id or 'Not Set'}) ---")
        print(text)
        print("--- END DRY RUN ---")
        return 0

    if not token or not chat_id:
        sys.stderr.write(
            "Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables are required.\n"
        )
        return 1

    # 3. Send
    print(f"Sending message from '{args.file}'...")
    try:
        send_telegram_message(text, token, chat_id)
        print("Success: Message sent.")
        return 0
    except Exception as e:
        sys.stderr.write(f"Error sending message: {e}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
