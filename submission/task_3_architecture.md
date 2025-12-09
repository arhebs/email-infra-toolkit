# Architecture for 1200 Sender Inboxes (High-Volume Outreach)

**Assumption:** This architecture is designed to manage **1200 active sender inboxes** (not just targets), implying a
daily send capacity of ~50,000–60,000 emails.

## 1. High-Level Strategy

To ensure high deliverability and redundancy at this scale, we use a **hybrid infrastructure**:

- **Tier 1 (Premium):** 20% of inboxes on Google Workspace / Microsoft 365 (high trust, higher cost). Used for
  high-value targets.
- **Tier 2 (Bulk/Warmup):** 80% of inboxes on custom SMTP relays or specialized cold-email providers. Used for scaling
  volume.

## 2. Core Components

1. **Control Plane (API):** Central management for Clients, Campaigns, and Quotas.
2. **Scheduler & Queue:** A decoupled system (e.g., Redis + Celery/BullMQ). The scheduler generates "Send Jobs,"
   pushing them to a queue. This handles backpressure if providers slow down.
3. **Smart Workers:** Stateless workers pick up jobs and enforce:
    - **Per-Inbox Limits:** Max 40–50 emails/day per inbox.
    - **Per-Domain Limits:** Prevents burning a single domain.
4. **Database:** PostgreSQL stores all state (Campaigns, Contacts, Logs).

## 3. Reply Handling & Conversation Flow (Closing the Loop)

Cold outreach is only valuable if **replies are processed**.

- **Reply Monitoring Worker:** Uses IMAP (or Gmail/Graph API) to poll every sender inbox.
- **Classification:** Distinguishes "Out of Office" from actual leads using regex or LLM.
- **Sequence Stop:** Automatically updates the database to **stop further emails** to a lead who has replied.

## 4. Rotation & Health (The "Immune System")

- **Automated Health Checks:** We monitor Bounce Rate and Complaint Rate per domain continuously.
- **Circuit Breakers:** If a domain's bounce rate > 3%, it is automatically paused for a "cooldown" period.
- **Warm-up Pool:** We maintain a buffer of ~50–100 fresh domains in "warm-up mode" (sending low volume to seed list)
  to replace any burned domains immediately.

## 5. Estimated Cost (Monthly)

- **Domains (~400 domains @ $12/yr):** ~$400/mo.
- **Infrastructure (VPS, DB, Monitoring):** ~$150/mo.
- **Mailboxes (Hybrid Mix):** ~$4,000–$6,000/mo (depending on the ratio of GSuite vs. cheaper SMTP providers).
- **Total:** **~$4,500 – $6,500 / month** (approx $3–5 per active inbox).

---

*For a detailed technical breakdown, including database schema and component diagrams, please refer
to `docs/architecture.md` in this repository.*

