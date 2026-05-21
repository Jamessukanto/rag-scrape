from unittest.mock import MagicMock

from openstax_biology.config import Settings
from openstax_biology.rag.retriever import Retriever


def test_retrieve_ranked_no_neighbor_expansion():
    settings = Settings(use_rerank=False)
    store = MagicMock()
    store.query.return_value = [
        {"id": "biology:a:1", "metadata": {"next_id": "biology:a:2"}, "document": "hit"},
    ]
    embedder = MagicMock()
    embedder.embed_query.return_value = [0.1]
    precomputed = [0.9, 0.8]

    retriever = Retriever(store=store, embedder=embedder, settings=settings)
    hits = retriever.retrieve_ranked("q", query_vector=precomputed)

    store.query.assert_called_once_with(precomputed, n_results=10)
    embedder.embed_query.assert_not_called()
    assert len(hits) == 1
    assert hits[0]["id"] == "biology:a:1"


def test_retrieve_expands_neighbors():
    settings = Settings(use_rerank=False)
    store = MagicMock()
    store.query.return_value = [
        {
            "id": "biology:a:1",
            "metadata": {"next_id": "biology:a:2"},
            "document": "Middle",
        }
    ]
    store.get_by_id.return_value = {
        "id": "biology:a:2",
        "metadata": {},
        "document": "After",
    }
    embedder = MagicMock()
    embedder.embed_query.return_value = [0.1]

    retriever = Retriever(store=store, embedder=embedder, settings=settings)
    hits = retriever.retrieve("q")

    ids = {h["id"] for h in hits}
    assert "biology:a:1" in ids
    assert "biology:a:2" in ids
