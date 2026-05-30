"""Конфігурація застосунку з .env через Pydantic Settings."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSettings(BaseSettings):
    """Налаштування Telegram-бота."""
    token: str = Field(alias="BOT_TOKEN")
    parse_mode: str = Field(default="HTML", alias="BOT_PARSE_MODE")
    use_webhook: bool = Field(default=False, alias="BOT_USE_WEBHOOK")
    webhook_url: str = Field(default="", alias="BOT_WEBHOOK_URL")
    webhook_port: int = Field(default=8080, alias="BOT_WEBHOOK_PORT")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class PostgresSettings(BaseSettings):
    """Налаштування PostgreSQL."""
    host: str = Field(alias="POSTGRES_HOST")
    port: int = Field(default=5432, alias="POSTGRES_PORT")
    user: str = Field(alias="POSTGRES_USER")
    password: str = Field(alias="POSTGRES_PASSWORD")
    db: str = Field(alias="POSTGRES_DB")

    @property
    def dsn(self) -> str:
        return (f"postgresql+asyncpg://{self.user}:{self.password}"
                f"@{self.host}:{self.port}/{self.db}")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class RedisSettings(BaseSettings):
    """Налаштування Redis."""
    host: str = Field(alias="REDIS_HOST")
    port: int = Field(default=6379, alias="REDIS_PORT")
    db: int = Field(default=0, alias="REDIS_DB")

    @property
    def dsn(self) -> str:
        return f"redis://{self.host}:{self.port}/{self.db}"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class AppSettings(BaseSettings):
    """Загальні налаштування застосунку."""
    timezone: str = Field(default="Europe/Kyiv", alias="APP_TIMEZONE")
    log_level: str = Field(default="INFO", alias="APP_LOG_LEVEL")
    admin_ids_raw: str = Field(default="", alias="APP_ADMIN_IDS")

    @property
    def admin_ids(self) -> list[int]:
        if not self.admin_ids_raw:
            return []
        return [int(x.strip()) for x in self.admin_ids_raw.split(",") if x.strip()]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class Settings:
    """Агрегатор усіх груп налаштувань."""
    def __init__(self) -> None:
        self.bot = BotSettings()         # type: ignore[call-arg]
        self.pg = PostgresSettings()     # type: ignore[call-arg]
        self.redis = RedisSettings()     # type: ignore[call-arg]
        self.app = AppSettings()         # type: ignore[call-arg]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Кешований сінглтон налаштувань."""
    return Settings()
