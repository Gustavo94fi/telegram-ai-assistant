"""LLM replies and per-chat memory orchestration."""

from __future__ import annotations

import os
from functools import lru_cache

import anthropic

import db
import tools

# Haiku per project decision (fast + cheap for a live public demo).
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")
MAX_TOKENS = 1024

SYSTEM_PROMPT = (
    "You are a friendly, concise assistant living inside a Telegram chat. "
    "Keep answers short and conversational — this is a phone screen, not an essay. "
    "Use plain text only: no markdown headers or tables. "
    "You remember the recent conversation, so use that context naturally."
)

SUMMARY_PROMPT = (
    "Summarize the following web page content in 3-5 short bullet points, "
    "followed by a one-line takeaway. Reply in the same language as the page. "
    "Plain text only, no markdown."
)


@lru_cache(maxsize=1)
def _client() -> anthropic.Anthropic:
    # Reads ANTHROPIC_API_KEY from the environment; never hardcode keys.
    return anthropic.Anthropic()


def _first_text(response: anthropic.types.Message) -> str:
    return next((b.text for b in response.content if b.type == "text"), "")


def chat_reply(chat_id: int, user_text: str, db_path: str = db.DEFAULT_DB_PATH) -> str:
    """Answer a chat message using the last MAX_HISTORY messages as context."""
    db.add_message(chat_id, "user", user_text, db_path)
    history = db.get_history(chat_id, db_path)
    response = _client().messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=history,
    )
    answer = _first_text(response)
    db.add_message(chat_id, "assistant", answer, db_path)
    return answer


def summarize_url(chat_id: int, url: str, db_path: str = db.DEFAULT_DB_PATH) -> str:
    """Fetch a link, summarize it, and record the exchange in memory.

    Raises tools.ToolError if the page can't be fetched or read.
    """
    page_text = tools.fetch_page_text(url)
    response = _client().messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SUMMARY_PROMPT,
        messages=[{"role": "user", "content": f"URL: {url}\n\n{page_text}"}],
    )
    summary = _first_text(response)
    db.add_message(chat_id, "user", f"Summarize this link: {url}", db_path)
    db.add_message(chat_id, "assistant", summary, db_path)
    return summary
