from pathlib import Path

from openstax_biology.chunking.chunker import Chunker
from openstax_biology.ingest.parse import parse_html_file
from openstax_biology.models.block import Block, BlockType
from openstax_biology.models.chunk import ChunkType
from openstax_biology.models.page import PageDocument

FIXTURE = Path(__file__).parent / "fixtures" / "pages" / "1-1-the-science-of-biology.html"


def test_chunk_fixture_no_overlap():
    doc = parse_html_file(FIXTURE, slug="1-1-the-science-of-biology")
    chunker = Chunker(book_id="biology", max_chars=1800)
    chunks = chunker.chunk_pages([doc], manifest_order=[doc.slug])

    assert len(chunks) > 0
    texts = [c.text for c in chunks if c.chunk_type == ChunkType.TEXT]
    for i, t1 in enumerate(texts):
        for t2 in texts[i + 1 :]:
            assert not (t1 in t2 or t2 in t1) or t1 == t2


def test_chunk_prev_next_chain():
    doc = parse_html_file(FIXTURE, slug="1-1-the-science-of-biology")
    chunker = Chunker(book_id="biology")
    chunks = chunker.chunk_pages([doc], manifest_order=[doc.slug])

    assert chunks[0].metadata["prev_id"] is None
    assert chunks[-1].metadata["next_id"] is None
    for i in range(1, len(chunks)):
        assert chunks[i].metadata["prev_id"] == chunks[i - 1].id
        assert chunks[i - 1].metadata["next_id"] == chunks[i].id


def test_figure_chunks_separate():
    page = PageDocument(
        slug="test-page",
        title="Test",
        source_url="https://example.com/test",
        blocks=[
            Block(block_type=BlockType.PARAGRAPH, text="Para one.", order=0),
            Block(
                block_type=BlockType.FIGURE,
                text="Figure 1.1: A test figure.",
                image_url="https://example.com/img.png",
                order=1,
            ),
            Block(block_type=BlockType.PARAGRAPH, text="Para two.", order=2),
        ],
    )
    chunker = Chunker(max_chars=500)
    chunks = chunker.chunk_page(page)
    types = [c.chunk_type for c in chunks]
    assert ChunkType.FIGURE in types
    assert len(chunks) >= 3


def test_chunk_ids_deterministic():
    page = PageDocument(
        slug="x-page",
        title="X",
        source_url="https://example.com/x",
        blocks=[Block(block_type=BlockType.PARAGRAPH, text="Only paragraph.", order=0)],
    )
    chunker = Chunker(book_id="biology")
    c1 = chunker.chunk_page(page)
    c2 = chunker.chunk_page(page)
    assert [c.id for c in c1] == [c.id for c in c2]
    assert c1[0].id == "biology:x-page:0"
