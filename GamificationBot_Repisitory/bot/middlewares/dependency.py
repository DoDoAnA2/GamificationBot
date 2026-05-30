"""Middleware ін'єкції залежностей — створює AsyncSession і сервіси на запит."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.repositories.achievement import (
    AchievementRepository,
    UserAchievementRepository,
)
from bot.repositories.admin_log import AdminLogRepository
from bot.repositories.daily_quest import (
    DailyQuestRepository,
    UserQuestProgressRepository,
)
from bot.repositories.discipline import DisciplineRepository, TopicRepository
from bot.repositories.question import QuestionRepository
from bot.repositories.user import UserRepository
from bot.repositories.user_answer import UserAnswerRepository
from bot.repositories.user_progress import UserProgressRepository
from bot.services.gamification import GamificationService
from bot.services.leaderboard import LeaderboardService
from bot.services.quest import QuestService
from bot.services.quiz import QuizService
from bot.services.user import UserService


class DependencyMiddleware(BaseMiddleware):
    """Створює AsyncSession і репозиторії/сервіси для кожного оновлення."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        redis,
    ) -> None:
        self.session_factory = session_factory
        self.redis = redis

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with self.session_factory() as session:
            try:
                # Репозиторії
                user_repo = UserRepository(session)
                disc_repo = DisciplineRepository(session)
                topic_repo = TopicRepository(session)
                q_repo = QuestionRepository(session)
                ans_repo = UserAnswerRepository(session)
                prog_repo = UserProgressRepository(session)
                ach_repo = AchievementRepository(session)
                ua_repo = UserAchievementRepository(session)
                dq_repo = DailyQuestRepository(session)
                uq_repo = UserQuestProgressRepository(session)
                admin_log_repo = AdminLogRepository(session)

                # Сервіси
                user_service = UserService(user_repo)
                gamification = GamificationService(
                    user_repo=user_repo,
                    progress_repo=prog_repo,
                    answer_repo=ans_repo,
                    achievement_repo=ach_repo,
                    user_achievement_repo=ua_repo,
                )
                quiz_service = QuizService(q_repo, ans_repo, gamification)
                leaderboard_service = LeaderboardService(prog_repo, self.redis)
                quest_service = QuestService(dq_repo, uq_repo, prog_repo)

                # Прокидаємо в обробники через data-словник aiogram
                data.update({
                    "session": session,
                    "user_repo": user_repo,
                    "discipline_repo": disc_repo,
                    "topic_repo": topic_repo,
                    "question_repo": q_repo,
                    "user_answer_repo": ans_repo,
                    "user_progress_repo": prog_repo,
                    "achievement_repo": ach_repo,
                    "user_achievement_repo": ua_repo,
                    "daily_quest_repo": dq_repo,
                    "user_quest_progress_repo": uq_repo,
                    "admin_log_repo": admin_log_repo,
                    "user_service": user_service,
                    "quiz_service": quiz_service,
                    "gamification_service": gamification,
                    "leaderboard_service": leaderboard_service,
                    "quest_service": quest_service,
                })

                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise
