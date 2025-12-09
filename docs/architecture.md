# Outreach Infrastructure Architecture – 1200 Inbox Scale

This document describes a **provider-agnostic architecture** for running at least **1200 active cold-email sender
inboxes** while preserving deliverability, controlling cost, and keeping operational risk manageable.

The runtime code in this repo (`email_validator` and `messaging_notifier`) represents just two small building blocks of
this larger system:

- `email_validator` – validates recipient domains and MX records **before** they enter campaigns.
- `messaging_notifier` – sends operational notifications (e.g. validation summaries, alert messages) to Telegram.

Everything else here is conceptual, intended to show how you would integrate these tools into a real outreach platform.

---

## 1. Problem Statement & Constraints

We want to operate **~1200 dedicated sender inboxes** for cold outreach (e.g. B2B sales, partnership campaigns) with
the following constraints:

- **Deliverability-first**
    - Warm up new domains and inboxes gradually.
    - Keep per-inbox daily send volumes conservative (e.g. 40–60 cold emails/day once warmed).
    - Detect and react to bounce/spam complaints quickly.
- **Provider-agnostic**
    - Mix different mailbox providers (Google Workspace, Microsoft 365, third-party SMTP, etc.).
    - Avoid single-vendor lock-in or correlated risk.
- **Cost-aware**
    - Thousands of inboxes are expensive if all are on premium providers.
    - Use a **tiered strategy**: some high-reputation premium domains + a larger fleet on lower-cost providers.
- **Operationally tractable**
    - Central control plane for defining campaigns and quotas.
    - Queue/worker model for high throughput without overloading providers.
    - Instrumentation for monitoring and alerting.

---

## 2. High-Level Architecture

At a high level, the system looks like this:

```mermaid
flowchart LR
    Sources[Lead Sources / CRM] --> API[Control Plane / API]
    API --> Scheduler[Campaign Scheduler & Rules Engine]
    Scheduler --> Queue[Send Job Queue]
    Queue --> Workers[Mailer Workers]
    Workers --> Providers[Email Providers / SMTP Relays]
    Providers --> Recipients[Recipients / Inboxes]

    Providers --> Events[Webhook & Event Ingestion]
    Events --> Metrics[Metrics & Monitoring]
    Metrics --> API
```

- **Control Plane / API**
    - Manages clients, campaigns, domains, mailboxes, and quotas.
    - Exposes admin UI / API for operations teams.
- **Scheduler / Campaign Engine**
    - Turns campaigns and targeting rules into concrete “send email” jobs.
    - Respects per-inbox / per-domain quotas and warmup rules.
- **Queue**
    - Durable buffer (e.g. RabbitMQ, SQS, Kafka) holding jobs waiting to be sent.
- **Worker Pool**
    - Horizontally scalable workers that pull jobs from the queue and call external providers (SMTP / APIs).
    - Enforces per-inbox rate limits and backoff on errors.
- **Providers / SMTP Relays**
    - Email provider APIs and SMTP relays (Google, Microsoft, dedicated SMTP providers, etc.).
    - Return status codes and events (bounces, complaints, opens, clicks).
- **Events & Monitoring**
    - Webhook receivers and log ingestion pipelines.
    - Metrics, dashboards, and alerts on deliverability and throughput.
- **Data Plane (DB)**
    - PostgreSQL (or similar) storing clients, campaigns, domains, mailboxes, jobs, and events.

The code in this repo would typically be used:

- **Upstream** – `email_validator` runs as a batch job or API service to clean lists before they become
  `campaign_targets`.
- **Side-channel** – `messaging_notifier` sends operational summaries or alerts (e.g., “bounce rate > 8% on domain X”).

---

## 3. Core Components

### 3.1 Control Plane / API

**Responsibilities**

- Define **clients**, **campaigns**, **domains**, and **mailboxes**.
- Attach per-inbox and per-domain **quotas** and **warmup policies**.
- Manage **campaign targets** (recipient lists) and their statuses.

**Key entities (matching the spec’s conceptual schema)**

- `clients`: owners of campaigns.
- `campaigns`: sets of emails with shared messaging and scheduling.
- `domains`: sending domains and their warmup/health status.
- `mailboxes`: individual sender inboxes tied to domains and providers.
- `campaign_targets`: recipient emails and their latest send status.
- `send_jobs`: concrete units of work created by the scheduler for workers.
- `events`: delivery/bounce/complaint/open/click/reply events.

The control plane is the **source of truth** for:

- Which inboxes are allowed to send.
- How many emails per day per inbox/domain.
- Which campaigns are running, paused, or completed.

### 3.2 Campaign Scheduler & Rules Engine

