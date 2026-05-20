"""FastAPI application: ingestion endpoint, stats queries, Prometheus metrics."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

from backend.models import LLMMetric, ModelStats
from backend.db import get_pool, close_pool
from backend.cache import get_model_stats, set_model_stats
from backend.producer import produce_metric, flush
from backend.consumer import consume_loop
from backend.metrics import record_metric, active_models_count


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(consume_loop())
    yield
    task.cancel()
    flush()
    await close_pool()


app = FastAPI(title="LLM Dashboard v2", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse("frontend/index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/ingest", status_code=202)
async def ingest(metric: LLMMetric):
    produce_metric(metric)
    record_metric(
        model=metric.model_name,
        provider=metric.provider,
        success=metric.success,
        latency_ms=metric.latency_ms,
        prompt_tokens=metric.prompt_tokens,
        completion_tokens=metric.completion_tokens,
    )
    return {"queued": True}


@app.get("/models")
async def list_models():
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT DISTINCT model_name FROM llm_metrics ORDER BY 1")
    models = [r["model_name"] for r in rows]
    active_models_count.set(len(models))
    return {"models": models}


@app.get("/stats/{model_name}", response_model=ModelStats)
async def model_stats(model_name: str):
    cached = await get_model_stats(model_name)
    if cached:
        return ModelStats(**cached)

    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT
                model_name,
                provider,
                COUNT(*)                                    AS total_requests,
                AVG(latency_ms)                             AS avg_latency_ms,
                PERCENTILE_CONT(0.95) WITHIN GROUP
                    (ORDER BY latency_ms)                   AS p95_latency_ms,
                SUM(prompt_tokens)                          AS total_prompt_tokens,
                SUM(completion_tokens)                      AS total_completion_tokens,
                AVG(CASE WHEN success THEN 1.0 ELSE 0.0 END) AS success_rate
            FROM llm_metrics
            WHERE model_name = $1
            GROUP BY model_name, provider
            """,
            model_name,
        )

    if not row:
        raise HTTPException(status_code=404, detail="Model not found")

    stats = ModelStats(
        model_name=row["model_name"],
        provider=row["provider"],
        total_requests=row["total_requests"],
        avg_latency_ms=round(row["avg_latency_ms"], 2),
        p95_latency_ms=round(row["p95_latency_ms"], 2),
        total_prompt_tokens=row["total_prompt_tokens"],
        total_completion_tokens=row["total_completion_tokens"],
        success_rate=round(row["success_rate"], 4),
    )
    await set_model_stats(model_name, stats.model_dump())
    return stats


@app.get("/metrics")
async def prometheus_metrics():
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
