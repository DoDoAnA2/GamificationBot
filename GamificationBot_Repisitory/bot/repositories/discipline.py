"""Репозиторій дисциплін і тем."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from bot.models.discipline import Discipline
from bot.models.topic import Topic
from bot.repositories.base import BaseRepository


class DisciplineRepository(BaseRepository[Discipline]):
    model = Discipline

    async def list_active(self, language: str = "uk") -> list[Discipline]:
        stmt = (
            select(Discipline)
            .where(Discipline.is_active.is_(True))
            .where(Discipline.language == language)
            .order_by(Discipline.name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def by_slug(self, slug: str) -> Discipline | None:
        stmt = select(Discipline).where(Discipline.slug == slug)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def with_topics(self, discipline_id: int) -> Discipline | None:
        stmt = (
            select(Discipline)
            .options(selectinload(Discipline.topics))
            .where(Discipline.id == discipline_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()


class TopicRepository(BaseRepository[Topic]):
    model = Topic

    async def list_for_discipline(self, discipline_id: int) -> list[Topic]:
        stmt = (
            select(Topic)
            .where(Topic.discipline_id == discipline_id)
            .order_by(Topic.position, Topic.name)
        )
        return list((await self.session.execute(stmt)).scalars().all())
