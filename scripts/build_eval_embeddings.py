#!/usr/bin/env python3
"""Precompute Jina query embeddings for eval/gold.jsonl questions."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.eval.dataset import load_gold, save_gold, validate_gold


def main() -> None:
    cases = load_gold()
    errors = validate_gold(cases, require_embeddings=False)
    if errors:
        print("Validation errors:", *errors, sep="\n")
        sys.exit(1)

    embedder = JinaEmbedder()
    try:
        for case in cases:
            if case.query_embedding:
                print(f"skip {case.id} (already embedded)")
                continue
            print(f"embedding {case.id}...")
            case.query_embedding = embedder.embed_query(case.question)
    finally:
        embedder.close()

    save_gold(cases)
    print(f"Updated {len(cases)} cases with query_embedding")


if __name__ == "__main__":
    main()
