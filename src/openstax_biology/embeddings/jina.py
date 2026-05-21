import time
from datetime import UTC, datetime
from typing import Any

import httpx

from openstax_biology.config import Settings, get_settings
from openstax_biology.models.chunk import Chunk, ChunkType
from openstax_biology.models.embedding import EmbeddingRecord


class JinaEmbedder:
    def __init__(
        self,
        client: httpx.Client | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.Client(timeout=60.0)

    def close(self) -> None:
        if self._own_client:
            self.client.close()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.settings.jina_api_key}",
            "Content-Type": "application/json",
        }

    def _request_embeddings(
        self,
        inputs: list[Any],
        model: str,
        task: str,
    ) -> list[list[float]]:
        payload = {
            "model": model,
            "input": inputs,
            "task": task,
            "normalized": True,
        }
        max_retries = 5
        for attempt in range(max_retries):
            resp = self.client.post(
                self.settings.jina_embeddings_url,
                headers=self._headers(),
                json=payload,
            )
            if resp.status_code == 429 and attempt < max_retries - 1:
                time.sleep(2**attempt)
                continue
            resp.raise_for_status()
            data = resp.json()["data"]
            return [item["embedding"] for item in sorted(data, key=lambda x: x["index"])]
        raise RuntimeError("Failed to get embeddings after retries")

    def _input_for_chunk(self, chunk: Chunk) -> str | dict[str, Any]:
        if chunk.image_url and chunk.chunk_type == ChunkType.FIGURE:
            return {"text": chunk.text, "image": chunk.image_url}
        return chunk.text

    def _model_for_chunk(self, chunk: Chunk) -> str:
        if chunk.image_url and chunk.chunk_type == ChunkType.FIGURE:
            return self.settings.jina_omni_model
        return self.settings.jina_text_model

    def embed_passages(self, chunks: list[Chunk]) -> list[EmbeddingRecord]:
        records: list[EmbeddingRecord] = []
        batch_size = self.settings.embed_batch_size
        now = datetime.now(UTC).isoformat()

        i = 0
        while i < len(chunks):
            batch = chunks[i : i + batch_size]
            by_model: dict[str, list[Chunk]] = {}
            for ch in batch:
                model = self._model_for_chunk(ch)
                by_model.setdefault(model, []).append(ch)

            for model, model_chunks in by_model.items():
                inputs = [self._input_for_chunk(c) for c in model_chunks]
                vectors = self._request_embeddings(inputs, model, "retrieval.passage")
                for ch, vec in zip(model_chunks, vectors, strict=True):
                    meta = dict(ch.metadata)
                    meta["embedded_at"] = now
                    meta["chunk_type"] = ch.chunk_type.value
                    records.append(
                        EmbeddingRecord(
                            id=ch.id,
                            vector=vec,
                            model=model,
                            metadata=meta,
                        )
                    )
            i += batch_size

        return records

    def embed_query(self, text: str, *, has_image: bool = False) -> list[float]:
        model = self.settings.jina_omni_model if has_image else self.settings.jina_text_model
        inputs: list[Any] = [text]
        vectors = self._request_embeddings(inputs, model, "retrieval.query")
        return vectors[0]

    def rerank(self, query: str, documents: list[str], top_n: int) -> list[tuple[int, float]]:
        payload = {
            "model": self.settings.jina_rerank_model,
            "query": query,
            "documents": documents,
            "top_n": top_n,
        }
        resp = self.client.post(
            self.settings.jina_rerank_url,
            headers=self._headers(),
            json=payload,
        )
        resp.raise_for_status()
        results = resp.json()["results"]
        return [(r["index"], r["relevance_score"]) for r in results]
