"""Historical sync engine for Mailboxes."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import structlog
from google.oauth2.credentials import Credentials
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from mail_assistant.config import get_settings
from mail_assistant.core.models import (
    Mailbox,
    Message,
    MessageParticipant,
    Participant,
    SyncCheckpoint,
    Thread,
)
from mail_assistant.core.security import decrypt_token
from mail_assistant.providers.gmail.parser import parse_gmail_message
from mail_assistant.providers.gmail.provider import GmailProvider

logger = structlog.get_logger(__name__)


def _get_google_creds(mailbox: Mailbox) -> Credentials:
    settings = get_settings()
    client_secrets_path = Path(settings.gmail_client_secrets_path)
    if not client_secrets_path.exists():
        raise RuntimeError(f"Client secrets not found at {client_secrets_path}")

    with open(client_secrets_path) as f:
        client_config_all = json.load(f)
        client_config = client_config_all.get("web") or client_config_all.get("installed")
        if not client_config:
            raise ValueError("Invalid client_secrets.json format")

    access_token = decrypt_token(mailbox.encrypted_access_token) if mailbox.encrypted_access_token else None
    refresh_token = decrypt_token(mailbox.encrypted_refresh_token) if mailbox.encrypted_refresh_token else None

    return Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri=client_config.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=client_config.get("client_id"),
        client_secret=client_config.get("client_secret"),
        scopes=settings.gmail_scopes,
    )


async def _upsert_participant(session: AsyncSession, mailbox_id: uuid.UUID, p_data: dict) -> uuid.UUID | None:
    if not p_data or not p_data.get("email"):
        return None
    stmt = insert(Participant).values(
        mailbox_id=mailbox_id,
        email_address=p_data["email"],
        name=p_data.get("name"),
        domain=p_data.get("domain"),
    ).on_conflict_do_update(
        index_elements=['mailbox_id', 'email_address'],
        set_=dict(
            name=p_data.get("name"),
        )
    ).returning(Participant.id)
    return (await session.execute(stmt)).scalar_one()


async def sync_mailbox_historical(session: AsyncSession, mailbox_id: uuid.UUID, ctx: dict | None = None) -> None:
    """Perform a historical sync of a mailbox.
    
    Reads threads paginated from the provider, fetches the full thread content,
    parses the messages safely, and stores them in the database using upserts.
    """
    logger.info("Starting historical sync", mailbox_id=str(mailbox_id))
    
    result = await session.execute(select(Mailbox).where(Mailbox.id == mailbox_id))
    mailbox = result.scalar_one_or_none()
    if not mailbox:
        logger.error("Mailbox not found", mailbox_id=str(mailbox_id))
        return

    # Check for existing pending checkpoint
    result = await session.execute(
        select(SyncCheckpoint)
        .where(
            SyncCheckpoint.mailbox_id == mailbox_id,
            SyncCheckpoint.status == "in_progress",
        )
        .order_by(SyncCheckpoint.started_at.desc())
    )
    checkpoint = result.scalars().first()

    if not checkpoint:
        checkpoint = SyncCheckpoint(
            mailbox_id=mailbox_id,
            sync_type="initial_fetch",
            status="in_progress",
            started_at=datetime.now(timezone.utc),
        )
        session.add(checkpoint)
        await session.commit()
        await session.refresh(checkpoint)

    try:
        creds = _get_google_creds(mailbox)
        provider = GmailProvider(credentials=creds)

        page_token = checkpoint.last_page_token
        total_processed = checkpoint.progress_current or 0

        while True:
            logger.info("Fetching thread list page", mailbox_id=str(mailbox_id), page_token=page_token)
            page = await provider.list_threads(page_token=page_token, max_results=50)

            for t_item in page.threads:
                logger.debug("Fetching full thread", thread_id=t_item.id)
                raw_thread = await provider.get_thread(t_item.id)

                if not raw_thread.messages:
                    continue

                first_msg_date = datetime.fromtimestamp(
                    min(m.internal_date for m in raw_thread.messages) / 1000.0, timezone.utc
                )
                last_msg_date = datetime.fromtimestamp(
                    max(m.internal_date for m in raw_thread.messages) / 1000.0, timezone.utc
                )

                thread_subject = None
                parsed_msgs = []
                for msg in raw_thread.messages:
                    parsed = parse_gmail_message(msg)
                    parsed_msgs.append((msg, parsed))
                    if not thread_subject and parsed.get("subject"):
                        thread_subject = parsed["subject"]

                db_thread_stmt = insert(Thread).values(
                    mailbox_id=mailbox_id,
                    provider_thread_id=raw_thread.id,
                    snippet=raw_thread.snippet,
                    message_count=len(raw_thread.messages),
                    first_message_at=first_msg_date,
                    last_message_at=last_msg_date,
                    subject=thread_subject,
                    subject_normalized=thread_subject.lower() if thread_subject else None,
                ).on_conflict_do_update(
                    index_elements=['mailbox_id', 'provider_thread_id'],
                    set_=dict(
                        snippet=raw_thread.snippet,
                        message_count=len(raw_thread.messages),
                        first_message_at=first_msg_date,
                        last_message_at=last_msg_date,
                        subject=thread_subject,
                        subject_normalized=thread_subject.lower() if thread_subject else None,
                    )
                ).returning(Thread.id)
                db_thread_id = (await session.execute(db_thread_stmt)).scalar_one()

                for msg, parsed in parsed_msgs:
                    from_participant = parsed.get("from_participant")
                    from_email = from_participant.get("email") if from_participant else None
                    
                    db_msg_stmt = insert(Message).values(
                        thread_id=db_thread_id,
                        provider_message_id=msg.id,
                        provider_thread_id=raw_thread.id,
                        from_email=from_email,
                        subject=parsed.get("subject"),
                        body_text=parsed.get("body_text", ""),
                        body_text_length=len(parsed.get("body_text", "")),
                        message_id_header=parsed.get("message_id_header"),
                        in_reply_to_header=parsed.get("in_reply_to_header"),
                        references_headers=parsed.get("references_headers", []),
                        has_attachments=parsed.get("has_attachments", False),
                        provider_label_ids=msg.label_ids,
                        is_unread="UNREAD" in msg.label_ids,
                        internal_date=datetime.fromtimestamp(msg.internal_date / 1000.0, timezone.utc),
                    ).on_conflict_do_update(
                        index_elements=['thread_id', 'provider_message_id'],
                        set_=dict(
                            provider_label_ids=msg.label_ids,
                            is_unread="UNREAD" in msg.label_ids,
                        )
                    ).returning(Message.id)
                    db_msg_id = (await session.execute(db_msg_stmt)).scalar_one()

                    participants_to_upsert = [
                        ("from", [parsed.get("from_participant")] if parsed.get("from_participant") else []),
                        ("to", parsed.get("to_participants", [])),
                        ("cc", parsed.get("cc_participants", [])),
                        ("bcc", parsed.get("bcc_participants", [])),
                    ]
                    
                    for p_type, p_list in participants_to_upsert:
                        for p_data in p_list:
                            p_id = await _upsert_participant(session, mailbox_id, p_data)
                            if p_id:
                                mp_stmt = insert(MessageParticipant).values(
                                    message_id=db_msg_id,
                                    participant_id=p_id,
                                    role=p_type
                                ).on_conflict_do_nothing()
                                await session.execute(mp_stmt)

                # Enqueue classification task if ctx is provided
                if ctx and "redis" in ctx:
                    content_parts = [f"Subject: {thread_subject or 'No Subject'}"]
                    for msg, parsed in parsed_msgs:
                        from_p = parsed.get("from_participant", {})
                        from_email = from_p.get("email") if from_p else "Unknown"
                        content_parts.append(f"--- Message from {from_email} ---")
                        content_parts.append(parsed.get("body_text", ""))
                    thread_content = "\n".join(content_parts)
                    
                    await ctx["redis"].enqueue_job(
                        "classify_thread_task",
                        thread_id=raw_thread.id,
                        content=thread_content,
                        mailbox_id=str(mailbox_id)
                    )

                total_processed += 1

            checkpoint.progress_current = total_processed
            checkpoint.last_page_token = page.next_page_token
            mailbox.total_threads = total_processed
            await session.commit()

            page_token = page.next_page_token
            if not page_token:
                break

        checkpoint.status = "completed"
        mailbox.sync_status = "completed"
        mailbox.last_synced_at = datetime.now(timezone.utc)
        await session.commit()
        logger.info("Sync completed successfully", mailbox_id=str(mailbox_id))

    except Exception as e:
        logger.error("Sync failed", error=str(e), mailbox_id=str(mailbox_id))
        checkpoint.status = "failed"
        mailbox.sync_status = "failed"
        await session.commit()
        raise
