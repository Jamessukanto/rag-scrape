from pathlib import Path

from openstax_biology.ingest.parse import parse_html, parse_html_file
from openstax_biology.models.block import BlockType

FIXTURE = Path(__file__).parent / "fixtures" / "pages" / "1-1-the-science-of-biology.html"


def test_parse_fixture_page(sample_slug: str):
    doc = parse_html_file(FIXTURE, slug=sample_slug)
    assert doc.slug == sample_slug
    assert doc.chapter == "1"
    assert doc.source_url.endswith(sample_slug)
    assert len(doc.blocks) > 0


def test_parse_figures_and_headings(sample_html: str, sample_slug: str):
    doc = parse_html(sample_html, sample_slug)
    types = {b.block_type for b in doc.blocks}
    assert BlockType.FIGURE in types
    assert BlockType.HEADING in types
    assert BlockType.PARAGRAPH in types

    figures = [b for b in doc.blocks if b.block_type == BlockType.FIGURE]
    assert any("Figure" in f.text for f in figures)
    assert any(f.image_url for f in figures)


def test_parse_callouts_if_present(sample_html: str, sample_slug: str):
    doc = parse_html(sample_html, sample_slug)
    callouts = [b for b in doc.blocks if b.block_type == BlockType.CALLOUT]
    # Page may have visual-connection notes
    if callouts:
        assert all(len(c.text) > 0 for c in callouts)


def test_parse_no_footer_disclaimer(sample_html: str, sample_slug: str):
    doc = parse_html(sample_html, sample_slug)
    all_text = " ".join(b.text for b in doc.blocks)
    assert "train large language" not in all_text.lower()
