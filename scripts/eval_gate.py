#!/usr/bin/env python3
"""Compare eval results JSON against baseline regression gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.eval.gates import GateMode, check_gates
from openstax_biology.paths import (
    DEFAULT_BASELINE,
    DEFAULT_RESULTS_FULL,
    DEFAULT_RESULTS_RETRIEVAL,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Eval regression gate checker")
    parser.add_argument("--results", type=Path, default=None)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument(
        "--mode",
        choices=["retrieval", "full"],
        default=None,
        help="Gate set to apply (default: infer from results.mode or use full)",
    )
    args = parser.parse_args()

    results_path = args.results
    if results_path is None:
        mode_hint: GateMode | None = args.mode
        results_path = (
            DEFAULT_RESULTS_RETRIEVAL if mode_hint == "retrieval" else DEFAULT_RESULTS_FULL
        )

    if not results_path.exists():
        print(f"Results not found: {results_path}", file=sys.stderr)
        sys.exit(1)
    if not args.baseline.exists():
        print(f"Baseline not found: {args.baseline}", file=sys.stderr)
        sys.exit(1)

    results = json.loads(results_path.read_text(encoding="utf-8"))
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))

    mode: GateMode = args.mode or results.get("mode", "full")
    failures = check_gates(results, baseline, mode=mode)
    if failures:
        print(f"GATE FAILURES ({mode}):")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print(f"All gates passed ({mode}).")


if __name__ == "__main__":
    main()
