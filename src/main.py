from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
import httpx

from src.api import health, webhooks
from src.config.settings import get_settings
from src.telegram.client import TelegramClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    settings = get_settings()
    async with httpx.AsyncClient(base_url=settings.telegram_api_url, timeout=10) as http:
        app.state.telegram = TelegramClient(
            http,
            settings.telegram_bot_token.get_secret_value(),
            settings.telegram_chat_id,
        )
        yield


app = FastAPI(title="alert-notifier", lifespan=lifespan)
app.include_router(health.router)
app.include_router(webhooks.router)
