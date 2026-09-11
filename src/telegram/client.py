import httpx


class TelegramClient:
    def __init__(self, http: httpx.AsyncClient, token: str, chat_id: str) -> None:
        self._http = http
        self._token = token
        self._chat_id = chat_id

    async def send_message(self, text: str) -> None:
        response = await self._http.post(
            f"/bot{self._token}/sendMessage",
            json={"chat_id": self._chat_id, "text": text},
        )
        response.raise_for_status()
