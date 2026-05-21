import httpx
import pytest
import respx

from openstax_biology.config import Settings
from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.models.chunk import Chunk, ChunkType


@pytest.fixture
def settings():
    return Settings(jina_api_key="test-key", embed_batch_size=8)


@respx.mock
def test_embed_passages_text(settings: Settings):
    respx.post("https://api.jina.ai/v1/embeddings").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {"embedding": [0.1, 0.2, 0.3], "index": 0},
                ]
            },
        )
    )
    embedder = JinaEmbedder(settings=settings)
    chunk = Chunk(
        id="biology:test:0",
        chunk_type=ChunkType.TEXT,
        text="What is biology?",
        metadata={"slug": "test"},
    )
    records = embedder.embed_passages([chunk])
    embedder.close()
    assert len(records) == 1
    assert records[0].vector == [0.1, 0.2, 0.3]
    assert records[0].model == settings.jina_text_model


@respx.mock
def test_embed_query(settings: Settings):
    respx.post("https://api.jina.ai/v1/embeddings").mock(
        return_value=httpx.Response(
            200,
            json={"data": [{"embedding": [0.5, 0.6], "index": 0}]},
        )
    )
    embedder = JinaEmbedder(settings=settings)
    vec = embedder.embed_query("scientific method")
    embedder.close()
    assert vec == [0.5, 0.6]


@respx.mock
def test_embed_figure_uses_omni(settings: Settings):
    route = respx.post("https://api.jina.ai/v1/embeddings").mock(
        return_value=httpx.Response(
            200,
            json={"data": [{"embedding": [1.0], "index": 0}]},
        )
    )
    embedder = JinaEmbedder(settings=settings)
    chunk = Chunk(
        id="biology:test:0",
        chunk_type=ChunkType.FIGURE,
        text="Figure 1.2: Cyanobacteria",
        image_url="https://openstax.org/image.png",
        metadata={},
    )
    records = embedder.embed_passages([chunk])
    embedder.close()
    assert records[0].model == settings.jina_omni_model
    assert route.called
