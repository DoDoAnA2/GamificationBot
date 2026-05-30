"""Сервіс лідерборду з кешуванням у Redis."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from redis.asyncio import Redis

from bot.repositories.user_progress import UserProgressRepository

CACHE_TTL_SECONDS = 300  # 5 хв


@dataclass
class LeaderboardEntry:
    """Один запис у рейтингу."""
    user_id: int
    username: str | None
    first_name: str | None
    xp: int
    level: int


class LeaderboardService:
    """Топ-N з кешем у Redis. Інвалідація — пасивна по TTL."""

    def __init__(
        self,
        progress_repo: UserProgressRepository,
        redis: Redis,
    ) -> None:
        self.progress_repo = progress_repo
        self.redis = redis

    @staticmethod
    def _cache_key(window: str, discipline_id: int | None) -> str:
        disc_part = str(discipline_id) if discipline_id is not None else "all"
        return f"leaderboard:{window}:{disc_part}"

    async def get_top(
        self,
        n: int = 10,
        discipline_id: int | None = None,
        window: str = "all",  # "week" | "month" | "all"
    ) -> list[LeaderboardEntry]:
        cache_key = self._cache_key(window, discipline_id)
        cached = await self.redis.get(cache_key)
        if cached:
            try:
                data = json.loads(cached)
                return [LeaderboardEntry(**item) for item in data]
            except Exception:  # noqa: BLE001
                pass  # ігноруємо помилку кешу — підемо в БД

        since = self._window_since(window)
        rows = await self.progress_repo.top_n(
            n=n, discipline_id=discipline_id, since=since
        )
        result = [
            LeaderboardEntry(
                user_id=u.id,
                username=u.username,
                first_name=u.first_name,
                xp=p.xp,
                level=p.level,
            )
            for u, p in rows
        ]

        await self.redis.set(
            cache_key,
            json.dumps([asdict(r) for r in result], ensure_ascii=False),
            ex=CACHE_TTL_SECONDS,
        )
        return result

    async def get_user_rank(self, user_id: int, discipline_id: int) -> int | None:
        return await self.progress_repo.get_user_rank(user_id, discipline_id)

    @staticmethod
    def _window_since(window: str) -> datetime | None:
        now = datetime.now(timezone.utc)
        if window == "week":
            return now - timedelta(days=7)
        if window == "month":
            return now - timedelta(days=30)
        return None
