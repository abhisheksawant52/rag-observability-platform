"""Application configuration.

Settings are loaded from environment variables (prefix ``RAGOBS_``) or a local
``.env`` file using ``pydantic-settings``. Use :func:`get_settings` to obtain a
cached singleton instance.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the RAG observability service."""

    model_config = SettingsConfigDict(
        env_prefix="RAGOBS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="rag-observability-platform", description="Human-readable app name.")
    environment: str = Field(default="development", description="Deployment environment name.")
    log_level: str = Field(default="INFO", description="Root logging level.")

    service_name: str = Field(
        default="rag-observability",
        description="Service name reported to OpenTelemetry resources.",
    )
    otlp_endpoint: str = Field(
        default="http://localhost:4317",
        description="OTLP gRPC/HTTP endpoint for trace export.",
    )
    otlp_insecure: bool = Field(
        default=True,
        description="Whether to use an insecure OTLP channel (no TLS).",
    )
    prometheus_port: int = Field(
        default=9090,
        ge=1,
        le=65535,
        description="Port the Prometheus metrics server binds to.",
    )
    sample_rate: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Fraction of traces to sample (0.0-1.0).",
    )

    host: str = Field(default="0.0.0.0", description="Bind host for the API server.")
    port: int = Field(default=8000, ge=1, le=65535, description="Bind port for the API server.")
    max_events: int = Field(
        default=10_000,
        ge=1,
        description="Maximum number of trace events retained in the in-memory store.",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
