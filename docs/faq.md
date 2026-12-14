# Frequently asked questions

## Who can use the bot?

Only the Telegram user ids listed in `ALLOWED_USER_IDS`. Everybody else gets a polite refusal.

## Can the bot change the documentation?

No. The documentation folder is mounted read-only and the hooks block every tool except search
and read.

## Where are tool calls logged?

In `workspace/logs/tool_calls.jsonl`, one JSON object per call, written by the PostToolUse hook.
