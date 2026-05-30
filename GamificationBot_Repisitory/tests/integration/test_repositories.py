"""Інтеграційні тести репозиторіїв на in-memory SQLite."""
from __future__ import annotations

import pytest

from bot.models.discipline import Discipline
from bot.models.question import QuestionType
from bot.models.topic import Topic
from bot.repositories.discipline import DisciplineRepository, TopicRepository
from bot.repositories.question import QuestionRepository
from bot.repositories.user import UserRepository
from bot.repositories.user_progress import UserProgressRepository


@pytest.mark.asyncio
async def test_user_get_or_create(session):
    repo = UserRepository(session)
    user, created = await repo.get_or_create(
        telegram_id=42, username="alice", first_name="Alice", last_name=None,
    )
    assert created
    assert user.id == 42

    user2, created2 = await repo.get_or_create(
        telegram_id=42, username="alice", first_name="Alice", last_name=None,
    )
    assert not created2
    assert user2.id == 42


@pytest.mark.asyncio
async def test_discipline_with_topics_loads(session):
    repo = DisciplineRepository(session)
    disc = await repo.create(name="Test", slug="test", language="uk")

    topic_repo = TopicRepository(session)
    await topic_repo.create(discipline_id=disc.id, name="T1", position=0)
    await topic_repo.create(discipline_id=disc.id, name="T2", position=1)

    loaded = await repo.with_topics(disc.id)
    assert loaded is not None
    assert len(loaded.topics) == 2
    assert [t.name for t in loaded.topics] == ["T1", "T2"]


@pytest.mark.asyncio
async def test_user_progress_get_or_create_and_add_xp(session):
    user_repo = UserRepository(session)
    user, _ = await user_repo.get_or_create(
        telegram_id=1, username="u", first_name="U", last_name=None,
    )
    disc_repo = DisciplineRepository(session)
    disc = await disc_repo.create(name="D", slug="d", language="uk")

    prog_repo = UserProgressRepository(session)
    p1 = await prog_repo.add_xp(user.id, disc.id, xp=50, is_correct=True)
    assert p1.xp == 50
    assert p1.answers_total == 1
    assert p1.answers_correct == 1
    assert p1.accuracy == 1.0

    p2 = await prog_repo.add_xp(user.id, disc.id, xp=0, is_correct=False)
    assert p2.xp == 50
    assert p2.answers_total == 2
    assert p2.answers_correct == 1
    assert p2.accuracy == 0.5


@pytest.mark.asyncio
async def test_question_get_with_options(session):
    disc_repo = DisciplineRepository(session)
    topic_repo = TopicRepository(session)
    q_repo = QuestionRepository(session)

    disc = await disc_repo.create(name="D", slug="d", language="uk")
    topic = await topic_repo.create(discipline_id=disc.id, name="T", position=0)

    from bot.models.answer_option import AnswerOption

    q = await q_repo.create(
        topic_id=topic.id, text="Q?", type=QuestionType.SINGLE,
        difficulty=2, xp_reward=15,
    )
    session.add_all([
        AnswerOption(question_id=q.id, text="A", is_correct=True, position=0),
        AnswerOption(question_id=q.id, text="B", is_correct=False, position=1),
    ])
    await session.flush()

    loaded = await q_repo.get_with_options(q.id)
    assert loaded is not None
    assert len(loaded.options) == 2
    assert any(o.is_correct for o in loaded.options)


@pytest.mark.asyncio
async def test_top_n_returns_ordered_by_xp(session):
    user_repo = UserRepository(session)
    disc_repo = DisciplineRepository(session)
    prog_repo = UserProgressRepository(session)

    disc = await disc_repo.create(name="D", slug="d", language="uk")

    users = []
    for tid, xp in [(1, 100), (2, 500), (3, 250)]:
        u, _ = await user_repo.get_or_create(
            telegram_id=tid, username=f"u{tid}", first_name=f"U{tid}", last_name=None,
        )
        users.append(u)
        await prog_repo.add_xp(u.id, disc.id, xp=xp, is_correct=True)

    top = await prog_repo.top_n(n=10, discipline_id=disc.id)
    assert [u.id for u, _ in top] == [2, 3, 1]
