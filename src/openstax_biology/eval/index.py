"""Build Chroma index from eval fixture chunks."""

from __future__ import annotations

from pathlib import Path

from openstax_biology.config import Settings, get_settings
from openstax_biology.embeddings.chroma_store import ChromaStore
from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.embeddings.pipeline import embed_and_upsert
from openstax_biology.eval.dataset import load_fixture_chunks


def build_eval_index(
    settings: Settings | None = None,
    *,
    fixture_path: Path | None = None,
    reset: bool = True,
) -> int:
    settings = settings or get_settings()
    store = ChromaStore(settings)
    embedder = JinaEmbedder(settings=settings)
    try:
        chunks = load_fixture_chunks(fixture_path)
        return embed_and_upsert(
            chunks,
            store=store,
            embedder=embedder,
            reset=reset,
        )
    finally:
        embedder.close()
