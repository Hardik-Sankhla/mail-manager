"""Background tasks for historical and incremental synchronization."""

import uuid

import structlog

from mail_assistant.core.database import get_session_factory
from mail_assistant.sync.engine import sync_mailbox_historical

logger = structlog.get_logger(__name__)


async def sync_mailbox_task(ctx: dict, mailbox_id: uuid.UUID) -> None:
    """ARQ task to perform a historical sync for a mailbox."""
    logger.info("Starting sync_mailbox_task", mailbox_id=str(mailbox_id))

    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            await sync_mailbox_historical(session, mailbox_id, ctx=ctx)
            await session.commit()
            logger.info("Completed sync_mailbox_task", mailbox_id=str(mailbox_id))
        except Exception as e:
            await session.rollback()
            logger.error("Failed sync_mailbox_task", error=str(e), mailbox_id=str(mailbox_id))
            raise
