import time
from redis.asyncio import Redis

class RateLimitExceededException(Exception):
    """Raised when rate limits are exceeded."""
    def __init__(self, limit_type: str, retry_after: float):
        self.limit_type = limit_type
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded for {limit_type}. Retry after {retry_after:.1f}s")


# A standard Token Bucket algorithm implemented in Lua for atomicity
# Keys:
# 1. tokens_key: The key storing the number of tokens
# 2. ts_key: The key storing the last timestamp the bucket was updated
# Args:
# 1. rate: Tokens added per second
# 2. capacity: Maximum tokens in the bucket
# 3. now: Current timestamp in seconds
# 4. requested: Tokens requested
TOKEN_BUCKET_SCRIPT = """
local tokens_key = KEYS[1]
local ts_key = KEYS[2]

local rate = tonumber(ARGV[1])
local capacity = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local requested = tonumber(ARGV[4])

local fill_time = capacity / rate
local ttl = math.floor(fill_time * 2)

local last_tokens = tonumber(redis.call('get', tokens_key))
if last_tokens == nil then
    last_tokens = capacity
end

local last_refreshed = tonumber(redis.call('get', ts_key))
if last_refreshed == nil then
    last_refreshed = 0
end

local delta = math.max(0, now - last_refreshed)
local filled_tokens = math.min(capacity, last_tokens + (delta * rate))

local allowed = filled_tokens >= requested
local new_tokens = filled_tokens
if allowed then
    new_tokens = filled_tokens - requested
end

redis.call('setex', tokens_key, ttl, new_tokens)
redis.call('setex', ts_key, ttl, now)

return allowed and 1 or 0
"""


class AIRateLimiter:
    """Distributed Rate Limiter for AI models using Redis."""

    def __init__(self, redis_client: Redis, prefix: str = "ai_rl"):
        self.redis = redis_client
        self.prefix = prefix
        # Register the script once
        self._script = self.redis.register_script(TOKEN_BUCKET_SCRIPT)

    async def acquire(self, model: str, rpm_limit: int, tpm_limit: int, requested_tokens: int) -> None:
        """
        Acquire permissions for a request to an AI model.

        Raises:
            RateLimitExceededException: If either RPM or TPM limits are exceeded.
        """
        now = time.time()
        
        # RPM logic: rate is rpm_limit / 60 per second
        rpm_rate = rpm_limit / 60.0
        rpm_allowed = await self._script(
            keys=[f"{self.prefix}:{model}:rpm:tokens", f"{self.prefix}:{model}:rpm:ts"],
            args=[rpm_rate, rpm_limit, now, 1]
        )
        
        if not rpm_allowed:
            # For a rolling 1 minute window, wait at least (60 / rpm_limit) seconds
            retry_after = 60.0 / max(1, rpm_limit)
            raise RateLimitExceededException("RPM", retry_after)

        # TPM logic: rate is tpm_limit / 60 per second
        if requested_tokens > 0:
            tpm_rate = tpm_limit / 60.0
            tpm_allowed = await self._script(
                keys=[f"{self.prefix}:{model}:tpm:tokens", f"{self.prefix}:{model}:tpm:ts"],
                args=[tpm_rate, tpm_limit, now, requested_tokens]
            )
            
            if not tpm_allowed:
                retry_after = (requested_tokens / max(1, tpm_rate)) if tpm_rate > 0 else 60.0
                raise RateLimitExceededException("TPM", retry_after)
