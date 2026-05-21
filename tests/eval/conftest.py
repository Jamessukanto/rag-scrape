from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from openstax_biology.config import Settings
from openstax_biology.rag.retriever import Retriever


class FakeEvalCase:
    def __init__(
        self,
        cid: str = "t1",
        *,
        question: str | None = None,
        relevant_chunk_ids: list[str] | None = None,
    ) -> None:
        self.id = cid
        self.question = question or f"Q {cid}?"
        self.relevant_chunk_ids = relevant_chunk_ids or ["biology:a:0"]
        self.reference_answer = "ref"
        self.chapter = "1"
        self.slug = "1-1"
        self.query_embedding = [0.1, 0.2]
        self.is_negative = False


@pytest.fixture
def fake_eval_case() -> FakeEvalCase:
    return FakeEvalCase()


@pytest.fixture
def fake_eval_cases() -> list[FakeEvalCase]:
    return [FakeEvalCase("t1"), FakeEvalCase("t2")]


def patch_eval_runner(
    monkeypatch: pytest.MonkeyPatch,
    cases: list[Any],
    *,
    cache_path: Path | None = None,
    ranked_hits: list[dict] | None = None,
    agent_answer: str | None = None,
    skip_ragas: bool = True,
) -> tuple[MagicMock, list[str]]:
    """Patch runner deps; returns (retriever mock, agent call questions)."""
    from openstax_biology.eval import runner as runner_mod

    hits = ranked_hits or [
        {"id": "biology:a:0", "text": "ctx", "metadata": {}},
    ]
    monkeypatch.setattr(runner_mod, "load_gold", lambda gold_path=None: cases)
    monkeypatch.setattr(runner_mod, "validate_gold", lambda **kwargs: [])
    if skip_ragas:
        monkeypatch.setattr(runner_mod, "run_ragas_triad", lambda *a, **k: {})

    retriever = MagicMock(spec=Retriever)
    retriever.retrieve_ranked.return_value = hits

    agent_calls: list[str] = []

    class FakeAgent:
        def answer(self, question, **kwargs):
            agent_calls.append(question)
            ans = agent_answer or f"ans-{question}"
            return {"answer": ans, "sources": [{"text": "ctx", "metadata": {}}]}

    monkeypatch.setattr(runner_mod, "Retriever", lambda **kwargs: retriever)
    monkeypatch.setattr(runner_mod, "Agent", lambda **kwargs: FakeAgent())
    return retriever, agent_calls


@pytest.fixture
def eval_settings(tmp_path: Path) -> Settings:
    return Settings(chroma_dir=tmp_path / "chroma")
