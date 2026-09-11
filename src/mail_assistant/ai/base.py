from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel


@dataclass
class LLMResponse:
    """Standardized response from an LLM provider."""
    
    parsed: BaseModel
    raw_text: str
    model: str
    model_version: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    estimated_cost_usd: float
    finish_reason: str


class LLMProvider(Protocol):
    """Abstract interface for LLM providers."""

    async def classify_thread(
        self,
        thread_context: BaseModel,
        schema: type[BaseModel],
        system_prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        """Classify a thread into a structured Pydantic schema."""
        ...

    async def count_tokens(self, content: str, model: str) -> int:
        """Count tokens for a given string."""
        ...
