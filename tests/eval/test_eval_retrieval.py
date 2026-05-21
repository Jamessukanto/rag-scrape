from openstax_biology.eval.runner import run_eval
from tests.eval.conftest import FakeEvalCase, patch_eval_runner


def test_retrieval_only_skips_agent(monkeypatch, eval_settings, tmp_path):
    cases = [FakeEvalCase()]
    patch_eval_runner(
        monkeypatch,
        cases,
        ranked_hits=[{"id": "biology:a:0", "text": "answer text", "metadata": {}}],
    )

    out = run_eval(
        settings=eval_settings,
        results_dir=tmp_path / "results",
        mode="retrieval",
    )

    assert out["mode"] == "retrieval"
    assert out["ragas"] == {}
    assert out["retrieval"]["recall_at_5_p50"] == 1.0
