import time
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from mail_assistant.ai.rate_limiter import AIRateLimiter, RateLimitExceededException
from mail_assistant.ai.providers.gemini import GeminiProvider, GeminiQuotaExhaustedError
from mail_assistant.ai.base import LLMResponse
from mail_assistant.core.schemas import ThreadClassificationOutput


@pytest.mark.asyncio
async def test_rate_limiter():
    """Test that rate limiter limits based on mocked Redis responses."""
    mock_redis = AsyncMock()
    mock_redis.register_script.return_value = AsyncMock(return_value=1)
    
    limiter = AIRateLimiter(redis_client=mock_redis)
    
    # Should not raise exception
    await limiter.acquire("test-model", rpm_limit=10, tpm_limit=1000, requested_tokens=100)
    
    # Test RPM limit exceeded (script returns 0 for RPM check)
    mock_redis.register_script.return_value = AsyncMock(side_effect=[0]) # First call is RPM
    limiter = AIRateLimiter(redis_client=mock_redis)
    
    with pytest.raises(RateLimitExceededException) as exc:
        await limiter.acquire("test-model", rpm_limit=10, tpm_limit=1000, requested_tokens=100)
        
    assert exc.value.limit_type == "RPM"


@pytest.mark.asyncio
async def test_gemini_provider_fallback():
    """Test Gemini fallback on QuotaExhausted."""
    mock_redis = AsyncMock()
    mock_redis.register_script.return_value = AsyncMock(return_value=1)
    rate_limiter = AIRateLimiter(redis_client=mock_redis)
    
    provider = GeminiProvider(rate_limiter=rate_limiter)
    provider.primary_model = "primary"
    provider.fallback_model = "fallback"
    
    # We will mock _call_with_retries to raise GeminiQuotaExhaustedError on first call,
    # and return success on the second call
    mock_response = LLMResponse(
        parsed=MagicMock(),
        raw_text="{}",
        model="fallback",
        model_version="fallback",
        input_tokens=10,
        output_tokens=10,
        latency_ms=100.0,
        estimated_cost_usd=0.0,
        finish_reason="STOP"
    )
    
    with patch.object(provider, "_call_with_retries", new_callable=AsyncMock) as mock_call:
        mock_call.side_effect = [GeminiQuotaExhaustedError(), mock_response]
        
        # We need a dummy context
        from pydantic import BaseModel
        class DummyContext(BaseModel):
            pass
            
        res = await provider.classify_thread(
            thread_context=DummyContext(),
            schema=ThreadClassificationOutput,
            system_prompt="",
            model="primary",
            temperature=0.1,
            max_tokens=100
        )
        
        assert res.model == "fallback"
        assert mock_call.call_count == 2
        # First call with primary, second with fallback
        assert mock_call.call_args_list[0].kwargs["model"] == "primary"
        assert mock_call.call_args_list[1].kwargs["model"] == "fallback"
