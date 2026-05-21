from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from openstax_biology.paths import DEFAULT_CACHE_PATH


class CachedAnswer(TypedDict):
    id: str
    answer: str
    contexts: list[str]


def load_answer_cache(path: Path | None = None) -> dict[str, CachedAnswer]:
    cache_path = path or DEFAULT_CACHE_PATH
    if not cache_path.exists():
        return {}
    out: dict[str, CachedAnswer] = {}
    with cache_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            case_id = row["id"]
            out[case_id] = {
                "id": case_id,
                "answer": row["answer"],
                "contexts": row["contexts"],
            }
    return out


def append_answer_cache(
    entry: CachedAnswer,
    path: Path | None = None,
) -> None:
    cache_path = path or DEFAULT_CACHE_PATH
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
