import httpx

# Telegram counts UTF-16 code units, so an emoji takes two.
MAX_MESSAGE_UNITS = 4096


def _fit(text: str) -> str:
    # "replace" covers half of an emoji, which JS callers can send after slicing a string.
    encoded = text.encode("utf-16-le", "replace")
    if len(encoded) <= MAX_MESSAGE_UNITS * 2:
        return encoded.decode("utf-16-le")
    return encoded[: (MAX_MESSAGE_UNITS - 3) * 2].decode("utf-16-le", "ignore") + "..."


class TelegramClient:
    def __init__(self, http: httpx.AsyncClient, token: str, chat_id: str) -> None:
        self._http = http
        self._token = token
        self._chat_id = chat_id

    async def send_message(self, text: str) -> None:
        response = await self._http.post(
            f"/bot{self._token}/sendMessage",
            json={"chat_id": self._chat_id, "text": _fit(text)},
        )
        response.raise_for_status()
