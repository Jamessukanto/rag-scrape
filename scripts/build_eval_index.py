#!/usr/bin/env python3
"""Embed eval fixture chunks into eval/chroma."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.config import Settings
from openstax_biology.eval.index import build_eval_index
from openstax_biology.paths import EVAL_CHROMA


def main() -> None:
    parser = argparse.ArgumentParser(description="Build eval Chroma index from fixture")
    parser.add_argument("--no-reset", action="store_true", help="Upsert without reset")
    args = parser.parse_args()

    settings = Settings(chroma_dir=EVAL_CHROMA)
    if not settings.jina_api_key:
        print("Error: JINA_API_KEY required", file=sys.stderr)
        sys.exit(1)

    n = build_eval_index(settings, reset=not args.no_reset)
    print(f"Indexed {n} chunks into {EVAL_CHROMA}")


if __name__ == "__main__":
    main()
