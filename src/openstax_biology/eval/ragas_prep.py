from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openstax_biology.util.text import truncate


@dataclass(frozen=True)
class RagasEvalConfig:
    """Token/call limits for Ragas (separate from answer-generation profile)."""

    max_contexts: int = 3
    max_chars_per_context: int = 600
    max_answer_chars: int = 512
    answer_relevancy_strictness: int = 1


def prepare_ragas_contexts(
    contexts: list[list[str]],
    *,
    max_contexts: int = 3,
    max_chars_per_context: int = 600,
) -> list[list[str]]:
    """Top-N contexts, truncated — cuts context_precision LLM calls (~1 per chunk)."""
    out: list[list[str]] = []
    for ctx_list in contexts:
        non_empty = [c for c in ctx_list if c and c.strip()]
        trimmed = [
            truncate(c, max_chars_per_context) for c in non_empty[:max_contexts]
        ]
        out.append(trimmed if trimmed else [""])
    return out


def prepare_ragas_rows(
    rows: list[dict[str, Any]],
    config: RagasEvalConfig,
) -> list[dict[str, Any]]:
    """Apply context and answer caps before Ragas evaluate()."""
    prepared: list[dict[str, Any]] = []
    for row in rows:
        ctx_list = row.get("retrieved_contexts") or []
        non_empty = [c for c in ctx_list if c and c.strip()]
        contexts = [
            truncate(c, config.max_chars_per_context)
            for c in non_empty[: config.max_contexts]
        ]
        if not contexts:
            contexts = [""]
        response = row.get("response") or ""
        if response:
            response = truncate(response, config.max_answer_chars)
        prepared.append({**row, "retrieved_contexts": contexts, "response": response})
    return prepared


def build_ragas_metrics(config: RagasEvalConfig) -> list[Any]:
    """Triad metrics with reduced answer_relevancy strictness (fewer LLM calls)."""
    from ragas.metrics import AnswerRelevancy, context_precision, faithfulness

    answer_relevancy = AnswerRelevancy(strictness=config.answer_relevancy_strictness)
    return [faithfulness, answer_relevancy, context_precision]
