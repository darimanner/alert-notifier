# alert-notifier

[![CI](https://github.com/darimanner/alert-notifier/actions/workflows/ci.yml/badge.svg)](https://github.com/darimanner/alert-notifier/actions/workflows/ci.yml)
![Python 3.14](https://img.shields.io/badge/python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

Small webhook service that delivers alerts to a Telegram chat. It accepts
notifications from Prometheus Alertmanager and Grafana as they are, and a simple
JSON format for your own scripts, cron jobs and n8n workflows.

```mermaid
flowchart LR
    AM[Alertmanager] -->|/webhooks/alertmanager| N[alert-notifier]
    G[Grafana] -->|/webhooks/alertmanager| N
    S[Scripts, cron, n8n] -->|/webhooks/alerts| N
    N -->|Bot API| T[Telegram chat]
```

A message in the chat looks like this:

```
[FIRING] DiskFull (critical)
db-1 has 2% free space

[RESOLVED] HighLoad
load is back to normal
```

## Quick start

You need a bot token from [@BotFather](https://t.me/BotFather) and the id of a
chat the bot can post to.

```bash
cp .env.example .env   # then fill it in
docker compose up --build -d
```

Send a test alert, with the secret from your `.env`:

```bash
curl -X POST http://localhost:8000/webhooks/alerts \
  -H "X-Webhook-Secret: <your WEBHOOK_SECRET>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test alert", "message": "It works", "severity": "info"}'
```

| Variable | Description |
| --- | --- |
| `WEBHOOK_SECRET` | shared secret that callers send in `X-Webhook-Secret`, at least 16 characters |
| `TELEGRAM_BOT_TOKEN` | bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | id of the chat, group or channel the bot posts to |

The service speaks plain HTTP. If callers reach it over the internet, put it
behind a reverse proxy with TLS, otherwise the secret travels in the clear.

## Connect a source

The secret goes in a custom header, which needs Alertmanager 0.28+ or Grafana 12+.

### Alertmanager

```yaml
receivers:
  - name: telegram
    webhook_configs:
      - url: http://alert-notifier:8000/webhooks/alertmanager
        http_config:
          http_headers:
            X-Webhook-Secret:
              secrets: ["<your WEBHOOK_SECRET>"]
```

### Grafana

Add a contact point of type Webhook with the URL
`http://alert-notifier:8000/webhooks/alertmanager` and an extra header
`X-Webhook-Secret`, or provision it:

```yaml
apiVersion: 1
contactPoints:
  - orgId: 1
    name: alert-notifier
    receivers:
      - uid: alert-notifier
        type: webhook
        settings:
          url: http://alert-notifier:8000/webhooks/alertmanager
          headers:
            X-Webhook-Secret: <your WEBHOOK_SECRET>
```

Both send alerts in groups, and a group becomes one message. The text comes from
the `alertname` and `severity` labels and the `summary` annotation, or
`description` when there is no summary.

### Anything else

`POST /webhooks/alerts` takes one alert:

```json
{
  "title": "Backup failed",
  "message": "pg_dump exited with code 1",
  "severity": "critical",
  "source": "cron"
}
```

Only `title` is required. `severity` is `info` (default), `warning` or `critical`.

## Responses

| Code | Meaning |
| --- | --- |
| `200` | delivered to Telegram |
| `401` | missing or wrong `X-Webhook-Secret` |
| `422` | invalid payload |
| `502` | Telegram is unreachable or refused the message |

The service keeps no queue: on `502` the alert is not stored, and the caller has
to send it again. Text over Telegram's limit of 4096 characters is cut.

`GET /health` answers `200` while the process is up. Interactive API docs are at
`/docs`.

## Development

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pre-commit install
uv run fastapi dev src/main.py
```

```bash
uv run ruff check .
uv run ruff format .
uv run pytest
```

## License

[MIT](LICENSE)
