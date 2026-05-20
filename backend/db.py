"""Async PostgreSQL connection pool via asyncpg."""
import os
import asyncpg
from typing import Optional

_pool: Optional[asyncpg.Pool] = None

DSN = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/llm_dashboard")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS llm_metrics (
    id          BIGSERIAL PRIMARY KEY,
    model_name  TEXT NOT NULL,
    provider    TEXT NOT NULL,
    prompt_tokens     INT NOT NULL,
    completion_tokens INT NOT NULL,
    latency_ms  FLOAT NOT NULL,
    success     BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    ts          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_llm_metrics_model ON llm_metrics(model_name, ts DESC);
"""


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(DSN, min_size=2, max_size=10)
        async with _pool.acquire() as conn:
            await conn.execute(CREATE_TABLE)
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
