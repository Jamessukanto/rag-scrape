"""Repository-root paths shared by library code and scripts."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

EVAL_GOLD = REPO_ROOT / "eval" / "gold.jsonl"
EVAL_CHROMA = REPO_ROOT / "eval" / "chroma"
EVAL_RESULTS = REPO_ROOT / "eval" / "results"
DEFAULT_BASELINE = REPO_ROOT / "eval" / "baseline.json"
DEFAULT_FIXTURE_PATH = REPO_ROOT / "eval" / "fixtures" / "chunks_fixture.jsonl"
DEFAULT_CACHE_PATH = EVAL_RESULTS / "cache.jsonl"
DEFAULT_RESULTS_FULL = EVAL_RESULTS / "latest-full.json"
DEFAULT_RESULTS_RETRIEVAL = EVAL_RESULTS / "latest-retrieval.json"
