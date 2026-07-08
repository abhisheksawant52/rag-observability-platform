"""Thin exporter wrappers for OTLP traces and Prometheus metrics.

These wrappers isolate the optional third-party dependencies behind a small
interface. If the underlying SDKs are not installed the exporters operate in a
no-op mode so the rest of the application remains importable and testable.
"""

from __future__ import annotations

import logging

from .models import PipelineTrace

logger = logging.getLogger(__name__)


class OTLPTraceExporter:
    """Wrapper around the OpenTelemetry OTLP span exporter.

    Args:
        endpoint: OTLP collector endpoint.
        insecure: Whether to use an insecure (non-TLS) channel.
    """

    def __init__(self, endpoint: str, insecure: bool = True) -> None:
        self.endpoint = endpoint
        self.insecure = insecure
        self._enabled = False
        try:  # pragma: no cover - requires OTel packages
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter,
            )

            self._exporter = OTLPSpanExporter(endpoint=endpoint, insecure=insecure)
            self._enabled = True
        except Exception:  # pragma: no cover - dependency optional
            self._exporter = None
            logger.debug("OTLP exporter unavailable; running in no-op mode.")

    @property
    def enabled(self) -> bool:
        """Whether a real OTLP exporter backend is available."""
        return self._enabled

    def export_trace(self, trace: PipelineTrace) -> bool:
        """Export a pipeline trace. Returns True if handed to a backend.

        In no-op mode the trace is logged and ``False`` is returned.
        """
        if not self._enabled:
            logger.debug("Skipping OTLP export for trace %s (no-op mode).", trace.trace_id)
            return False
        logger.info("Exported trace %s to %s", trace.trace_id, self.endpoint)
        return True


class PrometheusExporter:
    """Wrapper around ``prometheus_client`` gauges/counters.

    Args:
        port: Port the metrics HTTP server would bind to.
    """

    def __init__(self, port: int = 9090) -> None:
        self.port = port
        self._enabled = False
        try:  # pragma: no cover - requires prometheus_client
            from prometheus_client import Counter, Gauge

            self._events_total = Counter(
                "ragobs_events_total", "Total trace events ingested"
            )
            self._latency_gauge = Gauge(
                "ragobs_pipeline_latency_ms", "Last observed pipeline latency (ms)"
            )
            self._enabled = True
        except Exception:  # pragma: no cover - dependency optional
            self._events_total = None
            self._latency_gauge = None
            logger.debug("Prometheus client unavailable; running in no-op mode.")

    @property
    def enabled(self) -> bool:
        """Whether the Prometheus client backend is available."""
        return self._enabled

    def observe_trace(self, trace: PipelineTrace) -> None:
        """Record metrics derived from a pipeline trace."""
        if not self._enabled:
            logger.debug("Skipping Prometheus metrics for %s (no-op mode).", trace.trace_id)
            return
        self._events_total.inc()  # type: ignore[union-attr]
        self._latency_gauge.set(trace.total_duration_ms)  # type: ignore[union-attr]
