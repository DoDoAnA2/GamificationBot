"""Юніт-тести системи стріків."""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import AsyncMock

import pytest

from bot.models.user import User
from bot.services.gamification import GamificationService


def _make_service():
    """Створює GamificationService з мок-репозиторіями (для unit-тестів стріку)."""
    return GamificationService(
        user_repo=AsyncMock(session=AsyncMock(flush=AsyncMock())),
        progress_repo=AsyncMock(),
        answer_repo=AsyncMock(),
        achievement_repo=AsyncMock(),
        user_achievement_repo=AsyncMock(),
    )


@pytest.mark.asyncio
async def test_first_activity_starts_streak():
    """Перша активність ставить стрік 1."""
    user = User(id=1, current_streak=0, max_streak=0,
                last_active_date=None, streak_shields=1)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 1
    assert not broken
    assert user.current_streak == 1
    assert user.max_streak == 1


@pytest.mark.asyncio
async def test_same_day_does_not_change_streak():
    """Повторна активність у той самий день не міняє стрік."""
    today = date.today()
    user = User(id=1, current_streak=5, max_streak=5,
                last_active_date=today, streak_shields=1)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 5
    assert not broken


@pytest.mark.asyncio
async def test_consecutive_day_increments():
    """Активність на наступний день інкрементує стрік."""
    yesterday = date.today() - timedelta(days=1)
    user = User(id=1, current_streak=5, max_streak=5,
                last_active_date=yesterday, streak_shields=1)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 6
    assert not broken
    assert user.max_streak == 6


@pytest.mark.asyncio
async def test_two_day_gap_with_shield_saves_streak():
    """Дводенна перерва з'їдає бронежилет, але стрік збережено."""
    two_days_ago = date.today() - timedelta(days=2)
    user = User(id=1, current_streak=10, max_streak=10,
                last_active_date=two_days_ago, streak_shields=1)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 11
    assert not broken
    assert user.streak_shields == 0  # шит витратився


@pytest.mark.asyncio
async def test_two_day_gap_without_shield_breaks():
    """Дводенна перерва без шита обнуляє стрік."""
    two_days_ago = date.today() - timedelta(days=2)
    user = User(id=1, current_streak=10, max_streak=10,
                last_active_date=two_days_ago, streak_shields=0)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 1
    assert broken
    assert user.max_streak == 10  # рекорд не вщухнув


@pytest.mark.asyncio
async def test_long_gap_resets_streak():
    """Тиждень без активності обнуляє стрік незалежно від шита."""
    week_ago = date.today() - timedelta(days=7)
    user = User(id=1, current_streak=20, max_streak=20,
                last_active_date=week_ago, streak_shields=1)
    service = _make_service()
    streak, broken = await service.update_streak(user)
    assert streak == 1
    assert broken
