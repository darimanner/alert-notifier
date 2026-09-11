# alert-notifier

Webhook service that receives alerts over HTTP and forwards them to a Telegram chat through a bot.

## How it works

`POST /webhooks/alerts` accepts a JSON alert, checks the `X-Webhook-Secret` header and sends a formatted message to the configured chat.

```json
{
  "title": "Disk almost full",
  "message": "db-1 has 2% free space",
  "severity": "critical",
  "source": "grafana"
}
```

Only `title` is required. `severity` is one of `info`, `warning` or `critical` and defaults to `info`.

| Response | Meaning |
| --- | --- |
| `200` | alert delivered to Telegram |
| `401` | missing or wrong `X-Webhook-Secret` |
| `422` | invalid payload |
| `502` | Telegram did not accept the message |

## Configuration

Copy `.env.example` to `.env` and fill it in:

| Variable | Description |
| --- | --- |
| `WEBHOOK_SECRET` | shared secret that callers send in `X-Webhook-Secret`, at least 16 characters |
| `TELEGRAM_BOT_TOKEN` | bot token from `@BotFather` |
| `TELEGRAM_CHAT_ID` | id of the chat, group or channel the bot posts to |

## Run locally

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pre-commit install
uv run fastapi dev src/main.py
```

Send a test alert:

```bash
curl -X POST http://127.0.0.1:8000/webhooks/alerts \
  -H "X-Webhook-Secret: $WEBHOOK_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test alert", "severity": "info"}'
```

## Run with Docker

```bash
docker compose up --build
```

## Checks

```bash
uv run ruff check .
uv run ruff format .
uv run pytest
```

## Layout

```
src/
  api/          routers and dependencies
  config/       settings from environment
  schemas/      alert payloads
  telegram/     Bot API client
  main.py
tests/
docker/         Docker build files
compose.yaml
```
