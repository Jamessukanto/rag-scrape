"""Shared text helpers for RAG prompts and eval."""

from __future__ import annotations

from typing import Any


def truncate(text: str, max_chars: int | None) -> str:
    if max_chars is None or max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def chunk_text(hit: dict[str, Any]) -> str:
    return hit.get("text") or hit.get("document") or ""
