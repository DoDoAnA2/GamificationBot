"""Middleware журналювання оновлень."""
from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.core.logging import get_logger

log = get_logger("aiogram")


class LoggingMiddleware(BaseMiddleware):
    """Логує тип події, user_id і час обробки."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        start = time.monotonic()
        meta: dict[str, Any] = {"event_type": type(event).__name__}

        if isinstance(event, Message):
            meta["user_id"] = event.from_user.id if event.from_user else None
            meta["text"] = (event.text or "")[:80]
        elif isinstance(event, CallbackQuery):
            meta["user_id"] = event.from_user.id if event.from_user else None
            meta["data"] = event.data

        try:
            result = await handler(event, data)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            log.info("update_handled", elapsed_ms=elapsed_ms, **meta)
            return result
        except Exception as exc:
            elapsed_ms = int((time.monotonic() - start) * 1000)
            log.exception("update_failed", elapsed_ms=elapsed_ms,
                          error=str(exc), **meta)
            raise
