# RAG Observability Platform

> Observability and tracing for Retrieval-Augmented Generation pipelines — latency, token usage, and retrieval quality, exported to OpenTelemetry and Prometheus.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abhisheksawant52/rag-observability-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/abhisheksawant52/rag-observability-platform/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## Overview

RAG applications are hard to debug: a single answer flows through retrieval,
reranking, and generation, and quality problems can hide in any stage. This
platform gives you end-to-end visibility into that pipeline. Instrumented apps
send trace/span events to a FastAPI collector service, which aggregates them and
computes the metrics that matter for retrieval systems.

The platform captures **latency** per stage, **token usage** (prompt and
completion), and **retrieval-quality metrics** — precision@k, recall@k, mean
reciprocal rank (MRR), and nDCG@k. Traces are exported via **OpenTelemetry
(OTLP)** to backends such as Jaeger, and operational metrics are exposed to
**Prometheus** for dashboards and alerting in Grafana.

It ships as two pieces: a lightweight **instrumentation SDK** (context managers
you wrap around each RAG stage) and a **collector API** that ingests, aggregates,
and forwards the resulting telemetry. The metric functions are pure Python and
dependency-free, so they can also be used standalone for offline evaluation.

## Architecture

```mermaid
flowchart LR
    RAG[RAG Application] -->|instrumentation SDK| SDK[rag_observability.tracing]
    SDK -->|POST /v1/traces| API[FastAPI Collector API]
    API --> COL[TraceCollector\nin-memory store]
    COL --> OTLP[OTLP Exporter]
    COL --> PROM[Prometheus Exporter]
    OTLP --> JAEGER[(Jaeger)]
    PROM --> GRAF[(Prometheus / Grafana)]
    API -->|GET /v1/metrics/summary| DASH[Dashboards / Alerts]
```

Components:

- **Instrumentation SDK** (`tracing.py`) — context managers `retrieve_span`,
  `rerank_span`, and `generate_span` that record timing, tokens, and attributes.
- **Collector API** (`main.py`, `api/routes.py`) — FastAPI service exposing
  health, trace ingestion, and metrics query endpoints.
- **Collector** (`collector.py`) — thread-safe, bounded in-memory store that
  aggregates spans into `PipelineTrace` summaries.
- **Metrics** (`metrics.py`) — pure-Python retrieval-quality and aggregation
  functions.
- **Exporters** (`exporters.py`) — OTLP and Prometheus wrappers with no-op
  fallback when optional SDKs are absent.

## Features

- End-to-end tracing of RAG stages (retrieve → rerank → generate).
- Retrieval-quality metrics: precision@k, recall@k, MRR, nDCG@k.
- Latency and token-usage aggregation (mean, p95, totals).
- OpenTelemetry (OTLP) trace export and Prometheus metrics export.
- FastAPI service with liveness (`/health`) and readiness (`/ready`) probes.
- Pydantic models and typed, docstringed, dependency-free metric functions.
- Multi-stage Docker image running as a non-root user.

## Tech Stack

Python 3.11+ · FastAPI · Uvicorn · Pydantic v2 · pydantic-settings ·
OpenTelemetry (OTLP) · Prometheus client · pytest · ruff · black · GitHub Actions

## Getting Started

### Prerequisites

- Python 3.11 or newer
- `make` (optional, for convenience targets)
- Docker (optional, for containerized runs)

### Install

```bash
python -m venv .venv && source .venv/bin/activate
make install            # pip install -e ".[dev]"
```

### Configuration

Copy the example environment file and adjust as needed. All variables use the
`RAGOBS_` prefix and are optional (defaults shown in the table below).

```bash
cp .env.example .env
```

### Run

```bash
uvicorn rag_observability.main:app --host 0.0.0.0 --port 8000
```

Then check the service is up:

```bash
curl http://localhost:8000/health
```

Interactive API docs are available at `http://localhost:8000/docs`.

## Project Structure

```
.
├── src/rag_observability/
│   ├── __init__.py          # package metadata / __version__
│   ├── config.py            # pydantic-settings Settings (RAGOBS_*)
│   ├── logging_config.py    # structured JSON logging
│   ├── main.py              # FastAPI app factory + health/ready
│   ├── tracing.py           # OpenTelemetry span helpers (SDK)
│   ├── metrics.py           # precision@k / recall@k / MRR / nDCG
│   ├── collector.py         # in-memory trace aggregation
│   ├── exporters.py         # OTLP + Prometheus wrappers
│   ├── models.py            # pydantic models
│   └── api/routes.py        # trace ingestion + metrics endpoints
├── tests/                   # pytest suite
├── docs/architecture.md     # components & data flow
├── Dockerfile               # multi-stage, non-root image
├── pyproject.toml           # packaging + tooling config
└── .github/workflows/ci.yml # CI pipeline
```

## Configuration

All settings are read from environment variables (prefix `RAGOBS_`) or a `.env`
file. See [`.env.example`](.env.example).

| Variable                  | Default                  | Description                                   |
| ------------------------- | ------------------------ | --------------------------------------------- |
| `RAGOBS_APP_NAME`         | `rag-observability-platform` | Human-readable application name.          |
| `RAGOBS_ENVIRONMENT`      | `development`            | Deployment environment name.                  |
| `RAGOBS_LOG_LEVEL`        | `INFO`                   | Root logging level.                           |
| `RAGOBS_HOST`             | `0.0.0.0`                | API bind host.                                |
| `RAGOBS_PORT`             | `8000`                   | API bind port.                                |
| `RAGOBS_SERVICE_NAME`     | `rag-observability`      | Service name on OpenTelemetry resources.      |
| `RAGOBS_OTLP_ENDPOINT`    | `http://localhost:4317`  | OTLP endpoint for trace export.               |
| `RAGOBS_OTLP_INSECURE`    | `true`                   | Use an insecure (non-TLS) OTLP channel.       |
| `RAGOBS_SAMPLE_RATE`      | `1.0`                    | Fraction of traces to sample (0.0–1.0).       |
| `RAGOBS_PROMETHEUS_PORT`  | `9090`                   | Prometheus metrics server port.               |
| `RAGOBS_MAX_EVENTS`       | `10000`                  | Max trace events retained in memory.          |

## Deployment

Build and run the container (the image exposes port `8000` and includes a
`HEALTHCHECK` against `/health`):

```bash
make docker-build
# or:
docker build -t rag-observability-platform:latest .

docker run --rm -p 8000:8000 \
  -e RAGOBS_OTLP_ENDPOINT=http://otel-collector:4317 \
  rag-observability-platform:latest
```

See [docs/architecture.md](docs/architecture.md) for the full component and
data-flow description and a typical deployment topology.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Please report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
