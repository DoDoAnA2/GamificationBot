"""Заповнення БД початковими даними: дисципліни, теми, питання, бейджі.

Запуск:
    python -m seeds.seed_data
"""
from __future__ import annotations

import asyncio

from bot.core.db import make_engine, make_session_factory
from bot.models.achievement import Achievement, Rarity
from bot.models.answer_option import AnswerOption
from bot.models.discipline import Discipline
from bot.models.question import Question, QuestionType
from bot.models.topic import Topic

# ---------- ДИСЦИПЛІНИ І ТЕМИ ---------- #

DISCIPLINES_SEED = [
    {
        "name": "Алгоритми та структури даних",
        "slug": "algorithms",
        "description": "Базові алгоритми, оцінка складності, структури даних.",
        "language": "uk",
        "topics": [
            {
                "name": "Складність алгоритмів",
                "description": "Big-O, Big-Theta, Big-Omega.",
                "questions": [
                    {
                        "text": "Яку асимптотичну складність має бінарний пошук у "
                                "відсортованому масиві?",
                        "difficulty": 2,
                        "explanation": "Кожен крок зменшує діапазон удвічі, тому "
                                       "час пропорційний log₂(n).",
                        "options": [
                            ("O(1)", False),
                            ("O(log n)", True),
                            ("O(n)", False),
                            ("O(n log n)", False),
                        ],
                    },
                    {
                        "text": "Яка середня часова складність сортування злиттям?",
                        "difficulty": 3,
                        "explanation": "Merge sort гарантовано працює O(n log n) у "
                                       "середньому і в гіршому випадку.",
                        "options": [
                            ("O(n²)", False),
                            ("O(n log n)", True),
                            ("O(n)", False),
                            ("O(log n)", False),
                        ],
                    },
                ],
            },
            {
                "name": "Структури даних",
                "description": "Масиви, списки, дерева, хеш-таблиці.",
                "questions": [
                    {
                        "text": "Яка часова складність вставки в кінець "
                                "динамічного масиву (амортизована)?",
                        "difficulty": 2,
                        "explanation": "Завдяки доекспоненційному переалокуванню "
                                       "амортизована вартість O(1).",
                        "options": [
                            ("O(1) амортизована", True),
                            ("O(log n)", False),
                            ("O(n)", False),
                            ("O(n log n)", False),
                        ],
                    },
                ],
            },
        ],
    },
    {
        "name": "Бази даних",
        "slug": "databases",
        "description": "Реляційні БД, SQL, нормалізація.",
        "language": "uk",
        "topics": [
            {
                "name": "Нормальні форми",
                "description": "1НФ, 2НФ, 3НФ, BCNF.",
                "questions": [
                    {
                        "text": "Що описує перша нормальна форма (1НФ)?",
                        "difficulty": 2,
                        "explanation": "1НФ забороняє багатозначні (повторювані) "
                                       "атрибути в одній комірці.",
                        "options": [
                            ("Атомарність значень атрибутів", True),
                            ("Відсутність часткових залежностей від ключа", False),
                            ("Відсутність транзитивних залежностей", False),
                            ("Усі ключі — сурогатні", False),
                        ],
                    },
                ],
            },
        ],
    },
    {
        "name": "Англійська мова: програмування",
        "slug": "english-prog",
        "description": "Профільна англійська для розробників.",
        "language": "uk",
        "topics": [
            {
                "name": "Базові терміни",
                "description": "Variable, function, class, scope...",
                "questions": [
                    {
                        "text": "How do you call a unit of code that performs a "
                                "specific task and can be called by name?",
                        "difficulty": 1,
                        "explanation": "A function is a named, reusable block of code.",
                        "options": [
                            ("Variable", False),
                            ("Function", True),
                            ("Loop", False),
                            ("Module", False),
                        ],
                    },
                ],
            },
        ],
    },
]


# ---------- БЕЙДЖІ (24 шт. за вимогами) ---------- #

