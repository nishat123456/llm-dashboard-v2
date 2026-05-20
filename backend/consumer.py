"""Kafka consumer -- reads llm-metrics topic and writes to PostgreSQL."""
import asyncio
import json
import os
from confluent_kafka import Consumer, KafkaError

from backend.models import LLMMetric
from backend.db import get_pool
from backend.cache import invalidate_model

TOPIC = "llm-metrics"


def _build_consumer() -> Consumer:
    return Consumer({
        "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        "group.id": "llm-dashboard-consumers",
        "auto.offset.reset": "earliest",
    })


async def consume_loop() -> None:
    consumer = _build_consumer()
    consumer.subscribe([TOPIC])
    pool = await get_pool()
    print(f"[Consumer] Listening on topic: {TOPIC}")
    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                await asyncio.sleep(0)
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    print(f"[Consumer] Error: {msg.error()}")
                continue
            try:
                data = json.loads(msg.value())
                metric = LLMMetric(**data)
                async with pool.acquire() as conn:
                    await conn.execute(
                        """INSERT INTO llm_metrics
                           (model_name, provider, prompt_tokens, completion_tokens,
                            latency_ms, success, error_message, ts)
                           VALUES ($1,$2,$3,$4,$5,$6,$7,to_timestamp($8))""",
                        metric.model_name, metric.provider,
                        metric.prompt_tokens, metric.completion_tokens,
                        metric.latency_ms, metric.success,
                        metric.error_message, metric.timestamp,
                    )
                await invalidate_model(metric.model_name)
            except Exception as e:
                print(f"[Consumer] Processing error: {e}")
    finally:
        consumer.close()
