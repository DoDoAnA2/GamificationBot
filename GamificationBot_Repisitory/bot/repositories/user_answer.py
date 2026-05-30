"""Репозиторій відповідей користувача."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from bot.models.user_answer import UserAnswer
from bot.repositories.base import BaseRepository


class UserAnswerRepository(BaseRepository[UserAnswer]):
    model = UserAnswer

    async def record(
        self,
        user_id: int,
        question_id: int,
        is_correct: bool,
        response_time_ms: int = 0,
    ) -> UserAnswer:
        ans = UserAnswer(
            user_id=user_id,
            question_id=question_id,
            is_correct=is_correct,
            response_time_ms=response_time_ms,
        )
        self.session.add(ans)
        await self.session.flush()
        return ans

    async def list_for_user(self, user_id: int, since: datetime | None = None) -> list[UserAnswer]:
        stmt = select(UserAnswer).where(UserAnswer.user_id == user_id)
        if since is not None:
            stmt = stmt.where(UserAnswer.answered_at >= since)
        return list((await self.session.execute(stmt)).scalars().all())
