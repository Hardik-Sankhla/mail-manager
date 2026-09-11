# AI Inbox Operations — System Architecture

**Version**: 0.1.0-draft
**Date**: 2026-09-11
**Status**: DRAFT — Awaiting Review

---

## 1. Architectural Overview

The system is organized as a layered pipeline where data flows downward through increasingly semantic processing stages, with feedback flowing upward through the learning loop.

```mermaid
graph TB
    subgraph External
        EP[Email Provider<br/>Gmail / Future Providers]
    end

    subgraph Adapter Layer
        MPA[Mail Provider Adapter]
        MPA -->|OAuth 2.0| EP
    end

    subgraph Data Layer
        IS[Ingestion & Sync Engine]
        TN[Thread Normalizer]
        DB[(PostgreSQL)]
        IS --> TN --> DB
        MPA --> IS
    end

    subgraph Intelligence Layer
        MKM[Mailbox Knowledge Model]
        AIP[AI Understanding Pipeline]
        DB --> MKM --> AIP
    end

    subgraph Decision Layer
        PE[Policy Engine]
        AP[Action Planner]
        SG[Safety Gate]
        AIP --> PE --> AP --> SG
    end

    subgraph Execution Layer
        AE[Action Executor]
        AV[Audit & Verification]
        SG --> AE -->|via MPA| EP
        AE --> AV --> DB
    end

    subgraph Learning Layer
        UF[User Feedback]
        LL[Learning Loop]
        UF --> LL --> DB
        LL -.->|Update preferences| PE
    end

    subgraph Presentation Layer
        API[API Server<br/>FastAPI]
        UI[Operations Center<br/>Web UI]
        API --> UI
        DB --> API
    end
```

---

## 2. Layer Responsibilities

### 2.1 Mail Provider Adapter

**Purpose**: Abstract all provider-specific operations behind a uniform interface.

**Design**:

```python
class MailProvider(Protocol):
    """Abstract interface for email providers."""

    async def authenticate(self, credentials: AuthCredentials) -> AuthSession: ...
    async def list_threads(self, query: str, page_token: str | None, max_results: int) -> ThreadListPage: ...
    async def get_thread(self, thread_id: str, format: MessageFormat) -> RawThread: ...
    async def get_message(self, message_id: str, format: MessageFormat) -> RawMessage: ...
    async def list_labels(self) -> list[ProviderLabel]: ...
    async def create_label(self, name: str, visibility: LabelVisibility) -> ProviderLabel: ...
    async def modify_thread_labels(self, thread_id: str, add: list[str], remove: list[str]) -> None: ...
    async def batch_modify_labels(self, message_ids: list[str], add: list[str], remove: list[str]) -> None: ...
    async def list_history(self, start_history_id: str, history_types: list[str]) -> HistoryPage: ...
    async def get_profile(self) -> UserProfile: ...
```

**Initial Implementation**: `GmailProvider` using `google-api-python-client`.

**Gmail API Scope Selection**:

| Scope | Purpose | Risk Level |
|---|---|---|
| `gmail.readonly` | Read threads, messages, labels, metadata | LOW |
| `gmail.modify` | Apply/remove labels, archive (remove INBOX label) | MEDIUM |
| `gmail.labels` | Create/manage custom labels | LOW |

> [!IMPORTANT]
> We explicitly **DO NOT** request:
> - `mail.google.com` (permanent delete)
> - `gmail.send` (send email)
> - `gmail.compose` (create/send drafts)
>
> These are unnecessary for MVP and represent unacceptable risk.

**Gmail API Quota Budget** (per-user, per-minute: 6,000 units):

| Operation | Unit Cost | Budget Impact |
|---|---|---|
| `threads.list` | 5 | Low — pagination-friendly |
| `messages.list` | 5 | Low |
| `history.list` | 2 | Very low — incremental sync |
| `threads.get` (full) | 40 | **Primary bottleneck** — budget ~150 threads/min |
| `messages.get` (full) | 20 | Moderate |
| `messages.batchModify` | 50 | Moderate — max 1000 msg IDs per call |
| `labels.create` | 5 | Low — one-time |

### 2.2 Ingestion & Sync Engine

**Purpose**: Reliably synchronize the mailbox into the local data store.

**Two modes**:

#### Initial Historical Ingestion

