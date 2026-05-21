from openstax_biology.ingest.discover import (
    EXCLUDED_PAGE_SUFFIXES,
    INCLUDED_CHAPTERS,
    chapter_from_slug,
    extract_slugs_from_html,
    filter_slugs_for_chapters,
    is_content_slug,
    seed_slugs,
    sort_slugs,
)


def test_included_chapters():
    assert INCLUDED_CHAPTERS == (27, 29, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43)


def test_chapter_from_slug():
    assert chapter_from_slug("27-introduction") == 27
    assert chapter_from_slug("27-1-animal-form-and-function") == 27
    assert chapter_from_slug("preface") is None
    assert chapter_from_slug("index") is None


def test_is_content_slug():
    assert is_content_slug("27-introduction")
    assert is_content_slug("27-1-features-of-the-animal-kingdom")
    assert not is_content_slug("27-key-terms")
    assert not is_content_slug("27-chapter-summary")
    assert not is_content_slug("27-review-questions")
    assert not is_content_slug("27-critical-thinking-questions")
    assert not is_content_slug("27-visual-connection-questions")
    assert not is_content_slug("27-introduction-to-animal-diversity")
    assert not is_content_slug("27-199d6fe81970")


def test_seed_slugs_only_included_chapters():
    seeds = seed_slugs()
    assert seeds == [f"{n}-introduction" for n in sorted(INCLUDED_CHAPTERS)]
    assert "1-introduction" not in seeds
    assert "preface" not in seeds


def test_extract_slugs_from_html_href_and_json():
    html = """
    <a href="/books/biology/pages/1-1-the-science-of-biology">Sec</a>
    {"slug":"27-2-features-used-to-classify-animals"}
    {"slug":"27-key-terms"}
    """
    slugs = extract_slugs_from_html(html)
    assert "1-1-the-science-of-biology" in slugs
    assert "27-2-features-used-to-classify-animals" in slugs
    assert "27-key-terms" in slugs


def test_filter_slugs_for_chapters():
    slugs = [
        "27-introduction",
        "27-1-animal-form-and-function",
        "27-key-terms",
        "28-introduction",
        "29-1-evolution-and-the-origin-of-species",
        "preface",
    ]
    kept = filter_slugs_for_chapters(slugs, {27, 29})
    assert kept == [
        "27-introduction",
        "27-1-animal-form-and-function",
        "29-1-evolution-and-the-origin-of-species",
    ]


def test_excluded_suffixes_cover_study_pages():
    for suffix in EXCLUDED_PAGE_SUFFIXES:
        assert not is_content_slug(f"27-{suffix}")


def test_sort_slugs_chapter_order():
    slugs = [
        "29-2-evolution-of-populations",
        "27-introduction",
        "27-1-animal-form-and-function",
        "29-introduction",
    ]
    ordered = sort_slugs(slugs)
    assert ordered.index("27-introduction") < ordered.index("27-1-animal-form-and-function")
    assert ordered.index("29-introduction") < ordered.index("29-2-evolution-of-populations")
    assert ordered.index("27-1-animal-form-and-function") < ordered.index("29-introduction")
