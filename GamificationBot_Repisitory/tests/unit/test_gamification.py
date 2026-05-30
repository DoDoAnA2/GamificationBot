"""Юніт-тести для чистих функцій модуля гейміфікації."""
from __future__ import annotations

import pytest

from bot.services.gamification import (
    GamificationContext,
    calculate_xp,
    check_criterion,
    level_for_xp,
    level_threshold,
)


class _FakeProgress:
    def __init__(self, xp: int = 0, level: int = 1, sessions: int = 0) -> None:
        self.xp = xp
        self.level = level
        self.sessions_completed = sessions


class _FakeUser:
    def __init__(self, current_streak: int = 0) -> None:
        self.current_streak = current_streak


# ---------- calculate_xp ---------- #

@pytest.mark.parametrize(
    "difficulty,response_ms,streak,expected_min,expected_max",
    [
        (1, 1000, 0, 13, 13),       # base 10 * 1.3 (швидко) * 1.0 = 13
        (3, 1000, 0, 26, 26),       # base 20 * 1.3 = 26
        (5, 1000, 0, 65, 65),       # base 50 * 1.3 = 65
        (1, 60_000, 0, 8, 9),       # base 10 * 0.85 = 8.5 → 8 або 9
        (3, 15_000, 5, 25, 25),     # base 20 * 1.0 * 1.25 = 25
        (3, 1000, 100, 39, 39),     # streak капається на 1.5 → base 20 * 1.3 * 1.5 = 39
    ],
)
def test_calculate_xp(difficulty, response_ms, streak, expected_min, expected_max):
    """XP лежить у вузькому інтервалі і не виходить за межі мультиплікаторів."""
    xp = calculate_xp(difficulty, response_ms, streak)
    assert expected_min <= xp <= expected_max


def test_calculate_xp_min_one():
    """XP завжди >= 1, навіть для абсурдних вхідних значень."""
    assert calculate_xp(1, 10**9, 0) >= 1


# ---------- level_threshold / level_for_xp ---------- #

def test_level_threshold_known_values():
    assert level_threshold(1) == 100
    assert level_threshold(2) == 300
    assert level_threshold(3) == 600
    assert level_threshold(10) == 5500


def test_level_for_xp_boundaries():
    assert level_for_xp(0) == 0
    assert level_for_xp(99) == 0
    assert level_for_xp(100) == 1
    assert level_for_xp(299) == 1
    assert level_for_xp(300) == 2
    assert level_for_xp(599) == 2
    assert level_for_xp(600) == 3
    assert level_for_xp(5500) == 10
    assert level_for_xp(5499) == 9


def test_level_for_xp_monotone():
    """level_for_xp монотонно неспадає."""
    prev = -1
    for xp in range(0, 20_000, 137):
        cur = level_for_xp(xp)
        assert cur >= prev
        prev = cur


# ---------- check_criterion ---------- #

def test_criterion_streak_in_session_pass():
    ctx = GamificationContext(user=_FakeUser(), correct_in_session=12)
    assert check_criterion(
        {"type": "streak", "metric": "correct_in_session", "threshold": 10}, ctx
    )


def test_criterion_streak_in_session_fail():
    ctx = GamificationContext(user=_FakeUser(), correct_in_session=5)
    assert not check_criterion(
        {"type": "streak", "metric": "correct_in_session", "threshold": 10}, ctx
    )


def test_criterion_threshold_xp():
    ctx = GamificationContext(user=_FakeUser(), progress=_FakeProgress(xp=600))
    assert check_criterion(
        {"type": "threshold", "metric": "xp", "value": 500}, ctx
    )


def test_criterion_threshold_level():
    ctx = GamificationContext(user=_FakeUser(), progress=_FakeProgress(level=10))
    assert check_criterion(
        {"type": "threshold", "metric": "level", "value": 10}, ctx
    )
    assert not check_criterion(
        {"type": "threshold", "metric": "level", "value": 11}, ctx
    )


def test_criterion_count_sessions():
    ctx = GamificationContext(user=_FakeUser(), progress=_FakeProgress(sessions=50))
    assert check_criterion(
        {"type": "count", "metric": "sessions", "value": 50}, ctx
    )


def test_criterion_composite_and():
    ctx = GamificationContext(
        user=_FakeUser(current_streak=10),
        progress=_FakeProgress(level=15, sessions=50),
    )
    assert check_criterion(
        {"type": "composite", "all": [
            {"type": "threshold", "metric": "level", "value": 15},
            {"type": "count", "metric": "sessions", "value": 50},
            {"type": "streak", "metric": "daily", "threshold": 7},
        ]}, ctx,
    )


def test_criterion_composite_failure():
    ctx = GamificationContext(
        user=_FakeUser(current_streak=2),
        progress=_FakeProgress(level=15, sessions=50),
    )
    # стрік недостатній — composite не пройде
    assert not check_criterion(
        {"type": "composite", "all": [
            {"type": "threshold", "metric": "level", "value": 15},
            {"type": "streak", "metric": "daily", "threshold": 7},
        ]}, ctx,
    )


def test_criterion_unknown_type():
    """Невідомий тип критерію має повертати False (а не падати)."""
    ctx = GamificationContext(user=_FakeUser())
    assert not check_criterion({"type": "unknown_xyz"}, ctx)
