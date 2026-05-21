"""Shared RAG defaults for chat and offline eval (keep in sync with EvalProfile)."""

from openstax_biology.eval.profile import DEFAULT_PROFILE

# Single product budget: prompt and Ragas use the same chunk texts.
ANSWER_CONTEXT_K = DEFAULT_PROFILE.answer_top_k
MAX_CONTEXT_CHARS = DEFAULT_PROFILE.max_context_chars
RAGAS_MAX_CONTEXTS = DEFAULT_PROFILE.ragas_max_contexts
RAGAS_MAX_CONTEXT_CHARS = DEFAULT_PROFILE.ragas_max_context_chars
