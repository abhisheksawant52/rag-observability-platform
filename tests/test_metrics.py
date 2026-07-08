"""Unit tests for retrieval-quality metric functions."""

from __future__ import annotations

import math

from rag_observability.metrics import (
    aggregate_latency,
    aggregate_tokens,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def test_precision_at_k() -> None:
    retrieved = ["d1", "d2", "d3", "d4"]
    relevant = {"d1", "d3"}
    # 2 of top-4 relevant -> 0.5
    assert precision_at_k(retrieved, relevant, 4) == 0.5
    # top-2 has 1 relevant (d1) -> 0.5
    assert precision_at_k(retrieved, relevant, 2) == 0.5
    # top-1 is relevant -> 1.0
    assert precision_at_k(retrieved, relevant, 1) == 1.0


def test_recall_at_k() -> None:
    retrieved = ["d1", "d2", "d3", "d4"]
    relevant = {"d1", "d3", "d5"}
    # found 2 of 3 relevant within top-4
    assert recall_at_k(retrieved, relevant, 4) == 2 / 3
    # empty relevant set -> 0.0
    assert recall_at_k(retrieved, set(), 4) == 0.0


def test_mean_reciprocal_rank() -> None:
    # first relevant at rank 2 -> 0.5
    assert mean_reciprocal_rank(["d0", "d1", "d2"], {"d1"}) == 0.5
    # first relevant at rank 1 -> 1.0
    assert mean_reciprocal_rank(["d1", "d2"], {"d1"}) == 1.0
    # no relevant -> 0.0
    assert mean_reciprocal_rank(["d1", "d2"], {"dx"}) == 0.0


def test_ndcg_at_k_perfect_ranking() -> None:
    relevance = {"d1": 3.0, "d2": 2.0, "d3": 1.0}
    retrieved = ["d1", "d2", "d3"]
    # ideal ranking equals retrieved ranking -> nDCG == 1.0
    assert math.isclose(ndcg_at_k(retrieved, relevance, 3), 1.0)


def test_ndcg_at_k_known_value() -> None:
    relevance = {"d1": 0.0, "d2": 2.0, "d3": 1.0}
    retrieved = ["d1", "d2", "d3"]
    # DCG = 0/log2(2) + 2/log2(3) + 1/log2(4) = 1.2618595 + 0.5 = 1.7618595
    # IDCG (order d2,d3,d1) = 2/log2(2) + 1/log2(3) + 0 = 2 + 0.6309298 = 2.6309298
    expected = (2 / math.log2(3) + 1 / math.log2(4)) / (2 / math.log2(2) + 1 / math.log2(3))
    assert math.isclose(ndcg_at_k(retrieved, relevance, 3), expected)


def test_aggregate_latency() -> None:
    stats = aggregate_latency([10.0, 20.0, 30.0])
    assert stats["count"] == 3.0
    assert stats["total_ms"] == 60.0
    assert stats["mean_ms"] == 20.0
    assert stats["min_ms"] == 10.0
    assert stats["max_ms"] == 30.0
    assert aggregate_latency([])["count"] == 0.0


def test_aggregate_tokens() -> None:
    totals = aggregate_tokens([10, 5], [20, 15])
    assert totals["total_input"] == 15
    assert totals["total_output"] == 35
    assert totals["total"] == 50
