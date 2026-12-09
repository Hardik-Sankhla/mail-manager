"""Gmail provider implementation."""

import asyncio
from typing import Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import (
    retry,
    retry_if_exception,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from mail_assistant.providers import (
    AuthCredentials,
    AuthSession,
    HistoryPage,
    LabelVisibility,
    MailProvider,
    MessageFormat,
    ProviderLabel,
    RawMessage,
    RawMessageHeader,
    RawMessagePart,
    RawThread,
    ThreadListItem,
    ThreadListPage,
    UserProfile,
)


def is_retryable_http_error(e: BaseException) -> bool:
    """Return True if exception is a retryable HttpError (e.g., 429, 500, 502, 503, 504)."""
    if isinstance(e, HttpError):
        status = e.resp.status
        if status == 429 or status >= 500:
            return True
    return False


retry_decorator = retry(
    retry=retry_if_exception_type(Exception) & retry_if_exception(is_retryable_http_error),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    stop=stop_after_attempt(5),
    reraise=True,
)


class GmailProvider(MailProvider):
    """Gmail implementation of the MailProvider protocol."""

    def __init__(self, credentials: Credentials | None = None) -> None:
        """Initialize the Gmail provider.
        
        Args:
            credentials: The OAuth2 credentials.
        """
        self._credentials = credentials
        self._service = None
        if credentials:
            self._service = build("gmail", "v1", credentials=credentials, cache_discovery=False)

    @property
    def provider_type(self) -> str:
        return "gmail"

    async def authenticate(self, credentials: AuthCredentials) -> AuthSession:
        raise NotImplementedError("Authentication is handled by the FastAPI OAuth callback route.")

    @retry_decorator
    async def get_profile(self) -> UserProfile:
        def _call():
            return self._service.users().getProfile(userId="me").execute()

        profile = await asyncio.to_thread(_call)
        return UserProfile(
            email_address=profile.get("emailAddress", ""),
            messages_total=profile.get("messagesTotal", 0),
            threads_total=profile.get("threadsTotal", 0),
            history_id=str(profile.get("historyId", "")),
        )

    @retry_decorator
    async def list_threads(
        self,
        query: str = "",
        page_token: str | None = None,
        max_results: int = 100,
    ) -> ThreadListPage:
        def _call():
            return (
                self._service.users()
                .threads()
                .list(userId="me", q=query, pageToken=page_token, maxResults=max_results)
                .execute()
            )

        response = await asyncio.to_thread(_call)

        threads = []
        for t in response.get("threads", []):
            threads.append(
                ThreadListItem(
                    id=t.get("id", ""),
                    snippet=t.get("snippet", ""),
                    history_id=str(t.get("historyId", "")),
                )
            )

        return ThreadListPage(
            threads=threads,
            next_page_token=response.get("nextPageToken"),
            result_size_estimate=response.get("resultSizeEstimate", 0),
        )

    def _parse_part(self, part_data: dict[str, Any]) -> RawMessagePart:
        headers = [
            RawMessageHeader(name=h.get("name", ""), value=h.get("value", ""))
            for h in part_data.get("headers", [])
        ]

        body_data = None
        body_size = 0
        if "body" in part_data:
            body_data = part_data["body"].get("data")
            body_size = part_data["body"].get("size", 0)

        parts = []
        for child in part_data.get("parts", []):
            parts.append(self._parse_part(child))

        return RawMessagePart(
            mime_type=part_data.get("mimeType", ""),
            body_data=body_data,
            body_size=body_size,
            filename=part_data.get("filename"),
            headers=headers,
            parts=parts,
        )

    def _parse_message(self, msg_data: dict[str, Any]) -> RawMessage:
        payload = msg_data.get("payload")
        parsed_payload = self._parse_part(payload) if payload else None

        headers = []
        if payload:
            headers = [
                RawMessageHeader(name=h.get("name", ""), value=h.get("value", ""))
                for h in payload.get("headers", [])
            ]

        return RawMessage(
            id=msg_data.get("id", ""),
            thread_id=msg_data.get("threadId", ""),
            label_ids=msg_data.get("labelIds", []),
            snippet=msg_data.get("snippet", ""),
            internal_date=int(msg_data.get("internalDate", 0)),
            size_estimate=msg_data.get("sizeEstimate", 0),
            headers=headers,
            payload=parsed_payload,
            raw=msg_data.get("raw"),
        )

    @retry_decorator
    async def get_thread(
        self,
        thread_id: str,
        format: MessageFormat = MessageFormat.FULL,
    ) -> RawThread:
        gmail_format = format.value if format != MessageFormat.MINIMAL else "minimal"

        def _call():
            return (
                self._service.users()
                .threads()
                .get(userId="me", id=thread_id, format=gmail_format)
                .execute()
            )

        thread_data = await asyncio.to_thread(_call)

        messages = [self._parse_message(m) for m in thread_data.get("messages", [])]

        return RawThread(
            id=thread_data.get("id", ""),
            snippet=thread_data.get("snippet", ""),
            history_id=str(thread_data.get("historyId", "")),
            messages=messages,
        )

    @retry_decorator
    async def get_message(
        self,
        message_id: str,
        format: MessageFormat = MessageFormat.FULL,
    ) -> RawMessage:
        gmail_format = format.value if format != MessageFormat.MINIMAL else "minimal"

        def _call():
            return (
                self._service.users()
                .messages()
                .get(userId="me", id=message_id, format=gmail_format)
                .execute()
            )

        msg_data = await asyncio.to_thread(_call)
        return self._parse_message(msg_data)

    @retry_decorator
    async def list_labels(self) -> list[ProviderLabel]:
        def _call():
            return self._service.users().labels().list(userId="me").execute()

        response = await asyncio.to_thread(_call)

        labels = []
        for l in response.get("labels", []):
            labels.append(
                ProviderLabel(
                    id=l.get("id", ""),
                    name=l.get("name", ""),
                    label_type=l.get("type", "user"),
                    message_count=l.get("messagesTotal", 0),
                    threads_count=l.get("threadsTotal", 0),
                    color=l.get("color", {}).get("backgroundColor"),
                )
            )
        return labels

    async def create_label(
        self,
        name: str,
        visibility: LabelVisibility = LabelVisibility.SHOW,
    ) -> ProviderLabel:
        raise NotImplementedError("Read-only phase")

    async def modify_thread_labels(
        self,
        thread_id: str,
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> None:
        raise NotImplementedError("Read-only phase")

    async def batch_modify_labels(
        self,
        message_ids: list[str],
        add_label_ids: list[str] | None = None,
        remove_label_ids: list[str] | None = None,
    ) -> None:
        raise NotImplementedError("Read-only phase")

    @retry_decorator
    async def list_history(
        self,
        start_history_id: str,
        history_types: list[str] | None = None,
        page_token: str | None = None,
    ) -> HistoryPage:
        def _call():
            req = self._service.users().history().list(userId="me", startHistoryId=start_history_id)
            if history_types:
                req.historyTypes = history_types
            if page_token:
                req.pageToken = page_token
            return req.execute()

        response = await asyncio.to_thread(_call)

        return HistoryPage(
            history=[],
            next_page_token=response.get("nextPageToken"),
            history_id=str(response.get("historyId", "")),
        )
