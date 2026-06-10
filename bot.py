"""Telegram bot entrypoint: handlers, rate limiting, polling."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections import defaultdict, deque
from collections.abc import Callable

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import brain
import db
import tools

logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

ERROR_REPLY = "Something went wrong, please try again or send /reset."
RATE_LIMIT_REPLY = "You're sending messages too fast — give me a few seconds and try again."

START_MESSAGE = (
    "Hi! I'm an AI assistant demo.\n\n"
    "- Chat with me: I remember the last 20 messages of our conversation.\n"
    "- Send me a link and I'll read it and summarize it.\n"
    "- /reset wipes my memory of this chat.\n\n"
    "Go ahead, ask me something!"
)


class RateLimiter:
    """Sliding-window limiter: at most max_calls per window_s, per chat."""

    def __init__(
        self,
        max_calls: int = 10,
        window_s: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_calls = max_calls
        self.window_s = window_s
        self._clock = clock
        self._calls: dict[int, deque[float]] = defaultdict(deque)

    def allow(self, chat_id: int) -> bool:
        now = self._clock()
        calls = self._calls[chat_id]
        while calls and now - calls[0] >= self.window_s:
            calls.popleft()
        if len(calls) >= self.max_calls:
            return False
        calls.append(now)
        return True


rate_limiter = RateLimiter()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(START_MESSAGE)


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    try:
        await asyncio.to_thread(db.clear_history, chat_id)
        await update.message.reply_text("Memory wiped. We're starting fresh!")
    except Exception:
        logger.exception("Failed to reset chat %s", chat_id)
        await update.message.reply_text(ERROR_REPLY)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    text = update.message.text or ""

    if not rate_limiter.allow(chat_id):
        await update.message.reply_text(RATE_LIMIT_REPLY)
        return

    try:
        await context.bot.send_chat_action(chat_id, ChatAction.TYPING)
        url = tools.extract_url(text)
        if url:
            reply = await asyncio.to_thread(brain.summarize_url, chat_id, url)
        else:
            reply = await asyncio.to_thread(brain.chat_reply, chat_id, text)
        await update.message.reply_text(reply or ERROR_REPLY)
    except tools.ToolError as exc:
        await update.message.reply_text(str(exc))
    except Exception:
        logger.exception("Failed to handle message in chat %s", chat_id)
        await update.message.reply_text(ERROR_REPLY)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN environment variable is not set.")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY environment variable is not set.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot starting (polling) with model %s", brain.MODEL)
    app.run_polling()


if __name__ == "__main__":
    main()
