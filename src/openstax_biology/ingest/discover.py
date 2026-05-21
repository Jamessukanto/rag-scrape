import json
import re
from pathlib import Path

import httpx

from openstax_biology.config import Settings, get_settings

PAGE_PATH_PATTERN = re.compile(r"/books/biology/pages/([a-z0-9][a-z0-9-]*)")
SLUG_JSON_PATTERN = re.compile(r'"slug"\s*:\s*"([a-z0-9][a-z0-9-]*)')

# Chapters to ingest in full (introduction + numbered sections only).
INCLUDED_CHAPTERS: tuple[int, ...] = (27, 29, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43)

# End-of-chapter study pages (present in page JSON, not in href nav).
EXCLUDED_PAGE_SUFFIXES: frozenset[str] = frozenset(
    {
        "key-terms",
        "chapter-summary",
        "visual-connection-questions",
        "review-questions",
        "critical-thinking-questions",
    }
)


def chapter_from_slug(slug: str) -> int | None:
    if slug in ("preface", "index"):
        return None
    parts = slug.split("-")
    if parts and parts[0].isdigit():
        return int(parts[0])
    return None


def is_content_slug(slug: str) -> bool:
    """True for {chapter}-introduction and {chapter}-{N}-… section pages."""
    chapter = chapter_from_slug(slug)
    if chapter is None:
        return False
    if slug == f"{chapter}-introduction":
        return True
    parts = slug.split("-")
    if len(parts) < 3 or parts[0] != str(chapter) or not parts[1].isdigit():
        return False
    suffix = "-".join(parts[2:])
    return suffix not in EXCLUDED_PAGE_SUFFIXES


def seed_slugs(chapters: tuple[int, ...] | None = None) -> list[str]:
    """Chapter introduction pages used as crawl seeds."""
    chapters = chapters or INCLUDED_CHAPTERS
    return [f"{n}-introduction" for n in sorted(chapters)]


def extract_slugs_from_html(html: str) -> set[str]:
    """OpenStax embeds the TOC in JSON; hrefs alone miss section pages."""
    found = set(PAGE_PATH_PATTERN.findall(html))
    found.update(SLUG_JSON_PATTERN.findall(html))
    return found


def filter_slugs_for_chapters(slugs: list[str], chapters: set[int]) -> list[str]:
    """Keep content pages for configured chapters."""
    return [
        s
        for s in slugs
        if (ch := chapter_from_slug(s)) is not None and ch in chapters and is_content_slug(s)
    ]


def sort_slugs(slugs: list[str]) -> list[str]:
    """Stable order: chapter number, then introduction before numbered sections."""

    def sort_key(slug: str) -> tuple:
        parts = slug.split("-")
        if not parts or not parts[0].isdigit():
            return (999, 999, slug)
        chapter = int(parts[0])
        if slug.endswith("-introduction"):
            return (chapter, 0, slug)
        section = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 999
        return (chapter, section, slug)

    return sorted(set(slugs), key=sort_key)


def discover_urls(
    client: httpx.Client | None = None,
    settings: Settings | None = None,
    chapters: tuple[int, ...] | None = None,
) -> list[str]:
    """Crawl chapter introductions; collect numbered sections from embedded JSON."""
    settings = settings or get_settings()
    chapters = chapters or INCLUDED_CHAPTERS
    chapter_set = set(chapters)
    own_client = client is None
    if own_client:
        client = httpx.Client(timeout=30.0, follow_redirects=True)

    assert client is not None
    slugs: set[str] = set(seed_slugs(chapters))

    for slug in list(slugs):
        url = f"{settings.base_url}{slug}"
        try:
            resp = client.get(url)
            resp.raise_for_status()
            slugs |= extract_slugs_from_html(resp.text)
        except httpx.HTTPError:
            continue

    filtered = filter_slugs_for_chapters(list(slugs), chapter_set)
    return sort_slugs(filtered)


def save_manifest(
    path: Path | None = None,
    settings: Settings | None = None,
    chapters: tuple[int, ...] | None = None,
) -> Path:
    settings = settings or get_settings()
    path = path or settings.manifest_path
    path.parent.mkdir(parents=True, exist_ok=True)
    chapters = chapters or INCLUDED_CHAPTERS
    payload = {
        "book_id": settings.book_id,
        "chapters": list(chapters),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def load_manifest_chapters(
    path: Path | None = None, settings: Settings | None = None
) -> tuple[int, ...]:
    settings = settings or get_settings()
    path = path or settings.manifest_path
    if not path.exists():
        return INCLUDED_CHAPTERS
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = data.get("chapters")
    if raw:
        return tuple(int(c) for c in raw)
    return INCLUDED_CHAPTERS
