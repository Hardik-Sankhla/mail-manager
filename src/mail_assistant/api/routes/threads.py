from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from mail_assistant.core.database import get_session
from mail_assistant.core.models import Thread

# We mount this under the root since we look up threads by their own ID
router = APIRouter(prefix="/threads", tags=["threads"])

@router.get("/{thread_id}")
async def get_thread(thread_id: UUID, session: AsyncSession = Depends(get_session)):
    """Get detailed thread information and timeline."""
    
    result = await session.execute(
        select(Thread)
        .options(selectinload(Thread.messages))
        .where(Thread.id == thread_id)
    )
    thread = result.scalar_one_or_none()
    
    if not thread:
        return {"error": "Thread not found"}

    # Return a structured representation of the thread + classification context
    return {
        "id": str(thread.id),
        "subject": thread.subject,
        "first_message_at": thread.first_message_at,
        "classification": {
            "intent": "Unknown",
            "urgency": "Unknown",
            "importance": "Unknown",
            "actionability": "Unknown"
        },
        "participants": [],
        "timeline": [
            {
                "id": str(msg.id),
                "type": "message",
                "timestamp": msg.internal_date,
                "from": msg.from_email,
                "snippet": msg.body_snippet,
            }
            for msg in thread.messages
        ]
    }
