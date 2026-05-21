from openstax_biology.eval.profile import DEFAULT_PROFILE


def test_default_profile_rag_budget():
    assert DEFAULT_PROFILE.use_rerank is True
    assert DEFAULT_PROFILE.retrieve_top_k == 10
    assert DEFAULT_PROFILE.eval_k == 5
    assert DEFAULT_PROFILE.answer_top_k == 3
    assert DEFAULT_PROFILE.max_context_chars == 600
    assert DEFAULT_PROFILE.ragas_max_contexts == 3
    assert DEFAULT_PROFILE.ragas_max_context_chars == 600
