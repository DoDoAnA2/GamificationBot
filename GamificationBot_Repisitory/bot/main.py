"""Точка входу Telegram-бота."""
from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.core.config import get_settings
from bot.core.db import make_engine, make_session_factory
from bot.core.logging import get_logger, setup_logging
from bot.core.redis import make_fsm_storage, make_redis
from bot.handlers import routers
from bot.middlewares import (
    DependencyMiddleware,
    LoggingMiddleware,
    ThrottlingMiddleware,
)


async def main() -> None:
    setup_logging()
    log = get_logger("bot.main")

    settings = get_settings()
    log.info("starting", webhook=settings.bot.use_webhook)

    # Інфраструктура
    engine = make_engine()
    session_factory = make_session_factory(engine)
    redis = make_redis()
    fsm_storage = make_fsm_storage(redis)

    # Bot + Dispatcher
    bot = Bot(
        token=settings.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=fsm_storage)

    # Middleware (порядок важить!)
    dp.update.middleware(LoggingMiddleware())
    dp.message.middleware(ThrottlingMiddleware(rate=0.3))
    dp.callback_query.middleware(ThrottlingMiddleware(rate=0.3))
    dp.update.middleware(DependencyMiddleware(session_factory, redis))

    # Реєстрація роутерів
    for router in routers:
        dp.include_router(router)

    # Запуск
    try:
        if settings.bot.use_webhook:
            log.warning("webhook mode is configured but launcher uses polling here; "
                        "вебхук-сервер потрібно запускати окремо")
        await bot.delete_webhook(drop_pending_updates=True)
        log.info("polling started")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        await redis.aclose()
        await engine.dispose()
        log.info("shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())
