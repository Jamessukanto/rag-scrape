#!/usr/bin/env python3
"""Embed chunks.jsonl and store vectors in ChromaDB."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.chunking.chunker import load_chunks_jsonl
from openstax_biology.config import get_settings
from openstax_biology.embeddings.chroma_store import ChromaStore
from openstax_biology.embeddings.jina import JinaEmbedder
from openstax_biology.embeddings.pipeline import embed_and_upsert


def main() -> None:
    parser = argparse.ArgumentParser(description="Embed chunks into ChromaDB")
    parser.add_argument(
        "--chunks",
        type=Path,
        default=None,
        help="Path to chunks.jsonl (default: data/processed/chunks.jsonl)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete and recreate the Chroma collection before upserting",
    )
    args = parser.parse_args()

    settings = get_settings()
    chunks_path = args.chunks or settings.chunks_path
    if not chunks_path.exists():
        print(f"Chunks file not found: {chunks_path}. Run ingest first.")
        sys.exit(1)

    chunks = load_chunks_jsonl(chunks_path)
    if not chunks:
        print("No chunks to embed.")
        sys.exit(1)

    embedder = JinaEmbedder(settings=settings)
    store = ChromaStore(settings=settings)

    try:
        if args.reset:
            print(f"Reset collection {settings.collection_name}")

        count = embed_and_upsert(
            chunks,
            store=store,
            embedder=embedder,
            reset=args.reset,
        )
        print(f"Embedded and stored {count} records in {settings.chroma_dir}")
    finally:
        embedder.close()


if __name__ == "__main__":
    main()
