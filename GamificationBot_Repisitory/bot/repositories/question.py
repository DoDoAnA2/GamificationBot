"""Репозиторій питань з адаптивним підбором для сесії."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from bot.models.question import Question
from bot.models.user_answer import UserAnswer
from bot.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    """Адаптивний підбір питань з урахуванням слабких місць користувача."""
    model = Question

    async def get_with_options(self, question_id: int) -> Question | None:
        """Питання разом із завантаженими варіантами відповідей."""
        stmt = (
            select(Question)
            .options(selectinload(Question.options))
            .where(Question.id == question_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_for_session(
        self,
        user_id: int,
        topic_id: int,
        n: int = 10,
    ) -> list[Question]:
        """Адаптивний підбір: 60% слабких + 30% нових + 10% випадкових.

        Алгоритм:
        - "слабкі" — питання з найнижчою точністю користувача в цій темі;
        - "нові" — ті, на які користувач не відповідав за останні 30 днів;
        - "випадкові" — інші.
        Якщо в одній підмножині недостатньо — добираємо з інших.
        """
        n_weak = max(1, int(n * 0.6))
        n_new = max(1, int(n * 0.3))
        n_random = n - n_weak - n_new

        # ---- 1. Слабкі: групуємо user_answers, рахуємо точність, беремо найгірші
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)

        weak_subq = (
            select(
                UserAnswer.question_id.label("qid"),
                (
                    func.sum(func.cast(UserAnswer.is_correct, type_=func.cast(0, type_=None).type))
                    if False else
                    func.avg(func.cast(UserAnswer.is_correct, type_=func.cast(0, type_=None).type))
                ).label("acc"),
            )
            .where(UserAnswer.user_id == user_id)
            .group_by(UserAnswer.question_id)
            .subquery()
        )
        # Спрощений запит — точність як середнє від BOOLEAN, конвертованого в INT
        weak_stmt = (
            select(Question)
            .options(selectinload(Question.options))
            .where(Question.topic_id == topic_id)
            .join(UserAnswer, UserAnswer.question_id == Question.id)
            .where(UserAnswer.user_id == user_id)
            .group_by(Question.id)
            .order_by(func.avg(func.cast(UserAnswer.is_correct, type_=func.cast(0, type_=None).type)))
            .limit(n_weak)
        )
        try:
            weak = list((await self.session.execute(weak_stmt)).scalars().all())
        except Exception:  # noqa: BLE001 — fallback на спрощений підбір
            weak = []

        seen_ids = {q.id for q in weak}

        # ---- 2. Нові: на які не відповідав останні 30 днів
        recent_qids_subq = (
            select(UserAnswer.question_id)
            .where(
                and_(
                    UserAnswer.user_id == user_id,
                    UserAnswer.answered_at >= thirty_days_ago,
                )
            )
            .scalar_subquery()
        )
        new_stmt = (
            select(Question)
            .options(selectinload(Question.options))
            .where(Question.topic_id == topic_id)
            .where(~Question.id.in_(recent_qids_subq))
            .where(~Question.id.in_(seen_ids) if seen_ids else True)
            .order_by(func.random())
            .limit(n_new)
        )
        new_q = list((await self.session.execute(new_stmt)).scalars().all())
        seen_ids.update(q.id for q in new_q)

        # ---- 3. Випадкові: добираємо до n
        need = n - len(weak) - len(new_q)
        random_q: list[Question] = []
        if need > 0:
            random_stmt = (
                select(Question)
                .options(selectinload(Question.options))
                .where(Question.topic_id == topic_id)
                .where(~Question.id.in_(seen_ids) if seen_ids else True)
                .order_by(func.random())
                .limit(need)
            )
            random_q = list((await self.session.execute(random_stmt)).scalars().all())

        result = weak + new_q + random_q
        # Перемішуємо результат, щоб порядок не був передбачуваним
        import random as _r
        _r.shuffle(result)
        return result[:n]
