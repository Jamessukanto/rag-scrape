# OpenStax Biology RAG

Terminal Q&A over [OpenStax Biology (1st edition)](https://openstax.org/books/biology/pages/): index the textbook, retrieve matching sections, answer with citations ([docs/SPEC.md](docs/SPEC.md) · [docs/DESIGN.md](docs/DESIGN.md)).

## Submission deliverables

| Item | Location |
|------|----------|
| **GitHub repo link** | https://github.com/Jamessukanto/rag-scrape |
| **Application code** | In repo (`src/`, `scripts/`, `Makefile`, etc.) |
| **Implementation plan** | [docs/SPEC.md](docs/SPEC.md) + [docs/DESIGN.md](docs/DESIGN.md) |
| **AI assistant transcript** | [docs/CHAT_TRANSCRIPT.md](docs/CHAT_TRANSCRIPT.md) |

Regenerate the transcript after more Cursor sessions: `python scripts/export_cursor_transcript.py`

## Quick start

```bash
python3.11 -m venv .venv && source .venv/bin/activate
make install
cp .env.example .env    # JINA_API_KEY, GROQ_API_KEY
make help
```

Env variables setup:

| Variable | Used for |
|----------|----------|
| `JINA_API_KEY` | Ingest, embed, chat, eval bootstrap |
| `GROQ_API_KEY` | Chat and full eval only |

---

## Pipeline

Run in order for a fresh build. All outputs live under gitignored `data/`.

### 1. Ingest — download and chunk the book

```bash
make ingest
```

| Output | Contents |
|--------|----------|
| `data/manifest.json` | Chapters and page slugs |
| `data/raw/{slug}.html` | Cached HTML |
| `data/processed/pages.jsonl` | Parsed pages |
| `data/processed/chunks.jsonl` | Chunks for embedding |

### 2. Embed — index chunks in Chroma

```bash
make embed
```
Outputs production vector index (`biology_chunks`) at `data/chroma/`

### 3. Chat — ask questions

```bash
make chat
```

Prints an answer with citations to stdout. Optional log: `data/rag_cli_log.md`.

---

## Offline evaluation

```bash
make eval-bootstrap
```

Indexes the committed fixture into `eval/chroma/` and refreshes precomputed query vectors in `eval/gold.jsonl` (44 questions already in git). 

### Retrieval-only eval

```bash
make eval-pr
```

Runs retrieval on all gold questions (precomputed query vectors; no Groq), writes `eval/results/latest-retrieval.json`, then pass/fail against `gates_retrieval` in `eval/baseline.json` (recall@5, precision@5, MRR, NDCG at p50).

Same command CI runs on pull requests.

### Full RAG eval

```bash
make eval-release
```

Runs retrieval plus Groq answers and Ragas judges on **half the gold set** (every other case). Requires `GROQ_API_KEY` and `JINA_API_KEY`. Chat and full eval share the same RAG stack: Jina vector search → optional **rerank** (text, not extra embeddings) → **3** chunks × **600** chars into the prompt, no neighbor expansion, `temperature=0` in eval. Ragas grades the same context strings and user-facing answer. Judges use `RAGAS_JUDGE_MODEL` (default `llama-3.1-8b-instant`); generation defaults to `CHAT_MODEL=llama-3.3-70b-versatile`. Eval uses `eval/chroma/` (fixture); chat uses `data/chroma/` (full book). Delete `eval/results/cache.jsonl` after prompt or model changes. Results include gold `relevant_chunk_ids`, `reference_answer`, full `answer`, and `contexts`. Writes `eval/results/latest-full.json`, then pass/fail against `eval/baseline.json`.

Optional LangSmith:

```bash
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY=...
export LANGCHAIN_PROJECT=openstax-biology-eval
```

---

## Development

```bash
make test
make lint
```
