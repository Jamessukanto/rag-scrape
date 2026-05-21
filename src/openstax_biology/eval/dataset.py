from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from openstax_biology.models.chunk import Chunk
from openstax_biology.paths import DEFAULT_FIXTURE_PATH, EVAL_GOLD

DEFAULT_GOLD_PATH = EVAL_GOLD


class EvalCase(BaseModel):
    id: str
    question: str
    relevant_chunk_ids: list[str] = Field(default_factory=list)
    reference_answer: str = ""
    chapter: str = ""
    slug: str = ""
    difficulty: str = "medium"
    query_type: str = "factual"
    query_embedding: list[float] | None = None

    @property
    def is_negative(self) -> bool:
        return self.query_type == "negative" or not self.relevant_chunk_ids


def load_fixture_chunks(fixture_path: Path | None = None) -> list[Chunk]:
    path = fixture_path or DEFAULT_FIXTURE_PATH
    chunks: list[Chunk] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(Chunk.model_validate(json.loads(line)))
    return chunks


def load_fixture_chunk_ids(fixture_path: Path | None = None) -> set[str]:
    return {c.id for c in load_fixture_chunks(fixture_path)}


def load_gold(path: Path | None = None) -> list[EvalCase]:
    gold_path = path or DEFAULT_GOLD_PATH
    cases: list[EvalCase] = []
    with gold_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(EvalCase.model_validate(json.loads(line)))
    return cases


def validate_gold(
    cases: list[EvalCase] | None = None,
    *,
    gold_path: Path | None = None,
    fixture_path: Path | None = None,
    require_embeddings: bool = False,
) -> list[str]:
    """Return list of validation errors (empty if valid)."""
    cases = cases or load_gold(gold_path)
    chunk_ids = load_fixture_chunk_ids(fixture_path)
    errors: list[str] = []

    seen_ids: set[str] = set()
    for case in cases:
        if case.id in seen_ids:
            errors.append(f"duplicate case id: {case.id}")
        seen_ids.add(case.id)

        if not case.question.strip():
            errors.append(f"{case.id}: empty question")

        for cid in case.relevant_chunk_ids:
            if cid not in chunk_ids:
                errors.append(f"{case.id}: unknown chunk id {cid}")

        if case.is_negative and case.relevant_chunk_ids:
            errors.append(f"{case.id}: negative case must have empty relevant_chunk_ids")

        if require_embeddings:
            if not case.query_embedding:
                errors.append(f"{case.id}: missing query_embedding")
            elif len(case.query_embedding) < 64:
                errors.append(f"{case.id}: query_embedding too short")

    if len(cases) < 30:
        errors.append(f"expected at least 30 gold cases, got {len(cases)}")

    return errors


def save_gold(cases: list[EvalCase], path: Path | None = None) -> None:
    gold_path = path or DEFAULT_GOLD_PATH
    gold_path.parent.mkdir(parents=True, exist_ok=True)
    with gold_path.open("w", encoding="utf-8") as f:
        for case in cases:
            f.write(json.dumps(case.model_dump(), ensure_ascii=False) + "\n")


def cases_to_ragas_rows(
    cases: list[EvalCase],
    *,
    answers: list[str],
    contexts: list[list[str]],
) -> list[dict[str, Any]]:
    """Build rows using Ragas SingleTurn column names (see ragas.dataset_schema)."""
    rows: list[dict[str, Any]] = []
    for case, answer, ctx_list in zip(cases, answers, contexts, strict=True):
        rows.append(
            {
                "user_input": case.question,
                "response": answer,
                "retrieved_contexts": ctx_list,
                "reference": case.reference_answer or "",
            }
        )
    return rows
