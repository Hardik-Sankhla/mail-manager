"""Pydantic schemas for API request/response and internal data transfer.

These schemas define the data contracts between layers:
- API ↔ Client (request/response)
- AI Pipeline ↔ Policy Engine (classification output)
- Action Planner ↔ Executor (action commands)
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

# ── Enums as Literals ─────────────────────────────────────────

IntentType = Literal[
    "request",
    "notification",
    "scheduling",
    "discussion",
    "promotion",
    "alert",
    "transactional",
    "social",
    "other",
]

RelationshipType = Literal[
    "colleague",
    "manager",
    "direct_report",
    "recruiter",
    "vendor",
    "customer",
    "automated_system",
    "unknown_person",
    "other",
]

ImportanceLevel = Literal["critical", "high", "medium", "low"]
UrgencyLevel = Literal["immediate", "soon", "whenever", "none"]

ActionabilityLevel = Literal[
    "reply_required",
    "action_required",
    "review_needed",
    "informational",
    "none",
]

WorkflowState = Literal[
    "new",
    "active",
    "waiting_on_others",
    "stalled",
    "completed",
    "archived",
]

ConfidenceLevel = Literal["high", "medium", "low"]
RiskLevel = Literal["none", "low", "medium", "high"]

ActionType = Literal[
    "CLASSIFY",
    "LABEL",
    "UNLABEL",
    "ARCHIVE",
    "UNARCHIVE",
    "MARK_IMPORTANT",
    "SURFACE",
    "REQUEST_REVIEW",
]

OperationStatus = Literal[
    "pending",
    "approved",
    "executing",
    "completed",
    "failed",
    "rolled_back",
]

SyncStatus = Literal["pending", "syncing", "synced", "error"]


# ── Classification Schemas ────────────────────────────────────


class ThreadClassificationOutput(BaseModel):
    """Schema for LLM classification output. Enforced via structured output."""

    # Summarization
    subject_summary: str = Field(max_length=200)
    conversation_summary: str = Field(max_length=500)

    # Classification dimensions
    domain: str = Field(max_length=100, description="User-discoverable category")
    intent: IntentType
    relationship: RelationshipType
    importance: ImportanceLevel
    urgency: UrgencyLevel
    actionability: ActionabilityLevel
    required_action: str | None = Field(default=None, max_length=200)
    workflow_state: WorkflowState

    # Confidence
    classification_confidence: ConfidenceLevel
    confidence_explanation: str = Field(max_length=300)

    # Evidence
    classification_evidence: list[str] = Field(default_factory=list, max_length=5)

    # Routing
    recommended_destination: str | None = Field(default=None, max_length=100)
    recommended_actions: list[str] = Field(default_factory=list, max_length=3)


# ── Thread Context (Input to AI Pipeline) ─────────────────────


class ThreadParticipantContext(BaseModel):
    """Participant info provided to the AI pipeline."""

    email: str
    display_name: str | None = None
    domain: str | None = None
    is_automated: bool = False
    message_count: int = 0


class MessageContext(BaseModel):
    """Single message info provided to the AI pipeline."""

    from_email: str | None = None
    from_name: str | None = None
    date: datetime
    body_text: str = ""
    has_attachments: bool = False
    is_reply: bool = False


class ThreadContext(BaseModel):
    """Complete thread context for AI classification input."""

    thread_id: str
    subject: str | None = None
    message_count: int = 0
    first_message_date: datetime | None = None
    last_message_date: datetime | None = None
    is_in_inbox: bool = True
    is_unread: bool = False

    participants: list[ThreadParticipantContext] = Field(default_factory=list)
    messages: list[MessageContext] = Field(default_factory=list)

    # Pre-computed signals
    is_automated_sender: bool = False
    primary_sender_domain: str | None = None
    has_list_unsubscribe: bool = False


# ── Action Schemas ────────────────────────────────────────────


class ActionCommand(BaseModel):
    """A single action to execute against the mailbox."""

    action_type: ActionType
    thread_id: UUID
    provider_thread_id: str

    # Action-specific data
    label_name: str | None = None
    label_id: str | None = None

    # Decision context
    classification_id: UUID | None = None
    policy_id: UUID | None = None
    confidence: ConfidenceLevel | None = None
    risk_level: RiskLevel = "none"


class ActionResult(BaseModel):
    """Result of executing an action."""

    operation_id: UUID
    action_type: ActionType
    status: OperationStatus
    previous_state: dict | None = None
    actual_changes: dict | None = None
    failure_reason: str | None = None
    verified: bool = False


# ── API Response Schemas ──────────────────────────────────────


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str
    database: str = "unknown"
    redis: str = "unknown"


class MailboxStatusResponse(BaseModel):
    """Mailbox sync status."""

    mailbox_id: UUID
    provider_type: str
    provider_email: str
    sync_status: SyncStatus
    last_synced_at: datetime | None = None
    total_threads: int = 0
    classified_threads: int = 0


class ThreadSummaryResponse(BaseModel):
    """Thread listing item."""

    id: UUID
    provider_thread_id: str
    subject: str | None = None
    snippet: str | None = None
    message_count: int = 0
    last_message_at: datetime | None = None
    is_in_inbox: bool = True
    is_unread: bool = False
    primary_sender_email: str | None = None

    # Current classification (if exists)
    domain: str | None = None
    importance: ImportanceLevel | None = None
    urgency: UrgencyLevel | None = None
    actionability: ActionabilityLevel | None = None
    workflow_state: WorkflowState | None = None
    classification_confidence: ConfidenceLevel | None = None


class ClassificationSummaryResponse(BaseModel):
    """Aggregate classification statistics."""

    total_classified: int = 0
    high_confidence: int = 0
    medium_confidence: int = 0
    low_confidence: int = 0
    domain_distribution: dict[str, int] = Field(default_factory=dict)
    importance_distribution: dict[str, int] = Field(default_factory=dict)
    actionability_distribution: dict[str, int] = Field(default_factory=dict)


class OperationResponse(BaseModel):
    """Operation log entry."""

    id: UUID
    action_type: ActionType
    status: OperationStatus
    thread_id: UUID | None = None
    provider_thread_id: str | None = None
    confidence_at_action: ConfidenceLevel | None = None
    risk_level: RiskLevel | None = None
    is_rolled_back: bool = False
    created_at: datetime
    completed_at: datetime | None = None
