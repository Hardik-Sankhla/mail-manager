import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from mail_assistant.core.models import Mailbox, SyncCheckpoint
from mail_assistant.sync.engine import sync_mailbox_historical


@pytest.fixture
def mock_gmail_provider():
    provider_mock = AsyncMock()
    
    # Mock get_profile
    profile = AsyncMock()
    profile.history_id = "100"
    profile.messages_total = 10
    profile.threads_total = 10
    provider_mock.get_profile.return_value = profile

    # Mock list_threads to return 2 pages
    page1 = AsyncMock()
    page1.threads = [AsyncMock(id=f"thread_{i}") for i in range(5)]
    page1.next_page_token = "page2_token"

    page2 = AsyncMock()
    page2.threads = [AsyncMock(id=f"thread_{i}") for i in range(5, 10)]
    page2.next_page_token = None

    async def list_threads_mock(page_token=None, max_results=50):
        if page_token == "page2_token":
            return page2
        return page1
    
    provider_mock.list_threads.side_effect = list_threads_mock

    # Mock get_thread
    async def get_thread_mock(thread_id):
        if thread_id == "thread_6":
            # Simulate a crash on thread 6 (in page 2)
            raise RuntimeError("Simulated crash")
        
        thread = AsyncMock()
        thread.id = thread_id
        thread.snippet = "Snippet"
        
        msg = AsyncMock()
        msg.id = f"msg_{thread_id}"
        msg.internal_date = int(datetime.now(timezone.utc).timestamp() * 1000)
        msg.label_ids = ["INBOX"]
        
        # Payload headers
        msg.headers = []
        payload = AsyncMock()
        payload.headers = [
            AsyncMock(name="From", value="Test User <test@example.com>"),
            AsyncMock(name="Subject", value="Test Subject")
        ]
        payload.mime_type = "text/plain"
        payload.body_data = "SGVsbG8=" # Hello
        payload.parts = []
        msg.payload = payload
        
        thread.messages = [msg]
        return thread

    provider_mock.get_thread.side_effect = get_thread_mock
    return provider_mock


@pytest.fixture
def mock_db_session():
    session = AsyncMock()
    
    # Mock execute to return something reasonable
    # Return a mocked Mailbox and a mock Checkpoint when queried
    
    class MockResult:
        def __init__(self, data):
            self.data = data
        def scalar_one_or_none(self):
            return self.data[0] if self.data else None
        def scalars(self):
            return self
        def first(self):
            return self.data[0] if self.data else None
        def scalar_one(self):
            return uuid.uuid4()
            
    mailbox = Mailbox(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        provider_type="gmail",
        provider_email="test@example.com"
    )
    checkpoint = SyncCheckpoint(
        mailbox_id=mailbox.id,
        sync_type="initial_fetch",
        status="in_progress",
        started_at=datetime.now(timezone.utc),
        last_page_token=None,
        progress_current=0
    )
    
    async def execute_mock(stmt, *args, **kwargs):
        stmt_str = str(stmt).lower()
        if "mailboxes" in stmt_str and "select" in stmt_str:
            return MockResult([mailbox])
        if "sync_checkpoints" in stmt_str and "select" in stmt_str:
            return MockResult([checkpoint])
        return MockResult([uuid.uuid4()])
        
    session.execute.side_effect = execute_mock
    return session, mailbox, checkpoint


@pytest.mark.asyncio
async def test_sync_mailbox_historical_interrupt_resume(mock_db_session, mock_gmail_provider):
    session, mailbox, checkpoint = mock_db_session

    with patch("mail_assistant.sync.engine.GmailProvider", return_value=mock_gmail_provider), \
         patch("mail_assistant.sync.engine._get_google_creds"):
        
        # First run, should crash at thread 6
        with pytest.raises(RuntimeError, match="Simulated crash"):
            await sync_mailbox_historical(session, mailbox.id)
        
        assert checkpoint.status == "failed"
        assert checkpoint.last_page_token == "page2_token"
        assert checkpoint.progress_current == 5
        
        # Fix the mock so it doesn't crash anymore
        async def get_thread_mock_fixed(thread_id):
            thread = AsyncMock()
            thread.id = thread_id
            thread.snippet = "Snippet"
            msg = AsyncMock()
            msg.id = f"msg_{thread_id}"
            msg.internal_date = int(datetime.now(timezone.utc).timestamp() * 1000)
            msg.label_ids = ["INBOX"]
            msg.headers = []
            payload = AsyncMock()
            payload.headers = []
            payload.mime_type = "text/plain"
            payload.body_data = ""
            payload.parts = []
            msg.payload = payload
            thread.messages = [msg]
            return thread
        
        mock_gmail_provider.get_thread.side_effect = get_thread_mock_fixed

        # Second run: should resume from page2_token and finish
        checkpoint.status = "in_progress"
        
        await sync_mailbox_historical(session, mailbox.id)

        assert checkpoint.status == "completed"
        assert mailbox.sync_status == "completed"
