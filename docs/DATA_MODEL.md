# AI Inbox Operations — Data Model

**Version**: 0.1.0-draft
**Date**: 2026-09-11
**Status**: DRAFT — Awaiting Review

---

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o{ mailboxes : owns
    mailboxes ||--o{ threads : contains
    mailboxes ||--o{ sync_checkpoints : tracks
    threads ||--o{ messages : contains
    threads ||--o{ classifications : classified_by
    threads ||--o{ operations : target_of
    threads ||--o{ feedback : corrected_by
    messages ||--o{ message_participants : has
    participants ||--o{ message_participants : appears_in
    participants }o--|| organizations : belongs_to
    classifications }o--|| classification_runs : produced_by
    policies ||--o{ operations : authorizes
    operations ||--o{ operation_details : contains

    users {
        uuid id PK
        text email
        text display_name
        jsonb settings
        timestamp created_at
        timestamp updated_at
    }

    mailboxes {
        uuid id PK
        uuid user_id FK
        text provider_type
        text provider_email
        text provider_user_id
        text encrypted_refresh_token
        text encrypted_access_token
        timestamp token_expires_at
        text last_history_id
        text sync_status
        timestamp last_synced_at
        integer total_threads
        integer classified_threads
        timestamp created_at
        timestamp updated_at
    }

    threads {
        uuid id PK
        uuid mailbox_id FK
        text provider_thread_id UK
        text subject
        text subject_normalized
        integer message_count
        timestamp first_message_at
        timestamp last_message_at
        text snippet
        text[] provider_label_ids
        boolean is_in_inbox
        boolean is_unread
        boolean is_important
        boolean is_starred
        boolean has_attachments
        boolean is_automated_sender
        text primary_sender_email
        text primary_sender_domain
        timestamp created_at
        timestamp updated_at
    }

    messages {
        uuid id PK
        uuid thread_id FK
        text provider_message_id UK
        text provider_thread_id
        text from_email
        text from_name
        text subject
        text body_text
        integer body_text_length
        text body_snippet
        text message_id_header
        text in_reply_to_header
        text[] references_headers
        boolean has_attachments
        jsonb attachment_metadata
        text[] provider_label_ids
        boolean is_unread
        timestamp internal_date
        integer size_bytes
        jsonb raw_headers
        timestamp created_at
    }

    message_participants {
        uuid id PK
        uuid message_id FK
        uuid participant_id FK
        text role
        integer position
    }

    participants {
        uuid id PK
        uuid mailbox_id FK
        text email UK
        text display_name
        text domain
        uuid organization_id FK
        boolean is_automated
        integer message_count
        timestamp first_seen_at
        timestamp last_seen_at
        timestamp created_at
        timestamp updated_at
    }

    organizations {
        uuid id PK
        text domain UK
        text name
        text org_type
        integer participant_count
        integer thread_count
        timestamp first_seen_at
        timestamp last_seen_at
        timestamp created_at
    }

    classifications {
        uuid id PK
        uuid thread_id FK
        uuid classification_run_id FK
        integer version
        text domain
        text intent
        text relationship
        text importance
        text urgency
        text actionability
        text required_action
        text workflow_state
        text subject_summary
        text conversation_summary
        text classification_confidence
        text confidence_explanation
        text[] classification_evidence
        text risk_level
        text recommended_destination
        text[] recommended_actions
        text model_id
        text model_version
        integer input_tokens
        integer output_tokens
        float estimated_cost_usd
        integer latency_ms
        boolean is_current
        timestamp created_at
    }

    classification_runs {
        uuid id PK
        uuid mailbox_id FK
        text run_type
        text status
        integer total_threads
        integer completed_threads
        integer failed_threads
        integer total_input_tokens
        integer total_output_tokens
        float total_estimated_cost_usd
        text model_id
        jsonb config
        timestamp started_at
        timestamp completed_at
    }

    policies {
        uuid id PK
        text name UK
        text description
        integer version
        jsonb conditions
        text[] allowed_actions
        text min_confidence
        text risk_level
        boolean requires_approval
        boolean enabled
        boolean is_system_default
        timestamp created_at
        timestamp updated_at
    }

    operations {
        uuid id PK
        uuid mailbox_id FK
        uuid thread_id FK
        uuid classification_id FK
        uuid policy_id FK
        text action_type
        text status
        jsonb previous_state
        jsonb requested_changes
        jsonb actual_changes
        text provider_thread_id
        text[] provider_message_ids
        text confidence_at_action
        text risk_level
        boolean requires_approval
        boolean is_approved
        uuid approved_by
        timestamp approved_at
        text failure_reason
        jsonb rollback_info
        boolean is_rolled_back
        timestamp rolled_back_at
        text batch_id
        timestamp created_at
        timestamp completed_at
    }

    operation_details {
        uuid id PK
        uuid operation_id FK
        text step
        text status
        text detail
        jsonb provider_response
        timestamp created_at
    }

    feedback {
        uuid id PK
        uuid thread_id FK
        uuid classification_id FK
        uuid user_id FK
        text feedback_type
        jsonb original_classification
        jsonb corrected_classification
        text correction_reason
        text[] affected_dimensions
        boolean applied
        timestamp created_at
    }

    sync_checkpoints {
        uuid id PK
        uuid mailbox_id FK
        text sync_type
        text checkpoint_data
        text status
        integer progress_total
        integer progress_current
        text last_page_token
        text last_history_id
        timestamp started_at
        timestamp updated_at
    }
```

---

## 2. Table Specifications

### 2.1 `users`

Represents a user of the system.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, DEFAULT gen_random_uuid() | |
| `email` | TEXT | NOT NULL, UNIQUE | Primary email / login identity |
| `display_name` | TEXT | | Human-readable name |
| `settings` | JSONB | DEFAULT '{}' | User preferences (taxonomy, notification prefs) |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

### 2.2 `mailboxes`

Represents a connected email account.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `user_id` | UUID | FK → users.id, NOT NULL | |
| `provider_type` | TEXT | NOT NULL, CHECK IN ('gmail', 'microsoft', 'imap') | Provider identifier |
| `provider_email` | TEXT | NOT NULL | Email address at provider |
| `provider_user_id` | TEXT | | Provider's internal user ID |
| `encrypted_refresh_token` | TEXT | | Encrypted OAuth refresh token |
| `encrypted_access_token` | TEXT | | Encrypted current access token |
| `token_expires_at` | TIMESTAMPTZ | | Access token expiry |
| `last_history_id` | TEXT | | Gmail historyId for incremental sync |
| `sync_status` | TEXT | DEFAULT 'pending' | pending/syncing/synced/error |
| `last_synced_at` | TIMESTAMPTZ | | Last successful sync |
| `total_threads` | INTEGER | DEFAULT 0 | Total thread count |
| `classified_threads` | INTEGER | DEFAULT 0 | Classified thread count |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `idx_mailboxes_user_id` ON (user_id)
- `UNIQUE(user_id, provider_type, provider_email)`

### 2.3 `threads`

Canonical representation of an email conversation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `mailbox_id` | UUID | FK → mailboxes.id, NOT NULL | |
| `provider_thread_id` | TEXT | NOT NULL | Gmail thread ID |
| `subject` | TEXT | | Original subject line |
| `subject_normalized` | TEXT | | Subject with Re:/Fwd: stripped |
| `message_count` | INTEGER | DEFAULT 0 | |
| `first_message_at` | TIMESTAMPTZ | | |
| `last_message_at` | TIMESTAMPTZ | | |
| `snippet` | TEXT | | Provider-supplied snippet |
| `provider_label_ids` | TEXT[] | DEFAULT '{}' | Current label IDs at provider |
| `is_in_inbox` | BOOLEAN | DEFAULT true | Has INBOX label |
| `is_unread` | BOOLEAN | DEFAULT false | Has UNREAD label |
| `is_important` | BOOLEAN | DEFAULT false | Has IMPORTANT label |
| `is_starred` | BOOLEAN | DEFAULT false | Has STARRED label |
| `has_attachments` | BOOLEAN | DEFAULT false | Any message has attachments |
| `is_automated_sender` | BOOLEAN | DEFAULT false | From automated/notification sender |
| `primary_sender_email` | TEXT | | Sender of first message |
| `primary_sender_domain` | TEXT | | Domain of primary sender |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `UNIQUE(mailbox_id, provider_thread_id)`
- `idx_threads_mailbox_last_msg` ON (mailbox_id, last_message_at DESC)
- `idx_threads_primary_sender_domain` ON (mailbox_id, primary_sender_domain)
- `idx_threads_is_in_inbox` ON (mailbox_id) WHERE is_in_inbox = true
- `idx_threads_is_automated` ON (mailbox_id, is_automated_sender)

### 2.4 `messages`

Individual email messages within a thread.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `thread_id` | UUID | FK → threads.id, NOT NULL | |
| `provider_message_id` | TEXT | NOT NULL | Gmail message ID |
| `provider_thread_id` | TEXT | NOT NULL | Denormalized for query efficiency |
| `from_email` | TEXT | | Sender email |
| `from_name` | TEXT | | Sender display name |
| `subject` | TEXT | | Per-message subject |
| `body_text` | TEXT | | Extracted plain text body |
| `body_text_length` | INTEGER | | Character count |
| `body_snippet` | TEXT | | First ~200 chars |
| `message_id_header` | TEXT | | RFC 2822 Message-ID |
| `in_reply_to_header` | TEXT | | In-Reply-To header |
| `references_headers` | TEXT[] | DEFAULT '{}' | References header values |
| `has_attachments` | BOOLEAN | DEFAULT false | |
| `attachment_metadata` | JSONB | | [{name, mime_type, size}] |
| `provider_label_ids` | TEXT[] | DEFAULT '{}' | |
| `is_unread` | BOOLEAN | DEFAULT false | |
| `internal_date` | TIMESTAMPTZ | NOT NULL | Provider internal timestamp |
| `size_bytes` | INTEGER | | Message size |
| `raw_headers` | JSONB | | Selected raw headers for analysis |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `UNIQUE(thread_id, provider_message_id)`
- `idx_messages_thread_date` ON (thread_id, internal_date ASC)
- `idx_messages_from_email` ON (from_email)

### 2.5 `participants`

Known email participants (senders/recipients) across the mailbox.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `mailbox_id` | UUID | FK → mailboxes.id | |
| `email` | TEXT | NOT NULL | |
| `display_name` | TEXT | | Most recent display name |
| `domain` | TEXT | | Extracted domain |
| `organization_id` | UUID | FK → organizations.id | |
| `is_automated` | BOOLEAN | DEFAULT false | noreply@, notifications@, etc. |
| `message_count` | INTEGER | DEFAULT 0 | Total messages involving this participant |
| `first_seen_at` | TIMESTAMPTZ | | |
| `last_seen_at` | TIMESTAMPTZ | | |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `UNIQUE(mailbox_id, email)`
- `idx_participants_domain` ON (mailbox_id, domain)
- `idx_participants_org` ON (organization_id)

### 2.6 `organizations`

Inferred organizations based on email domains.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `domain` | TEXT | NOT NULL, UNIQUE | |
| `name` | TEXT | | Inferred or user-provided name |
| `org_type` | TEXT | | company, service, personal, unknown |
| `participant_count` | INTEGER | DEFAULT 0 | |
| `thread_count` | INTEGER | DEFAULT 0 | |
| `first_seen_at` | TIMESTAMPTZ | | |
| `last_seen_at` | TIMESTAMPTZ | | |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |

### 2.7 `classifications`

Semantic classifications of threads. Versioned — each re-classification creates a new row.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `thread_id` | UUID | FK → threads.id, NOT NULL | |
| `classification_run_id` | UUID | FK → classification_runs.id | |
| `version` | INTEGER | NOT NULL | Incremented per re-classification |
| `domain` | TEXT | | User-discoverable category |
| `intent` | TEXT | NOT NULL | request, notification, scheduling, etc. |
| `relationship` | TEXT | NOT NULL | colleague, recruiter, automated, etc. |
| `importance` | TEXT | NOT NULL | critical, high, medium, low |
| `urgency` | TEXT | NOT NULL | immediate, soon, whenever, none |
| `actionability` | TEXT | NOT NULL | reply_required, review_needed, etc. |
| `required_action` | TEXT | | Human-readable action needed |
| `workflow_state` | TEXT | NOT NULL | new, active, waiting, completed, etc. |
| `subject_summary` | TEXT | | AI-generated subject summary |
| `conversation_summary` | TEXT | | AI-generated thread summary |
| `classification_confidence` | TEXT | NOT NULL | high, medium, low |
| `confidence_explanation` | TEXT | | Why this confidence level |
| `classification_evidence` | TEXT[] | DEFAULT '{}' | Supporting evidence |
| `risk_level` | TEXT | | none, low, medium, high |
| `recommended_destination` | TEXT | | Proposed label/category |
| `recommended_actions` | TEXT[] | DEFAULT '{}' | Suggested actions |
| `model_id` | TEXT | NOT NULL | Model used (gemini-2.5-flash, etc.) |
| `model_version` | TEXT | | Specific model version |
| `input_tokens` | INTEGER | | Tokens consumed |
| `output_tokens` | INTEGER | | Tokens produced |
| `estimated_cost_usd` | FLOAT | | Cost estimate for this classification |
| `latency_ms` | INTEGER | | LLM call latency |
| `is_current` | BOOLEAN | DEFAULT true | Is this the active classification |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `idx_classifications_thread_current` ON (thread_id) WHERE is_current = true
- `idx_classifications_run` ON (classification_run_id)
- `idx_classifications_domain` ON (domain) WHERE is_current = true
- `idx_classifications_confidence` ON (classification_confidence) WHERE is_current = true
- `idx_classifications_importance` ON (importance) WHERE is_current = true
- `idx_classifications_actionability` ON (actionability) WHERE is_current = true

### 2.8 `classification_runs`

Tracks batch classification jobs.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `mailbox_id` | UUID | FK → mailboxes.id | |
| `run_type` | TEXT | NOT NULL | initial_audit, incremental, reclassification |
| `status` | TEXT | NOT NULL | pending, running, completed, failed, cancelled |
| `total_threads` | INTEGER | DEFAULT 0 | |
| `completed_threads` | INTEGER | DEFAULT 0 | |
| `failed_threads` | INTEGER | DEFAULT 0 | |
| `total_input_tokens` | INTEGER | DEFAULT 0 | |
| `total_output_tokens` | INTEGER | DEFAULT 0 | |
| `total_estimated_cost_usd` | FLOAT | DEFAULT 0 | |
| `model_id` | TEXT | | |
| `config` | JSONB | | Run configuration (batch_size, etc.) |
| `started_at` | TIMESTAMPTZ | | |
| `completed_at` | TIMESTAMPTZ | | |

### 2.9 `policies`

Declarative automation policies.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `name` | TEXT | NOT NULL, UNIQUE | Human-readable policy name |
| `description` | TEXT | | What this policy does |
| `version` | INTEGER | DEFAULT 1 | Version number |
| `conditions` | JSONB | NOT NULL | Matching conditions on classification |
| `allowed_actions` | TEXT[] | NOT NULL | Action types this policy authorizes |
| `min_confidence` | TEXT | NOT NULL | Minimum confidence for auto-action |
| `risk_level` | TEXT | NOT NULL | Risk level of actions |
| `requires_approval` | BOOLEAN | DEFAULT false | Needs user approval |
| `enabled` | BOOLEAN | DEFAULT true | |
| `is_system_default` | BOOLEAN | DEFAULT false | Built-in vs user-created |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

**Policy conditions schema** (JSONB):

```json
{
    "domain": ["promotional", "newsletter"],
    "importance": ["low"],
    "actionability": ["none"],
    "is_automated_sender": true,
    "classification_confidence": ["high"]
}
```

### 2.10 `operations`

Complete audit trail of every mailbox mutation.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `mailbox_id` | UUID | FK → mailboxes.id | |
| `thread_id` | UUID | FK → threads.id | |
| `classification_id` | UUID | FK → classifications.id | Classification that triggered this |
| `policy_id` | UUID | FK → policies.id | Policy that authorized this |
| `action_type` | TEXT | NOT NULL | LABEL, UNLABEL, ARCHIVE, etc. |
| `status` | TEXT | NOT NULL | pending, approved, executing, completed, failed, rolled_back |
| `previous_state` | JSONB | | Provider state before mutation |
| `requested_changes` | JSONB | NOT NULL | What was requested |
| `actual_changes` | JSONB | | What actually happened |
| `provider_thread_id` | TEXT | | |
| `provider_message_ids` | TEXT[] | | Messages affected |
| `confidence_at_action` | TEXT | | Classification confidence when acted |
| `risk_level` | TEXT | | |
| `requires_approval` | BOOLEAN | DEFAULT false | |
| `is_approved` | BOOLEAN | | |
| `approved_by` | UUID | FK → users.id | |
| `approved_at` | TIMESTAMPTZ | | |
| `failure_reason` | TEXT | | If status = failed |
| `rollback_info` | JSONB | | Data needed to reverse this operation |
| `is_rolled_back` | BOOLEAN | DEFAULT false | |
| `rolled_back_at` | TIMESTAMPTZ | | |
| `batch_id` | TEXT | | Groups operations in same batch |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |
| `completed_at` | TIMESTAMPTZ | | |

**Indexes**:
- `idx_operations_mailbox_created` ON (mailbox_id, created_at DESC)
- `idx_operations_thread` ON (thread_id)
- `idx_operations_status` ON (status) WHERE status IN ('pending', 'executing')
- `idx_operations_batch` ON (batch_id) WHERE batch_id IS NOT NULL
- `idx_operations_rollback` ON (mailbox_id) WHERE is_rolled_back = false AND status = 'completed'

### 2.11 `feedback`

User corrections to classifications.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `thread_id` | UUID | FK → threads.id | |
| `classification_id` | UUID | FK → classifications.id | Classification being corrected |
| `user_id` | UUID | FK → users.id | |
| `feedback_type` | TEXT | NOT NULL | correction, approval, rejection |
| `original_classification` | JSONB | | Snapshot of original classification |
| `corrected_classification` | JSONB | | User's correction |
| `correction_reason` | TEXT | | Optional user explanation |
| `affected_dimensions` | TEXT[] | | Which dimensions changed |
| `applied` | BOOLEAN | DEFAULT false | Has this been incorporated |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | |

**Indexes**:
- `idx_feedback_thread` ON (thread_id)
- `idx_feedback_unapplied` ON (applied) WHERE applied = false

### 2.12 `sync_checkpoints`

Resumable sync state.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | |
| `mailbox_id` | UUID | FK → mailboxes.id | |
| `sync_type` | TEXT | NOT NULL | initial_list, initial_fetch, incremental |
| `checkpoint_data` | TEXT | | Serialized checkpoint state |
| `status` | TEXT | NOT NULL | in_progress, completed, failed |
| `progress_total` | INTEGER | | Total items to process |
| `progress_current` | INTEGER | | Items processed so far |
| `last_page_token` | TEXT | | Gmail pagination token |
| `last_history_id` | TEXT | | Gmail history ID |
| `started_at` | TIMESTAMPTZ | | |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | |

---

## 3. Design Notes

### 3.1 Why Not Store Raw HTML?

We store only extracted `body_text`. Raw HTML is:
- A security risk (XSS, injection surface)
- Extremely large (10x–100x plain text)
- Not needed for classification (semantic meaning is in text)
- Available from the provider if ever needed (re-fetch by message ID)

### 3.2 Why Versioned Classifications?

Threads can be re-classified as:
- New messages arrive (thread state changes)
- User provides feedback (corrections)
- Model improves (new model version)
- Taxonomy evolves (user changes categories)

Keeping all versions enables:
- Classification drift analysis
- Evaluation of model improvements
- User feedback effectiveness tracking
- Audit trail

### 3.3 Why JSONB for Policy Conditions?

Policy conditions are inherently flexible. Different policies match on different dimensions. JSONB allows:
- Variable condition shapes without schema migration
- PostgreSQL indexing on JSONB paths
- Easy human-readable inspection
- Simple equality matching

### 3.4 Token Encryption

OAuth tokens use application-level encryption (Fernet symmetric encryption with a key derived from a user-provided or environment-sourced secret). The encryption key is never stored alongside the encrypted data.
