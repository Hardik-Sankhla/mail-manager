import time
import logging
from google import genai
from google.genai.errors import APIError
from pydantic import BaseModel
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from mail_assistant.ai.base import LLMProvider, LLMResponse
from mail_assistant.ai.rate_limiter import AIRateLimiter, RateLimitExceededException
from mail_assistant.config import get_settings

logger = logging.getLogger(__name__)


class GeminiQuotaExhaustedError(Exception):
    """Raised when the daily quota is exhausted for a model."""
    pass


class GeminiProvider(LLMProvider):
    """Gemini implementation of the LLM Provider."""

    def __init__(self, rate_limiter: AIRateLimiter):
        settings = get_settings()
        self.api_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else None
        self.client = genai.Client(api_key=self.api_key)
        self.rate_limiter = rate_limiter
        self.rpm_limit = settings.gemini_rpm_limit
        self.tpm_limit = settings.gemini_tpm_limit
        self.primary_model = settings.gemini_model
        self.fallback_model = settings.gemini_fallback_model

    async def classify_thread(
        self,
        thread_context: BaseModel,
        schema: type[BaseModel],
        system_prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        
        # Try primary model first, fallback to fallback_model if Quota is exhausted
        try:
            return await self._call_with_retries(
                model=model,
                thread_context=thread_context,
                schema=schema,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens
            )
        except GeminiQuotaExhaustedError:
            if model != self.fallback_model:
                logger.warning(f"Quota exhausted for {model}. Falling back to {self.fallback_model}.")
                return await self._call_with_retries(
                    model=self.fallback_model,
                    thread_context=thread_context,
                    schema=schema,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
            raise

    # Retry on 429 and 503 errors
    def _is_retryable_error(exception: BaseException) -> bool:
        if isinstance(exception, APIError):
            if exception.code == 429:
                # 429 Too Many Requests
                return True
            if exception.code in (500, 502, 503, 504):
                # Server errors
                return True
        return False

    @retry(
        retry=retry_if_exception_type(APIError),
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1.5, min=2, max=30)
    )
    async def _call_with_retries(
        self,
        model: str,
        thread_context: BaseModel,
        schema: type[BaseModel],
        system_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        
        # Approximate input tokens to request capacity
        # For a real implementation, count_tokens should be used, but for now we approximate
        approx_tokens = len(system_prompt) // 4 + len(thread_context.model_dump_json()) // 4
        
        # 1. Check local rate limiter before making API call
        await self.rate_limiter.acquire(
            model=model,
            rpm_limit=self.rpm_limit,
            tpm_limit=self.tpm_limit,
            requested_tokens=approx_tokens
        )

        # 2. Prepare payload
        contents = thread_context.model_dump_json(indent=2)

        start_time = time.time()
        
        try:
            # 3. Call the model
            response = await self.client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=genai.types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                    response_schema=schema,
                )
            )
        except APIError as e:
            if e.code == 429:
                # Could be RPM, TPM, or RPD (Daily Limit).
                # The GenAI SDK doesn't easily distinguish between daily limit and minute limit 429s, 
                # but typically minute limits hit our internal rate limiter first.
                # If we get a 429 despite our internal limiter, it might be the daily limit.
                # Let tenacity handle retries. If it fails after max retries, it will bubble up.
                raise
            raise

        latency_ms = (time.time() - start_time) * 1000

        # Cost approximation (September 2026 free tier is free, but we track estimates)
        # Assuming Flash pricing: $0.075 / 1M input, $0.30 / 1M output
        usage = response.usage_metadata
        in_tokens = usage.prompt_token_count if usage else approx_tokens
        out_tokens = usage.candidates_token_count if usage else 0
        est_cost = (in_tokens / 1_000_000 * 0.075) + (out_tokens / 1_000_000 * 0.30)

        # 4. Parse response using the schema directly
        # google-genai validates via pydantic if response_schema is passed, and response.parsed contains it
        parsed_obj = response.parsed

        return LLMResponse(
            parsed=parsed_obj,
            raw_text=response.text or "",
            model=model,
            model_version=model, # SDK doesn't expose precise version trivially here
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            latency_ms=latency_ms,
            estimated_cost_usd=est_cost,
            finish_reason=response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN"
        )

    async def count_tokens(self, content: str, model: str) -> int:
        """Count tokens using the SDK."""
        response = await self.client.aio.models.count_tokens(
            model=model,
            contents=content
        )
        return response.total_tokens
