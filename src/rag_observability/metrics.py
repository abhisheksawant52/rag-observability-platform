"""Retrieval-quality and aggregation metric functions.

All functions here are pure Python and depend only on the standard library so
they can be imported and unit-tested without any third-party dependency.

Conventions:
    * ``retrieved`` is an ordered sequence of document ids (rank 1 first).
    * ``relevant`` is the set of ground-truth relevant document ids.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence


def precision_at_k(retrieved: Sequence[str], relevant: Iterable[str], k: int) -> float:
    """Return precision@k: fraction of the top-k results that are relevant.

    Args:
        retrieved: Ranked list of retrieved document ids.
        relevant: Ground-truth relevant document ids.
        k: Cutoff rank (must be positive).

    Returns:
        Precision in the range ``[0.0, 1.0]``.
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    relevant_set = set(relevant)
    top_k = retrieved[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for doc in top_k if doc in relevant_set)
    return hits / k


def recall_at_k(retrieved: Sequence[str], relevant: Iterable[str], k: int) -> float:
    """Return recall@k: fraction of relevant docs found within the top-k.

    Args:
        retrieved: Ranked list of retrieved document ids.
        relevant: Ground-truth relevant document ids.
        k: Cutoff rank (must be positive).

    Returns:
        Recall in the range ``[0.0, 1.0]``.
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    relevant_set = set(relevant)
    if not relevant_set:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for doc in top_k if doc in relevant_set)
    return hits / len(relevant_set)


def mean_reciprocal_rank(retrieved: Sequence[str], relevant: Iterable[str]) -> float:
    """Return the reciprocal rank of the first relevant document.

    For a single query this equals ``1 / rank`` of the first relevant hit, or
    ``0.0`` if no relevant document is retrieved. Averaging over queries yields
    the mean reciprocal rank (MRR).

    Args:
        retrieved: Ranked list of retrieved document ids.
        relevant: Ground-truth relevant document ids.

    Returns:
        Reciprocal rank in the range ``[0.0, 1.0]``.
    """
    relevant_set = set(relevant)
    for index, doc in enumerate(retrieved, start=1):
        if doc in relevant_set:
            return 1.0 / index
    return 0.0


def dcg_at_k(retrieved: Sequence[str], relevance: Mapping[str, float], k: int) -> float:
    """Return the discounted cumulative gain at rank k.

    Args:
        retrieved: Ranked list of retrieved document ids.
        relevance: Mapping of document id to graded relevance (default 0.0).
        k: Cutoff rank (must be positive).

    Returns:
        The DCG@k value.
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    dcg = 0.0
    for index, doc in enumerate(retrieved[:k], start=1):
        gain = float(relevance.get(doc, 0.0))
        dcg += gain / math.log2(index + 1)
    return dcg


def ndcg_at_k(retrieved: Sequence[str], relevance: Mapping[str, float], k: int) -> float:
    """Return the normalized discounted cumulative gain at rank k.

    nDCG@k divides the DCG of the retrieved ranking by the ideal DCG obtained
    by sorting all documents by their relevance grade.

    Args:
        retrieved: Ranked list of retrieved document ids.
        relevance: Mapping of document id to graded relevance.
        k: Cutoff rank (must be positive).

    Returns:
        nDCG in the range ``[0.0, 1.0]``.
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    actual = dcg_at_k(retrieved, relevance, k)
    ideal_order = sorted(relevance, key=lambda doc: relevance[doc], reverse=True)
    ideal = dcg_at_k(ideal_order, relevance, k)
    if ideal == 0.0:
        return 0.0
    return actual / ideal


def aggregate_latency(latencies_ms: Sequence[float]) -> dict[str, float]:
    """Aggregate a sequence of latency samples (milliseconds).

    Args:
        latencies_ms: Latency samples in milliseconds.

    Returns:
        Dict with ``count``, ``total_ms``, ``mean_ms``, ``min_ms``, ``max_ms``,
        and ``p95_ms`` keys.
    """
    if not latencies_ms:
        return {
            "count": 0.0,
            "total_ms": 0.0,
            "mean_ms": 0.0,
            "min_ms": 0.0,
            "max_ms": 0.0,
            "p95_ms": 0.0,
        }
    ordered = sorted(latencies_ms)
    total = float(sum(ordered))
    count = len(ordered)
    rank = max(0, math.ceil(0.95 * count) - 1)
    return {
        "count": float(count),
        "total_ms": total,
        "mean_ms": total / count,
        "min_ms": float(ordered[0]),
        "max_ms": float(ordered[-1]),
        "p95_ms": float(ordered[rank]),
    }


def aggregate_tokens(input_tokens: Sequence[int], output_tokens: Sequence[int]) -> dict[str, int]:
    """Aggregate token usage counts.

    Args:
        input_tokens: Per-span input (prompt) token counts.
        output_tokens: Per-span output (completion) token counts.

    Returns:
        Dict with ``total_input``, ``total_output``, and ``total`` keys.
    """
    total_input = int(sum(input_tokens))
    total_output = int(sum(output_tokens))
    return {
        "total_input": total_input,
        "total_output": total_output,
        "total": total_input + total_output,
    }
