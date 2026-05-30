"""Модель питання та допоміжний enum типів."""
from __future__ import annotations

import enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    BigInteger,
    Enum,
    ForeignKey,
    Integer,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.models.base import Base, IdMixin, TimestampMixin

if TYPE_CHECKING:
    from bot.models.answer_option import AnswerOption
    from bot.models.topic import Topic
    from bot.models.user import User
    from bot.models.user_answer import UserAnswer


class QuestionType(str, enum.Enum):
    """Типи питань: одна відповідь, кілька, відкрита."""
    SINGLE = "single"
    MULTI = "multi"
    OPEN = "open"


class Question(Base, IdMixin, TimestampMixin):
    """Питання — атомна одиниця навчального контенту."""
    __tablename__ = "questions"

    topic_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    created_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[QuestionType] = mapped_column(
        Enum(QuestionType, name="question_type"),
        default=QuestionType.SINGLE, nullable=False,
    )
    difficulty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    xp_reward: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    extra_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    topic: Mapped["Topic"] = relationship(back_populates="questions")
    options: Mapped[list["AnswerOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan",
        order_by="AnswerOption.position",
    )
    user_answers: Mapped[list["UserAnswer"]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )
    author: Mapped["User | None"] = relationship(foreign_keys=[created_by])

    def __repr__(self) -> str:
        return f"<Question id={self.id} difficulty={self.difficulty}>"
