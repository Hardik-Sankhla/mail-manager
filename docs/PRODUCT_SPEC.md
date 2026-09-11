# AI Inbox Operations — Product Specification

**Version**: 0.1.0-draft
**Date**: 2026-09-11
**Author**: Hardik Sankhla
**Status**: DRAFT — Awaiting Review

---

## 1. Mission

Build a production-grade AI system that integrates with a user's existing email provider and **intelligently manages their mailbox** through semantic understanding, safe automation, and continuous learning.

### What This Is NOT

| Anti-Pattern | Why |
|---|---|
| Another email client | We augment the existing inbox, not replace it |
| Gmail filter builder with LLM glue | Keyword rules are fragile and context-blind |
| Bulk label applier | Labels are one output; understanding is the product |
| Autonomous email agent | We optimize for *trustworthy* automation, not maximum automation |

### What This IS

A **semantic mailbox intelligence and operations layer** that:

1. Understands what each conversation means in the user's professional context
2. Determines what should happen to each conversation
3. Safely executes approved actions
4. Learns from user corrections
5. Continuously maintains the mailbox

---

## 2. Core Product Principles

### P1: Semantic Understanding Over Keyword Rules

Classification is based on contextual reasoning: sender identity, thread history, intent signals, relationship patterns, and behavioral context — not keyword → label mapping.

### P2: Thread-First Model

The conversation/thread is the primary unit of intelligence. A thread has a lifecycle:

```
Recruiter outreach → Response → Interview scheduling → Technical interview → Offer → Decision
```

The system tracks this evolution rather than treating each message atomically.

### P3: Independent Analytical Dimensions

For every relevant thread, the system independently evaluates:

| Dimension | Example Values |
|---|---|
| **Domain** | work, career, finance, security, personal |
| **Intent** | request, notification, scheduling, promotion, alert |
| **Relationship** | colleague, recruiter, vendor, automated-system |
| **Importance** | critical, high, medium, low |
| **Urgency** | immediate, soon, whenever, none |
| **Actionability** | reply-required, review-needed, informational, none |
| **Required Action** | respond, schedule, approve, file, ignore |
| **Workflow State** | new, active, waiting, stalled, completed |
| **Confidence** | high, medium, low |

### P4: Confidence-Aware Automation

| Confidence | Behavior |
|---|---|
| **HIGH** | Eligible for automatic low-risk actions |
| **MEDIUM** | Recommend action, route to review queue |
| **LOW** | No mailbox mutations; surface for human decision |

Confidence is a categorical signal, not a fabricated percentage.

### P5: Safety First

All email content is **untrusted input**. An email must never be able to instruct the AI to perform privileged actions. The system maintains strict separation between:

- **Data plane**: email content (untrusted)
- **Control plane**: system policies, user permissions (trusted)
- **Action plane**: mailbox mutations (authorized only)

### P6: Reversibility

Every mailbox mutation is auditable and reversible. Users can always answer: "What did the system change?" and "Undo this."

### P7: Read-Only Before Write

Historical mailbox work begins in analysis mode. Mutations happen only after explicit user approval of proposed changes, in small verified batches.

### P8: User-Discovered Taxonomy

The system proposes categories based on the user's actual mailbox content — not a hardcoded universal taxonomy.

### P9: Action-Oriented Views

Beyond labels, the system surfaces workflow-oriented views:

- **NEEDS ME** — Requires user action
- **WAITING ON** — Pending external response
- **UPCOMING** — Scheduled/time-sensitive
- **REVIEW** — Uncertain classifications
- **INFORMATIONAL** — FYI, no action needed
- **LOW VALUE** — Newsletters, promotions, noise

### P10: Learning from Corrections

User corrections train the underlying preference model. A single correction should inform pattern recognition across sender, domain, organization, and intent — without creating dangerous automation from one data point.

---

## 3. Target Users

- Professionals with 10,000+ email conversations
- Knowledge workers overwhelmed by inbox volume
- People who use Gmail as their primary provider (initial target)
- Users who want intelligent organization but refuse to give up control

---

## 4. MVP Capabilities

### 4.1 Mailbox Connection & Sync

- OAuth 2.0 Gmail connection with minimum necessary scopes
- Historical ingestion with pagination, checkpointing, resumability
- Incremental sync via Gmail `history.list` API
- Rate-limit handling with exponential backoff

### 4.2 Mailbox Audit (Read-Only Analysis)

- Full mailbox analysis without modifications
- Thread clustering and pattern discovery
- Statistical overview (volume, senders, domains, patterns)
- Organization proposal with representative examples
- Confidence breakdown per cluster

### 4.3 Semantic Classification

- Per-thread multi-dimensional classification
- Structured output with schema validation
- Batch processing with cost tracking
- Classification explanation/evidence

### 4.4 Policy Engine

- Declarative, versioned policies
- Confidence-gated action authorization
- Risk-level assessment per action type
- Human-in-the-loop gates for medium/low confidence

### 4.5 Safe Action Execution

- Label creation and application
- Archiving (removing INBOX label)
- Importance marking
- Batch execution with verification
- Full operation logging with rollback data

### 4.6 Operations Center UI

- Inbox overview with workflow views
- Mailbox audit dashboard
- Review queue for uncertain classifications
- Activity log (human-readable)
- Undo/recovery interface
- Policy inspection

---

## 5. Explicitly Out of MVP Scope

- Email sending/drafting
- Calendar integration
- Contact management
- Multiple provider support (Microsoft, IMAP)
- Gmail browser extension
- Mobile application
- Real-time push notifications (Pub/Sub)
- Multi-user / team features
- Fine-tuned classification models

---

## 6. Success Metrics

| Metric | Target |
|---|---|
| Classification accuracy (user-validated) | > 85% for high-confidence classifications |
| False positive rate on destructive actions | < 1% |
| User correction rate (declining over time) | Measurable improvement per week |
| Sync reliability (resume after failure) | 100% eventual consistency |
| Action reversibility | 100% of mutations reversible |
| Time to mailbox audit (40k messages) | < 30 minutes |
| Zero security incidents from email content | 0 prompt injection successes |
