from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from openstax_biology.config import Settings, get_settings
from openstax_biology.models.embedding import EmbeddingRecord


def _flatten_metadata(meta: dict[str, Any]) -> dict[str, str | int | float | bool]:
    flat: dict[str, str | int | float | bool] = {}
    for key, value in meta.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            flat[key] = value
        else:
            flat[key] = str(value)
    return flat


class ChromaStore:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = chromadb.PersistentClient(
            path=str(self.settings.chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._create_collection()

    @property
    def collection(self):
        return self._collection

    def _create_collection(self):
        return self._client.get_or_create_collection(
            name=self.settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset(self) -> None:
        """Delete and recreate the collection (use before re-embed after filter changes)."""
        try:
            self._client.delete_collection(self.settings.collection_name)
        except Exception:
            pass
        self._collection = self._create_collection()

    def upsert(self, records: list[EmbeddingRecord]) -> int:
        if not records:
            return 0
        self._collection.upsert(
            ids=[r.id for r in records],
            embeddings=[r.vector for r in records],
            metadatas=[_flatten_metadata(r.metadata) for r in records],
            documents=[r.metadata.get("text", r.id) for r in records],
        )
        return len(records)

    def query(
        self,
        query_vector: list[float],
        n_results: int = 10,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_vector],
            "n_results": n_results,
            "include": ["metadatas", "documents", "distances"],
        }
        if where:
            kwargs["where"] = where
        result = self._collection.query(**kwargs)
        hits: list[dict[str, Any]] = []
        if not result["ids"] or not result["ids"][0]:
            return hits
        for i, doc_id in enumerate(result["ids"][0]):
            hits.append(
                {
                    "id": doc_id,
                    "distance": result["distances"][0][i] if result.get("distances") else None,
                    "metadata": result["metadatas"][0][i] if result.get("metadatas") else {},
                    "document": result["documents"][0][i] if result.get("documents") else "",
                }
            )
        return hits

    def get_by_id(self, chunk_id: str) -> dict[str, Any] | None:
        result = self._collection.get(ids=[chunk_id], include=["metadatas", "documents"])
        if not result["ids"]:
            return None
        return {
            "id": result["ids"][0],
            "metadata": result["metadatas"][0] if result.get("metadatas") else {},
            "document": result["documents"][0] if result.get("documents") else "",
        }

    def count(self) -> int:
        return self._collection.count()
