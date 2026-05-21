from openstax_biology.eval.dataset import load_gold, validate_gold
from openstax_biology.paths import EVAL_GOLD


def test_gold_schema_valid():
    errors = validate_gold(gold_path=EVAL_GOLD)
    assert errors == [], errors


def test_gold_has_coverage():
    cases = load_gold(EVAL_GOLD)
    assert len(cases) >= 40
    chapters = {c.chapter for c in cases if c.chapter}
    assert len(chapters) >= 10
    negatives = [c for c in cases if c.is_negative]
    assert len(negatives) >= 3


def test_gold_query_types():
    cases = load_gold(EVAL_GOLD)
    types = {c.query_type for c in cases}
    assert "factual" in types
    assert "negative" in types
