#!/usr/bin/env python3
"""Interactive RAG chat over OpenStax Biology."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openstax_biology.config import get_settings
from openstax_biology.rag.agent import Agent

# RAG product Q&A log (not the Cursor dev transcript in docs/CHAT_TRANSCRIPT.md)
CLI_LOG_PATH = Path(__file__).resolve().parents[1] / "data" / "rag_cli_log.md"


def _append_cli_log(question: str, answer: str) -> None:
    ts = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    CLI_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not CLI_LOG_PATH.exists():
        CLI_LOG_PATH.write_text(
            "# RAG CLI log\n\nQ&A from `python scripts/chat.py` (OpenStax biology tutor).\n",
            encoding="utf-8",
        )
    block = f"\n### {ts}\n\n**User:** {question}\n\n**Assistant:** {answer}\n"
    with CLI_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(block)


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG chat over OpenStax Biology")
    parser.add_argument("--question", "-q", type=str, help="Single question (non-interactive)")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.jina_api_key:
        print("Warning: JINA_API_KEY not set")
    if not settings.chat_api_key:
        print("Warning: GROQ_API_KEY not set (or legacy OPENAI_API_KEY)")

    agent = Agent(settings=settings)

    if args.question:
        result = agent.answer(args.question)
        print(result["answer"])
        _append_cli_log(args.question, result["answer"])
        return

    print("OpenStax Biology RAG (type 'quit' or Ctrl+C to exit)\n")
    try:
        while True:
            try:
                question = input("You: ").strip()
            except EOFError:
                break
            if not question:
                continue
            if question.lower() in {"quit", "exit", "q"}:
                break
            result = agent.answer(question)
            print(f"\nAssistant: {result['answer']}\n")
            _append_cli_log(question, result["answer"])
    except KeyboardInterrupt:
        print("\nBye.")


if __name__ == "__main__":
    main()
