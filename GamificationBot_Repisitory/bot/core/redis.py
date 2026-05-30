"""Redis-клієнт і FSM-storage для aiogram."""
from __future__ import annotations

from aiogram.fsm.storage.redis import DefaultKeyBuilder, RedisStorage
from redis.asyncio import Redis

from bot.core.config import get_settings


def make_redis() -> Redis:
    """Створює async Redis-клієнт за налаштуваннями."""
    settings = get_settings()
    return Redis(
        host=settings.redis.host,
        port=settings.redis.port,
        db=settings.redis.db,
        decode_responses=True,
    )


def make_fsm_storage(redis: Redis) -> RedisStorage:
    """FSM-storage для aiogram із префіксом ключів fsm:."""
    return RedisStorage(
        redis=redis,
        key_builder=DefaultKeyBuilder(prefix="fsm", with_destiny=True),
    )
