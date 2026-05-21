from openstax_biology.rag.prompts import format_context


def test_format_context_truncates_chunk_text():
    chunks = [
        {
            "text": "x" * 100,
            "metadata": {"title": "T", "source_url": "https://example.com"},
        }
    ]
    out = format_context(chunks, max_chars_per_chunk=20)
    assert "..." in out
    assert len(out) < 100
