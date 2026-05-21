from __future__ import annotations

import math
from typing import Any


def recall_at_k(relevant: set[str], ranked_ids: list[str], k: int) -> float:
    if not relevant:
        return 1.0
    top = ranked_ids[:k]
    hits = len(relevant.intersection(top))
    return hits / len(relevant)


def precision_at_k(relevant: set[str], ranked_ids: list[str], k: int) -> float:
    if k <= 0:
        return 0.0
    top = ranked_ids[:k]
    hits = len(relevant.intersection(top))
    return hits / k


def reciprocal_rank_at_k(relevant: set[str], ranked_ids: list[str], k: int) -> float:
    if not relevant:
        return 0.0
    for i, doc_id in enumerate(ranked_ids[:k], start=1):
        if doc_id in relevant:
            return 1.0 / i
    return 0.0


def ndcg_at_k(relevant: set[str], ranked_ids: list[str], k: int) -> float:
    if not relevant:
        return 1.0
    dcg = 0.0
    for i, doc_id in enumerate(ranked_ids[:k], start=1):
        rel = 1.0 if doc_id in relevant else 0.0
        if rel:
            dcg += rel / math.log2(i + 1)
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_hits + 1))
    if idcg == 0:
        return 0.0
    return dcg / idcg


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (len(sorted_vals) - 1) * (p / 100.0)
    low = int(math.floor(rank))
    high = int(math.ceil(rank))
    if low == high:
        return sorted_vals[low]
    weight = rank - low
    return sorted_vals[low] * (1 - weight) + sorted_vals[high] * weight


def per_case_ir_metrics(
    relevant_ids: list[str],
    ranked_ids: list[str],
    k: int,
    *,
    is_negative: bool = False,
) -> dict[str, float]:
    relevant = set(relevant_ids)
    if is_negative:
        return {
            "recall_at_k": 1.0 if not ranked_ids[:k] else 1.0,
            "precision_at_k": precision_at_k(relevant, ranked_ids, k),
            "mrr_at_k": 1.0,
            "ndcg_at_k": 1.0,
        }
    return {
        "recall_at_k": recall_at_k(relevant, ranked_ids, k),
        "precision_at_k": precision_at_k(relevant, ranked_ids, k),
        "mrr_at_k": reciprocal_rank_at_k(relevant, ranked_ids, k),
        "ndcg_at_k": ndcg_at_k(relevant, ranked_ids, k),
    }


def aggregate_ir_metrics(
    per_case: list[dict[str, float]],
    *,
    skip_negative: bool = True,
    negative_flags: list[bool] | None = None,
) -> dict[str, Any]:
    metrics = ["recall_at_k", "precision_at_k", "mrr_at_k", "ndcg_at_k"]
    filtered: list[dict[str, float]] = []
    for i, row in enumerate(per_case):
        if skip_negative and negative_flags and negative_flags[i]:
            continue
        filtered.append(row)

    out: dict[str, Any] = {"n_cases": len(filtered)}
    for metric in metrics:
        vals = [r[metric] for r in filtered]
        out[f"{metric}_mean"] = sum(vals) / len(vals) if vals else 0.0
        out[f"{metric}_p50"] = percentile(vals, 50)
        out[f"{metric}_p95"] = percentile(vals, 95)
    return out


def aggregate_scores(scores: list[float | None]) -> dict[str, float]:
    vals = [s for s in scores if s is not None]
    if not vals:
        return {"mean": 0.0, "p50": 0.0, "p95": 0.0, "n": 0}
    return {
        "mean": sum(vals) / len(vals),
        "p50": percentile(vals, 50),
        "p95": percentile(vals, 95),
        "n": float(len(vals)),
    }
