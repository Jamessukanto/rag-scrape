from __future__ import annotations

from typing import Any, Literal

GateMode = Literal["retrieval", "full"]


def _get_nested(data: dict, *keys: str, default: float = 0.0) -> float:
    cur: object = data
    for key in keys:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key, default)
    return float(cur) if isinstance(cur, (int, float)) else default


def _gates_for_mode(baseline: dict[str, Any], mode: GateMode) -> dict[str, float]:
    if mode == "retrieval":
        return baseline.get("gates_retrieval") or baseline.get("gates", {})
    merged: dict[str, Any] = {}
    merged.update(baseline.get("gates_retrieval") or baseline.get("gates", {}))
    merged.update(baseline.get("gates_full") or {})
    return merged


def check_gates(
    results: dict[str, Any],
    baseline: dict[str, Any],
    *,
    mode: GateMode = "full",
) -> list[str]:
    gates = _gates_for_mode(baseline, mode)
    failures: list[str] = []

    checks_min = [
        ("recall_at_5_p50_min", _get_nested(results, "retrieval", "recall_at_5_p50")),
        ("precision_at_5_p50_min", _get_nested(results, "retrieval", "precision_at_5_p50")),
        ("mrr_at_5_p50_min", _get_nested(results, "retrieval", "mrr_at_5_p50")),
        ("ndcg_at_5_p50_min", _get_nested(results, "retrieval", "ndcg_at_5_p50")),
    ]
    if mode == "full":
        checks_min.extend(
            [
                ("faithfulness_p50_min", _get_nested(results, "ragas", "faithfulness", "p50")),
                ("faithfulness_p95_min", _get_nested(results, "ragas", "faithfulness", "p95")),
                (
                    "answer_relevancy_p50_min",
                    _get_nested(results, "ragas", "answer_relevancy", "p50"),
                ),
                (
                    "context_precision_p50_min",
                    _get_nested(results, "ragas", "context_precision", "p50"),
                ),
            ]
        )

    for gate_key, actual in checks_min:
        threshold = gates.get(gate_key)
        if threshold is None:
            continue
        if actual < float(threshold):
            failures.append(f"{gate_key}: {actual:.4f} < {threshold}")

    if mode == "full":
        max_latency = gates.get("latency_ms_p95_max")
        if max_latency is not None:
            actual = _get_nested(results, "latency", "p95_ms")
            if actual > float(max_latency):
                failures.append(f"latency_ms_p95_max: {actual:.1f} > {max_latency}")

    return failures
