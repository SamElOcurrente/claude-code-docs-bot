#!/usr/bin/env python3
"""PostToolUse hook: append every tool call to a JSONL audit log."""

import datetime as dt
import json
import os
import sys
from pathlib import Path

event = json.load(sys.stdin)
log = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")) / "logs" / "tool_calls.jsonl"
log.parent.mkdir(parents=True, exist_ok=True)
with log.open("a") as f:
    f.write(
        json.dumps(
            {
                "time": dt.datetime.now(dt.UTC).isoformat(),
                "session": event.get("session_id"),
                "tool": event.get("tool_name"),
                "input": event.get("tool_input"),
            }
        )
        + "\n"
    )
