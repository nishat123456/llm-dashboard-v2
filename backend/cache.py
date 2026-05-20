"""Redis cache layer for hot model stats queries."""
import json
import os
import redis.asyncio as aioredis
from typing import Optional

CACHE_TTL = 60  # seconds

_redis: Optional[aioredis.Redis] = None


def _get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379"),
            decode_responses=True,
        )
    return _redis


async def get_model_stats(model_name: str) -> Optional[dict]:
    r = _get_redis()
    cached = await r.get(f"stats:{model_name}")
    if cached:
        return json.loads(cached)
    return None


async def set_model_stats(model_name: str, stats: dict) -> None:
    r = _get_redis()
    await r.setex(f"stats:{model_name}", CACHE_TTL, json.dumps(stats))


async def invalidate_model(model_name: str) -> None:
    r = _get_redis()
    await r.delete(f"stats:{model_name}")


async def get_model_list() -> list[str]:
    r = _get_redis()
    keys = await r.keys("stats:*")
    return [k.replace("stats:", "") for k in keys]
