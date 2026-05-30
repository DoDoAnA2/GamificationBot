"""Обробник налаштувань: мова, приватність."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.repositories.user import UserRepository
from bot.services.user import UserService

router = Router(name="settings")


@router.message(Command("lang_uk"))
async def set_lang_uk(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Спершу натисни /start.")
        return
    await user_service.set_language(user, "uk")
    await message.answer("Мова інтерфейсу: українська ✅")


@router.message(Command("lang_en"))
async def set_lang_en(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Спершу натисни /start.")
        return
    await user_service.set_language(user, "en")
    await message.answer("Interface language: English ✅")


@router.message(Command("hide_me"))
async def hide_in_leaderboard(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        return
    await user_service.update_settings(user, {"hidden_in_leaderboard": True})
    await message.answer("Тебе приховано з публічного лідерборду 🙈")


@router.message(Command("show_me"))
async def show_in_leaderboard(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        return
    await user_service.update_settings(user, {"hidden_in_leaderboard": False})
    await message.answer("Тебе знову показуємо в лідерборді 👀")


@router.message(Command("delete_me"))
async def delete_account(
    message: Message,
    user_repo: UserRepository,
) -> None:
    """GDPR-сумісне видалення облікового запису."""
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("У нас немає твого профілю.")
        return
    await user_repo.delete(user)
    await message.answer(
        "Твій обліковий запис і всі пов'язані дані видалено. "
        "Якщо передумаєш — натисни /start, щоб зареєструватися знову."
    )
