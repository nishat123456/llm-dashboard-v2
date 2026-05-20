"""Prometheus metrics definitions for LLM telemetry."""
from prometheus_client import Counter, Histogram, Gauge

llm_requests_total = Counter(
    "llm_requests_total",
    "Total LLM API requests",
    ["model", "provider", "success"],
)

llm_latency_seconds = Histogram(
    "llm_latency_seconds",
    "LLM response latency in seconds",
    ["model", "provider"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total tokens used",
    ["model", "token_type"],  # token_type: prompt | completion
)

active_models_count = Gauge(
    "active_models_count",
    "Number of distinct models currently tracked",
)


def record_metric(model: str, provider: str, success: bool,
                  latency_ms: float, prompt_tokens: int, completion_tokens: int) -> None:
    llm_requests_total.labels(model=model, provider=provider, success=str(success)).inc()
    llm_latency_seconds.labels(model=model, provider=provider).observe(latency_ms / 1000.0)
    llm_tokens_total.labels(model=model, token_type="prompt").inc(prompt_tokens)
    llm_tokens_total.labels(model=model, token_type="completion").inc(completion_tokens)
