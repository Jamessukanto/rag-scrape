from openstax_biology.eval.ragas_prep import (
    RagasEvalConfig,
    prepare_ragas_contexts,
    prepare_ragas_rows,
)


def test_prepare_ragas_contexts_limits_count_and_chars():
    long = "a" * 1000
    contexts = [[long, "short", "mid", "extra1", "extra2"]]
    out = prepare_ragas_contexts(
        contexts, max_contexts=2, max_chars_per_context=10
    )
    assert len(out[0]) == 2
    assert out[0][0].endswith("...")
    assert len(out[0][0]) == 10


def test_prepare_ragas_contexts_empty_becomes_placeholder():
    out = prepare_ragas_contexts([[]], max_contexts=3, max_chars_per_context=100)
    assert out[0] == [""]


def test_prepare_ragas_rows_truncates_response():
    rows = [
        {
            "user_input": "q",
            "response": "x" * 800,
            "retrieved_contexts": ["ctx"],
            "reference": "gt",
        }
    ]
    cfg = RagasEvalConfig(max_answer_chars=50, max_contexts=1, max_chars_per_context=100)
    out = prepare_ragas_rows(rows, cfg)
    assert len(out[0]["response"]) == 50
    assert out[0]["response"].endswith("...")


def test_double_context_trim_is_idempotent():
    """Matches ragas_runner: prepare_ragas_contexts then prepare_ragas_rows."""
    long = "b" * 500
    contexts = [[long, "ok"]]
    cfg = RagasEvalConfig(max_contexts=2, max_chars_per_context=20)
    once = prepare_ragas_contexts(
        contexts, max_contexts=cfg.max_contexts, max_chars_per_context=cfg.max_chars_per_context
    )
    rows = [
        {
            "user_input": "q",
            "response": "a",
            "retrieved_contexts": once[0],
            "reference": "",
        }
    ]
    twice = prepare_ragas_rows(rows, cfg)
    assert twice[0]["retrieved_contexts"] == once[0]


def test_build_ragas_metrics_uses_strictness_one():
    from openstax_biology.eval.ragas_prep import build_ragas_metrics

    metrics = build_ragas_metrics(RagasEvalConfig(answer_relevancy_strictness=1))
    assert len(metrics) == 3
    ar = metrics[1]
    assert ar.name == "answer_relevancy"
    assert ar.strictness == 1
