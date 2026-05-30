"""Сервіс щоденних квестів: генерація і трекінг."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date

from bot.models.daily_quest import DailyQuest
from bot.models.user_quest_progress import UserQuestProgress
from bot.repositories.daily_quest import (
    DailyQuestRepository,
    UserQuestProgressRepository,
)
from bot.repositories.user_progress import UserProgressRepository

# Шаблони квестів (параметри підставляються випадково)
QUEST_TEMPLATES: list[dict] = [
    {
        "code": "answer_n",
        "name": "Дай {n} правильних відповідей",
        "description": "Відповідай правильно на питання — {n} разів за день.",
        "param_n_range": (10, 20),
        "criterion_type": "count_correct",
        "reward_xp_base": 30,
    },
    {
        "code": "session_accuracy",
        "name": "Точність {acc}% у сесії",
        "description": "Зроби сесію з не менш ніж {acc}% правильних.",
        "param_n_range": (70, 90),
        "criterion_type": "session_accuracy",
        "reward_xp_base": 25,
    },
    {
        "code": "complete_n_sessions",
        "name": "Заверши {n} сесій",
        "description": "Заверши {n} навчальних сесій сьогодні.",
        "param_n_range": (1, 3),
        "criterion_type": "sessions",
        "reward_xp_base": 40,
    },
]


@dataclass
class QuestEvent:
    """Подія для трекера прогресу квестів."""
    type: str   # "answer", "session_finished", "streak_kept"
    user_id: int
    payload: dict


class QuestService:
    """Генерація і трекінг щоденних квестів."""

    def __init__(
        self,
        quest_repo: DailyQuestRepository,
        progress_repo: UserQuestProgressRepository,
        user_progress_repo: UserProgressRepository,
    ) -> None:
        self.quest_repo = quest_repo
        self.progress_repo = progress_repo
        self.user_progress_repo = user_progress_repo

    async def generate_for_date(self, target: date, n: int = 3) -> list[DailyQuest]:
        """Генерує n квестів на дату; ідемпотентно (не дублює)."""
        existing = await self.quest_repo.list_for_date(target)
        if existing:
            return existing

        templates = random.sample(QUEST_TEMPLATES, k=min(n, len(QUEST_TEMPLATES)))
        created: list[DailyQuest] = []
        for tpl in templates:
            param_n = random.randint(*tpl["param_n_range"])
            criterion = {
                "type": tpl["criterion_type"],
                "value": param_n,
            }
            quest = DailyQuest(
                code=tpl["code"],
                name=tpl["name"].format(n=param_n, acc=param_n),
                description=tpl["description"].format(n=param_n, acc=param_n),
                criterion=criterion,
                reward_xp=tpl["reward_xp_base"] + param_n,
                valid_date=target,
            )
            self.quest_repo.session.add(quest)
            created.append(quest)
        await self.quest_repo.session.flush()
        return created

    async def list_active_for_user(
        self, user_id: int, target: date
    ) -> list[UserQuestProgress]:
        """Повертає прогрес користувача за активними сьогодні квестами."""
        # Створимо UserQuestProgress для всіх сьогоднішніх квестів, якщо ще немає
        active = await self.quest_repo.list_for_date(target)
        result: list[UserQuestProgress] = []
        for q in active:
            up = await self.progress_repo.get_or_create(user_id, q.id)
            result.append(up)
        return result

    async def track(self, event: QuestEvent, target: date) -> list[UserQuestProgress]:
        """Інкрементує прогрес квестів на основі події. Повертає завершені сьогодні."""
        active_progress = await self.list_active_for_user(event.user_id, target)
        completed_now: list[UserQuestProgress] = []

        for up in active_progress:
            if up.is_completed:
                continue
            quest = up.quest
            ctype = quest.criterion.get("type")
            value = int(quest.criterion.get("value", 0))

            should_increment = (
                (ctype == "count_correct" and event.type == "answer"
                 and event.payload.get("is_correct"))
                or (ctype == "sessions" and event.type == "session_finished")
                or (ctype == "session_accuracy" and event.type == "session_finished"
                    and event.payload.get("accuracy", 0) * 100 >= value)
            )

            if not should_increment:
                continue

            up.progress_value += 1
            if up.progress_value >= value or ctype == "session_accuracy":
                up.is_completed = True
                from datetime import datetime as _dt
                up.completed_at = _dt.utcnow()
                completed_now.append(up)

        await self.progress_repo.session.flush()
        return completed_now
