"""Обробник проходження навчальних сесій."""
from __future__ import annotations

import time
from datetime import date
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.config import get_settings
from bot.keyboards.quiz import (
    disciplines_kb,
    options_kb,
    session_finished_kb,
    topics_kb,
)
from bot.repositories.discipline import DisciplineRepository, TopicRepository
from bot.repositories.question import QuestionRepository
from bot.repositories.user import UserRepository
from bot.repositories.user_progress import UserProgressRepository
from bot.services.gamification import GamificationService
from bot.services.quest import QuestEvent, QuestService
from bot.services.quiz import QuizService
from bot.states.user_states import UserStates

router = Router(name="quiz")


# ----------------------------------------------------------------------
# 1. Старт сесії: вибір дисципліни → теми
# ----------------------------------------------------------------------

@router.message(F.text == "🎯 Тренування")
async def open_disciplines(
    message: Message,
    state: FSMContext,
    discipline_repo: DisciplineRepository,
) -> None:
    user_lang = (message.from_user.language_code or "uk")[:2]
    if user_lang not in {"uk", "en"}:
        user_lang = "uk"
    disciplines = await discipline_repo.list_active(language=user_lang)
    if not disciplines:
        await message.answer("На жаль, поки немає доступних дисциплін.")
        return
    await message.answer(
        "Оберіть дисципліну для тренування:",
        reply_markup=disciplines_kb(disciplines),
    )
    await state.set_state(UserStates.discipline_selection)


@router.callback_query(F.data.startswith("disc:"), UserStates.discipline_selection)
async def select_discipline(
    cq: CallbackQuery,
    state: FSMContext,
    discipline_repo: DisciplineRepository,
    topic_repo: TopicRepository,
) -> None:
    if cq.data is None or not isinstance(cq.message, Message):
        return
    discipline_id = int(cq.data.split(":", 1)[1])
    topics = await topic_repo.list_for_discipline(discipline_id)
    if not topics:
        await cq.message.edit_text("У цій дисципліні поки немає тем.")
        return
    await cq.message.edit_text(
        "Оберіть тему:",
        reply_markup=topics_kb(topics, discipline_id),
    )
    await state.update_data(discipline_id=discipline_id)
    await state.set_state(UserStates.topic_selection)
    await cq.answer()


# ----------------------------------------------------------------------
# 2. Початок сесії: формування списку питань
# ----------------------------------------------------------------------

@router.callback_query(F.data.startswith("topic:"), UserStates.topic_selection)
async def start_session(
    cq: CallbackQuery,
    state: FSMContext,
    quiz_service: QuizService,
) -> None:
    if cq.data is None or cq.from_user is None or not isinstance(cq.message, Message):
        return
    topic_id = int(cq.data.split(":", 1)[1])
    questions = await quiz_service.build_session(
        user_id=cq.from_user.id,
        topic_id=topic_id,
    )
    if not questions:
        await cq.message.edit_text("У цій темі поки немає питань.")
        return

    await state.update_data(
        question_ids=[q.id for q in questions],
        current_index=0,
        correct_count=0,
        correct_streak=0,
        topic_id=topic_id,
        session_started=time.monotonic(),
        last_question_ts=time.monotonic(),
    )
    await state.set_state(UserStates.in_quiz)
    await _show_current_question(cq, state, quiz_service)


async def _show_current_question(
    cq: CallbackQuery,
    state: FSMContext,
    quiz_service: QuizService,
) -> None:
    """Показує поточне питання з варіантами."""
    if not isinstance(cq.message, Message):
        return
    data = await state.get_data()
    qids: list[int] = data["question_ids"]
    idx: int = data["current_index"]
    qid = qids[idx]
    question = await quiz_service.question_repo.get_with_options(qid)
    if question is None:
        await cq.message.edit_text("Помилка: питання зникло. Спробуйте ще раз.")
        await state.clear()
        return

    text = (
        f"<b>Питання {idx + 1} з {len(qids)}</b>\n"
        f"<i>(складність: {'⭐' * question.difficulty})</i>\n\n"
        f"{question.text}"
    )
    await cq.message.edit_text(
        text,
        reply_markup=options_kb(question.id, question.options),
    )
    await state.update_data(last_question_ts=time.monotonic())


# ----------------------------------------------------------------------
# 3. Обробка відповіді
# ----------------------------------------------------------------------

