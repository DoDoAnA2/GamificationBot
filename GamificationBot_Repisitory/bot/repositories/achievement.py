"""Репозиторій досягнень і нагород користувачам."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from bot.models.achievement import Achievement
from bot.models.user_achievement import UserAchievement
from bot.repositories.base import BaseRepository


class AchievementRepository(BaseRepository[Achievement]):
    model = Achievement

    async def by_code(self, code: str) -> Achievement | None:
        stmt = select(Achievement).where(Achievement.code == code)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_all(self) -> list[Achievement]:
        return list((await self.session.execute(select(Achievement))).scalars().all())


class UserAchievementRepository(BaseRepository[UserAchievement]):
    model = UserAchievement

    async def has(self, user_id: int, achievement_id: int) -> bool:
        stmt = select(UserAchievement).where(
            (UserAchievement.user_id == user_id)
            & (UserAchievement.achievement_id == achievement_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none() is not None

    async def award(self, user_id: int, achievement_id: int) -> UserAchievement | None:
        """Спроба видати бейдж. Повертає запис або None, якщо вже отриманий."""
        ua = UserAchievement(user_id=user_id, achievement_id=achievement_id)
        self.session.add(ua)
        try:
            await self.session.flush()
        except IntegrityError:
            await self.session.rollback()
            return None
        return ua

    async def list_for_user(self, user_id: int) -> list[UserAchievement]:
        stmt = (
            select(UserAchievement)
            .options(selectinload(UserAchievement.achievement))
            .where(UserAchievement.user_id == user_id)
            .order_by(UserAchievement.earned_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())
