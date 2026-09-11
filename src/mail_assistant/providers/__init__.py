"""Mail provider protocol — abstract interface for email providers.

All provider-specific logic must implement this protocol.
The rest of the application depends only on this interface,
never on Gmail-specific types or API calls.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Protocol, runtime_checkable


class MessageFormat(StrEnum):
    """Format for message retrieval."""

    FULL = "full"  # Complete message with parsed body
    METADATA = "metadata"  # Headers and metadata only
    MINIMAL = "minimal"  # IDs and labels only


class LabelVisibility(StrEnum):
    """Label visibility in provider UI."""

    SHOW = "labelShow"
    HIDE = "labelHide"
    SHOW_IF_UNREAD = "labelShowIfUnread"


@dataclass
class ProviderLabel:
    """A label/folder from the provider."""

    id: str
    name: str
    label_type: str = "user"  # system or user
    message_count: int = 0
    threads_count: int = 0
    color: str | None = None


@dataclass
class RawMessageHeader:
    """A single email header."""

    name: str
    value: str


@dataclass
class RawMessagePart:
    """A MIME part of a message."""

    mime_type: str
    body_data: str | None = None  # Base64-encoded body
    body_size: int = 0
    filename: str | None = None
    headers: list[RawMessageHeader] = field(default_factory=list)
    parts: list["RawMessagePart"] = field(default_factory=list)


@dataclass
class RawMessage:
    """Raw message from the provider, before normalization."""

    id: str
    thread_id: str
    label_ids: list[str] = field(default_factory=list)
    snippet: str = ""
    internal_date: int = 0  # Milliseconds since epoch
    size_estimate: int = 0
    headers: list[RawMessageHeader] = field(default_factory=list)
    payload: RawMessagePart | None = None
    raw: str | None = None  # Raw RFC 2822 message (if requested)


@dataclass
class RawThread:
    """Raw thread from the provider, before normalization."""

    id: str
    snippet: str = ""
    history_id: str = ""
    messages: list[RawMessage] = field(default_factory=list)


@dataclass
class ThreadListItem:
    """Minimal thread reference from a list operation."""

    id: str
    snippet: str = ""
    history_id: str = ""


@dataclass
class ThreadListPage:
    """A page of thread listing results."""

    threads: list[ThreadListItem] = field(default_factory=list)
    next_page_token: str | None = None
    result_size_estimate: int = 0


@dataclass
class HistoryRecord:
    """A single history change record."""

    id: str
    messages_added: list[dict] = field(default_factory=list)
    messages_deleted: list[dict] = field(default_factory=list)
    labels_added: list[dict] = field(default_factory=list)
    labels_removed: list[dict] = field(default_factory=list)


@dataclass
class HistoryPage:
    """A page of history records."""

    history: list[HistoryRecord] = field(default_factory=list)
    next_page_token: str | None = None
    history_id: str = ""  # Latest history ID after this page


@dataclass
class UserProfile:
    """User profile from the provider."""

    email_address: str
    messages_total: int = 0
    threads_total: int = 0
    history_id: str = ""


@dataclass
class AuthCredentials:
    """Credentials for authenticating with a provider."""

    client_secrets_path: str
    scopes: list[str] = field(default_factory=list)
    token_path: str | None = None


@dataclass
class AuthSession:
    """Result of successful authentication."""

    access_token: str
    refresh_token: str | None = None
    token_expiry: datetime | None = None
    user_email: str = ""
    user_id: str = ""


@runtime_checkable
class MailProvider(Protocol):
    """Abstract interface for email providers.

    All provider-specific implementations must satisfy this protocol.
    The system interacts with email exclusively through this interface.
    """

    @property
    def provider_type(self) -> str:
        """Provider identifier (e.g., 'gmail', 'microsoft')."""
        ...

    async def authenticate(self, credentials: AuthCredentials) -> AuthSession:
        """Authenticate with the provider and return a session."""
        ...

    async def get_profile(self) -> UserProfile:
        """Get the authenticated user's profile."""
        ...

    async def list_threads(
        self,
        query: str = "",
        page_token: str | None = None,
        max_results: int = 100,
    ) -> ThreadListPage:
        """List threads, optionally filtered by query."""
        ...

    async def get_thread(
        self,
        thread_id: str,
        format: MessageFormat = MessageFormat.FULL,
    ) -> RawThread:
        """Get a complete thread with all messages."""
        ...

    async def get_message(
        self,
        message_id: str,
        format: MessageFormat = MessageFormat.FULL,
    ) -> RawMessage:
        """Get a single message."""
        ...

    async def list_labels(self) -> list[ProviderLabel]:
        """List all labels/folders."""
        ...

    async def create_label(
        self,
        name: str,
        visibility: LabelVisibility = LabelVisibility.SHOW,
    ) -> ProviderLabel:
        """Create a new label."""
        ...

    async def modify_thread_labels(
        self,
        thread_id: str,
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> None:
        """Add or remove labels from a thread."""
        ...

    async def batch_modify_labels(
        self,
        message_ids: list[str],
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> None:
        """Batch modify labels on multiple messages (max 1000)."""
        ...

    async def list_history(
        self,
        start_history_id: str,
        history_types: list[str] | None = None,
        page_token: str | None = None,
    ) -> HistoryPage:
        """List mailbox changes since a history ID."""
        ...
