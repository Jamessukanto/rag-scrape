from openstax_biology.eval.retrieval_metrics import (
    aggregate_ir_metrics,
    ndcg_at_k,
    percentile,
    precision_at_k,
    recall_at_k,
    reciprocal_rank_at_k,
)


def test_recall_precision_at_k():
    relevant = {"a", "b"}
    ranked = ["x", "a", "y", "b", "z"]
    assert recall_at_k(relevant, ranked, 5) == 1.0
    assert precision_at_k(relevant, ranked, 5) == 0.4


def test_mrr_first_hit():
    relevant = {"b"}
    ranked = ["a", "b", "c"]
    assert reciprocal_rank_at_k(relevant, ranked, 5) == 0.5


def test_ndcg_perfect():
    relevant = {"a"}
    ranked = ["a", "b", "c"]
    assert ndcg_at_k(relevant, ranked, 3) == 1.0


def test_percentile_p50_p95():
    vals = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    assert percentile(vals, 50) == 0.55
    assert percentile(vals, 95) >= 0.9


def test_aggregate_ir_skips_negative():
    per_case = [
        {"recall_at_k": 1.0, "precision_at_k": 0.2, "mrr_at_k": 1.0, "ndcg_at_k": 0.8},
        {"recall_at_k": 0.0, "precision_at_k": 0.0, "mrr_at_k": 0.0, "ndcg_at_k": 0.0},
    ]
    agg = aggregate_ir_metrics(per_case, negative_flags=[False, True])
    assert agg["n_cases"] == 1
    assert agg["recall_at_k_mean"] == 1.0
