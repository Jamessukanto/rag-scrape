import re

from bs4 import BeautifulSoup, Comment, Tag

CHROME_SELECTORS = [
    "nav",
    "footer",
    ".navbar-bar-wrapper",
    ".PrevNextBar__BarWrapper-sc-13m2i12-5",
    ".hidden-but-accessible",
    "[data-analytics-region='openstax-navbar']",
]

FOOTER_PHRASES = (
    "order a print copy",
    "must not be used to train",
    "large language model",
    "llm providers",
)


def _remove_chrome(soup: BeautifulSoup) -> None:
    for selector in CHROME_SELECTORS:
        for el in soup.select(selector):
            el.decompose()

    for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
        comment.extract()


def _text_has_footer_phrase(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in FOOTER_PHRASES)


def clean_soup(soup: BeautifulSoup) -> BeautifulSoup:
    """Remove navigation, footer, and disclaimer chrome from parsed HTML."""
    _remove_chrome(soup)

    for tag in soup.find_all(["script", "style", "noscript", "iframe"]):
        tag.decompose()

    for el in list(soup.find_all(string=True)):
        if isinstance(el, str) and _text_has_footer_phrase(el):
            parent = el.parent
            if parent and isinstance(parent, Tag):
                parent.decompose()

    return soup


# Common publishing / HTML typography → ASCII for clean RAG text
_TYPO_TRANSLATE = str.maketrans(
    {
        "\u2019": "'",  # RIGHT SINGLE QUOTATION MARK → apostrophe
        "\u2018": "'",  # LEFT SINGLE QUOTATION MARK
        "\u201c": '"',  # LEFT DOUBLE QUOTATION MARK
        "\u201d": '"',  # RIGHT DOUBLE QUOTATION MARK
        "\u2013": "-",  # EN DASH
        "\u2014": "-",  # EM DASH
        "\u2212": "-",  # MINUS SIGN
        "\u00a0": " ",  # NO-BREAK SPACE
        "\u202f": " ",  # NARROW NO-BREAK SPACE
        "\u2009": " ",  # THIN SPACE
        "\u2026": "...",  # HORIZONTAL ELLIPSIS
        "\ufeff": None,  # BOM (delete)
    }
)


def normalize_typography(text: str) -> str:
    """Replace curly quotes, dashes, and odd spaces from web typography with ASCII."""
    return text.translate(_TYPO_TRANSLATE)


def normalize_whitespace(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_text(element: Tag) -> str:
    text = element.get_text(separator=" ", strip=True)
    text = normalize_typography(text)
    text = normalize_whitespace(text)
    return text