```mermaid
graph LR
    A[Start] --> B[List all thread IDs<br/>paginated]
    B --> C[Checkpoint<br/>page position]
    C --> D{More pages?}
    D -->|Yes| B
    D -->|No| E[Batch fetch<br/>thread details]
    E --> F[Normalize & store]
    F --> G[Checkpoint<br/>batch position]
    G --> H{More batches?}
    H -->|Yes| E
    H -->|No| I[Record historyId<br/>for incremental sync]
```

**Key properties**:
- Paginated thread listing (100 per page)
- Batched detail fetching (configurable batch size, respects quota)
- Persistent checkpoints (resume after crash/interruption)
- Rate-limit detection with exponential backoff + jitter
- Deduplication by thread_id (idempotent re-processing)
- Progress tracking (percentage, ETA)

#### Incremental Sync

```mermaid
graph LR
    A[Poll or<br/>receive notification] --> B[history.list<br/>since last historyId]
    B --> C{historyId<br/>valid?}
    C -->|Yes| D[Process deltas:<br/>messagesAdded<br/>labelsChanged]
    C -->|No / 404| E[Full re-sync<br/>required]
    D --> F[Update local state]
    F --> G[Store new historyId]
```

**MVP approach**: Polling-based (cron every 2-5 minutes). Pub/Sub push is a future optimization.

**History types we track**:
- `messageAdded` — new messages arrive
- `labelAdded` / `labelRemoved` — label changes (including external changes by user)
- `messagesDeleted` — user deleted messages

### 2.3 Thread Normalizer

**Purpose**: Transform provider-specific raw data into our canonical internal model.

**Extractions (deterministic, no LLM needed)**:
- Parse MIME headers → sender, recipients (To, CC, BCC), date, subject, Message-ID, In-Reply-To, References
- Extract plain text body (prefer text/plain, fallback to stripped HTML)
- Reconstruct thread ordering via header references
- Identify participants and their roles (sender vs recipient)
- Extract domain from email addresses → organization hints
- Detect automated senders (noreply@, notifications@, mailer-daemon, etc.)
- Identify quoted reply boundaries (heuristic-based)
- Detect attachments (type, size — not content)

### 2.4 Mailbox Knowledge Model

**Purpose**: Maintain the semantic state of the mailbox.

