"""Shared embed-and-upsert pipeline for production and eval indexes."""

from __future__ import annotations

from openstax_biology.embeddings.chroma_store import ChromaStore
from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.models.chunk import Chunk
from openstax_biology.models.embedding import EmbeddingRecord


def attach_chunk_text(records: list[EmbeddingRecord], chunks: list[Chunk]) -> None:
    for rec in records:
        rec.metadata["text"] = next(
            (c.text for c in chunks if c.id == rec.id),
            rec.metadata.get("text", ""),
        )


def embed_and_upsert(
    chunks: list[Chunk],
    *,
    store: ChromaStore,
    embedder: JinaEmbedder,
    reset: bool = False,
) -> int:
    if reset:
        store.reset()
    records = embedder.embed_passages(chunks)
    attach_chunk_text(records, chunks)
    return store.upsert(records)
