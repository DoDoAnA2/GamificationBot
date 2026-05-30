"""Модель досягнення (бейджа)."""
from __future__ import annotations

import enum
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.user_achievement import UserAchievement


class Rarity(str, enum.Enum):
    """Рідкісність бейджа."""
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    LEGENDARY = "legendary"


class Achievement(Base, IdMixin, TimestampMixin):
    """Декларативний опис бейджа з критерієм у JSONB."""
    __tablename__ = "achievements"

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str | None] = mapped_column(String(16), nullable=True)
    rarity: Mapped[Rarity] = mapped_column(
        Enum(Rarity, name="achievement_rarity"),
        default=Rarity.BRONZE, nullable=False,
    )
    is_secret: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    criterion: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    awards: Mapped[list["UserAchievement"]] = relationship(
        back_populates="achievement", cascade="all, delete-orphan"
    )
