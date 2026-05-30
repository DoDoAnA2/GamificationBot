"""Сервіс навчальних сесій."""
from __future__ import annotations

from dataclasses import dataclass

from bot.models.question import Question
from bot.repositories.question import QuestionRepository
from bot.repositories.user_answer import UserAnswerRepository
from bot.services.gamification import AwardResult, GamificationService


@dataclass
class SessionContext:
    """Минущий контекст однієї сесії, що зберігається у FSM-state."""
    question_ids: list[int]
    current_index: int
    correct_count: int
    correct_streak: int
    started_at_ts: float
    last_question_ts: float


@dataclass
class AnswerOutcome:
    """Результат однієї відповіді."""
    is_correct: bool
    correct_option_ids: list[int]
    explanation: str | None
    award: AwardResult


@dataclass
class SessionResult:
    """Підсумок сесії."""
    total: int
    correct: int
    accuracy: float
    total_xp: int


class QuizService:
    """Формує сесії, перевіряє відповіді, делегує гейміфікацію."""

    SESSION_LENGTH = 10

    def __init__(
        self,
        question_repo: QuestionRepository,
        answer_repo: UserAnswerRepository,
        gamification: GamificationService,
    ) -> None:
        self.question_repo = question_repo
        self.answer_repo = answer_repo
        self.gamification = gamification

    async def build_session(
        self, user_id: int, topic_id: int
    ) -> list[Question]:
        """Адаптивний підбір питань на сесію."""
        return await self.question_repo.get_for_session(
            user_id=user_id,
            topic_id=topic_id,
            n=self.SESSION_LENGTH,
        )

    async def check_answer(
        self,
        user,
        discipline_id: int,
        question_id: int,
        chosen_option_ids: list[int],
        response_time_ms: int,
        correct_streak_in_session: int,
    ) -> AnswerOutcome:
        """Перевіряє відповідь, фіксує результат, нараховує XP."""
        question = await self.question_repo.get_with_options(question_id)
        if question is None:
            raise ValueError(f"Питання id={question_id} не знайдено")

        correct_ids = {o.id for o in question.options if o.is_correct}
        chosen = set(chosen_option_ids)
        is_correct = chosen == correct_ids and len(correct_ids) > 0

        # Зберігаємо відповідь
        await self.answer_repo.record(
            user_id=user.id,
            question_id=question.id,
            is_correct=is_correct,
            response_time_ms=response_time_ms,
        )

        # Нараховуємо XP / бейджі
        award = await self.gamification.award_xp(
            user=user,
            discipline_id=discipline_id,
            difficulty=question.difficulty,
            is_correct=is_correct,
            response_time_ms=response_time_ms,
            correct_streak_in_session=correct_streak_in_session,
        )

        return AnswerOutcome(
            is_correct=is_correct,
            correct_option_ids=sorted(correct_ids),
            explanation=question.explanation,
            award=award,
        )
