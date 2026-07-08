"""OpenTelemetry-flavored tracing helpers for RAG pipelines.

These helpers provide light-weight context managers to record the canonical RAG
stages (retrieve, rerank, generate). When the OpenTelemetry SDK is installed the
helpers emit real spans; otherwise they degrade gracefully to producing
:class:`~rag_observability.models.SpanRecord` objects only, so the module is
importable and testable without the OTel packages present.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager

from .models import SpanRecord, StageType

try:  # pragma: no cover - exercised only when OTel is installed
    from opentelemetry import trace as _otel_trace

    _tracer = _otel_trace.get_tracer("rag_observability")
except Exception:  # pragma: no cover - dependency optional at runtime
    _otel_trace = None
    _tracer = None

AttributeValue = str | int | float | bool


@contextmanager
def record_stage(
    name: str,
    stage: StageType,
    attributes: Mapping[str, AttributeValue] | None = None,
) -> Iterator[SpanRecord]:
    """Context manager that records a RAG pipeline stage as a span.

    Args:
        name: Span name.
        stage: The RAG stage being recorded.
        attributes: Optional key/value attributes to attach to the span.

    Yields:
        A :class:`SpanRecord` populated with timing once the block exits. The
        record may be mutated inside the ``with`` block (e.g. to set token
        counts) before it is finalized.
    """
    attrs: dict[str, AttributeValue] = dict(attributes or {})
    span = SpanRecord(name=name, stage=stage, attributes=attrs)
    start = time.perf_counter()

    if _tracer is not None:  # pragma: no cover - requires OTel
        with _tracer.start_as_current_span(name) as otel_span:
            for key, value in attrs.items():
                otel_span.set_attribute(key, value)
            try:
                yield span
            finally:
                _finalize(span, start)
                otel_span.set_attribute("duration_ms", span.duration_ms or 0.0)
    else:
        try:
            yield span
        finally:
            _finalize(span, start)


def _finalize(span: SpanRecord, start: float) -> None:
    """Populate ``end_time`` and ``duration_ms`` on a span record."""
    from datetime import datetime, timezone

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    span.end_time = datetime.now(tz=timezone.utc)
    span.duration_ms = elapsed_ms


def retrieve_span(
    name: str = "retrieve",
    attributes: Mapping[str, AttributeValue] | None = None,
) -> AbstractContextManager[SpanRecord]:
    """Context manager for a retrieval stage span."""
    return record_stage(name, StageType.RETRIEVE, attributes)


def rerank_span(
    name: str = "rerank",
    attributes: Mapping[str, AttributeValue] | None = None,
) -> AbstractContextManager[SpanRecord]:
    """Context manager for a rerank stage span."""
    return record_stage(name, StageType.RERANK, attributes)


def generate_span(
    name: str = "generate",
    attributes: Mapping[str, AttributeValue] | None = None,
) -> AbstractContextManager[SpanRecord]:
    """Context manager for a generation stage span."""
    return record_stage(name, StageType.GENERATE, attributes)


def set_span_attributes(span: SpanRecord, **attributes: AttributeValue) -> SpanRecord:
    """Attach additional attributes to a span record and return it."""
    span.attributes.update(attributes)
    return span
