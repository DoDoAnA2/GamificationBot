"""Сервіс гейміфікації: XP, рівні, бейджі, стріки."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from bot.core.config import get_settings
from bot.models.achievement import Achievement
from bot.models.user import User
from bot.models.user_progress import UserProgress
from bot.repositories.achievement import (
    AchievementRepository,
    UserAchievementRepository,
)
from bot.repositories.user import UserRepository
from bot.repositories.user_answer import UserAnswerRepository
from bot.repositories.user_progress import UserProgressRepository

# ----------------------------------------------------------------------
# Чисті функції (тестуються незалежно)
# ----------------------------------------------------------------------

# Базовий XP за рівнями складності 1..5
BASE_XP_BY_DIFFICULTY: dict[int, int] = {1: 10, 2: 15, 3: 20, 4: 30, 5: 50}


def calculate_xp(
    difficulty: int,
    response_time_ms: int,
    correct_streak_in_session: int,
) -> int:
    """xp = base(difficulty) * time_multiplier * streak_bonus.

    - time_multiplier: 1.3 якщо <5с, 1.0 якщо до 30с, 0.85 якщо повільніше
    - streak_bonus: 1.0 + 0.05*k, але не більше 1.5
    """
    base = BASE_XP_BY_DIFFICULTY.get(difficulty, 10)

    if response_time_ms <= 5_000:
        time_mult = 1.3
    elif response_time_ms <= 30_000:
        time_mult = 1.0
    else:
        time_mult = 0.85

    streak_bonus = min(1.5, 1.0 + 0.05 * max(0, correct_streak_in_session))

    return max(1, int(round(base * time_mult * streak_bonus)))


def level_threshold(level: int) -> int:
    """Поріг XP для досягнення рівня L: 100 * L * (L+1) / 2."""
    return 100 * level * (level + 1) // 2


def level_for_xp(xp: int) -> int:
    """Знаходить найвищий рівень L, для якого threshold(L) <= xp."""
    if xp < level_threshold(1):
        return 0
    # Бінарний пошук
    lo, hi = 1, 1
    while level_threshold(hi) <= xp:
        hi *= 2
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if level_threshold(mid) <= xp:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ----------------------------------------------------------------------
# Перевірка декларативних критеріїв досягнень
# ----------------------------------------------------------------------

@dataclass
class GamificationContext:
    """Контекст події для перевірки бейджів."""
    user: User
    progress: UserProgress | None = None
    correct_in_session: int = 0
    session_finished: bool = False
    daily_xp: int = 0


def check_criterion(criterion: dict[str, Any], ctx: GamificationContext) -> bool:
    """Узагальнений валідатор декларативного критерію бейджа.

    Підтримувані типи:
        {"type":"streak", "metric":"correct_in_session", "threshold":10}
        {"type":"streak", "metric":"daily", "threshold":7}
        {"type":"threshold", "metric":"xp", "value":1000}
        {"type":"threshold", "metric":"level", "value":5}
        {"type":"count", "metric":"sessions", "value":50}
        {"type":"composite", "all":[...]}  — логічне AND
    """
    ctype = criterion.get("type")
    if ctype == "streak":
        metric = criterion.get("metric")
        threshold = int(criterion.get("threshold", 0))
        if metric == "correct_in_session":
            return ctx.correct_in_session >= threshold
        if metric == "daily":
            return ctx.user.current_streak >= threshold
        return False

    if ctype == "threshold":
        metric = criterion.get("metric")
        value = int(criterion.get("value", 0))
        if metric == "xp" and ctx.progress is not None:
            return ctx.progress.xp >= value
        if metric == "level" and ctx.progress is not None:
            return ctx.progress.level >= value
        if metric == "daily_xp":
            return ctx.daily_xp >= value
        return False

    if ctype == "count":
        metric = criterion.get("metric")
        value = int(criterion.get("value", 0))
        if metric == "sessions" and ctx.progress is not None:
            return ctx.progress.sessions_completed >= value
        return False

    if ctype == "composite":
        return all(check_criterion(c, ctx) for c in criterion.get("all", []))

    return False


# ----------------------------------------------------------------------
# Сервіс
# ----------------------------------------------------------------------

@dataclass
class AwardResult:
    """Результат нарахування XP."""
    xp_earned: int
    new_level: int | None
    level_up: bool
    badges: list[Achievement]


class GamificationService:
    """Координує XP, рівні, бейджі, стріки."""

    def __init__(
        self,
        user_repo: UserRepository,
        progress_repo: UserProgressRepository,
        answer_repo: UserAnswerRepository,
        achievement_repo: AchievementRepository,
        user_achievement_repo: UserAchievementRepository,
    ) -> None:
        self.user_repo = user_repo
        self.progress_repo = progress_repo
        self.answer_repo = answer_repo
        self.achievement_repo = achievement_repo
        self.user_achievement_repo = user_achievement_repo

    async def award_xp(
        self,
        user: User,
        discipline_id: int,
        difficulty: int,
        is_correct: bool,
        response_time_ms: int,
        correct_streak_in_session: int = 0,
    ) -> AwardResult:
        """Нараховує XP, оновлює рівень, перевіряє бейджі."""
        if is_correct:
            xp = calculate_xp(difficulty, response_time_ms, correct_streak_in_session)
        else:
            xp = 0

        progress = await self.progress_repo.add_xp(
            user.id, discipline_id, xp, is_correct
        )
        old_level = progress.level
        new_level = level_for_xp(progress.xp)

        level_up = False
        if new_level > old_level:
            progress.level = new_level
            level_up = True

        ctx = GamificationContext(
            user=user,
            progress=progress,
            correct_in_session=correct_streak_in_session,
        )
        new_badges = await self._check_and_award(user, ctx)

        return AwardResult(
            xp_earned=xp,
            new_level=new_level if level_up else None,
            level_up=level_up,
            badges=new_badges,
        )

    async def _check_and_award(
        self, user: User, ctx: GamificationContext
    ) -> list[Achievement]:
        """Проходить по всіх бейджах і видає ті, що задовольняють критерій."""
        all_achievements = await self.achievement_repo.list_all()
        awarded: list[Achievement] = []
        for ach in all_achievements:
            if not check_criterion(ach.criterion, ctx):
                continue
            if await self.user_achievement_repo.has(user.id, ach.id):
                continue
            ua = await self.user_achievement_repo.award(user.id, ach.id)
            if ua is not None:
                awarded.append(ach)
        return awarded

    # ------------------------------------------------------------------
    # Стріки
    # ------------------------------------------------------------------

    async def update_streak(self, user: User) -> tuple[int, bool]:
        """Оновлює стрік. Повертає (current, broken)."""
        tz = ZoneInfo(get_settings().app.timezone)
        today = date.fromisoformat(
            __import__("datetime").datetime.now(tz).date().isoformat()
        )
        last = user.last_active_date

        if last is None:
            user.current_streak = 1
        elif last == today:
            return user.current_streak, False
        elif last == today - timedelta(days=1):
            user.current_streak += 1
        else:
            # Перевіряємо «бронежилет»
            if user.streak_shields > 0 and last == today - timedelta(days=2):
                user.streak_shields -= 1
                user.current_streak += 1  # шит зберіг стрік
            else:
                broken = True
                user.current_streak = 1
                user.last_active_date = today
                if user.current_streak > user.max_streak:
                    user.max_streak = user.current_streak
                return user.current_streak, broken

        user.last_active_date = today
        if user.current_streak > user.max_streak:
            user.max_streak = user.current_streak
        return user.current_streak, False
