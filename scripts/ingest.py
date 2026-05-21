#!/usr/bin/env python3
"""Discover, fetch, parse, and chunk OpenStax Biology pages."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.config import get_settings
from openstax_biology.ingest.pipeline import run_ingest_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest OpenStax Biology pages")
    parser.add_argument(
        "--discover-only",
        action="store_true",
        help="Only discover URLs and write manifest",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Full pipeline: discover, fetch, parse, chunk",
    )
    parser.add_argument("--force", action="store_true", help="Re-fetch cached HTML")
    args = parser.parse_args()

    settings = get_settings()
    discover_only = args.discover_only or not args.full
    if args.full:
        discover_only = False

    slugs, pages = run_ingest_pipeline(
        discover_only=discover_only,
        settings=settings,
        force_fetch=args.force,
    )
    print(f"Discovered {len(slugs)} pages (chapters in {settings.manifest_path})")
    if not discover_only:
        print(f"Pages: {len(pages)} → {settings.pages_path}")
        print(f"Chunks → {settings.chunks_path}")


if __name__ == "__main__":
    main()
