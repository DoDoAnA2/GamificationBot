"""Репозиторій щоденних квестів і прогресу користувачів."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from bot.models.daily_quest import DailyQuest
from bot.models.user_quest_progress import UserQuestProgress
from bot.repositories.base import BaseRepository


class DailyQuestRepository(BaseRepository[DailyQuest]):
    model = DailyQuest

    async def list_for_date(self, target: date) -> list[DailyQuest]:
        stmt = select(DailyQuest).where(DailyQuest.valid_date == target)
        return list((await self.session.execute(stmt)).scalars().all())


class UserQuestProgressRepository(BaseRepository[UserQuestProgress]):
    model = UserQuestProgress

    async def get(self, user_id: int, quest_id: int) -> UserQuestProgress | None:  # type: ignore[override]
        stmt = select(UserQuestProgress).where(
            (UserQuestProgress.user_id == user_id)
            & (UserQuestProgress.quest_id == quest_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_or_create(self, user_id: int, quest_id: int) -> UserQuestProgress:
        progress = await self.get(user_id, quest_id)
        if progress is not None:
            return progress
        progress = UserQuestProgress(user_id=user_id, quest_id=quest_id)
        self.session.add(progress)
        await self.session.flush()
        return progress

    async def active_for_user(
        self, user_id: int, target: date
    ) -> list[UserQuestProgress]:
        stmt = (
            select(UserQuestProgress)
            .options(selectinload(UserQuestProgress.quest))
            .join(DailyQuest, DailyQuest.id == UserQuestProgress.quest_id)
            .where(UserQuestProgress.user_id == user_id)
            .where(DailyQuest.valid_date == target)
        )
        return list((await self.session.execute(stmt)).scalars().all())
