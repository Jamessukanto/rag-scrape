from unittest.mock import MagicMock

from openstax_biology.config import Settings
from openstax_biology.rag.agent import Agent
from openstax_biology.rag.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


def test_answer_uses_shared_prompts_and_retrieve_ranked(
    mock_retriever_ranked, mock_groq_client
):
    settings = Settings(
        groq_api_key="test",
        chat_model="llama-3.3-70b-versatile",
        use_rerank=True,
        answer_context_k=3,
        max_context_chars=600,
    )
    hits = [
        {
            "id": f"biology:1-1:{i}",
            "text": f"Chunk {i} text.",
            "metadata": {
                "title": "The Science of Biology",
                "source_url": "https://openstax.org/books/biology/pages/1-1",
            },
        }
        for i in range(5)
    ]
    retriever = mock_retriever_ranked(hits)
    mock_client = mock_groq_client("Short answer.")

    agent = Agent(retriever=retriever, settings=settings, client=mock_client)
    result = agent.answer(
        "What is biology?",
        temperature=0,
        max_tokens=256,
        expand_neighbors=False,
    )

    retriever.retrieve.assert_not_called()
    retriever.retrieve_ranked.assert_called_once_with(
        "What is biology?", top_k=10, query_vector=None
    )
    assert len(result["sources"]) == 3
    call_kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert call_kwargs["temperature"] == 0
    assert call_kwargs["messages"][0]["content"] == SYSTEM_PROMPT
    assert "What is biology?" in call_kwargs["messages"][1]["content"]
    assert USER_PROMPT_TEMPLATE.split("{")[0].strip() in call_kwargs["messages"][1]["content"]
    assert result["answer"] == "Short answer."


def test_answer_from_source_chunks_skips_retrieval(mock_groq_client):
    settings = Settings(groq_api_key="test")
    retriever = MagicMock()
    mock_client = mock_groq_client("From cache.")

    chunks = [
        {
            "id": "biology:test:0",
            "text": "Only chunk.",
            "metadata": {"title": "T", "source_url": "u"},
        },
    ]
    agent = Agent(retriever=retriever, settings=settings, client=mock_client)
    result = agent.answer("Q?", source_chunks=chunks, expand_neighbors=False)

    retriever.retrieve_ranked.assert_not_called()
    assert result["answer"] == "From cache."
    assert len(result["sources"]) == 1


def test_answer_strips_thinking_from_model_output(mock_retriever_ranked, mock_groq_client):
    settings = Settings(groq_api_key="test")
    retriever = mock_retriever_ranked(
        [{"id": "biology:1:0", "text": "Fact.", "metadata": {"title": "T", "source_url": "u"}}]
    )
    mock_client = mock_groq_client(
        "<think>\nReasoning here.\n</think>\n\nFinal."
    )

    agent = Agent(retriever=retriever, settings=settings, client=mock_client)
    result = agent.answer("Q?", expand_neighbors=False)
    assert result["answer"] == "Final."
