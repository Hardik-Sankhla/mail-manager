"""SQLAlchemy ORM models — canonical data model for AI Inbox Operations.

All 12 tables from DATA_MODEL.md implemented as SQLAlchemy mapped classes.
Uses SQLAlchemy 2.0 declarative mapping with type annotations.

Table relationships are defined with proper foreign keys, cascades,
and back_populates for bidirectional navigation.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


class User(Base):
    """Application user."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255))
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    mailboxes: Mapped[list["Mailbox"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Mailbox(Base):
    """A connected email account (e.g., a Gmail mailbox)."""

    __tablename__ = "mailboxes"
    __table_args__ = (UniqueConstraint("user_id", "provider_type", "provider_email"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider_type: Mapped[str] = mapped_column(String(50), nullable=False)  # gmail, microsoft, imap
    provider_email: Mapped[str] = mapped_column(String(320), nullable=False)
    provider_user_id: Mapped[str | None] = mapped_column(String(255))

    # OAuth tokens — encrypted at rest
    encrypted_refresh_token: Mapped[str | None] = mapped_column(Text)
    encrypted_access_token: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Sync state
    last_history_id: Mapped[str | None] = mapped_column(String(255))
    sync_status: Mapped[str] = mapped_column(
        String(50), default="pending", server_default="pending"
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Statistics
    total_threads: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    classified_threads: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="mailboxes")
    threads: Mapped[list["Thread"]] = relationship(
        back_populates="mailbox", cascade="all, delete-orphan"
    )
    sync_checkpoints: Mapped[list["SyncCheckpoint"]] = relationship(
        back_populates="mailbox", cascade="all, delete-orphan"
    )
    classification_runs: Mapped[list["ClassificationRun"]] = relationship(
        back_populates="mailbox", cascade="all, delete-orphan"
    )


class Thread(Base):
    """Canonical representation of an email conversation thread."""

    __tablename__ = "threads"
    __table_args__ = (
        UniqueConstraint("mailbox_id", "provider_thread_id"),
        Index("idx_threads_mailbox_last_msg", "mailbox_id", "last_message_at"),
        Index("idx_threads_primary_sender_domain", "mailbox_id", "primary_sender_domain"),
        Index(
            "idx_threads_is_in_inbox",
            "mailbox_id",
            postgresql_where="is_in_inbox = true",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mailboxes.id", ondelete="CASCADE"), nullable=False
    )
    provider_thread_id: Mapped[str] = mapped_column(String(255), nullable=False)

    # Thread metadata
    subject: Mapped[str | None] = mapped_column(Text)
    subject_normalized: Mapped[str | None] = mapped_column(Text)
    message_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    first_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    snippet: Mapped[str | None] = mapped_column(Text)

    # Provider state
    provider_label_ids: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )
    is_in_inbox: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    is_unread: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_important: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_starred: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    # Computed metadata
    has_attachments: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_automated_sender: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    primary_sender_email: Mapped[str | None] = mapped_column(String(320))
    primary_sender_domain: Mapped[str | None] = mapped_column(String(255))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    mailbox: Mapped["Mailbox"] = relationship(back_populates="threads")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan", order_by="Message.internal_date"
    )
    classifications: Mapped[list["Classification"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan"
    )
    operations: Mapped[list["Operation"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan"
    )
    feedback: Mapped[list["Feedback"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan"
    )


class Message(Base):
    """Individual email message within a thread."""

    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("thread_id", "provider_message_id"),
        Index("idx_messages_thread_date", "thread_id", "internal_date"),
        Index("idx_messages_from_email", "from_email"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    provider_message_id: Mapped[str] = mapped_column(String(255), nullable=False)
    provider_thread_id: Mapped[str] = mapped_column(String(255), nullable=False)

    # Sender
    from_email: Mapped[str | None] = mapped_column(String(320))
    from_name: Mapped[str | None] = mapped_column(String(255))

    # Content
    subject: Mapped[str | None] = mapped_column(Text)
    body_text: Mapped[str | None] = mapped_column(Text)
    body_text_length: Mapped[int | None] = mapped_column(Integer)
    body_snippet: Mapped[str | None] = mapped_column(String(500))

    # Threading headers
    message_id_header: Mapped[str | None] = mapped_column(String(500))
    in_reply_to_header: Mapped[str | None] = mapped_column(String(500))
    references_headers: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )

    # Attachments
    has_attachments: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    attachment_metadata: Mapped[dict | None] = mapped_column(JSONB)

    # Provider state
    provider_label_ids: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )
    is_unread: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    # Timestamps and metadata
    internal_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    raw_headers: Mapped[dict | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    thread: Mapped["Thread"] = relationship(back_populates="messages")
    message_participants: Mapped[list["MessageParticipant"]] = relationship(
        back_populates="message", cascade="all, delete-orphan"
    )


class Participant(Base):
    """Known email participant across the mailbox."""

    __tablename__ = "participants"
    __table_args__ = (
        UniqueConstraint("mailbox_id", "email"),
        Index("idx_participants_domain", "mailbox_id", "domain"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mailboxes.id", ondelete="CASCADE"), nullable=False
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255))
    domain: Mapped[str | None] = mapped_column(String(255))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), index=True
    )

    is_automated: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    message_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    organization: Mapped["Organization | None"] = relationship(back_populates="participants")
    message_participants: Mapped[list["MessageParticipant"]] = relationship(
        back_populates="participant"
    )


class MessageParticipant(Base):
    """Junction table: message ↔ participant with role."""

    __tablename__ = "message_participants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    participant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # from, to, cc, bcc
    position: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    message: Mapped["Message"] = relationship(back_populates="message_participants")
    participant: Mapped["Participant"] = relationship(back_populates="message_participants")


class Organization(Base):
    """Inferred organization based on email domain."""

    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str | None] = mapped_column(String(255))
    org_type: Mapped[str | None] = mapped_column(String(50))  # company, service, personal, unknown

    participant_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    thread_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    participants: Mapped[list["Participant"]] = relationship(back_populates="organization")


class Classification(Base):
    """Semantic classification of a thread. Versioned — each re-classification creates a new row."""

    __tablename__ = "classifications"
    __table_args__ = (
        Index(
            "idx_classifications_thread_current",
            "thread_id",
            postgresql_where="is_current = true",
        ),
        Index(
            "idx_classifications_confidence",
            "classification_confidence",
            postgresql_where="is_current = true",
        ),
        Index(
            "idx_classifications_importance",
            "importance",
            postgresql_where="is_current = true",
        ),
        Index(
            "idx_classifications_actionability",
            "actionability",
            postgresql_where="is_current = true",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    classification_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("classification_runs.id", ondelete="SET NULL"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Classification dimensions
    domain: Mapped[str | None] = mapped_column(String(100))
    intent: Mapped[str] = mapped_column(String(50), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    importance: Mapped[str] = mapped_column(String(20), nullable=False)
    urgency: Mapped[str] = mapped_column(String(20), nullable=False)
    actionability: Mapped[str] = mapped_column(String(50), nullable=False)
    required_action: Mapped[str | None] = mapped_column(String(500))
    workflow_state: Mapped[str] = mapped_column(String(50), nullable=False)

    # Summarization
    subject_summary: Mapped[str | None] = mapped_column(String(500))
    conversation_summary: Mapped[str | None] = mapped_column(Text)

    # Confidence
    classification_confidence: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence_explanation: Mapped[str | None] = mapped_column(Text)
    classification_evidence: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )

    # Risk and routing
    risk_level: Mapped[str | None] = mapped_column(String(20))
    recommended_destination: Mapped[str | None] = mapped_column(String(100))
    recommended_actions: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, server_default="{}"
    )

    # Model tracking
    model_id: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(100))
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float)
    latency_ms: Mapped[int | None] = mapped_column(Integer)

    # Versioning
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    thread: Mapped["Thread"] = relationship(back_populates="classifications")
    classification_run: Mapped["ClassificationRun | None"] = relationship(
        back_populates="classifications"
    )


class ClassificationRun(Base):
    """Batch classification job tracking."""

    __tablename__ = "classification_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mailboxes.id", ondelete="CASCADE"), nullable=False
    )
    run_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # initial_audit, incremental, reclassification
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )  # pending, running, completed, failed, cancelled

    total_threads: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    completed_threads: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    failed_threads: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    total_input_tokens: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    total_output_tokens: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    total_estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")

    model_id: Mapped[str | None] = mapped_column(String(100))
    config: Mapped[dict | None] = mapped_column(JSONB)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    mailbox: Mapped["Mailbox"] = relationship(back_populates="classification_runs")
    classifications: Mapped[list["Classification"]] = relationship(
        back_populates="classification_run"
    )