See [DATA_MODEL.md](file:///mnt/Storage/Career/mail-assistant/docs/DATA_MODEL.md) for the complete schema.

**Key entities**: User, Mailbox, Thread, Message, Participant, Organization, Classification, Policy, Operation, Feedback.

The knowledge model supports:
- Querying threads by any classification dimension
- Tracking classification history (re-classification over time)
- Linking threads to workflows
- Recording all mutations with rollback state

### 2.5 AI Understanding Pipeline

**Purpose**: Transform normalized thread data into structured semantic classifications.

This is a **staged pipeline**, not a single monolithic prompt.

```mermaid
graph TB
    subgraph "Stage 1: Deterministic Pre-Processing"
        S1A[Metadata Extraction]
        S1B[Sender/Entity Resolution]
        S1C[Automated Sender Detection]
        S1D[Thread Reconstruction]
    end

    subgraph "Stage 2: LLM Semantic Analysis"
        S2A[Conversation Summarization]
        S2B[Multi-Dimensional Classification]
    end

    subgraph "Stage 3: Deterministic Post-Processing"
        S3A[Schema Validation]
        S3B[Confidence Calibration]
        S3C[Risk Assessment]
    end

    S1A --> S1B --> S1C --> S1D --> S2A --> S2B --> S3A --> S3B --> S3C
```

#### Stage 1: Deterministic Pre-Processing (No LLM)

| Step | Logic | Output |
|---|---|---|
| Metadata extraction | Header parsing, MIME decoding | Structured metadata |
| Sender/entity resolution | Email → known participant/org lookup | Entity references |
| Automated sender detection | Domain patterns, header signals (List-Unsubscribe, Precedence: bulk) | `is_automated` flag |
| Thread reconstruction | In-Reply-To/References chain building | Ordered message sequence |

#### Stage 2: LLM Semantic Analysis

**Model**: Configurable (default: Gemini 2.5 Flash for cost efficiency, Gemini 2.5 Pro for ambiguous cases).

**Input preparation**: The pipeline constructs a structured prompt containing:
- Thread metadata (participants, domains, dates) — NOT raw HTML
- Sanitized text content (stripped HTML, truncated quoted replies)
- Pre-computed signals from Stage 1
- User's known taxonomy (if established)

**Output**: Structured JSON via Pydantic schema enforcement.

```python
class ThreadClassification(BaseModel):
    thread_id: str
    
    # Summarization
    subject_summary: str = Field(max_length=200)
    conversation_summary: str = Field(max_length=500)
    
    # Classification dimensions
    domain: str  # User-defined or proposed category
    intent: Literal["request", "notification", "scheduling",
                     "discussion", "promotion", "alert", 
                     "transactional", "social", "other"]
    relationship: Literal["colleague", "manager", "direct_report",
                          "recruiter", "vendor", "customer",
                          "automated_system", "unknown_person", "other"]
    importance: Literal["critical", "high", "medium", "low"]
    urgency: Literal["immediate", "soon", "whenever", "none"]
    actionability: Literal["reply_required", "action_required",
                           "review_needed", "informational", "none"]
    required_action: str | None = Field(max_length=200)
    workflow_state: Literal["new", "active", "waiting_on_others",
                            "stalled", "completed", "archived"]
    
    # Confidence
    classification_confidence: Literal["high", "medium", "low"]
    confidence_explanation: str = Field(max_length=300)
    
    # Evidence
    classification_evidence: list[str] = Field(max_items=5)
    
    # Routing
    recommended_destination: str | None  # Proposed label/category
    recommended_actions: list[str] = Field(max_items=3)
```

#### Stage 3: Deterministic Post-Processing (No LLM)

| Step | Logic | Output |
|---|---|---|
| Schema validation | Pydantic model parsing, type checks | Validated classification |
| Confidence calibration | Heuristic adjustments (e.g., new sender → lower confidence) | Adjusted confidence |
| Risk assessment | Action type × confidence → risk level | Risk tag |

### 2.6 Policy Engine

**Purpose**: Determine what the system is *allowed* to do, given a classification.

**Separation**: The AI determines "What is this?" — the policy engine determines "What are we allowed to do?"

**Policy structure**:

```python
@dataclass
class Policy:
    id: str
    version: int
    name: str
    description: str
    
    # Matching conditions
    conditions: PolicyConditions  # Match on classification dimensions
    
    # Authorized actions
    allowed_actions: list[ActionType]
    
    # Confidence requirements
    min_confidence: ConfidenceLevel  # HIGH, MEDIUM, LOW
    
    # Authorization level
    requires_approval: bool
    
    # Risk
    risk_level: RiskLevel
    
    # Active
    enabled: bool
    created_at: datetime
    updated_at: datetime
```

**Example policies**:

| Classification | Policy | Auto? |
|---|---|---|
| Newsletter + promotional + low importance | Archive | ✅ (if HIGH confidence) |
| Security alert + critical | Keep inbox, mark important, surface | ✅ |
| Career thread + high importance | Label as Career, surface | ✅ (labeling only) |
| Ambiguous domain + medium confidence | Send to review queue | ✅ |
| Unknown pattern + low confidence | No action, surface for review | N/A |
| Any thread + destructive action | Require explicit approval | ❌ Never auto |

**Policy evaluation order**: Most specific match wins. Explicit deny overrides allow.

### 2.7 Action Planner

**Purpose**: Convert validated intents into concrete provider operations.

**Action types** (MVP):

| Action | Provider Operation | Risk | Reversible |
|---|---|---|---|
| `CLASSIFY` | Store classification locally | None | ✅ |
| `LABEL` | `modify_thread_labels(add=[label])` | Low | ✅ |
| `UNLABEL` | `modify_thread_labels(remove=[label])` | Low | ✅ |
| `ARCHIVE` | `modify_thread_labels(remove=[INBOX])` | Medium | ✅ (add INBOX back) |
| `MARK_IMPORTANT` | `modify_thread_labels(add=[IMPORTANT])` | Low | ✅ |
| `SURFACE` | Move to review queue (local) | None | ✅ |
| `REQUEST_REVIEW` | Add to review queue (local) | None | ✅ |

**Explicitly NOT in MVP**:

| Action | Why Excluded |
|---|---|
| `DELETE` | Irreversible. Requires `mail.google.com` scope. |
| `SEND` | High risk. Requires `gmail.send` scope. |
| `CREATE_DRAFT` | Medium risk. Requires `gmail.compose` scope. |
| `FORWARD` | High risk. Data exfiltration vector. |

### 2.8 Safety Gate

**Purpose**: Final validation before any action reaches the provider.

**Checks**:

1. **Action allowlist**: Is this action type permitted at all?
2. **Policy authorization**: Does an active policy authorize this action for this classification?
3. **Confidence threshold**: Does the classification confidence meet the policy minimum?
4. **Rate limiting**: Are we within safe action-per-minute bounds?
5. **Batch size limits**: Is this batch within configured maximums?
6. **Duplicate detection**: Has this exact action already been executed?
7. **Prompt injection scan**: Does the classification evidence contain suspicious instruction-like content?

**If any check fails**: Action is blocked and logged with reason.

### 2.9 Action Executor

**Purpose**: Execute approved actions against the provider, with full audit trail.

**Execution contract**:

1. Record `Operation` with status `PENDING`
2. Capture pre-mutation state (current labels, inbox status)
3. Execute provider API call
4. Verify post-mutation state (read back from provider)
5. Update `Operation` with status `COMPLETED` or `FAILED`
6. Store rollback information

**Batch execution**: Process in configurable batch sizes (default: 50 threads per batch). Pause between batches. Verify each batch before proceeding.

### 2.10 Audit & Verification

**Purpose**: Maintain a complete, queryable history of every system action.

**Operation log fields**: See DATA_MODEL.md → `operations` table.

**Verification**: After each action, the system reads back the thread's state from the provider and confirms it matches expectations. Mismatches are logged as `VERIFICATION_FAILED`.

### 2.11 Learning Loop

**Purpose**: Incorporate user feedback into future classification and policy decisions.

**MVP learning approach**:
1. User corrects a classification → store as `Feedback` record
2. Before classifying a thread, check if similar patterns (sender, domain, organization) have existing corrections
3. Include relevant corrections as few-shot examples in classification prompts
4. Track correction frequency per pattern → surface patterns for policy creation

**NOT in MVP**: Fine-tuning, embedding-based retrieval, automated policy creation.

---

## 3. Technology Stack

### 3.1 Backend

| Component | Technology | Justification |
|---|---|---|
| Language | Python 3.13 | Ecosystem match (Google APIs, ML, async) |
| Package manager | uv | Already in workspace; fast, reliable |
| API framework | FastAPI | Async-first, Pydantic integration, OpenAPI docs |
| Database | PostgreSQL 16+ | Relational integrity, JSONB for flexible data, mature |
| ORM / Query | SQLAlchemy 2.0 (async) + asyncpg | Type-safe, async, migration support |
| Migrations | Alembic (async) | Standard for SQLAlchemy |
| Task queue | `arq` (Redis-backed) | Lightweight async task queue for background processing |
| Gmail API | `google-api-python-client` + `google-auth-oauthlib` | Official Google libraries |
| AI/LLM | `google-genai` (Gemini SDK) | Structured output, cost tracking, multi-model |
| Validation | Pydantic v2 | Schema enforcement for all data boundaries |
| HTTP client | `httpx` | Async HTTP for any external calls |

### 3.2 Frontend

| Component | Technology | Justification |
|---|---|---|
| Framework | Vanilla HTML/CSS/JS or lightweight framework | Aligned with project guidelines; premium design |
| Build | Vite (if needed) | Fast dev server |

### 3.3 Infrastructure

| Component | Technology | Justification |
|---|---|---|
| Cache | Redis | Required by arq; useful for rate-limit state |
| Secrets | OS keyring / environment variables | No credentials in code |
| Logging | `structlog` | Structured JSON logging, no email body logging |
| Observability | Prometheus metrics (optional) | Standard metrics export |

### 3.4 What We Are NOT Adding

| Technology | Why Not |
|---|---|
| Vector database | No embedding-based search needed in MVP |
| Elasticsearch | PostgreSQL full-text search sufficient for MVP |
| Kubernetes | Local/single-server deployment initially |
| Message broker (Kafka/RabbitMQ) | arq + Redis sufficient for task queue |
| MongoDB | Relational model is correct for this domain |

---

## 4. Model Provider Abstraction

```python
class LLMProvider(Protocol):
    """Abstract interface for LLM providers."""

    async def classify_thread(
        self,
        thread_context: ThreadContext,
        schema: type[BaseModel],
        system_prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse: ...
    
    async def count_tokens(
        self, 
        content: str, 
        model: str
    ) -> int: ...

@dataclass
class LLMResponse:
    parsed: BaseModel  # Schema-validated output
    raw_text: str
    model: str
    model_version: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    estimated_cost_usd: float
    finish_reason: str
```

**Initial implementation**: `GeminiProvider` using `google-genai`.

**Future**: `OpenAIProvider`, `AnthropicProvider`, `LocalProvider`.

**Cost tracking**: Every LLM call records token counts and estimated cost. Per-thread, per-batch, and per-day aggregations available.

---

## 5. API Design

### 5.1 REST API Structure

```
/api/v1/
├── auth/
│   ├── POST   /connect          # Initiate OAuth flow
│   ├── GET    /callback         # OAuth callback
│   └── DELETE /disconnect       # Revoke access
│
├── mailbox/
│   ├── GET    /status           # Sync status, stats
│   ├── POST   /sync             # Trigger sync
│   └── GET    /audit            # Mailbox audit results
│
├── threads/
│   ├── GET    /                  # List threads (with filters)
│   ├── GET    /{id}             # Thread detail + classification
│   ├── GET    /{id}/history     # Classification history
│   └── POST   /{id}/feedback    # Submit correction
│
├── classifications/
│   ├── GET    /summary          # Classification statistics
│   ├── GET    /review-queue     # Items needing review
│   └── POST   /approve          # Approve batch of classifications
│
├── actions/
│   ├── GET    /pending          # Pending actions
│   ├── POST   /execute          # Execute approved actions
│   └── POST   /rollback/{op_id} # Rollback a specific operation
│
├── policies/
│   ├── GET    /                  # List active policies
│   ├── PUT    /{id}             # Update policy
│   └── GET    /{id}/history     # Policy version history
│
├── operations/
│   ├── GET    /                  # Operation log
│   └── GET    /{id}             # Operation detail
│
└── analytics/
    ├── GET    /overview         # Dashboard data
    └── GET    /costs            # AI cost tracking
```

---

## 6. Deployment Architecture (MVP)

```mermaid
graph TB
    subgraph "Single Server"
        UI[Web UI<br/>Static files]
        API[FastAPI<br/>API Server]
        WK[arq Worker<br/>Background tasks]
        PG[(PostgreSQL)]
        RD[(Redis)]

        UI --> API
        API --> PG
        API --> RD
        WK --> PG
        WK --> RD
        WK -->|Gmail API| GG[Google APIs]
        WK -->|Gemini API| GM[Gemini]
    end
```

MVP runs as a local application or single-server deployment. No cloud infrastructure required beyond Google API access.

---

## 7. Key Architectural Decisions

### AD-1: Direct Gmail API vs. Gmail MCP

**Decision**: Use direct Gmail REST API via `google-api-python-client`.

**Rationale**:
- Full control over API calls, error handling, rate limiting
- MCP Gmail server is in Developer Preview — too immature for production
- Direct API provides access to all needed operations
- Better quota management and retry control
- MCP can be added as an alternative adapter later

### AD-2: PostgreSQL vs. SQLite

**Decision**: PostgreSQL.

**Rationale**:
- JSONB for flexible classification storage
- Concurrent read/write from API server + workers
- Full-text search capabilities
- Row-level locking for safe concurrent operations
- Production-grade, not a compromise

### AD-3: Polling vs. Push for Sync

**Decision**: MVP uses polling via `history.list`. Push (Pub/Sub) is a future enhancement.

**Rationale**:
- Polling is simpler and works without Google Cloud infrastructure
- `history.list` is very cheap (2 quota units)
- Push requires Cloud Pub/Sub topic setup and webhook endpoint
- 2-minute polling interval is acceptable for MVP

### AD-4: Single Model vs. Multi-Stage LLM

**Decision**: Multi-stage pipeline with deterministic pre/post-processing and a single LLM call for semantic analysis per thread.

**Rationale**:
- Deterministic steps are faster, cheaper, and more reliable than LLM
- One well-structured LLM call per thread minimizes cost
- Structured output enforcement prevents hallucination leakage
- Post-processing validation catches schema violations

### AD-5: Confidence as Category vs. Percentage

**Decision**: Categorical confidence (HIGH / MEDIUM / LOW).

**Rationale**:
- Fabricated 0.0–1.0 scores give false precision
- Categorical levels map cleanly to policy decisions
- Easier for users to understand
- LLMs are better at categorical assessment than numeric calibration

### AD-6: Batch Processing vs. Streaming

**Decision**: Batch processing for historical ingestion. Per-thread processing for incremental sync.

**Rationale**:
- Historical: must handle 40k+ threads efficiently
- Incremental: real-time processing of individual new threads
- Batch sizes configurable for rate-limit compliance
- Checkpointing between batches for reliability
