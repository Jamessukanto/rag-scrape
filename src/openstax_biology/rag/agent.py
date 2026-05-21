from typing import Any

import httpx
from openai import APIStatusError, OpenAI, RateLimitError

from openstax_biology.config import Settings, get_settings
from openstax_biology.rag.answer_parse import extract_user_answer
from openstax_biology.rag.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, format_context
from openstax_biology.rag.retriever import Retriever


class Agent:
    def __init__(
        self,
        retriever: Retriever | None = None,
        settings: Settings | None = None,
        client: OpenAI | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.retriever = retriever or Retriever(settings=self.settings)
        self.client = client or OpenAI(
            api_key=self.settings.chat_api_key,
            base_url=self.settings.groq_base_url,
            http_client=httpx.Client(trust_env=False),
        )

    def _complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
    ) -> str:
        create_kwargs = {
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            response = self.client.chat.completions.create(
                model=self.settings.primary_chat_model,
                **create_kwargs,
            )
        except (RateLimitError, APIStatusError) as err:
            if isinstance(err, RateLimitError) or err.status_code == 429:
                raise
            response = self.client.chat.completions.create(
                model=self.settings.chat_fallback_model,
                **create_kwargs,
            )
        except Exception:
            response = self.client.chat.completions.create(
                model=self.settings.chat_fallback_model,
                **create_kwargs,
            )
        raw = response.choices[0].message.content or ""
        return extract_user_answer(raw)

    def answer(
        self,
        question: str,
        top_k: int | None = None,
        *,
        query_vector: list[float] | None = None,
        max_context_chars: int | None = None,
        answer_top_k: int | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        expand_neighbors: bool = False,
        source_chunks: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Answer from retrieved context. Chat and eval share defaults (no neighbor expansion)."""
        context_k = answer_top_k if answer_top_k is not None else self.settings.answer_context_k
        char_limit = (
            max_context_chars
            if max_context_chars is not None
            else self.settings.max_context_chars
        )

        if source_chunks is not None:
            chunks = source_chunks[:context_k]
        else:
            fetch_k = top_k
            if fetch_k is None and self.settings.use_rerank:
                fetch_k = self.settings.retrieve_top_k
            if expand_neighbors:
                chunks = self.retriever.retrieve(
                    question, top_k=fetch_k, query_vector=query_vector
                )
            else:
                chunks = self.retriever.retrieve_ranked(
                    question, top_k=fetch_k, query_vector=query_vector
                )
            chunks = chunks[:context_k]

        context = format_context(chunks, max_chars_per_chunk=char_limit)
        user_content = USER_PROMPT_TEMPLATE.format(context=context, question=question)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        answer = self._complete(messages, temperature=temperature, max_tokens=max_tokens)
        return {
            "answer": answer,
            "sources": chunks,
            "question": question,
        }
