"""Normalize model output to the user-facing answer string."""

from __future__ import annotations

import re

# Qwen3 / Groq reasoning blocks (eval cache used ...)
_THINKING_BLOCK_RE = re.compile(
    r"<(?:think|redacted_thinking)>.*?</(?:think|redacted_thinking)>\s*",
    re.DOTALL | re.IGNORECASE,
)


def extract_user_answer(raw: str) -> str:
    """Return the cited answer only; drop chain-of-thought wrappers if present."""
    if not raw:
        return ""
    text = _THINKING_BLOCK_RE.sub("", raw).strip()
    return text or raw.strip()
