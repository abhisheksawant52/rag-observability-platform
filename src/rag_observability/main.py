"""FastAPI application factory for the RAG observability platform."""

from __future__ import annotations

from fastapi import FastAPI

from . import __version__
from .api import router
from .collector import TraceCollector
from .config import Settings, get_settings
from .exporters import OTLPTraceExporter, PrometheusExporter
from .logging_config import configure_logging
from .models import HealthStatus


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        settings: Optional settings override; defaults to :func:`get_settings`.

    Returns:
        A configured :class:`fastapi.FastAPI` instance.
    """
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Observability and tracing platform for RAG pipelines.",
    )

    # Wire up shared, request-accessible state.
    app.state.settings = settings
    app.state.collector = TraceCollector(max_events=settings.max_events)
    app.state.exporters = {
        "otlp": OTLPTraceExporter(settings.otlp_endpoint, insecure=settings.otlp_insecure),
        "prometheus": PrometheusExporter(port=settings.prometheus_port),
    }

    @app.get("/health", response_model=HealthStatus, tags=["system"])
    def health() -> HealthStatus:
        """Liveness probe."""
        return HealthStatus(status="ok", version=__version__, ready=True)

    @app.get("/ready", response_model=HealthStatus, tags=["system"])
    def ready() -> HealthStatus:
        """Readiness probe.

        Confirms the collector is initialized and ready to accept events.
        """
        collector_ready = app.state.collector is not None
        status = "ok" if collector_ready else "degraded"
        return HealthStatus(status=status, version=__version__, ready=collector_ready)

    app.include_router(router)
    return app


app = create_app()
