"""Модель щоденного квеста."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Date, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.user_quest_progress import UserQuestProgress


class DailyQuest(Base, IdMixin, TimestampMixin):
    """Денне завдання з декларативним критерієм у JSONB."""
    __tablename__ = "daily_quests"

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    criterion: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    reward_xp: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    valid_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    progress: Mapped[list["UserQuestProgress"]] = relationship(
        back_populates="quest", cascade="all, delete-orphan"
    )
