from pathlib import Path
from unittest.mock import MagicMock

import pytest

from openstax_biology.config import Settings

FIXTURES_DIR = Path(__file__).parent / "fixtures"
PAGE_FIXTURE = FIXTURES_DIR / "pages" / "1-1-the-science-of-biology.html"


@pytest.fixture
def sample_html() -> str:
    return PAGE_FIXTURE.read_text(encoding="utf-8")


@pytest.fixture
def sample_slug() -> str:
    return "1-1-the-science-of-biology"


@pytest.fixture
def agent_settings() -> Settings:
    return Settings(
        groq_api_key="test",
        chat_model="llama-3.3-70b-versatile",
        use_rerank=True,
    )


@pytest.fixture
def mock_retriever_ranked():
    def _factory(hits: list[dict]) -> MagicMock:
        retriever = MagicMock()
        retriever.retrieve_ranked.return_value = hits
        return retriever

    return _factory


@pytest.fixture
def mock_groq_client():
    def _factory(content: str = "answer", *, side_effect=None) -> MagicMock:
        mock_client = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = content
        if side_effect is not None:
            mock_client.chat.completions.create.side_effect = side_effect
        else:
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[mock_choice]
            )
        return mock_client

    return _factory
