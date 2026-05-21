from openstax_biology.rag.answer_parse import extract_user_answer


def test_extract_user_answer_strips_redacted_thinking():
    raw = (
        "<think>\nPlan: check section 1.\n</think>\n\n"
        "The four tissues are epithelial, connective, muscle, and nervous."
    )
    assert extract_user_answer(raw) == (
        "The four tissues are epithelial, connective, muscle, and nervous."
    )


def test_extract_user_answer_plain_text_unchanged():
    text = "Homeostasis maintains dynamic equilibrium."
    assert extract_user_answer(text) == text


def test_extract_user_answer_empty():
    assert extract_user_answer("") == ""
