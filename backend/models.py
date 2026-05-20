from pydantic import BaseModel, Field
from typing import Optional
import time


class LLMMetric(BaseModel):
    model_name: str
    provider: str = Field(..., description="e.g. groq, openai, anthropic")
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    latency_ms: float = Field(..., ge=0)
    success: bool = True
    error_message: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class ModelStats(BaseModel):
    model_name: str
    provider: str
    total_requests: int
    success_rate: float
    avg_latency_ms: float
    p95_latency_ms: float
    total_tokens: int
    error_count: int
