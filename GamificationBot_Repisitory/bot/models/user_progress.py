"""Модель прогресу користувача за дисципліною."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.discipline import Discipline
    from bot.models.user import User


class UserProgress(Base, IdMixin, TimestampMixin):
    """XP, рівень, точність користувача за дисципліною."""
    __tablename__ = "user_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "discipline_id", name="uq_user_progress_user_disc"),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    discipline_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("disciplines.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    xp: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sessions_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    answers_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    answers_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="progress")
    discipline: Mapped["Discipline"] = relationship(back_populates="progress")

    def __repr__(self) -> str:
        return (f"<UserProgress user={self.user_id} "
                f"disc={self.discipline_id} xp={self.xp} lvl={self.level}>")
