> **Note:** This repository is a short, self-contained example of the kind of work I do in the
> private repositories of the companies I have worked for. It is not production code and it
> contains no proprietary code, data or models. Paths, datasets and endpoints are placeholders:
> point them to your own data before running anything.

# claude-code-docs-bot

A **Telegram bot that answers questions from your documentation** (any folder of Markdown files),
built on **Claude Code in headless mode** instead of a hand-written agent loop:

```mermaid
flowchart LR
    U[Telegram user] --> B[bot.py<br/>allowlist, sessions]
    B -->|claude -p ... --resume| C[Claude Code]
    C -->|MCP stdio| M[docs MCP server<br/>search_docs, read_doc, list_docs]
    C -->|Task| A[docs-researcher subagent]
    C -.->|PreToolUse / PostToolUse| H[hooks<br/>guard + audit log]
    M --> D[(docs/*.md, read-only)]
```

## What it shows

- **Custom MCP server** (`src/docsbot/mcp_server.py`, Python MCP SDK): BM25 search over
  heading-sized chunks, safe file reading (no path traversal), document listing.
- **Claude Code headless** (`claude -p --output-format json`) driven from Python, with one
  **session per chat** (`--resume`) so follow-up questions keep context.
- **Subagent** (`workspace/.claude/agents/docs-researcher.md`) for questions that need several
  documents: it digs, the main agent writes the answer.
- **Hooks** (`workspace/.claude/settings.json`):
  - `PreToolUse` guard: only the docs tools and the subagent may run; anything else is blocked
    with an explanation (defence in depth on top of `--allowedTools`).
  - `PostToolUse` audit: every tool call is appended to a JSONL log.
- **Bot**: python-telegram-bot, user allowlist, `/new` to reset the conversation, long answers
  split for Telegram, timeouts.
- Docker image with Claude Code and the bot; docs mounted read-only.

## Run it

```bash
cp .env.example .env    # TELEGRAM_TOKEN, ALLOWED_USER_IDS, and ANTHROPIC_API_KEY or a Claude
                        # Code OAuth token (CLAUDE_CODE_OAUTH_TOKEN, from `claude setup-token`)
DOCS_DIR=/path/to/your/docs docker compose up -d --build
```

Locally: `uv sync --extra dev`, install Claude Code (`npm i -g @anthropic-ai/claude-code`), then
`DOCS_DIR=./docs uv run docsbot`.

Try the MCP server alone with the MCP inspector:
`npx @modelcontextprotocol/inspector uv run docsbot-mcp`.

The `docs/` folder contains sample pages (about this bot) so it works out of the box.
