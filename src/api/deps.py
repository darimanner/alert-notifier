import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from src.config.settings import Settings, get_settings
from src.telegram.client import TelegramClient


async def verify_webhook_secret(
    settings: Annotated[Settings, Depends(get_settings)],
    x_webhook_secret: Annotated[str, Header()] = "",
) -> None:
    expected = settings.webhook_secret.get_secret_value().encode()
    if not secrets.compare_digest(x_webhook_secret.encode(), expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook secret")


def get_telegram(request: Request) -> TelegramClient:
    return request.app.state.telegram
