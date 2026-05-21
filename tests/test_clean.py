from bs4 import BeautifulSoup

from openstax_biology.ingest.clean import clean_soup, normalize_typography, normalize_whitespace


def test_normalize_whitespace():
    assert normalize_whitespace("hello   world\n\nfoo") == "hello world foo"


def test_normalize_typography_curly_quotes():
    # U+2019 (RIGHT SINGLE QUOTATION MARK) → ASCII apostrophe
    assert normalize_typography("it\u2019s") == "it's"
    assert normalize_typography("\u201ccool\u201d") == '"cool"'
    assert normalize_typography("a\u2013b\u2014c") == "a-b-c"
    assert "\u00a0" not in normalize_typography("foo\u00a0bar")


def test_clean_removes_nav_and_footer_phrases():
    html = """
    <html><body>
    <nav>Skip to Contents</nav>
    <div data-type="page"><p>Real content about biology.</p></div>
    <footer>This content must not be used to train large language models.</footer>
    </body></html>
    """
    soup = BeautifulSoup(html, "lxml")
    clean_soup(soup)
    text = soup.get_text()
    assert "Real content" in text
    assert "train large language" not in text.lower()
    assert "Skip to Contents" not in text
