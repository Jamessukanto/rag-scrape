#!/usr/bin/env python3
"""Run offline RAG evaluation (default profile, precomputed query embeddings)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.config import Settings
from openstax_biology.eval.profile import DEFAULT_PROFILE
from openstax_biology.eval.runner import run_eval
from openstax_biology.paths import EVAL_CHROMA


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline RAG eval")
    parser.add_argument("--profile", default="default", choices=["default"])
    parser.add_argument(
        "--retrieval-only",
        action="store_true",
        help="Retrieval IR metrics only (no Groq/Ragas; uses precomputed query embeddings)",
    )
    parser.add_argument("--max-cases", type=int, default=None)
    parser.add_argument(
        "--release",
        action="store_true",
        help="Release eval: half gold sample (every other case), answer cache enabled",
    )
    parser.add_argument("--chroma-dir", type=Path, default=EVAL_CHROMA)
    args = parser.parse_args()

    mode = "retrieval" if args.retrieval_only else "full"

    if args.profile != "default":
        print("Only 'default' profile supported", file=sys.stderr)
        sys.exit(1)

    settings = Settings(
        chroma_dir=args.chroma_dir,
        use_rerank=DEFAULT_PROFILE.use_rerank,
    )

    if mode == "full" and not settings.chat_api_key:
        print("Error: GROQ_API_KEY required for full eval", file=sys.stderr)
        sys.exit(1)
    if mode == "full" and not settings.jina_api_key:
        print(
            "Error: JINA_API_KEY required for full eval (Ragas answer_relevancy embeddings)",
            file=sys.stderr,
        )
        sys.exit(1)

    if not args.chroma_dir.exists():
        print(
            f"Error: eval Chroma not found at {args.chroma_dir}.\n"
            "Run: make eval-bootstrap",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        result = run_eval(
            settings=settings,
            profile=DEFAULT_PROFILE,
            mode=mode,
            max_cases=args.max_cases,
            sample_half=args.release,
        )
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    print(json.dumps({k: v for k, v in result.items() if k != "per_case"}, indent=2))


if __name__ == "__main__":
    main()
