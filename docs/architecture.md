# Architecture

This document describes the components of the RAG Observability Platform and how
trace and metric data flows through the system.

## Overview

The platform is a FastAPI service that instrumented Retrieval-Augmented
Generation (RAG) applications send trace/span events to. It aggregates those
events in memory, computes retrieval-quality metrics, and forwards data to
external observability backends via OpenTelemetry (OTLP) and Prometheus.

## Data Flow

```mermaid
flowchart LR
    RAG[RAG Application] -->|instrumentation SDK| SDK[rag_observability.tracing]
    SDK -->|POST /v1/traces| API[FastAPI Collector API]
    API --> COL[TraceCollector\nin-memory store]
    COL --> OTLP[OTLPTraceExporter]
    COL --> PROM[PrometheusExporter]
    OTLP --> JAEGER[(Jaeger / OTLP Collector)]
    PROM --> GRAFANA[(Prometheus / Grafana)]
    API -->|GET /v1/metrics/summary| CONSUMER[Dashboards / Alerts]
```

## Components

### Instrumentation SDK (`tracing.py`)

Context managers (`retrieve_span`, `rerank_span`, `generate_span`) let RAG
applications wrap each pipeline stage and record timing, token usage, and custom
attributes. When the OpenTelemetry SDK is installed, real spans are emitted;
otherwise the helpers still produce `SpanRecord` objects for local aggregation.

### Collector API (`main.py`, `api/routes.py`)

A FastAPI application exposes:

- `GET /health` — liveness probe.
- `GET /ready` — readiness probe.
- `POST /v1/traces` — ingest a `TraceEvent`.
- `GET /v1/traces` — list known trace ids.
- `GET /v1/traces/{trace_id}` — fetch an aggregated `PipelineTrace`.
- `GET /v1/metrics/summary` — service-wide latency and token statistics.
- `POST /v1/metrics/retrieval` — validate retrieval-quality metrics.

### Collector (`collector.py`)

`TraceCollector` is a thread-safe, bounded (FIFO) in-memory store of trace
events. It aggregates spans per trace into a `PipelineTrace` and computes
service-wide summaries.

### Metrics (`metrics.py`)

Pure-Python retrieval-quality functions: `precision_at_k`, `recall_at_k`,
`mean_reciprocal_rank`, `ndcg_at_k`, plus latency and token aggregation helpers.
These have no third-party dependencies and are unit-tested independently.

### Exporters (`exporters.py`)

Thin wrappers around the OTLP span exporter and the Prometheus client. Both
degrade to a no-op mode when their optional SDKs are not installed, keeping the
service importable in minimal environments.

### Configuration (`config.py`)

`Settings` (pydantic-settings) reads environment variables prefixed with
`RAGOBS_`. `get_settings()` returns a cached singleton.

## Deployment Topology

The service is packaged as a multi-stage Docker image running as a non-root user
and listening on port `8000`. In a typical deployment it sits alongside an OTLP
collector (exporting to Jaeger) and a Prometheus server scraping its metrics,
with Grafana providing dashboards.
