from typing import Protocol

from openstax_biology.models.chunk import Chunk
from openstax_biology.models.embedding import EmbeddingRecord


class Embedder(Protocol):
    def embed_passages(self, chunks: list[Chunk]) -> list[EmbeddingRecord]: ...

    def embed_query(self, text: str, *, has_image: bool = False) -> list[float]: ...
