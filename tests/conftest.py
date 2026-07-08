"""Shared pytest fixtures."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from rag_observability.main import create_app


@pytest.fixture
def client() -> TestClient:
    """Return a FastAPI TestClient bound to a fresh app instance."""
    return TestClient(create_app())
