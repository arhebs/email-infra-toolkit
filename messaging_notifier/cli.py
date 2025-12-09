"""Command-line interface for the messaging notifier."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

from .notifier import read_message_file, send_telegram_message


def _build_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser for the notifier CLI."""

    parser = argparse.ArgumentParser(
        description="Send the contents of a text file to a Telegram chat."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=Path("messaging_notifier/message.txt"),
        help="Path to the message file (default: messaging_notifier/message.txt).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the message content but do not send it.",
    )
    return parser


def _load_env_config() -> tuple[str, str]:
    """Load Telegram configuration from environment variables.

    Returns
    -------
    (token, chat_id)

    Raises
    ------
    RuntimeError
        If any required environment variable is missing.
    """

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    missing = []
    if not token:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not chat_id:
        missing.append("TELEGRAM_CHAT_ID")
    if missing:
        raise RuntimeError(
            f"Missing required environment variables: {', '.join(missing)}"
        )
    return token, chat_id


def main(argv: Sequence[str] | None = None) -> int:
    """Run the messaging notifier CLI.

    Parameters
    ----------
    argv:
        Optional list of arguments; when omitted, argparse will consume
        ``sys.argv[1:]``.

    Returns
    -------
    int
        POSIX-style exit code (``0`` for success, non-zero for errors).
    """

    parser = _build_parser()
    try:
        args = parser.parse_args(argv)

        # Load configuration early so that both normal and dry-run modes
        # surface configuration issues consistently.
        token, chat_id = _load_env_config()

        try:
            message = read_message_file(args.file)
        except FileNotFoundError as exc:
            raise RuntimeError(f"Message file not found: {args.file}") from exc
        except OSError as exc:
            raise RuntimeError(f"Could not read message file '{args.file}': {exc}") from exc

        if args.dry_run:
            # In dry-run mode, just print the message content. Even if the
            # file is empty, this is treated as a successful run.
            if message:
                sys.stdout.write(message + "\n")
            else:
                sys.stdout.write("(message file is empty)\n")
            return 0

        if not message:
            # Empty file: treat as non-fatal and exit successfully, skipping
            # an API call.
            sys.stdout.write("Message file is empty; nothing to send.\n")
            return 0

        # Attempt to send the message; errors are surfaced as RuntimeError
        # from send_telegram_message.
        send_telegram_message(message, token=token, chat_id=chat_id)
        sys.stdout.write("Message sent successfully.\n")
        return 0
    except RuntimeError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    except Exception as exc:  # pragma: no cover - defensive guard
        sys.stderr.write(f"Unexpected error: {exc}\n")
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

