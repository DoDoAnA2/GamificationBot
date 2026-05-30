"""Прогрес виконання щоденного квеста користувачем."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.daily_quest import DailyQuest
    from bot.models.user import User


class UserQuestProgress(Base, IdMixin, TimestampMixin):
    """Прогрес користувача за конкретним квестом."""
    __tablename__ = "user_quest_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "quest_id", name="uq_user_quest"),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    quest_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("daily_quests.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    progress_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="quest_progress")
    quest: Mapped["DailyQuest"] = relationship(back_populates="progress")
