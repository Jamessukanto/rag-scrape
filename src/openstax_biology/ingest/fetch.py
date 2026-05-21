import time
from pathlib import Path

import httpx

from openstax_biology.config import Settings, get_settings


def page_url(slug: str, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    return f"{settings.base_url}{slug}"


def cache_path(slug: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.raw_dir / f"{slug}.html"


def fetch_page(
    slug: str,
    client: httpx.Client,
    settings: Settings | None = None,
    force: bool = False,
) -> Path:
    settings = settings or get_settings()
    path = cache_path(slug, settings)
    if path.exists() and not force:
        return path

    settings.raw_dir.mkdir(parents=True, exist_ok=True)
    url = page_url(slug, settings)
    resp = client.get(url)
    resp.raise_for_status()
    path.write_text(resp.text, encoding="utf-8")
    return path


def fetch_all(
    slugs: list[str],
    client: httpx.Client,
    settings: Settings | None = None,
    force: bool = False,
) -> list[Path]:
    settings = settings or get_settings()
    paths: list[Path] = []
    for slug in slugs:
        paths.append(fetch_page(slug, client, settings, force=force))
        time.sleep(settings.rate_limit_seconds)
    return paths
