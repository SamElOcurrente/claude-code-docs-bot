"""Telegram front-end: allowlist, one Claude Code session per chat."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .claude_runner import ask_claude

log = logging.getLogger("docsbot")
TELEGRAM_LIMIT = 4096


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    telegram_token: str
    allowed_user_ids: list[int] = []
    claude_model: str | None = None
    sessions_file: Path = Path("data/sessions.json")


def split_message(text: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    """Split on paragraph, then line boundaries so Markdown is not cut mid-line."""
    parts, current = [], ""
    for block in text.split("\n"):
        candidate = f"{current}\n{block}" if current else block
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            parts.append(current)
        while len(block) > limit:
            parts.append(block[:limit])
            block = block[limit:]
        current = block
    if current:
        parts.append(current)
    return parts or [""]


class Sessions:
    def __init__(self, path: Path):
        self.path = path
        self.data: dict[str, str] = json.loads(path.read_text()) if path.exists() else {}

    def get(self, chat_id: int) -> str | None:
        return self.data.get(str(chat_id))

    def set(self, chat_id: int, session_id: str | None) -> None:
        if session_id:
            self.data[str(chat_id)] = session_id
        else:
            self.data.pop(str(chat_id), None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data))


def build_app(settings: Settings) -> Application:
    sessions = Sessions(settings.sessions_file)
    allowed = filters.User(user_id=settings.allowed_user_ids)

    async def start(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(
            "Ask me anything about the documentation. /new starts over."
        )

    async def new(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        sessions.set(update.effective_chat.id, None)
        await update.message.reply_text("New conversation started.")

    async def question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        await context.bot.send_chat_action(chat_id, ChatAction.TYPING)
        answer = await ask_claude(
            update.message.text, sessions.get(chat_id), model=settings.claude_model
        )
        if not answer.is_error:
            sessions.set(chat_id, answer.session_id)
        log.info("chat=%s cost=%s error=%s", chat_id, answer.cost_usd, answer.is_error)
        for part in split_message(answer.text):
            await update.message.reply_text(part)

    async def denied(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
        log.warning("denied user %s", update.effective_user.id if update.effective_user else "?")
        await update.message.reply_text("Sorry, this bot is private.")

    app = Application.builder().token(settings.telegram_token).build()
    app.add_handler(CommandHandler("start", start, filters=allowed))
    app.add_handler(CommandHandler("new", new, filters=allowed))
    app.add_handler(MessageHandler(allowed & filters.TEXT & ~filters.COMMAND, question))
    app.add_handler(MessageHandler(~allowed, denied))
    return app


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    build_app(Settings()).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
