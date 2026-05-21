from openstax_biology.eval.cache import append_answer_cache
from openstax_biology.eval.runner import run_eval
from tests.eval.conftest import patch_eval_runner


def test_full_eval_uses_cache_and_skips_agent(
    monkeypatch, fake_eval_cases, eval_settings, tmp_path
):
    _, agent_calls = patch_eval_runner(monkeypatch, fake_eval_cases)

    cache_path = tmp_path / "cache.jsonl"
    append_answer_cache(
        {"id": "t1", "answer": "cached-answer", "contexts": ["cached-ctx"]},
        cache_path,
    )

    out = run_eval(
        settings=eval_settings,
        results_dir=tmp_path / "results",
        mode="full",
        answer_cache_path=cache_path,
    )

    assert len(agent_calls) == 1
    assert agent_calls[0] == "Q t2?"
    assert out["per_case"][0]["from_cache"] is True
    assert out["per_case"][0]["answer"] == "cached-answer"
    assert out["per_case"][0]["relevant_chunk_ids"] == ["biology:a:0"]
    assert out["per_case"][0]["reference_answer"] == "ref"
