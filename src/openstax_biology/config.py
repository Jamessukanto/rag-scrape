from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from openstax_biology.rag.defaults import ANSWER_CONTEXT_K, MAX_CONTEXT_CHARS


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    book_id: str = "biology"
    base_url: str = "https://openstax.org/books/biology/pages/"
    data_dir: Path = Path("data")
    chroma_dir: Path = Path("data/chroma")
    collection_name: str = "biology_chunks"

    jina_api_key: str = ""
    jina_text_model: str = "jina-embeddings-v5-text-small"
    jina_omni_model: str = "jina-embeddings-v5-omni-small"
    jina_rerank_model: str = "jina-reranker-v2-base-multilingual"
    jina_embeddings_url: str = "https://api.jina.ai/v1/embeddings"
    jina_rerank_url: str = "https://api.jina.ai/v1/rerank"

    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    chat_model: str = "llama-3.3-70b-versatile"
    chat_fallback_model: str = "llama-3.3-70b-versatile"
    # Ragas LLM judges (JSON prompts); default avoids Qwen parse issues on Groq.
    ragas_judge_model: str = "llama-3.1-8b-instant"
    ragas_judge_max_tokens: int = 1024
    # Backward-compatible legacy env names.
    openai_api_key: str = ""
    openai_model: str = ""

    max_chunk_chars: int = 1800
    embed_batch_size: int = 32
    rate_limit_seconds: float = 1.0
    use_rerank: bool = True
    retrieve_top_k: int = 10
    rerank_top_n: int = 20
    rerank_final_k: int = 5  # pool for IR@5; prompt uses first answer_context_k chunks
    answer_context_k: int = ANSWER_CONTEXT_K
    max_context_chars: int = MAX_CONTEXT_CHARS

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def manifest_path(self) -> Path:
        return self.data_dir / "manifest.json"

    @property
    def pages_path(self) -> Path:
        return self.processed_dir / "pages.jsonl"

    @property
    def chunks_path(self) -> Path:
        return self.processed_dir / "chunks.jsonl"

    @property
    def chat_api_key(self) -> str:
        return self.groq_api_key or self.openai_api_key

    @property
    def primary_chat_model(self) -> str:
        return self.chat_model or self.openai_model or "qwen/qwen3-32b"


def get_settings() -> Settings:
    return Settings()