ACHIEVEMENTS_SEED = [
    # Бронзові — прості
    {"code": "first_steps", "name": "Перші кроки", "icon": "👶",
     "description": "Завершити першу сесію.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "count", "metric": "sessions", "value": 1}},
    {"code": "ten_correct", "name": "Десятка", "icon": "🎯",
     "description": "10 правильних відповідей поспіль у сесії.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "streak", "metric": "correct_in_session", "threshold": 10}},
    {"code": "level_2", "name": "Рівень 2", "icon": "🌱",
     "description": "Досягти 2-го рівня в будь-якій дисципліні.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "threshold", "metric": "level", "value": 2}},
    {"code": "first_100_xp", "name": "Перша сотня", "icon": "💯",
     "description": "Заробити 100 XP в одній дисципліні.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "threshold", "metric": "xp", "value": 100}},
    {"code": "streak_3", "name": "Триденка", "icon": "🔥",
     "description": "3 дні поспіль активності.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "streak", "metric": "daily", "threshold": 3}},
    {"code": "five_sessions", "name": "Початківець", "icon": "📘",
     "description": "Завершити 5 сесій.",
     "rarity": Rarity.BRONZE,
     "criterion": {"type": "count", "metric": "sessions", "value": 5}},

    # Срібні — середні
    {"code": "level_5", "name": "Рівень 5", "icon": "⭐",
     "description": "Досягти 5-го рівня.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "threshold", "metric": "level", "value": 5}},
    {"code": "xp_500", "name": "П'ятсот", "icon": "💎",
     "description": "Заробити 500 XP в одній дисципліні.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "threshold", "metric": "xp", "value": 500}},
    {"code": "streak_7", "name": "Тиждень", "icon": "📅",
     "description": "7 днів поспіль активності.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "streak", "metric": "daily", "threshold": 7}},
    {"code": "twenty_sessions", "name": "Завзятий", "icon": "📚",
     "description": "Завершити 20 сесій.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "count", "metric": "sessions", "value": 20}},
    {"code": "perfect_session", "name": "Ідеаліст", "icon": "💯",
     "description": "Сесія з 10 правильних поспіль.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "streak", "metric": "correct_in_session", "threshold": 10}},
    {"code": "daily_xp_200", "name": "Продуктивний день", "icon": "☀️",
     "description": "Заробити 200 XP за день.",
     "rarity": Rarity.SILVER,
     "criterion": {"type": "threshold", "metric": "daily_xp", "value": 200}},

    # Золоті
    {"code": "level_10", "name": "Десятий рівень", "icon": "🏆",
     "description": "Досягти 10-го рівня.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "threshold", "metric": "level", "value": 10}},
    {"code": "xp_2500", "name": "Дві з половиною тисячі", "icon": "💰",
     "description": "Заробити 2500 XP в одній дисципліні.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "threshold", "metric": "xp", "value": 2500}},
    {"code": "streak_30", "name": "Місяць", "icon": "🗓",
     "description": "30 днів поспіль активності.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "streak", "metric": "daily", "threshold": 30}},
    {"code": "fifty_sessions", "name": "Дисципліна", "icon": "🎓",
     "description": "Завершити 50 сесій.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "count", "metric": "sessions", "value": 50}},
    {"code": "marathon", "name": "Марафонець", "icon": "🏃",
     "description": "20 правильних поспіль у сесії з 20 питань.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "streak", "metric": "correct_in_session", "threshold": 20}},
    {"code": "daily_xp_500", "name": "Гіперпродуктивний", "icon": "⚡",
     "description": "Заробити 500 XP за день.",
     "rarity": Rarity.GOLD,
     "criterion": {"type": "threshold", "metric": "daily_xp", "value": 500}},

    # Легендарні
    {"code": "level_20", "name": "Двадцятий рівень", "icon": "👑",
     "description": "Досягти 20-го рівня.",
     "rarity": Rarity.LEGENDARY,
     "criterion": {"type": "threshold", "metric": "level", "value": 20}},
    {"code": "xp_10000", "name": "Десятитисячник", "icon": "🌟",
     "description": "10 000 XP в одній дисципліні.",
     "rarity": Rarity.LEGENDARY,
     "criterion": {"type": "threshold", "metric": "xp", "value": 10_000}},
    {"code": "streak_100", "name": "Сотня днів", "icon": "💯",
     "description": "100 днів поспіль активності.",
     "rarity": Rarity.LEGENDARY,
     "criterion": {"type": "streak", "metric": "daily", "threshold": 100}},
    {"code": "hundred_sessions", "name": "Майстер", "icon": "🥇",
     "description": "Завершити 100 сесій.",
     "rarity": Rarity.LEGENDARY,
     "criterion": {"type": "count", "metric": "sessions", "value": 100}},
    {"code": "true_master", "name": "Справжній майстер", "icon": "🏅",
     "description": "Рівень 15 + 50 сесій + стрік 30 днів.",
     "rarity": Rarity.LEGENDARY,
     "is_secret": True,
     "criterion": {"type": "composite", "all": [
         {"type": "threshold", "metric": "level", "value": 15},
         {"type": "count", "metric": "sessions", "value": 50},
         {"type": "streak", "metric": "daily", "threshold": 30},
     ]}},
    {"code": "early_bird", "name": "Жайворонок", "icon": "🌅",
     "description": "Виконав щоденний квест до 09:00.",
     "rarity": Rarity.LEGENDARY,
     "is_secret": True,
     "criterion": {"type": "threshold", "metric": "daily_xp", "value": 50}},
]


async def seed() -> None:
    engine = make_engine()
    factory = make_session_factory(engine)

    async with factory() as session:
        # дисципліни → теми → питання → варіанти
        for d_data in DISCIPLINES_SEED:
            disc = Discipline(
                name=d_data["name"],
                slug=d_data["slug"],
                description=d_data["description"],
                language=d_data["language"],
            )
            session.add(disc)
            await session.flush()

            for pos, t_data in enumerate(d_data["topics"]):
                topic = Topic(
                    discipline_id=disc.id,
                    name=t_data["name"],
                    description=t_data["description"],
                    position=pos,
                )
                session.add(topic)
                await session.flush()

                for q_data in t_data["questions"]:
                    question = Question(
                        topic_id=topic.id,
                        text=q_data["text"],
                        type=QuestionType.SINGLE,
                        difficulty=q_data["difficulty"],
                        explanation=q_data["explanation"],
                        xp_reward=10 + 5 * q_data["difficulty"],
                    )
                    session.add(question)
                    await session.flush()
                    for i, (text, is_correct) in enumerate(q_data["options"]):
                        ao = AnswerOption(
                            question_id=question.id,
                            text=text,
                            is_correct=is_correct,
                            position=i,
                        )
                        session.add(ao)

        # бейджі
        for a_data in ACHIEVEMENTS_SEED:
            ach = Achievement(
                code=a_data["code"],
                name=a_data["name"],
                icon=a_data.get("icon"),
                description=a_data["description"],
                rarity=a_data["rarity"],
                is_secret=a_data.get("is_secret", False),
                criterion=a_data["criterion"],
            )
            session.add(ach)

        await session.commit()
        print(f"✓ Створено {len(DISCIPLINES_SEED)} дисциплін, "
              f"{len(ACHIEVEMENTS_SEED)} бейджів.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
