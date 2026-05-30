"""Модель теми у складі дисципліни."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.discipline import Discipline
    from bot.models.question import Question


class Topic(Base, IdMixin, TimestampMixin):
    """Тема (модуль) у межах дисципліни."""
    __tablename__ = "topics"

    discipline_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    discipline: Mapped["Discipline"] = relationship(back_populates="topics")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Topic id={self.id} name={self.name!r}>"
