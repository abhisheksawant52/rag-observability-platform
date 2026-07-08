"""Pydantic data models for trace events, spans, metrics, and health status."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    """Return the current UTC time (timezone-aware)."""
    return datetime.now(tz=timezone.utc)


class StageType(str, Enum):
    """Canonical RAG pipeline stages."""

    RETRIEVE = "retrieve"
    RERANK = "rerank"
    GENERATE = "generate"
    EMBED = "embed"
    OTHER = "other"


class SpanRecord(BaseModel):
    """A single span within a RAG pipeline trace."""

    span_id: str = Field(default_factory=lambda: uuid4().hex)
    name: str = Field(description="Human-readable span name.")
    stage: StageType = Field(default=StageType.OTHER, description="RAG stage the span belongs to.")
    start_time: datetime = Field(default_factory=_utcnow)
    end_time: datetime | None = Field(default=None)
    duration_ms: float | None = Field(default=None, ge=0.0)
    tokens_input: int = Field(default=0, ge=0)
    tokens_output: int = Field(default=0, ge=0)
    attributes: dict[str, str | int | float | bool] = Field(default_factory=dict)


class RetrievalMetrics(BaseModel):
    """Retrieval-quality metrics for a single query."""

    k: int = Field(ge=1, description="Cutoff rank used for the metrics.")
    precision_at_k: float = Field(ge=0.0, le=1.0)
    recall_at_k: float = Field(ge=0.0, le=1.0)
    mrr: float = Field(ge=0.0, le=1.0, description="Mean reciprocal rank.")
    ndcg_at_k: float = Field(ge=0.0, le=1.0, description="Normalized discounted cumulative gain.")


class TraceEvent(BaseModel):
    """An event ingested from an instrumented RAG application."""

    event_id: str = Field(default_factory=lambda: uuid4().hex)
    trace_id: str = Field(description="Correlates all spans belonging to one pipeline run.")
    service_name: str = Field(default="rag-observability")
    received_at: datetime = Field(default_factory=_utcnow)
    spans: list[SpanRecord] = Field(default_factory=list)
    retrieval_metrics: RetrievalMetrics | None = Field(default=None)
    attributes: dict[str, str | int | float | bool] = Field(default_factory=dict)


class PipelineTrace(BaseModel):
    """Aggregated view of a full RAG pipeline run."""

    trace_id: str
    service_name: str = "rag-observability"
    span_count: int = Field(default=0, ge=0)
    total_duration_ms: float = Field(default=0.0, ge=0.0)
    total_tokens_input: int = Field(default=0, ge=0)
    total_tokens_output: int = Field(default=0, ge=0)
    spans: list[SpanRecord] = Field(default_factory=list)
    retrieval_metrics: RetrievalMetrics | None = Field(default=None)


class HealthStatus(BaseModel):
    """Liveness/readiness response payload."""

    status: str = Field(description="Overall status, e.g. 'ok' or 'degraded'.")
    service: str = Field(default="rag-observability-platform")
    version: str
    ready: bool = Field(default=True)
