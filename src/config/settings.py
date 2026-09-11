from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    webhook_secret: SecretStr = Field(min_length=16)
    telegram_bot_token: SecretStr
    telegram_chat_id: str
    telegram_api_url: str = "https://api.telegram.org"


@lru_cache
def get_settings() -> Settings:
    return Settings()
