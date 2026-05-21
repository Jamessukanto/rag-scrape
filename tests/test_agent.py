from unittest.mock import MagicMock

from openstax_biology.rag.agent import Agent


def test_agent_answer_uses_context(agent_settings, mock_retriever_ranked, mock_groq_client):
    hits = [
        {
            "id": "biology:1-1:0",
            "text": "Biology is the study of living organisms.",
            "metadata": {
                "title": "The Science of Biology",
                "source_url": "https://openstax.org/books/biology/pages/1-1-the-science-of-biology",
            },
        }
    ]
    retriever = mock_retriever_ranked(hits)
    mock_client = mock_groq_client("Biology is the study of living organisms. [1]")

    agent = Agent(retriever=retriever, settings=agent_settings, client=mock_client)
    result = agent.answer("What is biology?")

    assert "Biology" in result["answer"]
    assert len(result["sources"]) == 1
    user_msg = mock_client.chat.completions.create.call_args.kwargs["messages"][1]["content"]
    assert "living organisms" in user_msg
    assert "openstax.org" in user_msg


def test_agent_falls_back_to_secondary_model(
    agent_settings, mock_retriever_ranked, mock_groq_client
):
    retriever = mock_retriever_ranked([])
    mock_client = mock_groq_client("fallback answer")
    mock_choice = MagicMock()
    mock_choice.message.content = "fallback answer"
    mock_client.chat.completions.create.side_effect = [
        RuntimeError("primary failed"),
        MagicMock(choices=[mock_choice]),
    ]

    settings = agent_settings.model_copy(
        update={"chat_fallback_model": "llama-3.3-70b-versatile"}
    )
    agent = Agent(retriever=retriever, settings=settings, client=mock_client)
    result = agent.answer("What is biology?")

    assert result["answer"] == "fallback answer"
    assert mock_client.chat.completions.create.call_count == 2
    first_call = mock_client.chat.completions.create.call_args_list[0]
    second_call = mock_client.chat.completions.create.call_args_list[1]
    assert first_call.kwargs["model"] == "llama-3.3-70b-versatile"
    assert second_call.kwargs["model"] == "llama-3.3-70b-versatile"
