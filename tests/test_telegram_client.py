import asyncio
import json

import httpx
import pytest

from src.telegram.client import MAX_MESSAGE_UNITS, TelegramClient


def send(text: str, status_code: int = 200) -> httpx.Request:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code, json={"ok": status_code == 200})

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="https://telegram.test", transport=httpx.MockTransport(handler)
        ) as http:
            await TelegramClient(http, "123:token", "42").send_message(text)

    asyncio.run(run())
    return requests[0]


def test_message_is_posted_to_the_bot_api():
    request = send("hello")

    assert str(request.url) == "https://telegram.test/bot123:token/sendMessage"
    assert json.loads(request.content) == {"chat_id": "42", "text": "hello"}


def test_half_of_an_emoji_does_not_break_sending():
    assert json.loads(send("fire \ud83d").content)["text"] == "fire ?"


def test_bot_api_error_is_raised():
    with pytest.raises(httpx.HTTPStatusError):
        send("hello", status_code=429)


@pytest.mark.parametrize("text", ["a" * 5000, "a" + "\N{FIRE}" * 5000])
def test_long_message_is_cut_to_the_telegram_limit(text):
    sent = json.loads(send(text).content)["text"]

    assert len(sent.encode("utf-16-le")) // 2 <= MAX_MESSAGE_UNITS
    assert sent.endswith("...")
    assert text.startswith(sent.removesuffix("..."))
