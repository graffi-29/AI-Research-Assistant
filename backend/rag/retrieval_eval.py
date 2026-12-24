"""Small, dependency-free metrics for evaluating ranked retrieval results.

The evaluator consumes the dictionaries returned by ``PaperIndexer.search``:
each result normally has a ``chunk_id`` (plus ``paper_id``, ``text`` and
``score``).  It deliberately does not import the indexer, embedding libraries,
or an LLM client, so labeled cases can be evaluated offline.
"""

from __future__ import annotations

from math import log2
from typing import Any, Iterable, Mapping, Sequence


def _validate_k(k: int) -> None:
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError("k must be a positive integer")


def _relevance_map(relevant: Mapping[Any, Any] | Iterable[Any]) -> dict[Any, float]:
    if isinstance(relevant, Mapping):
        return {identifier: float(grade) for identifier, grade in relevant.items()}
    return {identifier: 1.0 for identifier in relevant}


def _result_id(result: Any, result_key: str) -> Any:
    if isinstance(result, Mapping):
        if result_key in result:
            return result[result_key]
        if "id" in result:
            return result["id"]
    return result


def recall_at_k(
    retrieved: Sequence[Any],
    relevant: Mapping[Any, Any] | Iterable[Any],
    k: int,
    *,
    result_key: str = "chunk_id",
) -> float:
    """Return the fraction of labeled relevant items found in the top *k*."""
    _validate_k(k)
    relevance = _relevance_map(relevant)
    if not relevance:
        return 0.0
    found = {
        _result_id(result, result_key)
        for result in retrieved[:k]
        if _result_id(result, result_key) in relevance
    }
    return len(found) / len(relevance)


def reciprocal_rank(
    retrieved: Sequence[Any],
    relevant: Mapping[Any, Any] | Iterable[Any],
    k: int | None = None,
    *,
    result_key: str = "chunk_id",
) -> float:
    """Return reciprocal rank of the first relevant result, or zero if absent."""
    if k is not None:
        _validate_k(k)
    relevance = _relevance_map(relevant)
    limit = len(retrieved) if k is None else min(k, len(retrieved))
    for rank, result in enumerate(retrieved[:limit], start=1):
        if _result_id(result, result_key) in relevance:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    retrieved: Sequence[Any],
    relevant: Mapping[Any, Any] | Iterable[Any],
    k: int,
    *,
    result_key: str = "chunk_id",
) -> float:
    """Return graded nDCG@k; iterable labels are treated as relevance one."""
    _validate_k(k)
    relevance = _relevance_map(relevant)
    if not relevance:
        return 0.0

    def gain(grade: float, rank: int) -> float:
        return (2.0**grade - 1.0) / log2(rank + 1)

    actual = sum(
        gain(relevance[item_id], rank)
        for rank, result in enumerate(retrieved[:k], start=1)
        if (item_id := _result_id(result, result_key)) in relevance
    )
    ideal = sum(
        gain(grade, rank)
        for rank, grade in enumerate(sorted(relevance.values(), reverse=True)[:k], start=1)
    )
    return actual / ideal if ideal else 0.0


def evaluate_retrieval(
    cases: Iterable[Mapping[str, Any]],
    k_values: Iterable[int] = (5,),
    *,
    result_key: str = "chunk_id",
) -> dict[str, Any]:
    """Evaluate labeled cases and return per-query and macro-averaged metrics.

    Each case is a mapping with ``query``, ``results`` (in rank order), and
    ``relevant`` (an iterable of IDs or an ID-to-grade mapping).
    """
    ks = tuple(k_values)
    if not ks:
        raise ValueError("k_values must contain at least one value")
    for k in ks:
        _validate_k(k)

    per_query = []
    for case in cases:
        relevant = case.get("relevant", case.get("relevant_ids", ()))
        results = case.get("results", ())
        metrics = {}
        for k in ks:
            metrics[f"recall@{k}"] = recall_at_k(results, relevant, k, result_key=result_key)
            metrics[f"mrr@{k}"] = reciprocal_rank(
                results, relevant, k, result_key=result_key
            )
            metrics[f"ndcg@{k}"] = ndcg_at_k(results, relevant, k, result_key=result_key)
        per_query.append({"query": case.get("query", ""), **metrics})

    aggregate = {
        f"{metric}@{k}": (
            sum(item[f"{metric}@{k}"] for item in per_query) / len(per_query)
            if per_query
            else 0.0
        )
        for k in ks
        for metric in ("recall", "mrr", "ndcg")
    }
    return {"count": len(per_query), "metrics": aggregate, "per_query": per_query}


__all__ = [
    "evaluate_retrieval",
    "ndcg_at_k",
    "recall_at_k",
    "reciprocal_rank",
]
