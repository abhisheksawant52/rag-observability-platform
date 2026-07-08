"""RAG Observability Platform.

An observability and tracing platform for Retrieval-Augmented Generation (RAG)
pipelines. It captures latency, token usage, and retrieval-quality metrics
(precision@k, recall@k, MRR, nDCG), exports traces via OpenTelemetry (OTLP),
and exposes metrics to Prometheus.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
