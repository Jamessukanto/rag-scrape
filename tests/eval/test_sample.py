from openstax_biology.eval.dataset import EvalCase
from openstax_biology.eval.sample import sample_cases_half_stride


def _case(n: int) -> EvalCase:
    return EvalCase(
        id=f"c{n}",
        question=f"q{n}",
        relevant_chunk_ids=[f"biology:x:{n}"],
    )


def test_sample_cases_half_stride_takes_every_other():
    cases = [_case(i) for i in range(6)]
    sampled = sample_cases_half_stride(cases)
    assert [c.id for c in sampled] == ["c0", "c2", "c4"]
