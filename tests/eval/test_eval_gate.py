from openstax_biology.eval.gates import check_gates


def test_retrieval_gates_pass():
    results = {
        "mode": "retrieval",
        "retrieval": {
            "recall_at_5_p50": 0.72,
            "precision_at_5_p50": 0.45,
            "mrr_at_5_p50": 0.68,
            "ndcg_at_5_p50": 0.70,
        },
    }
    baseline = {
        "gates_retrieval": {
            "recall_at_5_p50_min": 0.55,
            "precision_at_5_p50_min": 0.35,
            "mrr_at_5_p50_min": 0.50,
            "ndcg_at_5_p50_min": 0.55,
        },
    }
    assert check_gates(results, baseline, mode="retrieval") == []


def test_retrieval_gate_detects_regression():
    results = {
        "mode": "retrieval",
        "retrieval": {"recall_at_5_p50": 0.40},
    }
    baseline = {"gates_retrieval": {"recall_at_5_p50_min": 0.55}}
    failures = check_gates(results, baseline, mode="retrieval")
    assert any("recall_at_5_p50_min" in f for f in failures)


def test_full_gates_include_ragas():
    results = {
        "mode": "full",
        "retrieval": {
            "recall_at_5_p50": 0.72,
            "precision_at_5_p50": 0.45,
            "mrr_at_5_p50": 0.68,
            "ndcg_at_5_p50": 0.70,
        },
        "ragas": {
            "faithfulness": {"p50": 0.60, "p95": 0.50},
            "answer_relevancy": {"p50": 0.80},
            "context_precision": {"p50": 0.78},
        },
        "latency": {"p95_ms": 5000},
    }
    baseline = {
        "gates_retrieval": {"recall_at_5_p50_min": 0.55},
        "gates_full": {
            "faithfulness_p50_min": 0.75,
            "faithfulness_p95_min": 0.55,
            "answer_relevancy_p50_min": 0.70,
            "context_precision_p50_min": 0.65,
            "latency_ms_p95_max": 30000,
        },
    }
    failures = check_gates(results, baseline, mode="full")
    assert any("faithfulness_p50_min" in f for f in failures)