@router.callback_query(F.data.startswith("qa:"), UserStates.in_quiz)
async def process_answer(
    cq: CallbackQuery,
    state: FSMContext,
    quiz_service: QuizService,
    quest_service: QuestService,
    user_repo: UserRepository,
) -> None:
    if (cq.data is None or cq.from_user is None
            or not isinstance(cq.message, Message)):
        return

    _, qid_str, opt_id_str = cq.data.split(":")
    qid = int(qid_str)
    opt_id = int(opt_id_str)

    data = await state.get_data()
    discipline_id: int = data["discipline_id"]
    correct_streak: int = data.get("correct_streak", 0)
    last_ts: float = data["last_question_ts"]
    response_ms = int((time.monotonic() - last_ts) * 1000)

    user = await user_repo.by_telegram_id(cq.from_user.id)
    if user is None:
        await cq.answer("Користувача не знайдено", show_alert=True)
        return

    outcome = await quiz_service.check_answer(
        user=user,
        discipline_id=discipline_id,
        question_id=qid,
        chosen_option_ids=[opt_id],
        response_time_ms=response_ms,
        correct_streak_in_session=correct_streak,
    )

    # Оновлюємо лічильники і трек квестів
    correct_count = data.get("correct_count", 0) + (1 if outcome.is_correct else 0)
    new_streak = correct_streak + 1 if outcome.is_correct else 0

    today = date.today() if not get_settings().app.timezone else \
        __import__("datetime").datetime.now(
            ZoneInfo(get_settings().app.timezone)
        ).date()
    await quest_service.track(
        QuestEvent(
            type="answer",
            user_id=user.id,
            payload={"is_correct": outcome.is_correct},
        ),
        target=today,
    )

    # Показуємо feedback
    feedback_lines = []
    if outcome.is_correct:
        feedback_lines.append(f"✅ Правильно! +{outcome.award.xp_earned} XP")
    else:
        feedback_lines.append("❌ Неправильно.")
    if outcome.explanation:
        feedback_lines.append(f"\n💡 {outcome.explanation}")
    if outcome.award.level_up:
        feedback_lines.append(
            f"\n🎉 Новий рівень: {outcome.award.new_level}!"
        )
    for badge in outcome.award.badges:
        feedback_lines.append(
            f"\n🏅 Отримано бейдж: <b>{badge.name}</b>"
        )

    feedback = "\n".join(feedback_lines)

    new_idx = data["current_index"] + 1
    await state.update_data(
        current_index=new_idx,
        correct_count=correct_count,
        correct_streak=new_streak,
    )

    # Чи закінчилася сесія?
    if new_idx >= len(data["question_ids"]):
        await _finish_session(cq, state, feedback, quiz_service, quest_service, user)
    else:
        # Показуємо feedback одним повідомленням і одразу наступне питання
        await cq.message.edit_text(feedback)
        # Невелика пауза щоб користувач прочитав, реалізована як окреме повідомлення
        await cq.message.answer("⏭ Наступне питання...")
        # Викликаємо edit на свіжому повідомленні через answer, але edit потребує message_id.
        # Простіше відправити нове:
        from bot.keyboards.quiz import options_kb as _opts_kb
        next_q = await quiz_service.question_repo.get_with_options(
            data["question_ids"][new_idx]
        )
        if next_q is not None:
            text = (
                f"<b>Питання {new_idx + 1} з {len(data['question_ids'])}</b>\n"
                f"<i>(складність: {'⭐' * next_q.difficulty})</i>\n\n"
                f"{next_q.text}"
            )
            await cq.message.answer(
                text,
                reply_markup=_opts_kb(next_q.id, next_q.options),
            )
            await state.update_data(last_question_ts=time.monotonic())
    await cq.answer()


async def _finish_session(
    cq: CallbackQuery,
    state: FSMContext,
    last_feedback: str,
    quiz_service: QuizService,
    quest_service: QuestService,
    user,
) -> None:
    """Завершує сесію, оновлює прогрес, видає підсумок."""
    if not isinstance(cq.message, Message):
        return
    data = await state.get_data()
    total = len(data["question_ids"])
    correct = data["correct_count"]
    accuracy = correct / total if total else 0.0

    # Інкремент сесій
    await quiz_service.gamification.progress_repo.increment_sessions(
        user.id, data["discipline_id"]
    )

    # Трек квестів типу "сесія завершена"
    today = __import__("datetime").datetime.now(
        ZoneInfo(get_settings().app.timezone)
    ).date()
    await quest_service.track(
        QuestEvent(
            type="session_finished",
            user_id=user.id,
            payload={"accuracy": accuracy, "correct": correct, "total": total},
        ),
        target=today,
    )

    # Оновлюємо стрік
    streak, broken = await quiz_service.gamification.update_streak(user)

    summary = (
        f"{last_feedback}\n\n"
        f"━━━━━━━━━━━━━━━\n"
        f"🏁 <b>Сесія завершена!</b>\n"
        f"Правильних: {correct} / {total} ({accuracy:.0%})\n"
        f"🔥 Стрік: {streak} {'(збережено бронежилетом!)' if broken else ''}"
    )
    await cq.message.answer(summary, reply_markup=session_finished_kb())
    await state.set_state(UserStates.quiz_finished)


# ----------------------------------------------------------------------
# 4. Скасування / кнопки після сесії
# ----------------------------------------------------------------------

@router.callback_query(F.data == "quiz_cancel")
async def cancel_quiz(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if isinstance(cq.message, Message):
        await cq.message.edit_text("Сесію скасовано. Повертаюся в головне меню.")
    await cq.answer()


@router.callback_query(F.data == "main")
async def back_to_main(cq: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.main_menu)
    if isinstance(cq.message, Message):
        await cq.message.edit_text("Головне меню. Оберіть дію через нижню клавіатуру.")
    await cq.answer()


@router.callback_query(F.data == "quiz_again")
async def quiz_again(
    cq: CallbackQuery,
    state: FSMContext,
    discipline_repo: DisciplineRepository,
) -> None:
    """Запропонувати ще одну сесію — починаємо з вибору дисципліни."""
    if not isinstance(cq.message, Message):
        return
    user_lang = (cq.from_user.language_code or "uk")[:2] if cq.from_user else "uk"
    if user_lang not in {"uk", "en"}:
        user_lang = "uk"
    disciplines = await discipline_repo.list_active(language=user_lang)
    await cq.message.answer(
        "Оберіть дисципліну для нової сесії:",
        reply_markup=disciplines_kb(disciplines),
    )
    await state.set_state(UserStates.discipline_selection)
    await cq.answer()
