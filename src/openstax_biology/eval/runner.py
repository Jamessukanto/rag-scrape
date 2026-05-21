from __future__ import annotations

import json
import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from openstax_biology.config import Settings, get_settings
from openstax_biology.eval.cache import (
    DEFAULT_CACHE_PATH,
    append_answer_cache,
    load_answer_cache,
)
from openstax_biology.eval.dataset import EvalCase, load_gold, validate_gold
from openstax_biology.eval.profile import DEFAULT_PROFILE, EvalProfile
from openstax_biology.eval.ragas_prep import RagasEvalConfig
from openstax_biology.eval.ragas_runner import run_ragas_triad
from openstax_biology.eval.retrieval_metrics import aggregate_ir_metrics, per_case_ir_metrics
from openstax_biology.eval.sample import sample_cases_half_stride
from openstax_biology.paths import EVAL_RESULTS
from openstax_biology.rag.agent import Agent
from openstax_biology.rag.retriever import Retriever
from openstax_biology.util.text import chunk_text

DEFAULT_RESULTS_DIR = EVAL_RESULTS

EvalMode = Literal["retrieval", "full"]


def _chunk_texts(chunks: list[dict[str, Any]]) -> list[str]:
    return [chunk_text(c) for c in chunks]


def _gold_fields(case: EvalCase) -> dict[str, Any]:
    return {
        "relevant_chunk_ids": list(case.relevant_chunk_ids),
        "reference_answer": case.reference_answer,
        "chapter": case.chapter,
        "slug": case.slug,
    }


