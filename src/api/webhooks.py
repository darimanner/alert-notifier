from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
import httpx

from src.api.deps import get_telegram, verify_webhook_secret
from src.schemas.alert import Alert
from src.schemas.alertmanager import AlertmanagerGroup
from src.telegram.client import TelegramClient

router = APIRouter(
    prefix="/webhooks",
    tags=["webhooks"],
    dependencies=[Depends(verify_webhook_secret)],
)

Telegram = Annotated[TelegramClient, Depends(get_telegram)]


async def _deliver(telegram: TelegramClient, text: str) -> dict[str, str]:
    try:
        await telegram.send_message(text)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Failed to deliver the alert to Telegram"
        ) from exc
    return {"status": "sent"}


@router.post("/alerts")
async def receive_alert(alert: Alert, telegram: Telegram) -> dict[str, str]:
    return await _deliver(telegram, alert.to_text())


@router.post("/alertmanager")
async def receive_alertmanager(
    group: AlertmanagerGroup, telegram: Telegram
) -> dict[str, str]:
    return await _deliver(telegram, group.to_text())
