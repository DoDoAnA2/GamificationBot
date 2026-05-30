"""Обробник лідерборду."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.services.leaderboard import LeaderboardService

router = Router(name="leaderboard")


def _windows_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📅 Тиждень", callback_data="lb:week"),
            InlineKeyboardButton(text="📆 Місяць", callback_data="lb:month"),
            InlineKeyboardButton(text="🏆 Весь час", callback_data="lb:all"),
        ],
    ])


@router.message(F.text == "🏆 Лідерборд")
async def show_leaderboard(
    message: Message,
    leaderboard_service: LeaderboardService,
) -> None:
    entries = await leaderboard_service.get_top(n=10, window="all")
    if not entries:
        await message.answer("Лідерборд поки порожній — будь першим!")
        return
    lines = ["<b>🏆 Топ-10 за весь час</b>\n"]
    medals = ["🥇", "🥈", "🥉"] + ["▪️"] * 7
    for i, e in enumerate(entries):
        name = e.first_name or e.username or f"user{e.user_id}"
        lines.append(f"{medals[i]} <b>{name}</b> — {e.xp} XP (рівень {e.level})")
    await message.answer("\n".join(lines), reply_markup=_windows_kb())


@router.callback_query(F.data.startswith("lb:"))
async def switch_window(
    cq: CallbackQuery,
    leaderboard_service: LeaderboardService,
) -> None:
    if cq.data is None or not isinstance(cq.message, Message):
        return
    window = cq.data.split(":", 1)[1]
    entries = await leaderboard_service.get_top(n=10, window=window)
    titles = {"week": "за тиждень", "month": "за місяць", "all": "за весь час"}
    if not entries:
        await cq.message.edit_text(f"Лідерборд {titles.get(window, '')} порожній.",
                                   reply_markup=_windows_kb())
        await cq.answer()
        return
    lines = [f"<b>🏆 Топ-10 {titles.get(window, '')}</b>\n"]
    medals = ["🥇", "🥈", "🥉"] + ["▪️"] * 7
    for i, e in enumerate(entries):
        name = e.first_name or e.username or f"user{e.user_id}"
        lines.append(f"{medals[i]} <b>{name}</b> — {e.xp} XP (рівень {e.level})")
    await cq.message.edit_text("\n".join(lines), reply_markup=_windows_kb())
    await cq.answer()
