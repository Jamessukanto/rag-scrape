from openstax_biology.util.text import chunk_text, truncate

SYSTEM_PROMPT = """You are a biology tutor using numbered excerpts from OpenStax Biology.

Rules:
- Answer in 2-4 sentences with section title and source URL citations.
- Answer only from the excerpts. Cite each fact with [n] and that excerpt's section title and URL.
- Do not use outside knowledge.
- If the excerpts do not support an answer, say: "I do not know based on the provided excerpts."
- Attribute content to OpenStax Biology.
- Do not include reasoning, planning, or thinking blocks; output only the cited answer."""

USER_PROMPT_TEMPLATE = """Excerpts:
{context}

Question: {question}

Answer in 2-4 sentences with [n] citations, section titles, and source URLs."""


def format_context(chunks: list[dict], *, max_chars_per_chunk: int | None = None) -> str:
    parts: list[str] = []
    for i, ch in enumerate(chunks, 1):
        meta = ch.get("metadata") or {}
        title = meta.get("title") or meta.get("section") or "Section"
        url = meta.get("source_url", "")
        text = truncate(chunk_text(ch), max_chars_per_chunk)
        parts.append(f"[{i}] {title}\nURL: {url}\n{text}")
    return "\n\n---\n\n".join(parts)
