from dataclasses import dataclass


@dataclass(frozen=True)
class EvalProfile:
    name: str
    use_rerank: bool
    retrieve_top_k: int
    eval_k: int
    answer_top_k: int = 3  # chunks passed to LLM and Ragas (after rerank)
    max_context_chars: int = 600
    answer_max_tokens: int = 256
    ragas_max_contexts: int = 3
    ragas_max_context_chars: int = 600
    ragas_max_answer_chars: int = 512
    ragas_answer_relevancy_strictness: int = 1


DEFAULT_PROFILE = EvalProfile(
    name="default",
    use_rerank=True,
    retrieve_top_k=10,
    eval_k=5,
    answer_top_k=3,
    max_context_chars=600,
    answer_max_tokens=384,
    ragas_max_contexts=3,
    ragas_max_context_chars=600,
    ragas_max_answer_chars=512,
    ragas_answer_relevancy_strictness=1,
)
