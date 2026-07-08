# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-08

### Added

- FastAPI collector service with `/health` liveness and `/ready` readiness
  probes.
- Trace ingestion and query API (`POST /v1/traces`, `GET /v1/traces`,
  `GET /v1/traces/{trace_id}`, `GET /v1/metrics/summary`,
  `POST /v1/metrics/retrieval`).
- Instrumentation SDK helpers (`retrieve_span`, `rerank_span`, `generate_span`)
  for recording RAG pipeline stages with timing, token usage, and attributes.
- Pure-Python retrieval-quality metrics: `precision_at_k`, `recall_at_k`,
  `mean_reciprocal_rank`, and `ndcg_at_k`, plus latency and token aggregation
  helpers.
- In-memory, thread-safe `TraceCollector` with bounded history and per-trace
  and service-wide aggregation.
- OTLP trace and Prometheus metrics exporter wrappers with graceful no-op
  fallback when optional SDKs are absent.
- `pydantic-settings` configuration with `RAGOBS_` environment prefix.
- Structured (JSON) logging configuration.
- Multi-stage Dockerfile (non-root `appuser`, `HEALTHCHECK`, port 8000).
- Test suite covering the health endpoints and metric functions.
- Project documentation, CI workflow, pre-commit hooks, and open-source
  hygiene files.

[0.1.0]: https://github.com/abhisheksawant52/rag-observability-platform/releases/tag/v0.1.0