**Responsibilities**

- Turn high-level campaign definitions into a stream of **send jobs**.
- Enforce:
    - Per-inbox daily send caps.
    - Per-domain caps.
    - Time-of-day windows and local time zones.
    - Warmup schedules.

**Typical flow**

1. Campaign is created with a target list and daily volume target (e.g. 20,000 sends/day).
2. Scheduler:
    - Looks up eligible mailboxes (warm, healthy, not at quota).
    - Distributes jobs across inboxes and domains to avoid overloading any single one.
    - Writes `send_jobs` into the queue, tagged with `mailbox_id`, `campaign_target_id`, and scheduled time.

This component is also where deliverability “best practices” live as code (e.g. avoid sudden volume spikes on new
domains).

### 3.3 Queue

**Responsibilities**

- Buffer `send_jobs` between the scheduler and worker pool.
- Provide durability and backpressure.

**Implementation options**

- Managed cloud queue (SQS / PubSub).
- RabbitMQ or Kafka for more advanced routing.

The queue should be monitored for:

- Depth (lag) – is the system keeping up?
- Age of oldest job – are SLAs being met?

### 3.4 Worker Pool (Mailer Workers)

**Responsibilities**

- Pull jobs from the queue.
- Apply final guardrails:
    - Confirm per-inbox quota not exceeded for the day.
    - Check mailbox health status (not in “paused” or “banned”).
- Assemble email content and call downstream provider API/SMTP.
- Persist send status and schedule retries on transient errors.

Workers are stateless processes that can be scaled horizontally. They use the same database for:

- Per-inbox sending statistics.
- Accessing mailbox credentials / provider configuration.

### 3.5 Providers / SMTP Relays

**Responsibilities**

- Execute the actual email send.
- Provide logs and events about delivery, bounces, spam complaints, etc.

**Examples**

- Google Workspace accounts (via OAuth/SMTP or Gmail API).
- Microsoft 365 (via Graph API / SMTP).
- Transactional ESPs (SendGrid, Mailgun, Postmark, etc.).

A typical deployment uses a mix:

- A smaller number of high-reputation premium domains for “sensitive” or high-value campaigns.
- A larger number of lower-cost domains/inboxes for bulk campaigns.

### 3.6 Events, Metrics, and Monitoring

**Responsibilities**

- Ingest provider webhooks and logs into `events`.
- Derive metrics such as:
    - Bounce rate per domain/inbox/campaign.
    - Complaint/spam rate.
    - Open/reply rates.
    - Queue depth and worker throughput.
- Feed dashboards and alerts.

**Example alerts**

- “Bounce rate for domain `example-saas.com` exceeds 8% over last 500 sends.”
- “Complaint rate for provider X > 0.3% – throttle or pause.”
- “Queue depth over 10,000 for >10 minutes – add workers or throttle campaigns.”

The **health scores** and **rotation logic** described below rely on these metrics.

---

## 4. Warmup & Rotation Strategy

### 4.1 Inbox & Domain Warmup

New domains and inboxes are at the highest risk of being flagged. A typical warmup plan:

- **Domain warmup**
    - Start with a small number of mailboxes per domain (e.g. 5–10).
    - Gradually introduce more mailboxes as the domain proves stable.
- **Inbox warmup schedule (example)**
    - Week 1: 5–10 cold emails/day.
    - Week 2: 15–20/day.
    - Week 3: 25–30/day.
    - Week 4+: 40–60/day, depending on provider and observed metrics.

Warmup logic lives in the **scheduler** and **control plane**:

- Each mailbox has:
    - `warmup_stage` (e.g. week number or explicit stage).
    - `status` (`warmup`, `active`, `limited`, `paused`, `banned`).
- The scheduler uses warmup rules to set daily caps per mailbox (`daily_quota`).

### 4.2 Health Scoring & Rotation

Every mailbox and domain gets a **health score** based on:

- Recent bounce rate.
- Spam/complaint rate.
- Engagement (opens/replies).
- Provider-level feedback loops, if any.

**Example scoring**

- Start each mailbox at score 100.
- On each time bucket (e.g. last 1,000 sends):
    - For each soft bounce: `score -= 0.5`.
    - For each hard bounce: `score -= 1`.
    - For each complaint: `score -= 5`.
    - For high engagement (replies): `score += 0.2`.
- Clamp scores between 0 and 100.

**Actions based on score**

- `80–100` – **Healthy**
    - Full quota allowed.
- `60–79` – **Caution**
    - Reduce daily quota by 25–50%.
    - Avoid assigning to aggressive campaigns.
- `40–59` – **At Risk**
    - Further reduce quota or temporarily pause sensitive campaigns.
