"""Модель дисципліни."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.topic import Topic
    from bot.models.user_progress import UserProgress


class Discipline(Base, IdMixin, TimestampMixin):
    """Освітня дисципліна (наприклад, «Алгоритми»)."""
    __tablename__ = "disciplines"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(2), default="uk", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    topics: Mapped[list["Topic"]] = relationship(
        back_populates="discipline", cascade="all, delete-orphan",
        order_by="Topic.position",
    )
    progress: Mapped[list["UserProgress"]] = relationship(back_populates="discipline")

    def __repr__(self) -> str:
        return f"<Discipline {self.slug!r}>"
