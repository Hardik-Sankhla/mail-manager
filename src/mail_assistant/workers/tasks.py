import logging
from typing import Any
import redis.asyncio as aioredis
from arq import Retry

from mail_assistant.config import get_settings
from mail_assistant.ai.rate_limiter import AIRateLimiter, RateLimitExceededException
from mail_assistant.ai.providers.gemini import GeminiProvider
from mail_assistant.intelligence.schemas import ThreadClassification
from mail_assistant.intelligence.prompts import CLASSIFICATION_SYSTEM_PROMPT
from mail_assistant.core.database import get_session_factory
from mail_assistant.core.models import Classification, Thread
from sqlalchemy import select, text
from pydantic import BaseModel

logger = logging.getLogger(__name__)

async def classify_thread_task(ctx: dict[str, Any], thread_id: str, content: str, mailbox_id: str) -> dict[str, Any]:
    """
    Background task to classify a thread using the Gemini API.
    Handles rate limit exceptions by deferring the task (via arq.Retry).
    """
    settings = get_settings()
    
    # Initialize redis and rate limiter
    redis_client = aioredis.from_url(settings.redis_url)
    rate_limiter = AIRateLimiter(redis_client=redis_client)
    provider = GeminiProvider(rate_limiter=rate_limiter)
    
    # For GeminiProvider context we use BaseModel
    class ThreadContext(BaseModel):
        thread_id: str
        content: str

    context = ThreadContext(thread_id=thread_id, content=content)
    
    try:
        response = await provider.classify_thread(
            thread_context=context,
            schema=ThreadClassification,
            system_prompt=CLASSIFICATION_SYSTEM_PROMPT,
            model=settings.gemini_model,
            temperature=settings.gemini_temperature,
            max_tokens=settings.gemini_max_output_tokens
        )
        
        logger.info(
            f"Successfully classified thread {thread_id} "
            f"(Cost: ${response.estimated_cost_usd:.6f}, Tokens: {response.input_tokens}+{response.output_tokens})"
        )
        
        classification_data: ThreadClassification = response.parsed
        
        # Save to database
        factory = get_session_factory()
        async with factory() as session:
            # Find the thread by provider_thread_id
            result = await session.execute(
                select(Thread).where(
                    Thread.provider_thread_id == thread_id,
                    Thread.mailbox_id == mailbox_id
                )
            )
            thread = result.scalar_one_or_none()
            
            if thread:
                # Mark old classifications as not current
                await session.execute(
                    text("UPDATE classifications SET is_current = false WHERE thread_id = :tid").bindparams(tid=thread.id)
                )
                
                # Insert new classification
                new_class = Classification(
                    thread_id=thread.id,
                    version=1,
                    domain="general", # Could map from intelligence if needed
                    intent=classification_data.intent.value,
                    relationship_type=classification_data.relationship_type.value,
                    importance=classification_data.importance.value,
                    urgency=classification_data.urgency.value,
                    actionability=classification_data.actionability.value,
                    required_action=classification_data.required_action,
                    workflow_state=classification_data.workflow_state.value,
                    subject_summary=classification_data.subject_summary,
                    conversation_summary=classification_data.conversation_summary,
                    classification_confidence=classification_data.classification_confidence.value,
                    confidence_explanation=classification_data.confidence_explanation,
                    classification_evidence=classification_data.classification_evidence,
                    risk_level=classification_data.risk_level.value,
                    recommended_destination=classification_data.recommended_destination,
                    recommended_actions=classification_data.recommended_actions,
                    model_id=response.model,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    estimated_cost_usd=response.estimated_cost_usd,
                    latency_ms=response.latency_ms,
                    is_current=True
                )
                session.add(new_class)
                await session.commit()
            
        await redis_client.aclose()
        return classification_data.model_dump()
        
    except RateLimitExceededException as e:
        logger.warning(f"Rate limit exceeded: {str(e)}. Deferring task.")
        await redis_client.aclose()
        # Defer task by e.retry_after seconds
        raise Retry(defer=e.retry_after)
    except Exception as e:
        logger.error(f"Error classifying thread {thread_id}: {str(e)}")
        await redis_client.aclose()
        raise
