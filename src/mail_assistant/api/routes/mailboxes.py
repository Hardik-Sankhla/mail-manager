"""Mailbox management endpoints."""

import uuid
from typing import Any

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mail_assistant.config import get_settings
from mail_assistant.core.database import get_session
from mail_assistant.core.models import Mailbox, SyncCheckpoint, Thread

router = APIRouter(prefix="/mailboxes", tags=["mailboxes"])


async def get_redis_pool():
    """Dependency for ARQ redis pool."""
    settings = get_settings()
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    pool = await create_pool(redis_settings)
    try:
        yield pool
    finally:
        await pool.close()


@router.get("")
async def list_mailboxes(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """List all registered mailboxes."""
    result = await session.execute(select(Mailbox))
    mailboxes = result.scalars().all()
    return {
        "mailboxes": [
            {
                "id": str(m.id),
                "provider_type": m.provider_type,
                "provider_email": m.provider_email,
                "sync_status": m.sync_status,
                "last_synced_at": m.last_synced_at.isoformat() if m.last_synced_at else None,
            }
            for m in mailboxes
        ]
    }


@router.get("/{mailbox_id}")
async def get_mailbox(
    mailbox_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    """Get mailbox details."""
    result = await session.execute(select(Mailbox).where(Mailbox.id == mailbox_id))
    mailbox = result.scalar_one_or_none()
    if not mailbox:
        raise HTTPException(status_code=404, detail="Mailbox not found")

    return {
        "id": str(mailbox.id),
        "provider_type": mailbox.provider_type,
        "provider_email": mailbox.provider_email,
        "sync_status": mailbox.sync_status,
        "total_threads": mailbox.total_threads,
        "last_synced_at": mailbox.last_synced_at.isoformat() if mailbox.last_synced_at else None,
    }


@router.post("/{mailbox_id}/sync")
async def start_sync(
    mailbox_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    redis_pool=Depends(get_redis_pool),
) -> dict[str, Any]:
    """Start historical sync job for the mailbox."""
    result = await session.execute(select(Mailbox).where(Mailbox.id == mailbox_id))
    mailbox = result.scalar_one_or_none()
    if not mailbox:
        raise HTTPException(status_code=404, detail="Mailbox not found")

    if mailbox.sync_status == "in_progress":
        return {"status": "already_in_progress"}

    # Update state
    mailbox.sync_status = "in_progress"
    await session.commit()

    # Enqueue task to run asynchronously
    await redis_pool.enqueue_job("sync_mailbox_task", mailbox_id)

    return {"status": "started", "message": "Historical sync started"}


@router.get("/{mailbox_id}/sync/status")
async def get_sync_status(
    mailbox_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> dict[str, Any]:
    """Get the status of the current or last sync."""
    result = await session.execute(
        select(SyncCheckpoint)
        .where(SyncCheckpoint.mailbox_id == mailbox_id)
        .order_by(SyncCheckpoint.started_at.desc())
    )
    checkpoint = result.scalars().first()
    if not checkpoint:
        return {"status": "none", "progress": 0}

    return {
        "status": checkpoint.status,
        "progress_current": checkpoint.progress_current,
        "started_at": checkpoint.started_at.isoformat() if checkpoint.started_at else None,
        "updated_at": checkpoint.updated_at.isoformat() if checkpoint.updated_at else None,
    }


@router.post("/{mailbox_id}/reclassify")
async def reclassify_all_threads(
    mailbox_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    redis_pool=Depends(get_redis_pool),
) -> dict[str, Any]:
    """Enqueue all threads in the mailbox for classification."""
    from mail_assistant.core.models import Message
    from sqlalchemy.orm import selectinload
    
    result = await session.execute(
        select(Thread)
        .where(Thread.mailbox_id == mailbox_id)
        .options(selectinload(Thread.messages))
    )
    threads = result.scalars().all()
    
    enqueued_count = 0
    for t in threads:
        if not t.messages:
            continue
            
        content_parts = [f"Subject: {t.subject or 'No Subject'}"]
        for msg in sorted(t.messages, key=lambda m: m.internal_date):
            from_email = msg.from_email or "Unknown"
            content_parts.append(f"--- Message from {from_email} ---")
            content_parts.append(msg.body_text or "")
            
        thread_content = "\n".join(content_parts)
        
        await redis_pool.enqueue_job(
            "classify_thread_task",
            thread_id=t.provider_thread_id,
            content=thread_content,
            mailbox_id=str(mailbox_id)
        )
        enqueued_count += 1

    return {"status": "started", "message": f"Enqueued {enqueued_count} threads for classification"}
