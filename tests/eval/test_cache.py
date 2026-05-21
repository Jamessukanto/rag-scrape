from openstax_biology.eval.cache import append_answer_cache, load_answer_cache


def test_answer_cache_roundtrip_and_last_wins(tmp_path):
    path = tmp_path / "cache.jsonl"
    append_answer_cache({"id": "a", "answer": "old", "contexts": ["x"]}, path)
    append_answer_cache({"id": "a", "answer": "new", "contexts": ["y"]}, path)
    loaded = load_answer_cache(path)
    assert loaded["a"]["answer"] == "new"
    assert loaded["a"]["contexts"] == ["y"]
