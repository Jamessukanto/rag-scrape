# OpenStax Biology RAG — Specification

**What** the system must deliver. 

## Goals

A CLI that answers biology questions from [OpenStax Biology (1st edition)](https://openstax.org/books/biology/pages/) by retrieving indexed textbook passages and responding with **cited section URLs**—not from general knowledge or training on scraped content.

## Non-goals

- Training or fine-tuning on OpenStax text or figures
- A hosted web app or live sync with OpenStax updates
- Answers unsupported by retrieved context

## Compliance

Retrieval-only use of OpenStax material (no training data). Every supported answer attributes section title and source URL to OpenStax Biology.

## Scope

| In scope | Out of scope |
|----------|--------------|
| Chapters **27, 29, 33–43** (intro + numbered sections) | Study/review pages, `index`, `preface` |
| Local vector index + terminal chat | Full-book eval in CI (fixture subset only today) |

## Required behavior

**Indexing.** Discover and cache pages, parse structured content, emit **non-overlapping** chunks with a stable global order (`prev_id` / `next_id`). Embed and store locally with metadata sufficient for citation (chapter, section, title, URL).

**Retrieval.** Rank passages for each question; **rerank on by default**. Feed the generator a **fixed** context budget (three excerpts, bounded length)—same budget for chat and eval.

**Answers.** Act as a biology tutor: **2–4 sentences**, **only** from retrieved excerpts; cite **`[n]`**, section title, and URL per fact; if unsupported, say *"I do not know based on the provided excerpts."*; no outside knowledge or user-visible chain-of-thought.

**Evaluation.**

| Checkpoint | Requirement |
|------------|-------------|
| PR | Real retrieval on committed gold; **no** answer-generation APIs; pass IR@5 gates |
| Release | Half-sample end-to-end run; Ragas triad + latency gates; judges separate from chat model |

## Acceptance criteria

1. `pytest` and `ruff check` pass
2. Fixture HTML parses content blocks; page chrome removed
3. Valid non-overlapping chunks and `prev_id` / `next_id` chain
4. Chroma index usable for chat and eval
5. Chat follows the answer policy and cites OpenStax URLs
6. `make eval-pr` passes `gates_retrieval` without Groq
7. `make eval-release` passes `gates_full` on the half-sample protocol

## Verification

- Parse/clean/chunk: HTML fixture under `tests/fixtures/pages/`
- Embed/store/RAG: mocked Jina and retriever in unit tests
- Eval: profile, metrics, cache, and gate tests

## Deferred

Neighbor expansion, production-index eval, and deeper retrieval tuning—see [DESIGN.md](DESIGN.md) § Possible extensions.
