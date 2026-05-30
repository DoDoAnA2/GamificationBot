"""Фоновий воркер: щоденна генерація квестів і нічні нагадування."""
from __future__ import annotations

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from bot.core.config import get_settings
from bot.core.db import make_engine, make_session_factory
from bot.core.logging import get_logger, setup_logging
from bot.repositories.daily_quest import (
    DailyQuestRepository,
    UserQuestProgressRepository,
)
from bot.repositories.user import UserRepository
from bot.repositories.user_progress import UserProgressRepository
from bot.services.quest import QuestService

log = get_logger("worker")


async def generate_daily_quests() -> None:
    """Запускається щодня о 06:00 за Київським часом."""
    settings = get_settings()
    engine = make_engine()
    session_factory = make_session_factory(engine)
    today = datetime.now(ZoneInfo(settings.app.timezone)).date()

    async with session_factory() as session:
        try:
            quest_repo = DailyQuestRepository(session)
            progress_repo = UserQuestProgressRepository(session)
            user_progress_repo = UserProgressRepository(session)
            service = QuestService(quest_repo, progress_repo, user_progress_repo)
            quests = await service.generate_for_date(today, n=3)
            await session.commit()
            log.info("daily_quests_generated", date=str(today),
                     count=len(quests))
        except Exception:
            await session.rollback()
            log.exception("daily_quests_generation_failed")
        finally:
            await engine.dispose()


async def streak_reminder() -> None:
    """Нагадування о 23:30: користувачам, чий стрік під загрозою."""
    settings = get_settings()
    engine = make_engine()
    session_factory = make_session_factory(engine)
    today = datetime.now(ZoneInfo(settings.app.timezone)).date()

    async with session_factory() as session:
        try:
            user_repo = UserRepository(session)
            users = await user_repo.list()
            count = 0
            for u in users:
                if u.current_streak >= 7 and u.last_active_date != today:
                    # У реальній системі — надсилаємо повідомлення через Bot.
                    # Тут лише логуємо для прикладу.
                    log.info("would_send_reminder", user_id=u.id,
                             streak=u.current_streak)
                    count += 1
            log.info("streak_reminders_sent", count=count)
        except Exception:
            log.exception("streak_reminder_failed")
        finally:
            await engine.dispose()


async def main() -> None:
    setup_logging()
    settings = get_settings()
    tz = ZoneInfo(settings.app.timezone)

    scheduler = AsyncIOScheduler(timezone=tz)
    scheduler.add_job(
        generate_daily_quests,
        CronTrigger(hour=6, minute=0, timezone=tz),
        id="generate_daily_quests",
        replace_existing=True,
    )
    scheduler.add_job(
        streak_reminder,
        CronTrigger(hour=23, minute=30, timezone=tz),
        id="streak_reminder",
        replace_existing=True,
    )
    scheduler.start()
    log.info("worker_started", timezone=str(tz))

    # Працюємо нескінченно
    try:
        await asyncio.Event().wait()
    finally:
        scheduler.shutdown()
        log.info("worker_stopped")


if __name__ == "__main__":
    asyncio.run(main())
