"""Сервіс роботи з користувачами."""
from __future__ import annotations

from typing import Any

from bot.models.user import User
from bot.repositories.user import UserRepository


class UserService:
    """Реєстрація, оновлення налаштувань, ролей."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    async def get_or_create(
        self,
        telegram_id: int,
        *,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
        language: str | None = None,
    ) -> tuple[User, bool]:
        return await self.user_repo.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            language=language or "uk",
        )

    async def set_language(self, user: User, language: str) -> None:
        if language not in {"uk", "en"}:
            raise ValueError("Підтримувані мови: uk, en")
        user.language = language
        await self.user_repo.session.flush()

    async def update_settings(self, user: User, payload: dict[str, Any]) -> None:
        merged = dict(user.settings or {})
        merged.update(payload)
        user.settings = merged
        await self.user_repo.session.flush()

    async def set_admin(self, user: User, flag: bool) -> None:
        user.is_admin = flag
        await self.user_repo.session.flush()
