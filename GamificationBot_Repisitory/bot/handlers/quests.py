"""Обробник списку щоденних квестів користувача."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.types import Message

from bot.core.config import get_settings
from bot.services.quest import QuestService

router = Router(name="quests")


@router.message(F.text == "⚡ Квести")
async def show_quests(
    message: Message,
    quest_service: QuestService,
) -> None:
    if message.from_user is None:
        return
    today = datetime.now(ZoneInfo(get_settings().app.timezone)).date()
    progress = await quest_service.list_active_for_user(message.from_user.id, today)
    if not progress:
        await message.answer("Сьогодні щоденних квестів ще немає. "
                             "Спробуй пізніше — генеруються о 06:00.")
        return
    lines = ["<b>⚡ Щоденні квести</b>\n"]
    for up in progress:
        q = up.quest
        target = int(q.criterion.get("value", 0))
        status = "✅" if up.is_completed else "▫️"
        lines.append(
            f"{status} <b>{q.name}</b>\n"
            f"   {q.description}\n"
            f"   Прогрес: {up.progress_value}/{target} • Нагорода: {q.reward_xp} XP"
        )
    await message.answer("\n\n".join(lines))
