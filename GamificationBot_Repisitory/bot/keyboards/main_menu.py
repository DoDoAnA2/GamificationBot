"""Клавіатури головного меню."""
from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu_kb() -> ReplyKeyboardMarkup:
    """Reply-клавіатура головного меню для студента."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎯 Тренування"), KeyboardButton(text="📊 Профіль")],
            [KeyboardButton(text="🏆 Лідерборд"), KeyboardButton(text="⚡ Квести")],
            [KeyboardButton(text="⚙️ Налаштування")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def admin_menu_kb() -> ReplyKeyboardMarkup:
    """Меню адміністратора."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Додати питання")],
            [KeyboardButton(text="📚 Дисципліни"), KeyboardButton(text="📈 Аналітика")],
            [KeyboardButton(text="🔙 Вихід з адмін-режиму")],
        ],
        resize_keyboard=True,
    )
