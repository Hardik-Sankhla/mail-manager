"""Health check endpoint — verifies API, database, and Redis connectivity."""

from fastapi import APIRouter

from mail_assistant import __version__
from mail_assistant.core.schemas import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check — returns system status.

    Verifies:
    - API server is running
    - Database is reachable
    - Redis is reachable
    """
    db_status = "unknown"
    redis_status = "unknown"

    # Check database
    try:
        from sqlalchemy import text

        from mail_assistant.core.database import get_engine

        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {type(e).__name__}"

    # Check Redis
    try:
        import redis.asyncio as aioredis

        from mail_assistant.config import get_settings

        settings = get_settings()
        r = aioredis.from_url(settings.redis_url)
        await r.ping()
        await r.aclose()
        redis_status = "ok"
    except Exception as e:
        redis_status = f"error: {type(e).__name__}"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        version=__version__,
        database=db_status,
        redis=redis_status,
    )
