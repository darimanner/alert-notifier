from collections.abc import Iterator

from fastapi.testclient import TestClient
import httpx
import pytest

from src.api.deps import get_telegram
from src.config.settings import Settings, get_settings
from src.main import app

SECRET = "test-webhook-secret"
URL = "/webhooks/alerts"
ALERTMANAGER_URL = "/webhooks/alertmanager"


class FakeTelegram:
    def __init__(self) -> None:
        self.messages: list[str] = []
        self.error: Exception | None = None

    async def send_message(self, text: str) -> None:
        if self.error:
            raise self.error
        self.messages.append(text)


@pytest.fixture
def telegram() -> Iterator[FakeTelegram]:
    fake = FakeTelegram()
    app.dependency_overrides[get_settings] = lambda: Settings(
        webhook_secret=SECRET, telegram_bot_token="token", telegram_chat_id="1"
    )
    app.dependency_overrides[get_telegram] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client(telegram: FakeTelegram) -> TestClient:
    return TestClient(app)


def test_alert_is_forwarded_to_telegram(client, telegram):
    response = client.post(
        URL,
        headers={"X-Webhook-Secret": SECRET},
        json={
            "title": "Disk almost full",
            "message": "db-1 has 2% free space",
            "severity": "critical",
            "source": "grafana",
        },
    )

    assert response.status_code == 200
    assert telegram.messages == [
        "[CRITICAL] Disk almost full\ndb-1 has 2% free space\nSource: grafana"
    ]


def test_long_message_is_accepted(client, telegram):
    response = client.post(
        URL,
        headers={"X-Webhook-Secret": SECRET},
        json={"title": "Test", "message": "a" * 5000},
    )

    assert response.status_code == 200


def test_alertmanager_group_is_sent_as_one_message(client, telegram):
    response = client.post(
        ALERTMANAGER_URL,
        headers={"X-Webhook-Secret": SECRET},
        json={
            "version": "4",
            "status": "firing",
            "receiver": "telegram",
            "alerts": [
                {
                    "status": "firing",
                    "labels": {"alertname": "DiskFull", "severity": "critical"},
                    "annotations": {"summary": "db-1 has 2% free space"},
                    "startsAt": "2026-12-22T10:00:00Z",
                },
                {
                    "status": "resolved",
                    "labels": {"alertname": "HighLoad"},
                    "annotations": {"description": "load is back to normal"},
                },
                {"status": "firing"},
            ],
        },
    )

    assert response.status_code == 200
    assert telegram.messages == [
        "[FIRING] DiskFull (critical)\ndb-1 has 2% free space\n\n"
        "[RESOLVED] HighLoad\nload is back to normal\n\n"
        "[FIRING] Unnamed alert"
    ]


def test_alertmanager_group_without_alerts_is_invalid(client, telegram):
    response = client.post(
        ALERTMANAGER_URL, headers={"X-Webhook-Secret": SECRET}, json={"alerts": []}
    )

    assert response.status_code == 422
    assert telegram.messages == []


@pytest.mark.parametrize("url", [URL, ALERTMANAGER_URL])
@pytest.mark.parametrize("headers", [{}, {"X-Webhook-Secret": "wrong-secret"}])
def test_request_without_valid_secret_is_rejected(client, telegram, headers, url):
    response = client.post(url, headers=headers, json={"title": "Test"})

    assert response.status_code == 401
    assert telegram.messages == []


def test_telegram_failure_returns_bad_gateway(client, telegram):
    telegram.error = httpx.ConnectError("unreachable")

    response = client.post(
        URL, headers={"X-Webhook-Secret": SECRET}, json={"title": "Test"}
    )

    assert response.status_code == 502
