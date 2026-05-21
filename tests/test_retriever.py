from unittest.mock import MagicMock

from openstax_biology.config import Settings
from openstax_biology.rag.retriever import Retriever


def test_expand_neighbors_includes_prev_next():
    settings = Settings(use_rerank=False)
    store = MagicMock()
    store.query.return_value = [
        {
            "id": "biology:a:1",
            "metadata": {"prev_id": "biology:a:0", "next_id": "biology:a:2"},
            "document": "Middle chunk",
        }
    ]
    store.get_by_id.side_effect = lambda cid: {
        "biology:a:0": {"id": "biology:a:0", "metadata": {}, "document": "Before"},
        "biology:a:2": {"id": "biology:a:2", "metadata": {}, "document": "After"},
    }.get(cid)

    embedder = MagicMock()
    embedder.embed_query.return_value = [0.1, 0.2]

    retriever = Retriever(store=store, embedder=embedder, settings=settings)
    hits = retriever.retrieve("scientific method")

    ids = {h["id"] for h in hits}
    assert "biology:a:0" in ids
    assert "biology:a:1" in ids
    assert "biology:a:2" in ids
