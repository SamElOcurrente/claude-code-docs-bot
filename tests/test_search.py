import json
import subprocess
import sys
from pathlib import Path

import pytest

from docsbot.claude_runner import build_command, parse_output
from docsbot.search import DocsIndex, chunk_markdown

DOCS = Path(__file__).resolve().parents[1] / "docs"
HOOK = Path(__file__).resolve().parents[1] / "workspace/.claude/hooks/guard.py"


def test_chunks_follow_headings():
    chunks = chunk_markdown("a.md", "# A\ntext\n## B\nmore\nlines")
    assert [(c.heading, c.start_line) for c in chunks] == [("A", 1), ("B", 3)]


def test_search_finds_the_right_section():
    idx = DocsIndex(DOCS)
    top = idx.search("who is allowed to use it", k=1)[0]
    assert top["path"] == "faq.md" and "Who can use" in top["heading"]


def test_read_blocks_path_traversal(tmp_path):
    (tmp_path / "ok.md").write_text("line one\nline two")
    idx = DocsIndex(tmp_path)
    assert idx.read("ok.md").startswith("1: line one")
    for bad in ("../etc/passwd", "/etc/passwd", "ok.txt"):
        with pytest.raises(ValueError):
            idx.read(bad)


def test_claude_command_and_output():
    cmd = build_command("hi", "sess-1")
    assert cmd[:3] == ["claude", "-p", "hi"] and cmd[cmd.index("--resume") + 1] == "sess-1"
    out = parse_output(json.dumps({"result": "hello", "session_id": "s2", "total_cost_usd": 0.01}))
    assert out.text == "hello" and out.session_id == "s2" and not out.is_error


@pytest.mark.parametrize(
    "event,blocked",
    [
        ({"tool_name": "mcp__docs__search_docs", "tool_input": {"query": "x"}}, False),
        ({"tool_name": "Bash", "tool_input": {"command": "ls"}}, True),
        ({"tool_name": "Task", "tool_input": {"subagent_type": "docs-researcher"}}, False),
        ({"tool_name": "Task", "tool_input": {"subagent_type": "general-purpose"}}, True),
        ({"tool_name": "Agent", "tool_input": {"subagent_type": "docs-researcher"}}, False),
    ],
)
def test_guard_hook(event, blocked):
    r = subprocess.run(
        [sys.executable, str(HOOK)], input=json.dumps(event), text=True, capture_output=True
    )
    assert (r.returncode == 2) == blocked
