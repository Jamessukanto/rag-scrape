from __future__ import annotations

from openstax_biology.eval.dataset import EvalCase


def sample_cases_half_stride(cases: list[EvalCase]) -> list[EvalCase]:
    """Deterministic half sample: every other case (even indices)."""
    if len(cases) <= 1:
        return cases
    sampled = cases[::2]
    if not sampled:
        return cases[:1]
    return sampled
