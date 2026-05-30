"""Базовий узагальнений репозиторій з типовими CRUD-операціями."""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.base import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """Узагальнений репозиторій. Конкретні наслідують і додають свої методи."""

    model: type[T]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, id_: int) -> T | None:
        """Отримати запис за PK або None."""
        return await self.session.get(self.model, id_)

    async def get_strict(self, id_: int) -> T:
        """Отримати запис за PK або кинути ValueError."""
        obj = await self.get(id_)
        if obj is None:
            raise ValueError(f"{self.model.__name__} id={id_} не знайдено")
        return obj

    async def list(self, **filters: Any) -> list[T]:
        """Вибірка з простими рівностями."""
        stmt = select(self.model)
        for col, val in filters.items():
            stmt = stmt.where(getattr(self.model, col) == val)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **data: Any) -> T:
        """Створити новий запис."""
        obj = self.model(**data)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, obj: T, **data: Any) -> T:
        """Оновити поля об'єкта."""
        for key, value in data.items():
            setattr(obj, key, value)
        await self.session.flush()
        return obj

    async def delete(self, obj: T) -> None:
        """Видалити об'єкт."""
        await self.session.delete(obj)
        await self.session.flush()

    async def delete_by_id(self, id_: int) -> int:
        """Видалити за PK; повертає кількість видалених рядків."""
        stmt = delete(self.model).where(self.model.id == id_)  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        return result.rowcount or 0
