# Email Infrastructure & Messaging Toolkit

## 👋 For the Reviewer (Test Task Deliverables)

This repository contains the solution for the "Polza Outreach Engine" technical task. The specific requested artifacts
are collected in the `submission/` folder:

1. **Email Validator** – `submission/task_1_email_validator.py`  
   Single-file script that reads emails, checks MX records, and prints the exact Russian status strings from the task.
2. **Telegram Notifier** – `submission/task_2_notifier.py`  
   Standalone notifier that reads a `.txt` file and sends it to a Telegram chat via a bot, with chunking and
   rate-limiting.
3. **Architecture Overview** – `submission/task_3_architecture.md`  
   Executive summary of an outreach system for ~1200 sender inboxes.

You can review just those three files for the original task, or explore the full modular toolkit and documentation
described below.

---

Toolkit for validating email domains and sending chat notifications (e.g., via Telegram) as part of an email outreach
infrastructure.

The repo contains two small, focused Python tools:

- **Email validator** (`email_validator`): parses email addresses, checks their domains via DNS/MX, and classifies
  them into machine-readable statuses.
- **Messaging notifier** (`messaging_notifier`): reads a text file and sends its contents to a Telegram chat using a bot
  token and chat ID, handling long messages via chunking.

Both are implemented as importable libraries with simple CLIs and are covered by tests.

---

## Install & Setup

1. **Clone the repository**

   ```bash
   git clone <your-fork-or-repo-url>
   cd email-infra-toolkit
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/macOS
   # .venv\\Scripts\\activate  # Windows (PowerShell or cmd)
   ```

3. **Install Python dependencies**

   ```bash
   pip install -r requirements.txt
   ```

You can now run tests and both CLIs directly with `python -m ...`.

---

## Email Validator Usage

The email validator lives in the `email_validator` package and exposes a CLI at `email_validator.cli`.

### Classifications

Each email is classified into one of four canonical statuses via `EmailStatus`:

- `invalid_format` – the address failed basic parsing (e.g. missing `@`, whitespace in the domain, etc.).
- `domain_not_found` – the domain does not exist (DNS `NXDOMAIN`).
- `mx_missing_or_invalid` – the domain exists but has no usable MX records or DNS returns an error such as `NoAnswer`.
- `domain_valid` – the domain exists and returns at least one MX record.

These status strings are stable and intended to be machine-consumed.

### Example inputs

An example file is provided at `examples/emails.txt`:

```text
valid@example.com
INVALID_FORMAT
no-mx-domain.example
nonexistent-domain.invalid
```

### Run the CLI

From the project root (with your virtual environment activated):

- **Validate emails from a file**

  ```bash
  python -m email_validator.cli --file examples/emails.txt
  ```

  Output (example):

  ```text
  valid@example.com -> domain_valid
  INVALID_FORMAT -> invalid_format
  no-mx-domain.example -> mx_missing_or_invalid
  nonexistent-domain.invalid -> domain_not_found
  ```

  Actual results will depend on live DNS for the domains you test.

- **Validate a single email**

  ```bash
  python -m email_validator.cli --email "user@example.com"
  ```

- **JSON output**

  Add the `--json` flag to get machine-readable output:

  ```bash
  python -m email_validator.cli --file examples/emails.txt --json
  ```

  Example shape:

  ```json
  [
    {"email": "valid@example.com", "status": "domain_valid"},
    {"email": "INVALID_FORMAT", "status": "invalid_format"}
  ]
  ```

### Exit codes

- `0` – processing completed successfully (even if some individual emails are invalid or have bad domains).
- `1` – input file missing or unreadable, invalid arguments (neither `--file` nor `--email`), or an internal error
  prevented processing.

---

## Messaging Notifier (Telegram) Usage

The messaging notifier lives in the `messaging_notifier` package with a CLI at `messaging_notifier.cli`. It reads a text
file, then sends its contents to a Telegram chat using the Bot API `sendMessage` endpoint.

### Configure Telegram bot & chat

