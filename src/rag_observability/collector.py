"""In-memory trace-event collector and aggregator.

The :class:`TraceCollector` ingests :class:`TraceEvent` objects sent by
instrumented RAG applications, retains a bounded history, and exposes aggregated
:class:`PipelineTrace` summaries plus service-wide statistics.
"""

from __future__ import annotations

from collections import OrderedDict, deque
from threading import Lock

from . import metrics as metrics_mod
from .models import PipelineTrace, SpanRecord, TraceEvent


class TraceCollector:
    """Thread-safe, bounded in-memory store of trace events.

    Args:
        max_events: Maximum number of trace events to retain. When exceeded, the
            oldest events are discarded (FIFO).
    """

    def __init__(self, max_events: int = 10_000) -> None:
        self._max_events = max_events
        self._events: deque[TraceEvent] = deque(maxlen=max_events)
        self._lock = Lock()

    def ingest(self, event: TraceEvent) -> TraceEvent:
        """Store a single trace event and return it."""
        with self._lock:
            self._events.append(event)
        return event

    def ingest_many(self, events: list[TraceEvent]) -> int:
        """Store multiple trace events; return the number ingested."""
        with self._lock:
            self._events.extend(events)
        return len(events)

    def clear(self) -> None:
        """Remove all stored events."""
        with self._lock:
            self._events.clear()

    def event_count(self) -> int:
        """Return the number of retained events."""
        with self._lock:
            return len(self._events)

    def _spans_for(self, trace_id: str) -> tuple[list[SpanRecord], TraceEvent | None]:
        spans: list[SpanRecord] = []
        last_event: TraceEvent | None = None
        for event in self._events:
            if event.trace_id == trace_id:
                spans.extend(event.spans)
                last_event = event
        return spans, last_event

    def summarize_trace(self, trace_id: str) -> PipelineTrace | None:
        """Aggregate all spans for a trace id into a :class:`PipelineTrace`.

        Returns ``None`` if the trace id is unknown.
        """
        with self._lock:
            spans, last_event = self._spans_for(trace_id)
        if last_event is None:
            return None

        durations = [s.duration_ms or 0.0 for s in spans]
        token_totals = metrics_mod.aggregate_tokens(
            [s.tokens_input for s in spans],
            [s.tokens_output for s in spans],
        )
        return PipelineTrace(
            trace_id=trace_id,
            service_name=last_event.service_name,
            span_count=len(spans),
            total_duration_ms=float(sum(durations)),
            total_tokens_input=token_totals["total_input"],
            total_tokens_output=token_totals["total_output"],
            spans=spans,
            retrieval_metrics=last_event.retrieval_metrics,
        )

    def list_trace_ids(self) -> list[str]:
        """Return the distinct trace ids currently stored (insertion order)."""
        with self._lock:
            seen: OrderedDict[str, None] = OrderedDict()
            for event in self._events:
                seen.setdefault(event.trace_id, None)
            return list(seen.keys())

    def service_summary(self) -> dict[str, float]:
        """Return service-wide aggregate statistics across all events."""
        with self._lock:
            spans = [span for event in self._events for span in event.spans]
            event_count = len(self._events)

        latencies = [s.duration_ms or 0.0 for s in spans]
        latency_stats = metrics_mod.aggregate_latency(latencies)
        token_totals = metrics_mod.aggregate_tokens(
            [s.tokens_input for s in spans],
            [s.tokens_output for s in spans],
        )
        return {
            "events": float(event_count),
            "spans": float(len(spans)),
            "mean_latency_ms": latency_stats["mean_ms"],
            "p95_latency_ms": latency_stats["p95_ms"],
            "total_tokens": float(token_totals["total"]),
        }
