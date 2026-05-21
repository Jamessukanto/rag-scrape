import tempfile
from pathlib import Path

from openstax_biology.config import Settings
from openstax_biology.embeddings.chroma_store import ChromaStore
from openstax_biology.models.embedding import EmbeddingRecord


def test_chroma_upsert_and_query():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=Path(tmp), chroma_dir=Path(tmp) / "chroma")
        store = ChromaStore(settings=settings)
        records = [
            EmbeddingRecord(
                id="biology:test:0",
                vector=[1.0, 0.0, 0.0],
                model="test-model",
                metadata={
                    "text": "Biology is the study of life.",
                    "source_url": "https://openstax.org/test",
                    "title": "Test",
                },
            ),
            EmbeddingRecord(
                id="biology:test:1",
                vector=[0.0, 1.0, 0.0],
                model="test-model",
                metadata={
                    "text": "The scientific method involves hypotheses.",
                    "source_url": "https://openstax.org/test2",
                    "title": "Methods",
                },
            ),
        ]
        store.upsert(records)
        assert store.count() == 2
        hits = store.query([1.0, 0.0, 0.0], n_results=1)
        assert len(hits) == 1
        assert hits[0]["id"] == "biology:test:0"

        store.reset()
        assert store.count() == 0
