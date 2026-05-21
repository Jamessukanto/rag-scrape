# OpenStax Biology RAG — Design

Implements [SPEC.md](SPEC.md). Code: `src/openstax_biology/` · CLIs: `scripts/`.

## Pipeline

| Stage | Script | Output |
|-------|--------|--------|
| Ingest | `scripts/ingest.py` | `data/manifest.json`, `raw/`, `processed/pages.jsonl`, `processed/chunks.jsonl` |
| Index | `scripts/embed.py` | `data/chroma/` (`biology_chunks`) |
| Chat | `scripts/chat.py` | stdout; optional `data/rag_cli_log.md` |

## Data models

Pydantic v2 in `models/`: `Block`, `PageDocument`, `Chunk`, `EmbeddingRecord`.

| Chunk field | Notes |
|-------------|-------|
| `id` | `{book_id}:{slug}:{page_seq}` |
| `chunk_type` | `text` \| `figure` \| `table` \| `callout` |
| `metadata` | citation fields + `seq`, `page_seq`, `prev_id`, `next_id` |

## Ingest

`ingest/discover.py`, `fetch.py`, `parse.py`, `clean.py`.

| Step | Behavior |
|------|----------|
| Discover | Seed `{chapter}-introduction`; slugs from page JSON; `INCLUDED_CHAPTERS` + `is_content_slug()` filter |
| Fetch | `RATE_LIMIT_SECONDS`; cache `data/raw/{slug}.html`; skip unless `--force` |
| Parse | `[data-type="page"]` / `#main-content`; `.os-figure`, `[data-type="note"]`, `table`; strip chrome |
| Clean | `normalize_typography()` then `normalize_whitespace()` |

## Retrieval

### Chunking (`chunking/chunker.py`)

- `MAX_CHUNK_CHARS` default 1800; one chunk per figure/table/callout
- Text packed per section; flush before limit; sentence-boundary split when over
- Global `prev_id` / `next_id` after manifest sort

### Embeddings (`embeddings/jina.py`)

| Role | Model | Task |
|------|-------|------|
| Passages | `jina-embeddings-v5-text-small` | `retrieval.passage` |
| Figures + URL | `jina-embeddings-v5-omni-small` | `retrieval.passage` |
| Query | text model | `retrieval.query` |
| Rerank | `jina-reranker-v2-base-multilingual` | `/v1/rerank` |

Batch 32, L2-normalized, 429 backoff (`2**attempt`). `Embedder` protocol for tests.

### Chroma (`embeddings/chroma_store.py`)

Persistent client, `biology_chunks`, cosine HNSW. Production `data/chroma/`; eval `eval/chroma/`. `--reset` recreates collection.

### Query path (`rag/retriever.py`, `rag/agent.py`)

Defaults from `eval/profile.py` → `rag/defaults.py` → `Settings`.

1. `embed_query` (or precomputed vector) → top **10**
2. Rerank → top **5** (`rerank_final_k`)
3. Prompt: top **3** × **600** chars (`format_context`)
4. `expand_neighbors` off in chat/eval

<br>

## Prompts (`rag/prompts.py`, `answer_parse.py`, `agent.py`)

- System/user templates: numbered excerpts + refusal string (see SPEC answer policy)
- `extract_user_answer()` strips `` / redacted-thinking wrappers
- Groq: `temperature=0.2`, `max_tokens=512` (chat); eval `temperature=0`, `answer_max_tokens=384`
- 429 re-raised; other errors → `CHAT_FALLBACK_MODEL`

## Offline eval

| Artifact | Role |
|----------|------|
| `eval/gold.jsonl` | 44 cases; `query_embedding`, `relevant_chunk_ids` |
| `eval/fixtures/chunks_fixture.jsonl` | Fixture corpus |
| `eval/chroma/` | Eval index |
| `eval/baseline.json` | `gates_retrieval` / `gates_full` |
| `eval/results/cache.jsonl` | Cached Groq answers |

`eval/runner.py`: retrieval-only skips Groq; full eval uses `source_chunks`, half_stride sample, Ragas via `ragas_prep.py` / `ragas_runner.py` (3×600 contexts, answer cap 512, `strictness=1`, `batch_size=1`, `RAGAS_JUDGE_MODEL`).


## Reliability

- **APIs:** 1 req/s crawl + HTML cache; Jina batch-32 + 429 backoff; passages embedded once at index (chat: one query embed, rerank on text only).
- **Tokens:** shared 3×600 prompt cap, no neighbor expansion; chat `max_tokens=512`, eval `answer_max_tokens=384`; `extract_user_answer()` strips thinking blocks.
- **Eval throughput:** committed `query_embedding` (no live Jina on PR); `eval-pr` skips Groq; `source_chunks` avoids a second retrieval; answer cache + half-sample release; Groq 429 fails fast.
- **Ragas cost:** same truncated contexts as agent; `AnswerRelevancy(strictness=1)`; smaller judge model; `temperature=0`, `batch_size=1`.



## Possible extensions

Neighbor expansion; full-book eval on `data/chroma/`; tune `USE_RERANK`, `retrieve_top_k`, `MAX_CHUNK_CHARS`.