class Policy(Base):
    """Declarative automation policy."""

    __tablename__ = "policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")

    # Matching conditions (JSONB for flexible matching)
    conditions: Mapped[dict] = mapped_column(JSONB, nullable=False)
    allowed_actions: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)

    min_confidence: Mapped[str] = mapped_column(String(20), nullable=False)  # high, medium, low
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)  # none, low, medium, high
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    is_system_default: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    operations: Mapped[list["Operation"]] = relationship(back_populates="policy")


class Operation(Base):
    """Audit trail for every mailbox mutation."""

    __tablename__ = "operations"
    __table_args__ = (
        Index("idx_operations_mailbox_created", "mailbox_id", "created_at"),
        Index("idx_operations_thread", "thread_id"),
        Index(
            "idx_operations_status",
            "status",
            postgresql_where="status IN ('pending', 'executing')",
        ),
        Index(
            "idx_operations_batch",
            "batch_id",
            postgresql_where="batch_id IS NOT NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mailboxes.id", ondelete="CASCADE"), nullable=False
    )
    thread_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("threads.id", ondelete="SET NULL")
    )
    classification_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("classifications.id", ondelete="SET NULL")
    )
    policy_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("policies.id", ondelete="SET NULL")
    )

    action_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # LABEL, UNLABEL, ARCHIVE, MARK_IMPORTANT, SURFACE, REQUEST_REVIEW
    status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # pending, approved, executing, completed, failed, rolled_back

    # State tracking
    previous_state: Mapped[dict | None] = mapped_column(JSONB)
    requested_changes: Mapped[dict] = mapped_column(JSONB, nullable=False)
    actual_changes: Mapped[dict | None] = mapped_column(JSONB)

    # Provider references
    provider_thread_id: Mapped[str | None] = mapped_column(String(255))
    provider_message_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    # Decision context
    confidence_at_action: Mapped[str | None] = mapped_column(String(20))
    risk_level: Mapped[str | None] = mapped_column(String(20))

    # Approval
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_approved: Mapped[bool | None] = mapped_column(Boolean)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Error handling
    failure_reason: Mapped[str | None] = mapped_column(Text)

    # Rollback
    rollback_info: Mapped[dict | None] = mapped_column(JSONB)
    is_rolled_back: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    rolled_back_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Batch grouping
    batch_id: Mapped[str | None] = mapped_column(String(100))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    thread: Mapped["Thread | None"] = relationship(back_populates="operations")
    policy: Mapped["Policy | None"] = relationship(back_populates="operations")


