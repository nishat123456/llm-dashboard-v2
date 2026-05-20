# LLM Dashboard v2

**Real-time LLM telemetry pipeline with Kafka, Redis, Prometheus, and Grafana.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/docker-compose-blue)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

---

## Architecture

```
LLM Call → POST /ingest → Kafka (llm-metrics topic)
                              ↓
                        Kafka Consumer → PostgreSQL (asyncpg)
                              ↓
                        Redis Cache (60s TTL)
                              ↓
                GET /stats/{model} ← FastAPI → Frontend
                              ↓
                        Prometheus /metrics → Grafana
```

**Stack**
- **FastAPI** — async REST API + static frontend
- **Kafka** (confluent-kafka) — durable event bus for metric ingestion
- **PostgreSQL** (asyncpg) — persistent time-series storage with indexed queries
- **Redis** (redis.asyncio) — 60-second hot-path cache for per-model stats
- **Prometheus** — counter/histogram/gauge metrics scraped from `/metrics`
- **Grafana** — pre-provisioned dashboard (request rate, latency p50/p95, token throughput, active models)
- **Kubernetes** — deployment manifests with health probes and resource limits

---

## Quick Start

```bash
git clone https://github.com/mmnishat/llm-dashboard-v2
cd llm-dashboard-v2
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---|---|
| API + Frontend | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin/admin) |

---

## API Reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/ingest` | Publish an `LLMMetric` to Kafka |
| `GET` | `/stats/{model}` | Per-model stats (cache-first) |
| `GET` | `/models` | List all tracked models |
| `GET` | `/metrics` | Prometheus scrape endpoint |
| `GET` | `/health` | Liveness check |

**Ingest payload:**
```json
{
  "model_name": "gpt-4o",
  "provider": "OpenAI",
  "prompt_tokens": 512,
  "completion_tokens": 256,
  "latency_ms": 850.0,
  "success": true,
  "timestamp": 1715000000.0
}
```

---

## Kubernetes Deployment

```bash
kubectl create namespace llm-dashboard
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

---

## Prometheus Metrics

| Metric | Type | Labels |
|---|---|---|
| `llm_requests_total` | Counter | `model`, `provider`, `success` |
| `llm_latency_seconds` | Histogram | `model`, `provider` |
| `llm_tokens_total` | Counter | `model`, `token_type` |
| `active_models_count` | Gauge | — |

---

## License

MIT © 2026 M M Nishat
