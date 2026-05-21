from __future__ import annotations

from typing import Any

from openstax_biology.eval.dataset import EvalCase, cases_to_ragas_rows
from openstax_biology.eval.ragas_prep import (
    RagasEvalConfig,
    build_ragas_metrics,
    prepare_ragas_contexts,
    prepare_ragas_rows,
)
from openstax_biology.eval.retrieval_metrics import aggregate_scores

DEFAULT_RAGAS_CONFIG = RagasEvalConfig()


def _groq_llm(*, for_ragas: bool = False):
    import httpx
    from langchain_openai import ChatOpenAI

    from openstax_biology.config import get_settings

    settings = get_settings()
    if for_ragas:
        model = settings.ragas_judge_model or settings.chat_fallback_model
        max_tokens = settings.ragas_judge_max_tokens
    else:
        model = settings.primary_chat_model
        max_tokens = 512
    return ChatOpenAI(
        model=model,
        api_key=settings.chat_api_key,
        base_url=settings.groq_base_url,
        temperature=0,
        max_tokens=max_tokens,
        http_client=httpx.Client(trust_env=False),
    )


def _ragas_embeddings():
    """Jina embeddings for answer_relevancy (Ragas defaults to OpenAI without this)."""
    from langchain_community.embeddings import JinaEmbeddings

    from openstax_biology.config import get_settings

    settings = get_settings()
    if not settings.jina_api_key:
        raise ValueError(
            "JINA_API_KEY required for Ragas answer_relevancy embeddings. "
            "Set it in .env (same key as make eval-bootstrap)."
        )
    return JinaEmbeddings(
        jina_api_key=settings.jina_api_key,
        model_name=settings.jina_text_model,
    )


def run_ragas_triad(
    cases: list[EvalCase],
    answers: list[str],
    contexts: list[list[str]],
    *,
    ragas_config: RagasEvalConfig | None = None,
) -> dict[str, Any]:
    """Run Ragas faithfulness, answer_relevancy, context_precision."""
    try:
        from datasets import Dataset
        from ragas import evaluate
    except ImportError as e:
        raise ImportError(
            "Ragas eval requires: pip install -e '.[eval]'"
        ) from e

    config = ragas_config or DEFAULT_RAGAS_CONFIG
    # Contexts from the runner already match the prompt budget; re-apply caps idempotently.
    trimmed_contexts = prepare_ragas_contexts(
        contexts,
        max_contexts=config.max_contexts,
        max_chars_per_context=config.max_chars_per_context,
    )
    rows = cases_to_ragas_rows(cases, answers=answers, contexts=trimmed_contexts)
    rows = prepare_ragas_rows(rows, config)
    metrics = build_ragas_metrics(config)

    dataset = Dataset.from_list(rows)
    llm = _groq_llm(for_ragas=True)
    embeddings = _ragas_embeddings()
    result = evaluate(
        dataset,
        metrics=metrics,
        llm=llm,
        embeddings=embeddings,
        batch_size=1,
    )

    df = result.to_pandas()
    scores: dict[str, Any] = {
        "config": {
            "max_contexts": config.max_contexts,
            "max_chars_per_context": config.max_chars_per_context,
            "max_answer_chars": config.max_answer_chars,
            "answer_relevancy_strictness": config.answer_relevancy_strictness,
        },
    }
    for col in ("faithfulness", "answer_relevancy", "context_precision"):
        if col in df.columns:
            vals = [float(v) for v in df[col].tolist() if v == v]  # skip NaN
            scores[col] = aggregate_scores(vals)
    return scores
