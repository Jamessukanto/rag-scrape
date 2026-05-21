# OpenStax Biology RAG — common tasks
# Run `make` or `make help` to list targets.

PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
RESULTS ?= eval/results/latest-full.json
GATE_MODE ?= full
EVAL_ARGS ?=

.PHONY: help install test lint \
	ingest-discover ingest ingest-force embed embed-reset chat \
	eval-bootstrap eval-chroma-clean eval-retrieval eval eval-gate \
	eval-pr eval-release eval-bootstrap-full gold-regenerate

help:
	@echo "OpenStax Biology RAG"
	@echo ""
	@echo "Setup"
	@echo "  make install            Install package with dev + eval extras"
	@echo "  make test               Run pytest"
	@echo "  make lint               Run ruff"
	@echo ""
	@echo "Pipeline"
	@echo "  make ingest-discover    Discover chapter pages → manifest"
	@echo "  make ingest             Full ingest → raw HTML, pages, chunks"
	@echo "  make embed              Embed chunks → data/chroma"
	@echo "  make chat               Interactive RAG chat"
	@echo ""
	@echo "Offline eval"
	@echo "  make eval-bootstrap     One-time: eval Chroma + query embeddings in gold"
	@echo "  make eval-retrieval     Real retrieval eval (no APIs) → latest-retrieval.json"
	@echo "  make eval               Full eval (Groq + Ragas) → latest-full.json"
	@echo "  make eval-gate          Pass/fail vs baseline (GATE_MODE=retrieval|full)"
	@echo "  make eval-pr            Retrieval eval + retrieval gate (CI on PRs)"
	@echo "  make eval-release       Full eval (half gold sample) + full gate"
	@echo "  make eval-bootstrap-full  bootstrap + eval-release (from scratch)"
	@echo ""
	@echo "Optional"
	@echo "  make eval-chroma-clean  Remove eval/chroma (re-bootstrap after)"
	@echo "  make ingest-force       Re-download cached HTML"
	@echo "  make embed-reset        Rebuild production Chroma from scratch"
	@echo "  make gold-regenerate    Rewrite eval/gold.jsonl (curators only)"

install:
	$(PIP) install -e ".[dev,eval]"

test:
	$(PYTHON) -m pytest tests/ -q

lint:
	$(PYTHON) -m ruff check .

# --- Pipeline ---

ingest-discover:
	$(PYTHON) scripts/ingest.py --discover-only

ingest:
	$(PYTHON) scripts/ingest.py --full

ingest-force:
	$(PYTHON) scripts/ingest.py --full --force

embed:
	$(PYTHON) scripts/embed.py

embed-reset:
	$(PYTHON) scripts/embed.py --reset

chat:
	$(PYTHON) scripts/chat.py

# --- Offline eval ---

eval-bootstrap:
	$(PYTHON) scripts/build_eval_index.py
	$(PYTHON) scripts/build_eval_embeddings.py

eval-chroma-clean:
	rm -rf eval/chroma

eval-retrieval:
	$(PYTHON) scripts/eval.py --retrieval-only $(EVAL_ARGS)

eval:
	$(PYTHON) scripts/eval.py $(EVAL_ARGS)

eval-gate:
	$(PYTHON) scripts/eval_gate.py --results $(RESULTS) --mode $(GATE_MODE)

eval-pr: eval-retrieval
	$(MAKE) eval-gate RESULTS=eval/results/latest-retrieval.json GATE_MODE=retrieval

eval-release:
	$(PYTHON) scripts/eval.py --release $(EVAL_ARGS)
	$(MAKE) eval-gate RESULTS=eval/results/latest-full.json GATE_MODE=full

eval-bootstrap-full: eval-bootstrap eval-release

gold-regenerate:
	$(PYTHON) scripts/generate_gold.py
