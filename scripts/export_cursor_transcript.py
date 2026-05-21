#!/usr/bin/env python3
"""Export Cursor agent transcript JSONL to Markdown for docs/CHAT_TRANSCRIPT.md."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRANSCRIPTS_DIR = (
    Path.home()
    / ".cursor/projects/Users-jamessukanto-Desktop-codes-projs-rag-scrape/agent-transcripts"
)
OUTPUT = REPO_ROOT / "docs" / "CHAT_TRANSCRIPT.md"

USER_QUERY_RE = re.compile(r"<user_query>\s*(.*?)\s*</user_query>", re.DOTALL)
SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"gsk_[A-Za-z0-9]{20,}"), "gsk_[REDACTED]"),
    (re.compile(r"jina_[A-Za-z0-9]{20,}"), "jina_[REDACTED]"),
    (
        re.compile(r"(?i)((?:GROQ|JINA|OPENAI)_API_KEY\s*=\s*)(\S+)"),
        r"\1[REDACTED]",
    ),
]
CURSOR_STUB_RE = re.compile(
    r"^(?:Reading |Checking |Exploring |Launching |I'll |Let me |Previous build|"
    r"A background |The earlier build|Confirming |Incorporating |Rewriting |"
    r"Reviewing |Updated \[|Having mapped|Clarifying both|Clarifying how|"
    r"Implementing scoped|Launching a background|Searching |Summarizing |"
    r"Tracing |Inspecting |Updating |Creating |Fixing |Running |"
    r"before answering|Good —|Good news).{0,280}\.?$",
    re.IGNORECASE | re.DOTALL,
)
CODE_CITE_RE = re.compile(r"```\d+:\d+:[^\n]+\n[\s\S]*?```", re.MULTILINE)
DEV_BOILERPLATE_MARKERS = (
    "DO NOT reiterate or summarize",
    "subagent result is already visible",
    "multi-task result synthesis is required",
    "Implement the plan as specified, it is attached",
    "To-do's from the plan have already been created",
)
MAX_CODE_FENCE_LINES = 8
MAX_TABLE_ROWS = 5
MAX_TURN_CHARS = 1400
TRUNCATION_NOTE = "\n\n_(Turn truncated for submission; see repository and SPEC/DESIGN.)_"


@dataclass(frozen=True)
class Session:
    session_id: str
    jsonl_path: Path
    started_at: datetime


def _extract_text(content: list) -> str:
    parts: list[str] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and block.get("text"):
            parts.append(block["text"])
    return "\n".join(parts).strip()


def _redact_secrets(text: str) -> str:
    for pattern, repl in SECRET_PATTERNS:
        text = pattern.sub(repl, text)
    return text


def _clean_user_message(text: str) -> str:
    m = USER_QUERY_RE.search(text)
    if m:
        return _redact_secrets(m.group(1).strip())
    return _redact_secrets(
        text.replace("<user_query>", "").replace("</user_query>", "").strip()
    )


def _clean_assistant_message(text: str) -> str:
    skip_phrases = (
        "DO NOT reiterate or summarize its contents",
        "end your response with a brief third-person confirmation",
        "You will be woken up via an automated system notification",
    )
    if any(p in text for p in skip_phrases) and len(text) < 800:
        return ""
    out: list[str] = []
    for line in text.splitlines():
        if line.strip() == "[REDACTED]":
            continue
        out.append(line)
    return _redact_secrets("\n".join(out).strip())


def _is_dev_boilerplate(text: str) -> bool:
    return any(marker in text for marker in DEV_BOILERPLATE_MARKERS)


def _is_cursor_stub(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    if len(stripped) < 100 and stripped.endswith(":"):
        return True
    if len(stripped) <= 300 and CURSOR_STUB_RE.match(stripped):
        return True
    if len(stripped) < 60:
        return True
    return False


def _truncate_markdown_tables(text: str, max_rows: int = MAX_TABLE_ROWS) -> str:
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        if not lines[i].strip().startswith("|"):
            out.append(lines[i])
            i += 1
            continue
        table: list[str] = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            table.append(lines[i])
            i += 1
        if len(table) > max_rows:
            out.append("_(table omitted)_")
        else:
            out.extend(table)
    return "\n".join(out)


def _strip_code_citations(text: str) -> str:
    return CODE_CITE_RE.sub("_(code citation omitted — see repository)_", text)


def _truncate_code_fences(text: str, max_lines: int = MAX_CODE_FENCE_LINES) -> str:
    out: list[str] = []
    i = 0
    while i < len(text):
        start = text.find("```", i)
        if start == -1:
            out.append(text[i:])
            break
        out.append(text[i:start])
        end = text.find("```", start + 3)
        if end == -1:
            out.append(text[start:])
            break
        end += 3
        block = text[start:end]
        lines = block.splitlines()
        if len(lines) > max_lines + 2:
            out.append(
                f"{lines[0]}\n# ... code excerpt omitted (see repository) ...\n{lines[-1]}"
            )
        else:
            out.append(block)
        i = end
    return "".join(out)


def _balance_fences(text: str) -> str:
    if text.count("```") % 2 == 0:
        return text
    last = text.rfind("```")
    return text[:last].rstrip() if last >= 0 else text


def _truncate_turn(text: str, max_chars: int = MAX_TURN_CHARS) -> str:
    if len(text) <= max_chars:
        return _balance_fences(text)
    cut = text[: max_chars - len(TRUNCATION_NOTE)].rstrip()
    cut = _balance_fences(cut)
    return cut + TRUNCATION_NOTE


def _compact_turn_text(_role: str, text: str) -> str:
    text = _redact_secrets(text)
    text = _strip_code_citations(text)
    text = _truncate_code_fences(text)
    text = _truncate_markdown_tables(text)
    return _truncate_turn(text)


def parse_jsonl(jsonl_path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        role = row.get("role")
        content = row.get("message", {}).get("content", [])
        text = _extract_text(content)
        if not text:
            continue
        if role == "user":
            text = _clean_user_message(text)
        elif role == "assistant":
            text = _clean_assistant_message(text)
        else:
            continue
        if not text:
            continue
        turns.append((role, text))
    return turns


def compact_turns(turns: list[tuple[str, str]]) -> list[tuple[str, str]]:
    merged: list[tuple[str, str]] = []
    for role, text in turns:
        if role == "user" and _is_dev_boilerplate(text):
            continue
        if role == "assistant" and _is_cursor_stub(text):
            continue
        if merged and merged[-1][0] == role:
            prev_role, prev_text = merged[-1]
            merged[-1] = (prev_role, f"{prev_text}\n\n{text}")
        else:
            merged.append((role, text))
    return [(role, _compact_turn_text(role, text)) for role, text in merged if text.strip()]


def discover_parent_sessions(transcripts_dir: Path) -> list[Session]:
    sessions: list[Session] = []
    if not transcripts_dir.is_dir():
        return sessions
    for child in transcripts_dir.iterdir():
        if not child.is_dir():
            continue
        session_id = child.name
        jsonl_path = child / f"{session_id}.jsonl"
        if not jsonl_path.is_file():
            continue
        started_at = datetime.fromtimestamp(jsonl_path.stat().st_mtime, tz=UTC)
        sessions.append(Session(session_id=session_id, jsonl_path=jsonl_path, started_at=started_at))
    sessions.sort(key=lambda s: s.started_at)
    return sessions


def _format_started_at(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def _session_date_range(sessions: list[Session]) -> str:
    if not sessions:
        return "n/a"
    first = _format_started_at(sessions[0].started_at).split()[0]
    last = _format_started_at(sessions[-1].started_at).split()[0]
    return first if first == last else f"{first} – {last}"


def sessions_to_markdown(sessions: list[Session], *, compact: bool = True) -> str:
    date_range = _session_date_range(sessions)
    compact_note = (
        " Exported with compaction: stub replies removed, adjacent turns merged, "
        "long code blocks and turns truncated."
        if compact
        else ""
    )
    sections: list[str] = [
        "# Chat Transcript (Developer ↔ Cursor)",
        "",
        "Submission record: conversations between the **developer** and the "
        "**Cursor AI assistant** while building this project (planning, implementation, docs).",
        "",
        f"**Source:** {len(sessions)} parent Cursor Agent sessions ({date_range}, chronological). "
        "Subagent transcripts excluded."
        + compact_note,
        "",
        "**Not included:** OpenStax RAG CLI Q&A (`python scripts/chat.py`) — see "
        "[`data/rag_cli_log.md`](../data/rag_cli_log.md) if present.",
        "",
        "**Regenerate:** `python scripts/export_cursor_transcript.py` "
        "(add `--full` for unfiltered export).",
        "",
        "---",
        "",
    ]

    for idx, session in enumerate(sessions, start=1):
        raw_turns = parse_jsonl(session.jsonl_path)
        turns = compact_turns(raw_turns) if compact else raw_turns
        sections.append(
            f"## Session {idx} — `{session.session_id}` "
            f"({_format_started_at(session.started_at)})"
        )
        sections.append("")
        if not turns:
            sections.append("_(No substantive turns after compaction.)_")
            sections.append("")
        for turn_idx, (role, text) in enumerate(turns, start=1):
            label = "Developer" if role == "user" else "Cursor"
            sections.append(f"### Turn {turn_idx} — {label}")
            sections.append("")
            sections.append(text)
            sections.append("")
        sections.append("---")
        sections.append("")

    return "\n".join(sections).rstrip() + "\n"


def jsonl_to_markdown(jsonl_path: Path, *, compact: bool = True) -> str:
    session_id = jsonl_path.parent.name
    started_at = datetime.fromtimestamp(jsonl_path.stat().st_mtime, tz=UTC)
    return sessions_to_markdown(
        [Session(session_id=session_id, jsonl_path=jsonl_path, started_at=started_at)],
        compact=compact,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        nargs="?",
        help="Transcript JSONL file or agent-transcripts directory (default: Cursor project dir)",
    )
    parser.add_argument(
        "output",
        nargs="?",
        help=f"Output Markdown path (default: {OUTPUT})",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Disable compaction (stub filtering, merge, truncation)",
    )
    args = parser.parse_args()

    out = Path(args.output) if args.output else OUTPUT
    source = Path(args.source) if args.source else None
    compact = not args.full

    n_sessions = 0
    if source is None:
        sessions = discover_parent_sessions(DEFAULT_TRANSCRIPTS_DIR)
        if not sessions:
            print(f"No parent sessions in {DEFAULT_TRANSCRIPTS_DIR}", file=sys.stderr)
            sys.exit(1)
        n_sessions = len(sessions)
        markdown = sessions_to_markdown(sessions, compact=compact)
    elif source.is_dir():
        sessions = discover_parent_sessions(source)
        if not sessions:
            print(f"No parent sessions in {source}", file=sys.stderr)
            sys.exit(1)
        n_sessions = len(sessions)
        markdown = sessions_to_markdown(sessions, compact=compact)
    elif source.is_file():
        if not source.exists():
            print(f"Transcript not found: {source}", file=sys.stderr)
            sys.exit(1)
        n_sessions = 1
        markdown = jsonl_to_markdown(source, compact=compact)
    else:
        print(f"Not found: {source}", file=sys.stderr)
        sys.exit(1)

    out.write_text(markdown, encoding="utf-8")
    line_count = markdown.count("\n") + 1
    mode = "compact" if compact else "full"
    print(f"Wrote {out} ({n_sessions} session(s), {line_count} lines, {mode})")


if __name__ == "__main__":
    main()
