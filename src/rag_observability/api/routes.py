"""API routes for trace ingestion and metrics queries."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from ..models import PipelineTrace, RetrievalMetrics, TraceEvent

router = APIRouter(prefix="/v1", tags=["observability"])


@router.post("/traces", status_code=202)
def ingest_trace(event: TraceEvent, request: Request) -> dict[str, str]:
    """Ingest a single trace event from an instrumented RAG application."""
    collector = request.app.state.collector
    exporters = request.app.state.exporters
    collector.ingest(event)

    summary = collector.summarize_trace(event.trace_id)
    if summary is not None:
        exporters["otlp"].export_trace(summary)
        exporters["prometheus"].observe_trace(summary)
    return {"status": "accepted", "event_id": event.event_id, "trace_id": event.trace_id}


@router.get("/traces", response_model=list[str])
def list_traces(request: Request) -> list[str]:
    """Return the distinct trace ids currently stored."""
    return request.app.state.collector.list_trace_ids()


@router.get("/traces/{trace_id}", response_model=PipelineTrace)
def get_trace(trace_id: str, request: Request) -> PipelineTrace:
    """Return the aggregated pipeline trace for a given trace id."""
    summary = request.app.state.collector.summarize_trace(trace_id)
    if summary is None:
        raise HTTPException(status_code=404, detail=f"Unknown trace_id: {trace_id}")
    return summary


@router.get("/metrics/summary")
def metrics_summary(request: Request) -> dict[str, float]:
    """Return service-wide aggregate latency and token statistics."""
    return request.app.state.collector.service_summary()


@router.post("/metrics/retrieval", response_model=RetrievalMetrics)
def compute_retrieval_metrics(payload: RetrievalMetrics) -> RetrievalMetrics:
    """Echo back validated retrieval-quality metrics.

    This endpoint validates and normalizes retrieval metrics submitted by a
    client; scoring itself is performed client-side via the SDK helpers in
    :mod:`rag_observability.metrics`.
    """
    return payload
