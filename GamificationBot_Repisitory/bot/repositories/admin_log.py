"""Репозиторій журналу адміністративних дій."""
from __future__ import annotations

from typing import Any

from bot.models.admin_log import AdminLog
from bot.repositories.base import BaseRepository


class AdminLogRepository(BaseRepository[AdminLog]):
    model = AdminLog

    async def write(
        self,
        admin_id: int,
        action: str,
        entity_type: str,
        entity_id: int | None = None,
        payload: dict[str, Any] | None = None,
    ) -> AdminLog:
        log = AdminLog(
            admin_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload or {},
        )
        self.session.add(log)
        await self.session.flush()
        return log
