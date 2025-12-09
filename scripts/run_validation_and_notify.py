"""End-to-end demo: validate emails then send a summary notification.

This script ties together the two main modules in this repo:

- ``email_validator`` – used here to classify email addresses from
  ``examples/emails.txt``.
- ``messaging_notifier`` – used to send a summary to Telegram via the
  Bot API.

Usage (from project root):

.. code-block:: bash

    export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
    export TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
    python scripts/run_validation_and_notify.py
"""

from __future__ import annotations

import os
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable, Mapping

# Allow running as "python scripts/run_validation_and_notify.py" by ensuring
# the repository root is on sys.path so that `email_validator` and
# `messaging_notifier` can be imported.
if __name__ == "__main__" and __package__ is None:  # pragma: no cover - path fix
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from email_validator.validator import EmailStatus, classify_email
from messaging_notifier.notifier import send_telegram_message

EXAMPLES_PATH = Path("examples/emails.txt")


def _load_emails_from_file(path: Path) -> list[str]:
    """Load non-empty email lines from a UTF-8 text file."""

    content = path.read_text(encoding="utf-8")
    emails: list[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped:
            emails.append(stripped)
    return emails


def build_validation_summary(emails: Iterable[str], source: Path) -> tuple[Mapping[EmailStatus, int], str]:
    """Classify ``emails`` and build a human-readable summary message.

    Returns a tuple ``(counts, message)`` where:

    - ``counts`` is a mapping from :class:`EmailStatus` to occurrence count.
    - ``message`` is a multi-line string suitable for sending via chat.
    """

    counts: Counter[EmailStatus] = Counter()
    total = 0
    for email in emails:
        status = classify_email(email)
        counts[status] += 1
        total += 1

    lines: list[str] = [f"Email validation summary for {source}", f"Total emails: {total}"]
    for status in EmailStatus:
        lines.append(f"{status.value}: {counts.get(status, 0)}")

    message = "\n".join(lines)
    return counts, message


def _load_telegram_config() -> tuple[str, str]:
    """Load Telegram configuration from environment variables."""

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    missing: list[str] = []
    if not token:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not chat_id:
        missing.append("TELEGRAM_CHAT_ID")
    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}"
        )
    return token, chat_id


def main() -> int:
    """Run the end-to-end validation and notification demo."""

    try:
        emails = _load_emails_from_file(EXAMPLES_PATH)
    except FileNotFoundError:
        print(f"Error: examples file not found at {EXAMPLES_PATH}")
        return 1
    except OSError as exc:
        print(f"Error: could not read examples file '{EXAMPLES_PATH}': {exc}")
        return 1

    if not emails:
        print(f"No emails found in {EXAMPLES_PATH}; nothing to validate.")
        return 0

    counts, summary = build_validation_summary(emails, EXAMPLES_PATH)
    print(summary)

    try:
        token, chat_id = _load_telegram_config()
    except RuntimeError as exc:
        print(f"Error: {exc}")
        return 1

    try:
        send_telegram_message(summary, token=token, chat_id=chat_id)
    except RuntimeError as exc:
        print(f"Error: failed to send summary to Telegram: {exc}")
        return 1

    print("Summary sent to Telegram.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