def run_eval(
    *,
    settings: Settings | None = None,
    profile: EvalProfile | None = None,
    gold_path: Path | None = None,
    results_dir: Path | None = None,
    mode: EvalMode = "full",
    max_cases: int | None = None,
    sample_half: bool = False,
    answer_cache_path: Path | None = DEFAULT_CACHE_PATH,
) -> dict[str, Any]:
    settings = settings or get_settings()
    profile = profile or DEFAULT_PROFILE
    settings.use_rerank = profile.use_rerank
    retrieval_only = mode == "retrieval"

    errors = validate_gold(gold_path=gold_path, require_embeddings=True)
    if errors:
        missing_emb = [e for e in errors if "missing query_embedding" in e]
        if missing_emb and len(missing_emb) == len(errors):
            raise ValueError(
                "Gold set has no precomputed query embeddings. Run first:\n"
                "  make eval-bootstrap\n"
                f"({len(missing_emb)} cases need embeddings)"
            ) from None
        raise ValueError("Gold validation failed:\n" + "\n".join(errors))

    cases = load_gold(gold_path)
    sample_strategy: str | None = None
    if sample_half:
        cases = sample_cases_half_stride(cases)
        sample_strategy = "half_stride"
    elif max_cases:
        cases = cases[:max_cases]
        sample_strategy = f"first_{max_cases}"

    retriever = Retriever(settings=settings)
    agent: Agent | None = None
    if not retrieval_only:
        agent = Agent(retriever=retriever, settings=settings)
        if os.environ.get("LANGCHAIN_TRACING_V2", "").lower() == "true":
            try:
                from langsmith import traceable

                agent.answer = traceable(name="eval_answer")(agent.answer)  # type: ignore[method-assign]
            except ImportError:
                pass

    answer_cache: dict[str, dict[str, Any]] = {}
    if not retrieval_only and answer_cache_path is not None:
        answer_cache = load_answer_cache(answer_cache_path)

    per_case_ir: list[dict[str, float]] = []
    negative_flags: list[bool] = []
    per_case_rows: list[dict[str, Any]] = []
    latencies_ms: list[float] = []
    answers: list[str] = []
    contexts: list[list[str]] = []

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    t0 = time.perf_counter()

    for case in cases:
        t_case = time.perf_counter()
        qv = case.query_embedding

        ranked = retriever.retrieve_ranked(
            case.question,
            top_k=profile.retrieve_top_k,
            query_vector=qv,
        )
        ranked_ids = [h["id"] for h in ranked]
        ir = per_case_ir_metrics(
            case.relevant_chunk_ids,
            ranked_ids,
            profile.eval_k,
            is_negative=case.is_negative,
        )
        per_case_ir.append(ir)
        negative_flags.append(case.is_negative)

        row: dict[str, Any] = {
            "id": case.id,
            "question": case.question,
            "ranked_ids": ranked_ids[: profile.eval_k],
            "ir": ir,
            **_gold_fields(case),
        }

        if retrieval_only:
            answers.append("")
            contexts.append([])
        else:
            assert agent is not None
            answer_chunks = ranked[: profile.answer_top_k]
            cached = answer_cache.get(case.id)
            if cached:
                answer = cached["answer"]
                ctx = cached["contexts"]
                row["from_cache"] = True
            else:
                result = agent.answer(
                    case.question,
                    query_vector=qv,
                    max_context_chars=profile.max_context_chars,
                    answer_top_k=profile.answer_top_k,
                    temperature=0,
                    max_tokens=profile.answer_max_tokens,
                    expand_neighbors=False,
                    source_chunks=answer_chunks,
                )
                answer = result["answer"]
                ctx = _chunk_texts(result["sources"])
                cache_entry = {"id": case.id, "answer": answer, "contexts": ctx}
                answer_cache[case.id] = cache_entry
                if answer_cache_path is not None:
                    append_answer_cache(cache_entry, answer_cache_path)
            answers.append(answer)
            contexts.append(ctx)
            row["answer"] = answer
            row["contexts"] = ctx
            row["answer_preview"] = answer[:200]

        latencies_ms.append((time.perf_counter() - t_case) * 1000)
        per_case_rows.append(row)

    total_ms = (time.perf_counter() - t0) * 1000
    ir_agg = aggregate_ir_metrics(per_case_ir, negative_flags=negative_flags)

    from openstax_biology.eval.retrieval_metrics import percentile

    latency_stats = {
        "p50_ms": percentile(latencies_ms, 50),
        "p95_ms": percentile(latencies_ms, 95),
        "mean_ms": sum(latencies_ms) / len(latencies_ms) if latencies_ms else 0,
        "total_ms": total_ms,
    }

    ragas_scores: dict[str, Any] = {}
    if mode == "full":
        ragas_config = RagasEvalConfig(
            max_contexts=profile.ragas_max_contexts,
            max_chars_per_context=profile.ragas_max_context_chars,
            max_answer_chars=profile.ragas_max_answer_chars,
            answer_relevancy_strictness=profile.ragas_answer_relevancy_strictness,
        )
        ragas_scores = run_ragas_triad(
            cases, answers, contexts, ragas_config=ragas_config
        )

    payload: dict[str, Any] = {
        "run_id": run_id,
        "profile": profile.name,
        "expand_neighbors": False,
        "mode": mode,
        "timestamp": datetime.now(UTC).isoformat(),
        "n_cases": len(cases),
        "sample_strategy": sample_strategy,
        "retrieval": {
            "recall_at_5_p50": ir_agg["recall_at_k_p50"],
            "recall_at_5_p95": ir_agg["recall_at_k_p95"],
            "precision_at_5_p50": ir_agg["precision_at_k_p50"],
            "precision_at_5_p95": ir_agg["precision_at_k_p95"],
            "mrr_at_5_p50": ir_agg["mrr_at_k_p50"],
            "mrr_at_5_p95": ir_agg["mrr_at_k_p95"],
            "ndcg_at_5_p50": ir_agg["ndcg_at_k_p50"],
            "ndcg_at_5_p95": ir_agg["ndcg_at_k_p95"],
            "raw": ir_agg,
        },
        "ragas": ragas_scores,
        "latency": latency_stats,
        "per_case": per_case_rows,
        "langsmith": {
            "tracing_enabled": (
                not retrieval_only and os.environ.get("LANGCHAIN_TRACING_V2", "") == "true"
            ),
            "project": os.environ.get("LANGCHAIN_PROJECT", ""),
        },
    }

    out_dir = results_dir or DEFAULT_RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    latest_name = "latest-retrieval.json" if retrieval_only else "latest-full.json"
    run_path = out_dir / f"{run_id}.json"
    latest_path = out_dir / latest_name
    text = json.dumps(payload, indent=2)
    run_path.write_text(text, encoding="utf-8")
    latest_path.write_text(text, encoding="utf-8")

    return payload
