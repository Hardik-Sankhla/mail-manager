import logging
from typing import Any
import redis.asyncio as aioredis
from arq import Retry

from mail_assistant.config import get_settings
from mail_assistant.ai.rate_limiter import AIRateLimiter, RateLimitExceededException
from mail_assistant.ai.providers.gemini import GeminiProvider
from mail_assistant.core.schemas import ThreadClassificationOutput
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# A dummy schema representing the thread context, normally fetched from the DB
class ThreadContext(BaseModel):
    thread_id: str
    content: str


async def classify_thread_task(ctx: dict[str, Any], thread_id: str, content: str) -> dict[str, Any]:
    """
    Background task to classify a thread using the Gemini API.
    Handles rate limit exceptions by deferring the task (via arq.Retry).
    """
    settings = get_settings()
    
    # Initialize redis and rate limiter
    # In a real app, redis connection should be cached in ctx during startup
    redis_client = aioredis.from_url(settings.redis_url)
    rate_limiter = AIRateLimiter(redis_client=redis_client)
    provider = GeminiProvider(rate_limiter=rate_limiter)
    
    context = ThreadContext(thread_id=thread_id, content=content)
    
    system_prompt = (
        "You are an email classification system. Analyze the email thread "
        "and return a JSON object exactly matching the schema."
    )
    
    try:
        response = await provider.classify_thread(
            thread_context=context,
            schema=ThreadClassificationOutput,
            system_prompt=system_prompt,
            model=settings.gemini_model,
            temperature=settings.gemini_temperature,
            max_tokens=settings.gemini_max_output_tokens
        )
        
        logger.info(
            f"Successfully classified thread {thread_id} "
            f"(Cost: ${response.estimated_cost_usd:.6f}, Tokens: {response.input_tokens}+{response.output_tokens})"
        )
        
        # We would then save response.parsed to the database here
        
        await redis_client.aclose()
        return response.parsed.model_dump()
        
    except RateLimitExceededException as e:
        logger.warning(f"Rate limit exceeded: {str(e)}. Deferring task.")
        await redis_client.aclose()
        # Defer task by e.retry_after seconds
        raise Retry(defer=e.retry_after)
    except Exception as e:
        logger.error(f"Error classifying thread {thread_id}: {str(e)}")
        await redis_client.aclose()
        raise
