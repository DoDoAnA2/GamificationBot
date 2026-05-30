"""Репозиторій користувачів."""
from __future__ import annotations

from sqlalchemy import select

from bot.models.user import User
from bot.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """CRUD + специфічні запити для користувачів."""
    model = User

    async def by_telegram_id(self, telegram_id: int) -> User | None:
        """Telegram ID збігається з PK, тому це просто .get()."""
        return await self.get(telegram_id)

    async def list_admins(self) -> list[User]:
        result = await self.session.execute(
            select(User).where(User.is_admin.is_(True))
        )
        return list(result.scalars().all())

    async def get_or_create(
        self,
        telegram_id: int,
        *,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
        language: str = "uk",
    ) -> tuple[User, bool]:
        """Повертає (user, created)."""
        user = await self.by_telegram_id(telegram_id)
        if user is not None:
            return user, False
        user = User(
            id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            language=language,
        )
        self.session.add(user)
        await self.session.flush()
        return user, True
