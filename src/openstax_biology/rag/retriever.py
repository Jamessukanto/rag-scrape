from typing import Any

from openstax_biology.config import Settings, get_settings
from openstax_biology.embeddings.chroma_store import ChromaStore
from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.util.text import chunk_text


class Retriever:
    def __init__(
        self,
        store: ChromaStore | None = None,
        embedder: JinaEmbedder | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or ChromaStore(self.settings)
        self.embedder = embedder or JinaEmbedder(settings=self.settings)

    def expand_neighbors(self, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        expanded: list[dict[str, Any]] = []
        for hit in hits:
            for chunk_id in [hit["id"]]:
                if chunk_id in seen:
                    continue
                seen.add(chunk_id)
                expanded.append(hit)
                meta = hit.get("metadata") or {}
                for neighbor_key in ("prev_id", "next_id"):
                    nid = meta.get(neighbor_key)
                    if nid and nid not in seen:
                        neighbor = self.store.get_by_id(nid)
                        if neighbor:
                            seen.add(nid)
                            expanded.append(
                                {
                                    "id": nid,
                                    "metadata": neighbor.get("metadata") or {},
                                    "document": neighbor.get("document") or "",
                                    "text": neighbor.get("document") or "",
                                }
                            )
        return expanded

    def retrieve_ranked(
        self,
        query: str,
        top_k: int | None = None,
        *,
        query_vector: list[float] | None = None,
    ) -> list[dict[str, Any]]:
        """Vector search (+ optional rerank). No neighbor expansion."""
        top_k = top_k or self.settings.retrieve_top_k
        vector = query_vector if query_vector is not None else self.embedder.embed_query(query)
        hits = self.store.query(vector, n_results=top_k)

        for hit in hits:
            hit["text"] = chunk_text(hit)

        if self.settings.use_rerank and hits:
            docs = [chunk_text(h) for h in hits]
            reranked = self.embedder.rerank(
                query,
                docs,
                top_n=min(self.settings.rerank_final_k, len(docs)),
            )
            hits = [hits[idx] for idx, _ in reranked]

        return hits

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        *,
        query_vector: list[float] | None = None,
    ) -> list[dict[str, Any]]:
        hits = self.retrieve_ranked(query, top_k=top_k, query_vector=query_vector)
        return self.expand_neighbors(hits)
