"""Command-line interface for the email validator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

from .validator import EmailStatus, classify_email


def _build_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser for the CLI."""

    parser = argparse.ArgumentParser(
        description="Validate email addresses using DNS/MX lookups."
    )
    parser.add_argument(
        "--file",
        type=Path,
        help="Path to a file containing one email address per line.",
    )
    parser.add_argument(
        "--email",
        help="Single email address to validate.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON list instead of plain text.",
    )
    return parser


def _load_emails_from_file(path: Path) -> List[str]:
    """Load non-empty email lines from a UTF-8 text file.

    Raises a ``RuntimeError`` with a user-friendly message when the file
    cannot be read.
    """

    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"could not read input file '{path}': {exc}") from exc

    emails: List[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped:
            emails.append(stripped)
    return emails


def _validate_args(args: argparse.Namespace) -> Tuple[List[str], bool]:
    """Validate parsed CLI arguments and derive email list and JSON flag.

    Ensures that exactly one of ``--file`` or ``--email`` is provided and
    returns a tuple ``(emails, as_json)``.
    """

    if bool(args.file) == bool(args.email):
        raise RuntimeError("specify exactly one of --file or --email")

    if args.file is not None:
        emails = _load_emails_from_file(args.file)
    else:
        emails = [args.email]

    return emails, bool(args.json)


def _classify_emails(emails: Iterable[str]) -> List[Tuple[str, EmailStatus]]:
    """Classify a sequence of email addresses.

    Wraps :func:`classify_email` and converts any unexpected error into a
    ``RuntimeError`` so the CLI can surface a clear, consistent message.
    """

    results: List[Tuple[str, EmailStatus]] = []
    for email in emails:
        try:
            status = classify_email(email)
        except Exception as exc:
            raise RuntimeError(f"failed to classify email '{email}': {exc}") from exc
        results.append((email, status))
    return results


def _print_results_plain(results: Iterable[Tuple[str, EmailStatus]]) -> None:
    """Print results as ``email -> status`` lines."""

    for email, status in results:
        sys.stdout.write(f"{email} -> {status.value}\n")


def _print_results_json(results: Iterable[Tuple[str, EmailStatus]]) -> None:
    """Print results as a JSON list to stdout."""

    payload = [{"email": email, "status": status.value} for email, status in results]
    json.dump(payload, sys.stdout)
    sys.stdout.write("\n")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the email validator CLI.

    Parameters
    ----------
    argv:
        Optional list of arguments; when omitted, ``sys.argv[1:]`` is used
        via ``argparse``'s default behavior.

    Returns
    -------
    int
        POSIX-style exit code (``0`` for success, non-zero for errors).
    """

    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
        emails, as_json = _validate_args(args)
        if not emails:
            sys.stdout.write("No emails to process.\n")
            return 0

        classified = _classify_emails(emails)
        if as_json:
            _print_results_json(classified)
        else:
            _print_results_plain(classified)
        return 0
    except RuntimeError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    except Exception as exc:  # pragma: no cover - defensive guard
        sys.stderr.write(f"Unexpected error: {exc}\n")
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
