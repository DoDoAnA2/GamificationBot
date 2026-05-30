"""Throttling — обмеження частоти повідомлень від одного користувача."""
from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.core.logging import get_logger

log = get_logger("throttling")


class ThrottlingMiddleware(BaseMiddleware):
    """Простий in-memory троттлінг: одне повідомлення на rate секунд на користувача."""

    def __init__(self, rate: float = 0.3) -> None:
        self.rate = rate
        self._last_event: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_id = self._extract_user_id(event)
        if user_id is None:
            return await handler(event, data)

        now = time.monotonic()
        last = self._last_event.get(user_id, 0.0)
        if now - last < self.rate:
            log.warning("throttled", user_id=user_id)
            if isinstance(event, CallbackQuery):
                await event.answer("Зачекайте секунду…", show_alert=False)
            return None

        self._last_event[user_id] = now
        return await handler(event, data)

    @staticmethod
    def _extract_user_id(event: TelegramObject) -> int | None:
        if isinstance(event, Message) and event.from_user is not None:
            return event.from_user.id
        if isinstance(event, CallbackQuery) and event.from_user is not None:
            return event.from_user.id
        return None
