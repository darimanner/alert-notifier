# AGENTS.md

alert-notifier receives alerts on an HTTP webhook and forwards them to a Telegram chat through the Bot API. FastAPI app, Python 3.14, managed with uv, shipped as a Docker image.

## Commands

```bash
uv sync
uv run fastapi dev src/main.py
uv run ruff check . --fix
uv run ruff format .
uv run pytest
uv run pre-commit run --all-files
docker compose up --build
```

## Layout

- `src/main.py`: app wiring, the lifespan owns the shared `httpx.AsyncClient`
- `src/config/settings.py`: `Settings` from env and `.env`, accessed through `get_settings()`
- `src/api/`: routers (`health`, `webhooks`) and dependencies (`deps.py`)
- `src/schemas/`: request models, one module per source, each renders its message with `to_text()`. `alertmanager.py` also covers Grafana, which sends the same format with extra fields
- `src/telegram/client.py`: thin Bot API client, the only place that talks to Telegram
- `docker/`: Docker build files. The build context is the repository root, see `compose.yaml`
- `tests/`: API tests with dependency overrides, no network

## Rules

- Routers stay thin: validate input, call a client or service, map errors to HTTP codes.
- New alert sources (Sentry, Uptime Kuma and so on) get their own schema and route under `/webhooks/`, then reuse `TelegramClient`.
- Every webhook route depends on `verify_webhook_secret`. Compare secrets with `secrets.compare_digest` only.
- The bot token is part of the Bot API URL: never log request URLs, `httpx` errors or settings values.
- Telegram limits a message to 4096 UTF-16 code units. `TelegramClient` cuts longer text, so a big alert group does not fail forever on retries.
- Settings come from environment variables only. Add every new variable to `.env.example`.
- Tests override `get_settings` and `get_telegram` and never call the real Bot API.
- Code is comment free unless the reason cannot be read from the code. Type hints everywhere.

## Commits

Imperative mood, subject line under 72 characters, everything in English.
