from typing import Any
import redis.asyncio as redis
from arq.connections import RedisSettings

from mail_assistant.config import get_settings
from mail_assistant.workers.sync_tasks import sync_mailbox_task
from mail_assistant.workers.tasks import classify_thread_task


async def startup(ctx: dict[str, Any]) -> None:
    """Initialize resources for the worker."""
    settings = get_settings()
    # E.g. Set up global DB pool, rate limiters, etc.
    # ctx['redis'] is automatically provided by arq if we need it
    pass


async def shutdown(ctx: dict[str, Any]) -> None:
    """Clean up resources."""
    pass


class WorkerSettings:
    """ARQ Worker configuration."""
    
    settings = get_settings()
    
    # We parse the redis URL to extract host/port/db
    # Simple parsing for local URL, for production use proper urllib.parse
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    
    functions = [
        classify_thread_task,
        sync_mailbox_task,
    ]
    
    on_startup = startup
    on_shutdown = shutdown
    
    # Restrict concurrency to prevent bursting the RPM limit
    # If RPM limit is 10-15, max_jobs=5 is a safe concurrency level
    max_jobs = 5
    
    # How often the worker checks for new jobs
    poll_delay = 0.5
