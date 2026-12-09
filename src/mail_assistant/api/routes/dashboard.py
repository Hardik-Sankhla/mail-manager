from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
from mail_assistant.core.database import get_session
from mail_assistant.core.models import Classification, Thread

router = APIRouter(prefix="/mailboxes/{mailbox_id}/dashboard", tags=["dashboard"])

@router.get("/overview")
async def get_dashboard_overview(mailbox_id: UUID, session: AsyncSession = Depends(get_session)):
    """Get the semantic overview of the mailbox."""
    
    # Query Needs You
    stmt_needs_you = (
        select(Classification)
        .join(Thread)
        .where(
            Thread.mailbox_id == mailbox_id,
            Classification.is_current == True,
            Classification.actionability.in_(["reply_required", "action_required"]),
            Classification.workflow_state.in_(["new", "active"])
        )
        .options(selectinload(Classification.thread))
        .order_by(Thread.last_message_at.desc())
        .limit(10)
    )
    res_needs_you = await session.execute(stmt_needs_you)
    needs_you_classes = res_needs_you.scalars().all()
    
    # Query Waiting
    stmt_waiting = (
        select(Classification)
        .join(Thread)
        .where(
            Thread.mailbox_id == mailbox_id,
            Classification.is_current == True,
            Classification.workflow_state == "waiting_on_others"
        )
        .options(selectinload(Classification.thread))
        .order_by(Thread.last_message_at.desc())
        .limit(10)
    )
    res_waiting = await session.execute(stmt_waiting)
    waiting_classes = res_waiting.scalars().all()
    
    # Query Upcoming
    stmt_upcoming = (
        select(Classification)
        .join(Thread)
        .where(
            Thread.mailbox_id == mailbox_id,
            Classification.is_current == True,
            Classification.intent == "scheduling"
        )
        .options(selectinload(Classification.thread))
        .order_by(Thread.last_message_at.desc())
        .limit(10)
    )
    res_upcoming = await session.execute(stmt_upcoming)
    upcoming_classes = res_upcoming.scalars().all()
    
    # Query Review Queue (Low Confidence)
    stmt_review = (
        select(Classification)
        .join(Thread)
        .where(
            Thread.mailbox_id == mailbox_id,
            Classification.is_current == True,
            Classification.classification_confidence == "low"
        )
        .options(selectinload(Classification.thread))
        .order_by(Thread.last_message_at.desc())
        .limit(10)
    )
    res_review = await session.execute(stmt_review)
    review_classes = res_review.scalars().all()
    
    # Format functions
    def format_item(c: Classification):
        return {
            "id": str(c.thread.id),
            "title": c.thread.subject or c.subject_summary or "No Subject",
            "subtitle": c.required_action or c.conversation_summary or "Action needed",
        }
    
    return {
        "metrics": {
            "needsYou": len(needs_you_classes),
            "waiting": len(waiting_classes),
            "upcoming": len(upcoming_classes),
            "reviewQueue": len(review_classes),
        },
        "needsYou": [format_item(c) for c in needs_you_classes],
        "waiting": [format_item(c) for c in waiting_classes],
        "upcoming": [format_item(c) for c in upcoming_classes],
        "reviewQueue": [format_item(c) for c in review_classes],
    }
