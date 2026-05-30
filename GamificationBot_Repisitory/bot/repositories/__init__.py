"""Реекспорт репозиторіїв."""
from bot.repositories.achievement import (
    AchievementRepository,
    UserAchievementRepository,
)
from bot.repositories.admin_log import AdminLogRepository
from bot.repositories.base import BaseRepository
from bot.repositories.daily_quest import (
    DailyQuestRepository,
    UserQuestProgressRepository,
)
from bot.repositories.discipline import DisciplineRepository, TopicRepository
from bot.repositories.question import QuestionRepository
from bot.repositories.user import UserRepository
from bot.repositories.user_answer import UserAnswerRepository
from bot.repositories.user_progress import UserProgressRepository

__all__ = [
    "AchievementRepository",
    "AdminLogRepository",
    "BaseRepository",
    "DailyQuestRepository",
    "DisciplineRepository",
    "QuestionRepository",
    "TopicRepository",
    "UserAchievementRepository",
    "UserAnswerRepository",
    "UserProgressRepository",
    "UserQuestProgressRepository",
    "UserRepository",
]
