"""Kafka producer -- sends LLM metrics to the llm-metrics topic."""
import json
import os
from typing import Optional
from confluent_kafka import Producer

from backend.models import LLMMetric

_producer: Optional[Producer] = None
TOPIC = "llm-metrics"


def _get_producer() -> Producer:
    global _producer
    if _producer is None:
        _producer = Producer({
            "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
            "client.id": "llm-dashboard-producer",
        })
    return _producer


def produce_metric(metric: LLMMetric) -> None:
    p = _get_producer()
    p.produce(
        TOPIC,
        key=metric.model_name,
        value=metric.model_dump_json(),
        callback=_delivery_report,
    )
    p.poll(0)


def flush() -> None:
    _get_producer().flush()


def _delivery_report(err, msg) -> None:
    if err:
        print(f"[Kafka] Delivery failed: {err}")
