#!/usr/bin/env python3
"""PreToolUse hook: only documentation tools and the subagent may run.

Exit code 2 blocks the call and sends stderr back to Claude as the reason.
"""

import json
import sys

# The subagent tool is called "Agent" in recent Claude Code versions and "Task" in older ones
SUBAGENT_TOOLS = {"Agent", "Task"}
ALLOWED = {"mcp__docs__search_docs", "mcp__docs__read_doc", "mcp__docs__list_docs", *SUBAGENT_TOOLS}
ALLOWED_SUBAGENTS = {"docs-researcher"}


def check(event: dict) -> str | None:
    tool = event.get("tool_name", "")
    if tool not in ALLOWED:
        return f"Tool '{tool}' is not available here: answer only from the documentation tools."
    if tool in SUBAGENT_TOOLS:
        agent = event.get("tool_input", {}).get("subagent_type")
        if agent not in ALLOWED_SUBAGENTS:
            return f"Subagent '{agent}' is not allowed; use docs-researcher."
    return None


if __name__ == "__main__":
    reason = check(json.load(sys.stdin))
    if reason:
        print(reason, file=sys.stderr)
        sys.exit(2)
