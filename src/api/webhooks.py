from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
import httpx

from src.api.deps import get_telegram, verify_webhook_secret
from src.schemas.alert import Alert
from src.telegram.client import TelegramClient

router = APIRouter(
    prefix="/webhooks",
    tags=["webhooks"],
    dependencies=[Depends(verify_webhook_secret)],
)


@router.post("/alerts")
async def receive_alert(
    alert: Alert,
    telegram: Annotated[TelegramClient, Depends(get_telegram)],
) -> dict[str, str]:
    try:
        await telegram.send_message(alert.to_text())
    except httpx.HTTPError as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Failed to deliver the alert to Telegram"
        ) from exc
    return {"status": "sent"}
