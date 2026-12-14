"""Run Claude Code in headless mode and parse its JSON result."""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2] / "workspace"
ALLOWED_TOOLS = [
    "mcp__docs__search_docs",
    "mcp__docs__read_doc",
    "mcp__docs__list_docs",
    "Agent",  # subagents ("Task" in older Claude Code versions)
    "Task",
]


@dataclass
class ClaudeAnswer:
    text: str
    session_id: str | None
    cost_usd: float | None
    is_error: bool


def build_command(prompt: str, session_id: str | None, model: str | None = None) -> list[str]:
    cmd = [
        "claude",
        "-p",
        prompt,
        "--output-format",
        "json",
        "--mcp-config",
        str(WORKSPACE / "mcp.json"),
        "--allowedTools",
        ",".join(ALLOWED_TOOLS),
        "--max-turns",
        "15",
    ]
    if session_id:
        cmd += ["--resume", session_id]
    if model:
        cmd += ["--model", model]
    return cmd


def parse_output(stdout: str) -> ClaudeAnswer:
    data = json.loads(stdout)
    return ClaudeAnswer(
        text=data.get("result") or "(no answer)",
        session_id=data.get("session_id"),
        cost_usd=data.get("total_cost_usd"),
        is_error=bool(data.get("is_error")),
    )


async def ask_claude(
    prompt: str, session_id: str | None = None, timeout: float = 300, model: str | None = None
) -> ClaudeAnswer:
    proc = await asyncio.create_subprocess_exec(
        *build_command(prompt, session_id, model),
        cwd=WORKSPACE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={**os.environ, "DOCS_DIR": os.environ.get("DOCS_DIR", str(WORKSPACE.parent / "docs"))},
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return ClaudeAnswer(
            "Sorry, that took too long. Try a more specific question.", session_id, None, True
        )
    if proc.returncode != 0 and not out:
        return ClaudeAnswer(f"Claude Code failed: {err.decode()[-500:]}", session_id, None, True)
    return parse_output(out.decode())
