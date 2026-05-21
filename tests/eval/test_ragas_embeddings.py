from unittest.mock import MagicMock

import pandas as pd

from openstax_biology.eval import ragas_runner as rr
from openstax_biology.eval.dataset import EvalCase


def test_run_ragas_triad_passes_embeddings_to_evaluate(monkeypatch):
    case = EvalCase(
        id="t1",
        question="What is X?",
        relevant_chunk_ids=["biology:a:0"],
        reference_answer="ref",
    )
    captured: dict = {}
    fake_emb = object()

    fake_result = MagicMock()
    fake_result.to_pandas.return_value = pd.DataFrame(
        {
            "faithfulness": [0.9],
            "answer_relevancy": [0.8],
            "context_precision": [0.7],
        }
    )

    def fake_evaluate(*args, **kwargs):
        captured.update(kwargs)
        return fake_result

    monkeypatch.setattr("ragas.evaluate", fake_evaluate)
    monkeypatch.setattr(rr, "_groq_llm", lambda **kwargs: MagicMock())
    monkeypatch.setattr(rr, "_ragas_embeddings", lambda: fake_emb)

    rr.run_ragas_triad([case], ["ans"], [["ctx"]])

    assert captured.get("embeddings") is fake_emb
