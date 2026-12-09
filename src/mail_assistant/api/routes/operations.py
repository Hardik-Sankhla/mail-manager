from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from mail_assistant.core.database import get_session

router = APIRouter(prefix="/mailboxes/{mailbox_id}/operations", tags=["operations"])

@router.get("/activity")
async def get_activity_log(mailbox_id: UUID, session: AsyncSession = Depends(get_session)):
    """Get audit trail of all AI mutations."""
    return {
        "activities": []
    }

@router.get("/policies")
async def get_policies(mailbox_id: UUID, session: AsyncSession = Depends(get_session)):
    """Get active automation policies."""
    return {
        "policies": []
    }
