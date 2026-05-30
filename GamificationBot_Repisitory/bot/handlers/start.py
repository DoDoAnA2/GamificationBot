"""Обробник /start — реєстрація і привітання."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards.main_menu import main_menu_kb
from bot.services.user import UserService
from bot.states.user_states import UserStates

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Реєструє користувача (FR1) і показує головне меню."""
    if message.from_user is None:
        return

    user, created = await user_service.get_or_create(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        language=message.from_user.language_code or "uk",
    )

    greeting = (
        f"Привіт, {user.first_name or 'друже'}! 👋\n\n"
        if created
        else f"З поверненням, {user.first_name or 'друже'}! 👋\n\n"
    )

    body = (
        "Я — бот для гейміфікованого вивчення дисциплін.\n"
        "За правильні відповіді отримуєш XP, рівні, бейджі. "
        "Не пропускай днів — підтримуй стрік!\n\n"
        "Натисни <b>🎯 Тренування</b> щоб почати."
    )

    await message.answer(greeting + body, reply_markup=main_menu_kb())
    await state.set_state(UserStates.main_menu)


@router.message(lambda m: m.text == "⚙️ Налаштування")
async def open_settings(message: Message) -> None:
    await message.answer(
        "Доступні налаштування:\n"
        "/lang_uk — українська мова\n"
        "/lang_en — English\n"
        "/hide_me — приховати в лідерборді\n"
        "/show_me — показати в лідерборді"
    )
