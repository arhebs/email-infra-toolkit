"""Standalone email domain validator for the Polza test task.

This script is intentionally self-contained and does not depend on the
`email_validator` package in this repository. It is designed to satisfy
the original requirement:

- one `.py` file;
- reads a list of email addresses;
- checks MX records for each domain;
- prints one of the requested Russian status strings.

Usage (from the repo root, after installing `dnspython`):

    python submission/task_1_email_validator.py path/to/emails.txt

Each line in the input file should contain a single email address.
"""

from __future__ import annotations

import argparse
import sys
from enum import Enum
from pathlib import Path
from typing import Iterable, List, Tuple

# Defensive import to prevent crash if dependency is missing. We alias the
# submodules we actually use so that static analyzers see the names in both
# the try and except branches.
try:
    import dns.exception as dns_exception
    import dns.resolver as dns_resolver
except ImportError:
    dns_exception = None  # type: ignore[assignment]
    dns_resolver = None  # type: ignore[assignment]
    sys.stderr.write("Ошибка: не установлен модуль 'dnspython'.\n")
    sys.stderr.write("Установите его командой: pip install dnspython\n")
    sys.exit(1)


class EmailStatus(str, Enum):
    """High-level statuses for email domain validation.

    The string *values* are the exact Russian phrases requested in the
    test assignment. They are what will be printed for each email.
    """

    INVALID_FORMAT = "некорректный формат адреса"
    DOMAIN_NOT_FOUND = "домен отсутствует"
    MX_MISSING_OR_INVALID = "MX-записи отсутствуют или некорректны"
    DOMAIN_VALID = "домен валиден"


def parse_email(email: str) -> Tuple[str, str] | None:
    """Parse an email address into ``(local_part, domain)``."""

    stripped = email.strip()
    if not stripped:
        return None
    if stripped.count("@") != 1:
        return None

    local_part, domain = stripped.split("@", 1)
    if not local_part or not domain:
        return None

    if any(ch.isspace() for ch in local_part) or any(ch.isspace() for ch in domain):
        return None

    return local_part, domain.lower()


def lookup_mx(domain: str) -> List[str] | None:
    """Resolve MX records for a domain."""

    stripped = domain.strip().lower()
    if not stripped:
        return None

    try:
        answers = dns_resolver.resolve(stripped, "MX")
    except dns_resolver.NXDOMAIN:
        return None
    except (dns_resolver.NoAnswer, dns_resolver.NoNameservers):
        return []
    except dns_exception.Timeout:
        # Treat DNS timeouts as "suspicious" MX and classify as
        # "MX-записи отсутствуют или некорректны", but warn the user.
        sys.stderr.write(f"[WARN] DNS timeout while resolving MX for {stripped}\n")
        return []
    except dns_exception.DNSException:
        # Catch syntax errors (e.g., invalid domain labels) and other DNS
        # exceptions to avoid crashing the script.
        return []

    hosts: List[str] = []
    for rdata in answers:
        hosts.append(str(rdata.exchange).rstrip("."))
    return hosts


def classify_email(email: str) -> EmailStatus:
    """Classify an email into one of the high-level statuses."""

    parsed = parse_email(email)
    if parsed is None:
        return EmailStatus.INVALID_FORMAT

    _, domain = parsed
    mx_hosts = lookup_mx(domain)
    if mx_hosts is None:
        return EmailStatus.DOMAIN_NOT_FOUND
    if not mx_hosts:
        return EmailStatus.MX_MISSING_OR_INVALID
    return EmailStatus.DOMAIN_VALID


def _load_emails_from_file(path: Path) -> List[str]:
    """Read non-empty email lines from a UTF-8 text file."""

    content = path.read_text(encoding="utf-8")
    emails: List[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped:
            emails.append(stripped)
    return emails


def run(path: Path) -> int:
    """Validate all emails from ``path`` and print statuses."""

    try:
        emails = _load_emails_from_file(path)
    except FileNotFoundError:
        sys.stderr.write(f"Ошибка: файл не найден: {path}\n")
        return 1
    except OSError as exc:
        sys.stderr.write(f"Ошибка: не удалось прочитать файл '{path}': {exc}\n")
        return 1

    if not emails:
        sys.stdout.write("В файле нет адресов для проверки.\n")
        return 0

    for email in emails:
        status = classify_email(email)
        sys.stdout.write(f"{email} -> {status.value}\n")

    return 0


def main(argv: Iterable[str] | None = None) -> int:
    """Entry point for command-line execution."""

    parser = argparse.ArgumentParser(
        description="Проверка email-доменов по MX-записям (один .py-файл, русские статусы)."
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Путь к текстовому файлу с email-адресами (по одному адресу на строку).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    return run(args.file)


if __name__ == "__main__":
    raise SystemExit(main())
