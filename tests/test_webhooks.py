from collections.abc import Iterator

from fastapi.testclient import TestClient
import httpx
import pytest

from src.api.deps import get_telegram
from src.config.settings import Settings, get_settings
from src.main import app

SECRET = "test-webhook-secret"
URL = "/webhooks/alerts"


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


@pytest.mark.parametrize("headers", [{}, {"X-Webhook-Secret": "wrong-secret"}])
def test_request_without_valid_secret_is_rejected(client, telegram, headers):
    response = client.post(URL, headers=headers, json={"title": "Test"})

    assert response.status_code == 401
    assert telegram.messages == []


def test_telegram_failure_returns_bad_gateway(client, telegram):
    telegram.error = httpx.ConnectError("unreachable")

    response = client.post(
        URL, headers={"X-Webhook-Secret": SECRET}, json={"title": "Test"}
    )

    assert response.status_code == 502