class Feedback(Base):
    """User correction to a classification."""

    __tablename__ = "feedback"
    __table_args__ = (
        Index("idx_feedback_thread", "thread_id"),
        Index(
            "idx_feedback_unapplied",
            "applied",
            postgresql_where="applied = false",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    classification_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("classifications.id", ondelete="SET NULL")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    feedback_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # correction, approval, rejection
    original_classification: Mapped[dict | None] = mapped_column(JSONB)
    corrected_classification: Mapped[dict | None] = mapped_column(JSONB)
    correction_reason: Mapped[str | None] = mapped_column(Text)
    affected_dimensions: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    applied: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    thread: Mapped["Thread"] = relationship(back_populates="feedback")


class SyncCheckpoint(Base):
    """Resumable sync state checkpoint."""

    __tablename__ = "sync_checkpoints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mailboxes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sync_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # initial_list, initial_fetch, incremental
    checkpoint_data: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # in_progress, completed, failed

    progress_total: Mapped[int | None] = mapped_column(Integer)
    progress_current: Mapped[int | None] = mapped_column(Integer)
    last_page_token: Mapped[str | None] = mapped_column(Text)
    last_history_id: Mapped[str | None] = mapped_column(String(255))

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    mailbox: Mapped["Mailbox"] = relationship(back_populates="sync_checkpoints")
