import re
from pathlib import Path

from openstax_biology.models.block import Block, BlockType
from openstax_biology.models.chunk import Chunk, ChunkType
from openstax_biology.models.page import PageDocument

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    parts = SENTENCE_SPLIT.split(text.strip())
    return [p.strip() for p in parts if p.strip()]


def _chunk_type_for_block(block: Block) -> ChunkType:
    mapping = {
        BlockType.FIGURE: ChunkType.FIGURE,
        BlockType.TABLE: ChunkType.TABLE,
        BlockType.CALLOUT: ChunkType.CALLOUT,
    }
    return mapping.get(block.block_type, ChunkType.TEXT)


class Chunker:
    def __init__(self, book_id: str = "biology", max_chars: int = 1800) -> None:
        self.book_id = book_id
        self.max_chars = max_chars

    def _make_chunk_id(self, slug: str, seq: int) -> str:
        return f"{self.book_id}:{slug}:{seq}"

    def _base_metadata(self, page: PageDocument, seq: int) -> dict:
        return {
            "book_id": self.book_id,
            "slug": page.slug,
            "title": page.title,
            "chapter": page.chapter,
            "section": page.section,
            "unit": page.unit,
            "source_url": page.source_url,
            "seq": seq,
        }

    def chunk_page(self, page: PageDocument, start_seq: int = 0) -> list[Chunk]:
        chunks: list[Chunk] = []
        seq = start_seq
        current_section: str | None = page.section
        text_buffer: list[str] = []

        def flush_text() -> None:
            nonlocal seq, text_buffer
            if not text_buffer:
                return
            combined = "\n\n".join(text_buffer)
            if len(combined) <= self.max_chars:
                meta = self._base_metadata(page, seq)
                meta["section"] = current_section
                chunks.append(
                    Chunk(
                        id=self._make_chunk_id(page.slug, seq),
                        chunk_type=ChunkType.TEXT,
                        text=combined,
                        metadata=meta,
                    )
                )
                seq += 1
                text_buffer = []
                return

            sentences = _split_sentences(combined)
            part: list[str] = []
            part_len = 0
            for sentence in sentences:
                add_len = len(sentence) + (2 if part else 0)
                if part and part_len + add_len > self.max_chars:
                    meta = self._base_metadata(page, seq)
                    meta["section"] = current_section
                    chunks.append(
                        Chunk(
                            id=self._make_chunk_id(page.slug, seq),
                            chunk_type=ChunkType.TEXT,
                            text="\n\n".join(part),
                            metadata=meta,
                        )
                    )
                    seq += 1
                    part = [sentence]
                    part_len = len(sentence)
                else:
                    part.append(sentence)
                    part_len += add_len
            if part:
                meta = self._base_metadata(page, seq)
                meta["section"] = current_section
                chunks.append(
                    Chunk(
                        id=self._make_chunk_id(page.slug, seq),
                        chunk_type=ChunkType.TEXT,
                        text="\n\n".join(part),
                        metadata=meta,
                    )
                )
                seq += 1
            text_buffer = []

        for block in page.blocks:
            if block.block_type == BlockType.HEADING:
                flush_text()
                if block.heading_level and block.heading_level >= 2:
                    current_section = block.text
                continue

            if block.block_type == BlockType.PARAGRAPH:
                candidate = block.text
                if text_buffer:
                    buf_len = sum(len(t) for t in text_buffer)
                    sep = 2 * (len(text_buffer) - 1) if text_buffer else 0
                    combined_len = buf_len + sep + 2 + len(candidate)
                    if combined_len > self.max_chars:
                        flush_text()
                text_buffer.append(candidate)
                continue

            flush_text()
            ctype = _chunk_type_for_block(block)
            meta = self._base_metadata(page, seq)
            meta["section"] = current_section
            chunks.append(
                Chunk(
                    id=self._make_chunk_id(page.slug, seq),
                    chunk_type=ctype,
                    text=block.text,
                    image_url=block.image_url,
                    metadata=meta,
                )
            )
            seq += 1

        flush_text()
        return chunks

    def chunk_pages(
        self,
        pages: list[PageDocument],
        manifest_order: list[str] | None = None,
    ) -> list[Chunk]:
        order_map = {slug: i for i, slug in enumerate(manifest_order or [])}
        sorted_pages = sorted(
            pages,
            key=lambda p: order_map.get(p.slug, 9999),
        )

        all_chunks: list[Chunk] = []
        global_seq = 0
        for page in sorted_pages:
            page_chunks = self.chunk_page(page, start_seq=0)
            for local_seq, ch in enumerate(page_chunks):
                ch.id = self._make_chunk_id(page.slug, local_seq)
                ch.metadata["seq"] = global_seq
                ch.metadata["page_seq"] = local_seq
                all_chunks.append(ch)
                global_seq += 1

        for i, ch in enumerate(all_chunks):
            ch.metadata["prev_id"] = all_chunks[i - 1].id if i > 0 else None
            ch.metadata["next_id"] = all_chunks[i + 1].id if i < len(all_chunks) - 1 else None

        return all_chunks


def write_chunks_jsonl(chunks: list[Chunk], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(chunk.model_dump_json() + "\n")


def load_chunks_jsonl(path: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(Chunk.model_validate_json(line))
    return chunks
