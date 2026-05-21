from pathlib import Path

import httpx

from openstax_biology.chunking.chunker import Chunker, write_chunks_jsonl
from openstax_biology.config import Settings, get_settings
from openstax_biology.ingest.discover import discover_urls, load_manifest_chapters, save_manifest
from openstax_biology.ingest.fetch import fetch_all
from openstax_biology.ingest.parse import parse_html_file
from openstax_biology.models.page import PageDocument


def write_pages_jsonl(pages: list[PageDocument], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for page in pages:
            f.write(page.model_dump_json() + "\n")


def run_ingest_pipeline(
    discover_only: bool = False,
    settings: Settings | None = None,
    force_fetch: bool = False,
) -> tuple[list[str], list[PageDocument]]:
    settings = settings or get_settings()
    chapters = load_manifest_chapters(settings=settings)

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        slugs = discover_urls(client=client, settings=settings, chapters=chapters)
    save_manifest(settings=settings, chapters=chapters)

    if discover_only:
        return slugs, []

    pages: list[PageDocument] = []
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        fetch_all(slugs, client, settings, force=force_fetch)
        for slug in slugs:
            raw_path = settings.raw_dir / f"{slug}.html"
            if raw_path.exists():
                pages.append(parse_html_file(raw_path, slug=slug, settings=settings))

    write_pages_jsonl(pages, settings.pages_path)

    chunker = Chunker(book_id=settings.book_id, max_chars=settings.max_chunk_chars)
    chunks = chunker.chunk_pages(pages, manifest_order=slugs)
    write_chunks_jsonl(chunks, settings.chunks_path)

    return slugs, pages
