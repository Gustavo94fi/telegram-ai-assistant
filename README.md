# Telegram AI Assistant

A Telegram bot powered by Claude that remembers your conversation and can read
and summarize any link you send it. Try it live from your phone — no install
needed.

## Features

- **Conversational AI** — replies with Claude (Anthropic API), keeping context
  from the last 20 messages of your chat.
- **Per-chat memory** — conversation history is stored in SQLite per chat and
  hard-capped, so it never grows without bound. `/reset` wipes it.
- **Link summarization** — paste a URL and the bot fetches the page, extracts
  the text, and returns a bullet-point summary.
- **Robust by design** — every error path answers the user (no silent hangs),
  and a per-user rate limit protects the API key in public demos.

## Architecture

```
bot.py     Telegram handlers, rate limiting, polling loop
brain.py   Claude API calls + memory orchestration
tools.py   URL detection, page fetching, HTML → text
db.py      SQLite persistence (last 20 messages per chat)
```

No webhooks, no servers: the bot uses long polling, so it runs from any
machine with internet access.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Get an Anthropic API key from [platform.claude.com](https://platform.claude.com).
3. Install and configure:

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in your tokens, or export them directly
```

Required environment variables:

| Variable | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token from @BotFather |
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `ANTHROPIC_MODEL` | Optional, defaults to `claude-haiku-4-5` |

## Run

```bash
python bot.py
```

Open your bot in Telegram, send `/start`, and chat away.

## Tests

```bash
pytest -q
ruff check .
```

Tests cover memory persistence and capping, `/reset`, the rate limiter, and
URL/HTML handling — no network or API key required.