1. Create a bot with [@BotFather](https://t.me/BotFather) and obtain your bot token.
2. Get the chat ID of the destination chat (e.g., by sending a message and using a helper bot or API call).
3. Export the configuration as environment variables:

   ```bash
   export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   export TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
   ```

   On Windows PowerShell:

   ```powershell
   $env:TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   $env:TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
   ```

### Example message file

An example message file is provided at `messaging_notifier/message.txt`:

```text
This is an example notification message.
```

### Run the CLI

With your virtual environment activated and env vars set:

- **Send the default example message**

  ```bash
  python -m messaging_notifier.cli
  ```

  This uses the default `--file messaging_notifier/message.txt`. On success, it prints:

  ```text
  Message sent successfully.
  ```

- **Specify a custom message file**

  ```bash
  python -m messaging_notifier.cli --file path/to/your_message.txt
  ```

- **Dry-run (no send)**

  To inspect what would be sent without hitting the Telegram API:

  ```bash
  python -m messaging_notifier.cli --file messaging_notifier/message.txt --dry-run
  ```

  This prints the message content to stdout and exits with code `0`, without making any HTTP requests, even if the file
  is empty.

### Long messages

If the message text is longer than Telegram’s message size limit (~4096 characters), the notifier:

- Splits the text into chunks (by newline/space where possible, or by length).
- Sends each chunk sequentially via `send_telegram_message`.

You do not need to change your usage; the chunking is handled internally.

### Exit codes

- `0` – configuration loaded, file read successfully, and either:
    - message sent successfully, or
    - `--dry-run` completed, or
    - message file was empty and send was skipped.
- `1` – any of:
    - `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` missing.
    - message file missing or unreadable.
    - Telegram API call fails (non-200 response, `ok: false`, or network error).

---

## Running Tests

The project uses `pytest` with tests colocated under each package:

- Email validator tests: `email_validator/tests/`
- Messaging notifier tests: `messaging_notifier/tests/`

From the project root, run:

```bash
pytest
```

Or run package-specific tests, for example:

```bash
pytest email_validator/tests
pytest messaging_notifier/tests
```

All tests should pass after running `pip install -r requirements.txt`.

---

## Architecture & Further Reading

For a deeper look at the broader email outreach system (beyond these small tools), including:

- Control plane, scheduler, queue, worker pool, providers, and monitoring.
- Warmup and rotation strategy for large numbers of sender inboxes.
- Cost/risk considerations for operating ~1200 active inboxes.

See:

- `docs/architecture.md` – high-level architecture write-up and diagram.

---

## Project Status

This repository is **fully runnable end-to-end**:

- All core features described in the spec for the initial toolkit are implemented:
    - Email parsing, MX lookup, and classification with a tested CLI.
    - File-based Telegram notifier with chunking, a CLI, and error handling.
    - Containerization (Dockerfile + docker-compose) and GitHub Actions CI.
- The conceptual outreach architecture (control plane, scheduler, queue, workers, providers, monitoring) is documented
  in `docs/architecture.md` but **not** implemented as code in this repo.

To run through the happy path:

1. Validate the example emails:

   ```bash
   python -m email_validator.cli --file examples/emails.txt
   ```

2. Send the example message to Telegram (with real credentials):

   ```bash
   export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   export TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
   python -m messaging_notifier.cli --file messaging_notifier/message.txt
   ```

3. Run the end-to-end demo script to validate and notify:

   ```bash
   export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
   export TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
   python scripts/run_validation_and_notify.py
   ```

---

## How This Demonstrates Skills

This toolkit is intentionally small but demonstrates several production-oriented skills:

- **Python application design**
    - Clean separation between reusable library code and thin CLI wrappers.
    - Use of enums and canonical status strings for machine-readable outputs.
- **DNS and API integrations**
    - Practical use of `dnspython` for MX lookups with explicit exception mapping.
    - `requests`-based integration with the Telegram Bot API, including structured error handling.
- **Testing discipline**
    - Pytest-based unit tests for all major behaviors:
        - Email parsing, MX lookup, classification.
        - File reading, chunking, Telegram sending, and both CLIs.
        - End-to-end summary-building helper for the demo script.
    - Use of `unittest.mock` and `capsys` to avoid real network and to assert CLI behavior.
- **Infrastructure & CI**
    - Dockerfile + docker-compose to run tests and CLIs in a containerized environment.
    - GitHub Actions workflow that runs tests on multiple Python versions.
- **System design & documentation**
    - `docs/architecture.md` and the Mermaid diagram in `docs/diagrams/` describe a realistic architecture for operating
      ~1200 cold-email inboxes with warmup, rotation, and monitoring.
