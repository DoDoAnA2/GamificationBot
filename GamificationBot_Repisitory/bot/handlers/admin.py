"""Обробник адмін-команд: додавання питань, дисциплін, перегляд аналітики."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.keyboards.main_menu import admin_menu_kb
from bot.models.question import QuestionType
from bot.repositories.admin_log import AdminLogRepository
from bot.repositories.discipline import TopicRepository
from bot.repositories.question import QuestionRepository
from bot.repositories.user import UserRepository
from bot.states.user_states import AdminStates

router = Router(name="admin")


def _is_admin_filter(message: Message) -> bool:
    """Фільтр для адмінських команд через сесію немає простого шляху;
    реальна перевірка робиться в кожному обробнику."""
    return True


# ----------------------------------------------------------------------
# /admin — вхід у режим
# ----------------------------------------------------------------------

@router.message(Command("admin"))
async def open_admin(
    message: Message,
    state: FSMContext,
    user_repo: UserRepository,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None or not user.is_admin:
        await message.answer("⛔ Ця команда доступна лише адміністраторам.")
        return
    await message.answer(
        "Адмін-режим. Що зробити?",
        reply_markup=admin_menu_kb(),
    )
    await state.set_state(AdminStates.admin_menu)


@router.message(AdminStates.admin_menu, F.text == "🔙 Вихід з адмін-режиму")
async def exit_admin(message: Message, state: FSMContext) -> None:
    from bot.keyboards.main_menu import main_menu_kb
    await state.clear()
    await message.answer("Вихід з адмін-режиму. ✅",
                         reply_markup=main_menu_kb())


# ----------------------------------------------------------------------
# Додавання питання — ланцюжок FSM-діалогів
# ----------------------------------------------------------------------

@router.message(AdminStates.admin_menu, F.text == "➕ Додати питання")
async def add_question_start(
    message: Message,
    state: FSMContext,
    topic_repo: TopicRepository,
) -> None:
    # Спочатку треба вибрати тему — для простоти зараз введемо topic_id рукою
    await message.answer(
        "Вкажіть topic_id, до якого додати питання (одним числом):"
    )
    await state.set_state(AdminStates.adding_question_text)
    await state.update_data(_step="topic_id")


@router.message(AdminStates.adding_question_text)
async def add_question_collect(
    message: Message,
    state: FSMContext,
    user_repo: UserRepository,
    question_repo: QuestionRepository,
    admin_log_repo: AdminLogRepository,
) -> None:
    """Покрокове введення: topic_id → text → type → options → difficulty → пояснення."""
    if message.text is None or message.from_user is None:
        return
    data = await state.get_data()
    step = data.get("_step", "topic_id")

    if step == "topic_id":
        try:
            topic_id = int(message.text.strip())
        except ValueError:
            await message.answer("Очікую число. Спробуйте ще раз:")
            return
        await state.update_data(topic_id=topic_id, _step="text")
        await message.answer("Введіть текст питання:")

    elif step == "text":
        await state.update_data(text=message.text.strip(), _step="type")
        await message.answer(
            "Тип питання: <b>single</b> (одна правильна), <b>multi</b> (кілька), "
            "<b>open</b> (відкрита).\nНаразі підтримується лише single. "
            "Напишіть «single» для продовження:"
        )

    elif step == "type":
        if message.text.strip().lower() != "single":
            await message.answer("Поки лише single. Введіть «single»:")
            return
        await state.update_data(type="single", _step="options")
        await message.answer(
            "Введіть варіанти відповідей у форматі (по одному на рядок), "
            "правильні позначайте «*» на початку:\n\n"
            "*Варіант А\nВаріант Б\nВаріант В"
        )

    elif step == "options":
        lines = [line.strip() for line in (message.text or "").split("\n") if line.strip()]
        options = []
        for line in lines:
            is_correct = line.startswith("*")
            text = line.lstrip("*").strip()
            options.append({"text": text, "is_correct": is_correct})
        if not any(o["is_correct"] for o in options):
            await message.answer("Жодного варіанту не позначено правильним. "
                                 "Додайте «*» на початку правильного:")
            return
        await state.update_data(options=options, _step="difficulty")
        await message.answer("Складність 1..5 (одне число):")

    elif step == "difficulty":
        try:
            difficulty = int(message.text.strip())
            if not 1 <= difficulty <= 5:
                raise ValueError
        except ValueError:
            await message.answer("Очікую число від 1 до 5:")
            return
        await state.update_data(difficulty=difficulty, _step="explanation")
        await message.answer("Пояснення (буде показано після відповіді) "
                             "або «-» щоб залишити без пояснення:")

    elif step == "explanation":
        explanation = None if message.text.strip() == "-" else message.text.strip()
        # Зберігаємо
        full = await state.get_data()
        question = await question_repo.create(
            topic_id=full["topic_id"],
            text=full["text"],
            type=QuestionType.SINGLE,
            difficulty=full["difficulty"],
            explanation=explanation,
            xp_reward=10 + 5 * full["difficulty"],
            created_by=message.from_user.id,
        )
        # Додаємо options через session.add у моделі AnswerOption
        from bot.models.answer_option import AnswerOption
        for i, opt in enumerate(full["options"]):
            ao = AnswerOption(
                question_id=question.id,
                text=opt["text"],
                is_correct=opt["is_correct"],
                position=i,
            )
            question_repo.session.add(ao)
        await question_repo.session.flush()

        await admin_log_repo.write(
            admin_id=message.from_user.id,
            action="create",
            entity_type="question",
            entity_id=question.id,
            payload={"text": full["text"][:120]},
        )

        await message.answer(
            f"✅ Питання #{question.id} додано до теми #{full['topic_id']}.",
            reply_markup=admin_menu_kb(),
        )
        await state.set_state(AdminStates.admin_menu)