- `< 40` – **Critical**
    - Pause mailbox or entire domain.
    - Route traffic to healthier domains while investigating.

The scheduler uses these scores to **rotate traffic**:

- Prefer high-score mailboxes for new campaigns.
- Spread sends across many domains and providers to avoid concentrated risk.

### 4.3 Example: 1200 Inbox Allocation

Assume:

- **1200 active inboxes**.
- Target average of **50 cold emails/day** per fully warm inbox.

Total potential daily send capacity:

- `1200 inboxes × 50 emails/day = 60,000 emails/day`.

We never want to run at 100% of theoretical capacity; design for **60–70%** utilization:

- At 60% utilization:
    - ~36,000 emails/day.
- At 70% utilization:
    - ~42,000 emails/day.

This leaves headroom for:

- Temporary throttling when health scores dip.
- Bursts for high-priority campaigns.

---

## 5. Cost & Risk Discussion (1200 Inboxes)

This section provides a **rough, order-of-magnitude** estimate for 1200 inboxes. Exact numbers depend heavily on
providers and negotiation, so treat this as illustrative rather than precise.

### 5.1 Example Provider Mix

Suppose we choose a tiered mix:

1. **Premium workspaces** (Google/Microsoft) – 400 inboxes
    - Approx. **$6–$8 per inbox/month** (including domain + storage).
    - Assume $7 average → `400 × $7 = $2,800/month`.
2. **Mid-tier providers** – 400 inboxes
    - Smaller email hosting providers with reasonable reputation.
    - Approx. **$3 per inbox/month** → `400 × $3 = $1,200/month`.
3. **Budget / bulk providers** – 400 inboxes
    - Cheaper providers or dedicated SMTP where you accept more manual tuning.
    - Approx. **$1.50 per inbox/month** → `400 × $1.50 = $600/month`.

**Mailbox & domain cost subtotal**

- `$2,800 + $1,200 + $600 ≈ $4,600/month`.

### 5.2 Ancillary Costs

Additional infrastructure and tooling costs (rough ranges):

- **Infrastructure**
    - Control plane, scheduler, workers, and queues on a cloud provider.
    - Small to medium compute footprint: **$300–$800/month**.
- **Observability**
    - Hosted metrics, logging, and alerting (e.g. Datadog, Grafana Cloud, Loki).
    - Ballpark **$200–$600/month** depending on retention and volume.
- **Deliverability tooling** (optional but recommended)
    - Inbox placement and reputation monitoring tools (e.g., seed-list testing, DMARC reporting).
    - Could range from **$200–$1,000+/month**.

**Total estimated monthly cost (illustrative)**

- Mailboxes & domains: ~**$4,600**
- Infra + observability: ~**$500–$1,400**
- Deliverability tooling: ~**$200–$1,000**

Reasonable envelope (for 1200 inboxes at healthy volume):

- **~$5,300–$7,000/month** total, depending on exact provider choices and monitoring depth.

### 5.3 Risk & Mitigation Summary

- **Risk: Provider shutdown or policy change**
    - Mitigation: multi-provider strategy; never rely on a single ESP or workspace.
- **Risk: Spam/complaint spikes**
    - Mitigation: automated scoring and throttling; pause bad actors automatically; rotate traffic.
- **Risk: Cost creep**
    - Mitigation: regular review of inbox utilization; decommission idle inboxes; migrate low-performing domains to
      cheaper tiers.
- **Risk: Data integrity issues**
    - Mitigation: strong DB schema (FKs, constraints), migrations, backups, and clear ownership of state transitions.

---

## 6. How the Toolkit Fits In

Although this repo does **not** implement the full architecture above, its modules fit naturally into it:

- **`email_validator`**
    - Runs as part of lead ingestion or data hygiene jobs.
    - Outputs machine-readable statuses (e.g. `invalid_format`, `domain_not_found`) that can be stored alongside
      `campaign_targets` and used to exclude risky emails before scheduling.
- **`messaging_notifier`**
  - Used by internal ops scripts and cron jobs to send:
    - Daily validation result summaries.
    - Alerts when bounce/complaint thresholds are exceeded.
    - Health and utilization reports for domains and inboxes.

Together, they demonstrate:

- Practical Python scripting around DNS and HTTP APIs.
- How you would carve off **focused, testable tools** and plug them into a much larger outreach system with thousands of
  active inboxes.

One concrete example of this composition in this repo is
`scripts/run_validation_and_notify.py`, which:

- Runs the email validator over `examples/emails.txt`.
- Aggregates counts per `EmailStatus` into a short summary.
- Uses `messaging_notifier` to send that summary to Telegram via the Bot API.

