from math import isclose, log2

from backend.rag.retrieval_eval import (
    evaluate_retrieval,
    ndcg_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_metrics_accept_indexer_result_dicts():
    results = [{"chunk_id": "noise"}, {"chunk_id": "answer"}, {"chunk_id": "other"}]

    assert recall_at_k(results, {"answer"}, 2) == 1.0
    assert reciprocal_rank(results, {"answer"}, 3) == 0.5
    assert isclose(ndcg_at_k(results, {"answer"}, 3), 1 / log2(3))


def test_evaluate_retrieval_aggregates_binary_and_graded_labels():
    report = evaluate_retrieval(
        [
            {
                "query": "first",
                "results": [{"chunk_id": "a"}, {"chunk_id": "b"}],
                "relevant": {"b": 2, "c": 1},
            },
            {
                "query": "second",
                "results": [{"chunk_id": "x"}],
                "relevant": ["x"],
            },
        ],
        k_values=(1, 2),
    )

    assert report["count"] == 2
    assert report["metrics"]["recall@1"] == 0.5
    assert report["metrics"]["mrr@2"] == 0.75
    assert report["per_query"][0]["ndcg@2"] > 0


def test_empty_relevant_set_and_empty_cases_are_zero():
    assert recall_at_k([{"chunk_id": "a"}], (), 1) == 0.0
    assert reciprocal_rank([], {"a"}, 1) == 0.0
    assert evaluate_retrieval([], (1,))["metrics"]["ndcg@1"] == 0.0
