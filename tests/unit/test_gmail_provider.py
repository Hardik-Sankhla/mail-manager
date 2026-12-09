"""Tests for Gmail Provider."""

import pytest
from unittest.mock import MagicMock

from mail_assistant.providers.gmail.provider import GmailProvider
from mail_assistant.providers import LabelVisibility


@pytest.fixture
def mock_creds():
    return MagicMock()


@pytest.fixture
def provider(mock_creds, mocker):
    mocker.patch("mail_assistant.providers.gmail.provider.build")
    return GmailProvider(credentials=mock_creds)


@pytest.mark.asyncio
async def test_read_only_safety(provider):
    """Test that all mutating methods raise NotImplementedError in Phase 1."""

    with pytest.raises(NotImplementedError, match="Read-only phase"):
        await provider.create_label("test", LabelVisibility.SHOW)

    with pytest.raises(NotImplementedError, match="Read-only phase"):
        await provider.modify_thread_labels("t1", ["l1"], ["l2"])

    with pytest.raises(NotImplementedError, match="Read-only phase"):
        await provider.batch_modify_labels(["m1"], ["l1"], ["l2"])
