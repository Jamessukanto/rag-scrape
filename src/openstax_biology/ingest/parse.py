from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag

from openstax_biology.config import Settings, get_settings
from openstax_biology.ingest.clean import (
    clean_soup,
    extract_text,
    normalize_typography,
    normalize_whitespace,
)
from openstax_biology.models.block import Block, BlockType
from openstax_biology.models.page import PageDocument

OPENSTAX_ORIGIN = "https://openstax.org"


def _chapter_from_slug(slug: str) -> str | None:
    if slug == "preface":
        return "preface"
    if slug == "index":
        return "index"
    parts = slug.split("-")
    if parts and parts[0].isdigit():
        return parts[0]
    return None


def _abs_url(src: str | None) -> str | None:
    if not src:
        return None
    if src.startswith("http"):
        return src
    return urljoin(OPENSTAX_ORIGIN, src)


def _find_page_root(soup: BeautifulSoup) -> Tag | None:
    page = soup.select_one('[data-type="page"]')
    if page:
        return page
    main = soup.select_one("#main-content")
    if main:
        return main
    return soup.body


def _parse_figure(div: Tag, order: int) -> Block:
    caption_el = div.select_one(".os-caption")
    number_el = div.select_one(".os-number")
    figure_num = number_el.get_text(strip=True) if number_el else None
    caption = extract_text(caption_el) if caption_el else ""
    img = div.select_one("img")
    alt = img.get("alt", "") if img else ""
    src = None
    if img:
        src = img.get("data-original-src") or img.get("src")
    label = f"Figure {figure_num}" if figure_num else "Figure"
    text = f"{label}: {caption}".strip(": ")
    if alt and alt not in text:
        text = f"{text} {alt}".strip()
    return Block(
        block_type=BlockType.FIGURE,
        text=normalize_whitespace(normalize_typography(text)),
        image_url=_abs_url(src),
        figure_number=figure_num,
        order=order,
    )


def _parse_callout(note: Tag, order: int) -> Block:
    title_el = note.select_one('[data-type="title"], .os-title')
    title = extract_text(title_el) if title_el else ""
    body_el = note.select_one(".os-note-body") or note
    body = extract_text(body_el)
    text = f"{title}: {body}".strip(": ") if title else body
    return Block(
        block_type=BlockType.CALLOUT,
        text=text,
        callout_title=title or None,
        order=order,
    )


def _parse_table(table: Tag, order: int) -> Block:
    return Block(
        block_type=BlockType.TABLE,
        text=extract_text(table),
        table_html=str(table),
        order=order,
    )


def _walk_elements(container: Tag, blocks: list[Block], order: int) -> int:
    for child in container.children:
        if isinstance(child, NavigableString):
            continue
        if not isinstance(child, Tag):
            continue

        if child.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(child.name[1])
            blocks.append(
                Block(
                    block_type=BlockType.HEADING,
                    text=extract_text(child),
                    heading_level=level,
                    order=order,
                )
            )
            order += 1
            continue

        if child.name == "p":
            text = extract_text(child)
            if text:
                blocks.append(
                    Block(block_type=BlockType.PARAGRAPH, text=text, order=order)
                )
                order += 1
            continue

        classes = child.get("class") or []
        if "os-figure" in classes or child.select_one(".os-figure"):
            fig = child if "os-figure" in classes else child.select_one(".os-figure")
            if fig:
                blocks.append(_parse_figure(fig, order))
                order += 1
            continue

        if child.get("data-type") == "note":
            blocks.append(_parse_callout(child, order))
            order += 1
            continue

        if child.name == "table":
            blocks.append(_parse_table(child, order))
            order += 1
            continue

        if child.name in ("div", "section", "article", "header"):
            order = _walk_elements(child, blocks, order)

    return order


def parse_html(
    html: str,
    slug: str,
    settings: Settings | None = None,
) -> PageDocument:
    settings = settings or get_settings()
    soup = BeautifulSoup(html, "lxml")
    clean_soup(soup)
    root = _find_page_root(soup)
    if root is None:
        root = soup

    title_el = root.select_one("h1") or soup.select_one("h1")
    title = extract_text(title_el) if title_el else slug.replace("-", " ").title()

    section_el = root.select_one("h2 .os-text, h2")
    section = extract_text(section_el) if section_el else None

    blocks: list[Block] = []
    _walk_elements(root, blocks, 0)

    source_url = f"{settings.base_url}{slug}"
    return PageDocument(
        slug=slug,
        title=title,
        chapter=_chapter_from_slug(slug),
        section=section,
        source_url=source_url,
        blocks=blocks,
    )


def parse_html_file(
    path: Path,
    slug: str | None = None,
    settings: Settings | None = None,
) -> PageDocument:
    slug = slug or path.stem
    html = path.read_text(encoding="utf-8")
    return parse_html(html, slug, settings)
