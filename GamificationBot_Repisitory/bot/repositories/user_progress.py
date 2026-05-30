"""Репозиторій прогресу користувача та лідерборду."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import desc, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from bot.models.user import User
from bot.models.user_progress import UserProgress
from bot.repositories.base import BaseRepository


class UserProgressRepository(BaseRepository[UserProgress]):
    model = UserProgress

    async def get_for(self, user_id: int, discipline_id: int) -> UserProgress | None:
        stmt = select(UserProgress).where(
            (UserProgress.user_id == user_id)
            & (UserProgress.discipline_id == discipline_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_or_create(
        self, user_id: int, discipline_id: int
    ) -> UserProgress:
        progress = await self.get_for(user_id, discipline_id)
        if progress is not None:
            return progress
        progress = UserProgress(user_id=user_id, discipline_id=discipline_id)
        self.session.add(progress)
        await self.session.flush()
        return progress

    async def add_xp(
        self,
        user_id: int,
        discipline_id: int,
        xp: int,
        is_correct: bool,
    ) -> UserProgress:
        """Атомарно нараховує XP і оновлює статистику відповідей."""
        progress = await self.get_or_create(user_id, discipline_id)
        progress.xp += xp
        progress.answers_total += 1
        if is_correct:
            progress.answers_correct += 1
        progress.accuracy = (
            progress.answers_correct / progress.answers_total
            if progress.answers_total else 0.0
        )
        await self.session.flush()
        return progress

    async def increment_sessions(self, user_id: int, discipline_id: int) -> None:
        progress = await self.get_or_create(user_id, discipline_id)
        progress.sessions_completed += 1
        await self.session.flush()

    async def list_for_user(self, user_id: int) -> list[UserProgress]:
        stmt = select(UserProgress).where(UserProgress.user_id == user_id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def top_n(
        self,
        n: int = 10,
        discipline_id: int | None = None,
        since: datetime | None = None,
    ) -> list[tuple[User, UserProgress]]:
        """Повертає топ-N (User, UserProgress) за XP. since — фільтр updated_at."""
        stmt = (
            select(User, UserProgress)
            .join(UserProgress, UserProgress.user_id == User.id)
            .order_by(desc(UserProgress.xp))
            .limit(n)
        )
        if discipline_id is not None:
            stmt = stmt.where(UserProgress.discipline_id == discipline_id)
        if since is not None:
            stmt = stmt.where(UserProgress.updated_at >= since)
        result = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]

    async def get_user_rank(self, user_id: int, discipline_id: int) -> int | None:
        """Повертає позицію користувача в загальному рейтингу за дисципліною."""
        # Підзапит з ROW_NUMBER() OVER ORDER BY xp DESC
        ranked = (
            select(
                UserProgress.user_id,
                func.row_number().over(
                    order_by=desc(UserProgress.xp)
                ).label("rank"),
            )
            .where(UserProgress.discipline_id == discipline_id)
            .subquery()
        )
        stmt = select(ranked.c.rank).where(ranked.c.user_id == user_id)
        rank = (await self.session.execute(stmt)).scalar_one_or_none()
        return int(rank) if rank is not None else None
