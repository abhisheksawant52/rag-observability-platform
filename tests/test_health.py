"""Tests for the health and readiness endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from rag_observability.main import create_app


def test_health_returns_200() -> None:
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ready"] is True


def test_ready_returns_200(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ingest_and_fetch_trace(client: TestClient) -> None:
    event = {
        "trace_id": "trace-123",
        "spans": [
            {"name": "retrieve", "stage": "retrieve", "duration_ms": 12.5, "tokens_input": 10}
        ],
    }
    accepted = client.post("/v1/traces", json=event)
    assert accepted.status_code == 202

    fetched = client.get("/v1/traces/trace-123")
    assert fetched.status_code == 200
    assert fetched.json()["span_count"] == 1
