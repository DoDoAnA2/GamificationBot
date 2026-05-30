"""Клавіатури процесу проходження сесії."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.models.answer_option import AnswerOption


def disciplines_kb(disciplines: list) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for d in disciplines:
        rows.append([
            InlineKeyboardButton(text=d.name, callback_data=f"disc:{d.id}")
        ])
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def topics_kb(topics: list, discipline_id: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for t in topics:
        rows.append([
            InlineKeyboardButton(text=t.name, callback_data=f"topic:{t.id}")
        ])
    rows.append([InlineKeyboardButton(
        text="🔙 До дисциплін", callback_data="back_disc"
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def options_kb(question_id: int, options: list[AnswerOption]) -> InlineKeyboardMarkup:
    """Кнопки варіантів відповіді у форматі qa:{qid}:{option_id}."""
    rows: list[list[InlineKeyboardButton]] = []
    for i, opt in enumerate(options):
        rows.append([InlineKeyboardButton(
            text=f"{chr(0x0410 + i)}. {opt.text[:60]}",  # А, Б, В, Г
            callback_data=f"qa:{question_id}:{opt.id}",
        )])
    rows.append([InlineKeyboardButton(
        text="🚪 Вийти з сесії", callback_data="quiz_cancel"
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def session_finished_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔁 Ще одна сесія", callback_data="quiz_again")],
        [InlineKeyboardButton(text="🏠 Головне меню", callback_data="main")],
    ])
