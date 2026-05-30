"""Реекспорт усіх роутерів."""
from bot.handlers import admin, leaderboard, profile, quests, quiz, settings, start

routers = [
    start.router,
    quiz.router,
    profile.router,
    leaderboard.router,
    quests.router,
    settings.router,
    admin.router,
]

__all__ = ["routers"]
