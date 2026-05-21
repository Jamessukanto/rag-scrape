import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import httpx

from openstax_biology.config import Settings
from openstax_biology.ingest.fetch import cache_path, fetch_page


def test_fetch_page_uses_cache():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=Path(tmp))
        slug = "test-slug"
        path = cache_path(slug, settings)
        path.parent.mkdir(parents=True)
        path.write_text("<html>cached</html>", encoding="utf-8")

        client = MagicMock()
        result = fetch_page(slug, client, settings)
        assert result == path
        client.get.assert_not_called()


def test_fetch_page_downloads_when_missing():
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=Path(tmp))
        slug = "new-slug"
        client = MagicMock()
        request = httpx.Request("GET", "https://openstax.org/books/biology/pages/new-slug")
        client.get.return_value = httpx.Response(200, text="<html>fresh</html>", request=request)

        path = fetch_page(slug, client, settings)
        assert path.exists()
        assert "fresh" in path.read_text(encoding="utf-8")
