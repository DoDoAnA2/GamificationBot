"""Обробник перегляду профілю."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from bot.repositories.achievement import UserAchievementRepository
from bot.repositories.user import UserRepository
from bot.repositories.user_progress import UserProgressRepository
from bot.services.gamification import level_threshold

router = Router(name="profile")


@router.message(F.text == "📊 Профіль")
async def show_profile(
    message: Message,
    user_repo: UserRepository,
    user_progress_repo: UserProgressRepository,
    user_achievement_repo: UserAchievementRepository,
) -> None:
    if message.from_user is None:
        return
    user = await user_repo.by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("Спершу натисни /start.")
        return

    progress = await user_progress_repo.list_for_user(user.id)
    badges = await user_achievement_repo.list_for_user(user.id)

    if not progress:
        body = "Ти ще не починав жодної сесії. Натисни 🎯 Тренування."
    else:
        lines = []
        for p in progress:
            next_th = level_threshold(p.level + 1)
            cur_th = level_threshold(p.level)
            xp_in_lvl = p.xp - cur_th
            xp_needed = next_th - cur_th
            bar_size = 10
            filled = int(bar_size * xp_in_lvl / xp_needed) if xp_needed else 0
            bar = "▰" * filled + "▱" * (bar_size - filled)
            lines.append(
                f"📚 <b>Дисципліна #{p.discipline_id}</b>\n"
                f"   Рівень: <b>{p.level}</b>\n"
                f"   XP: {p.xp} {bar} ({xp_in_lvl}/{xp_needed})\n"
                f"   Сесій: {p.sessions_completed}, "
                f"точність: {p.accuracy:.0%}"
            )
        body = "\n\n".join(lines)

    badge_part = (
        f"\n\n🏅 <b>Бейджі ({len(badges)}):</b>\n"
        + ", ".join(b.achievement.name for b in badges[:8])
        if badges else "\n\n🏅 Бейджів поки немає."
    )

    streak_part = (
        f"\n\n🔥 Поточний стрік: <b>{user.current_streak} днів</b>\n"
        f"🏆 Найкращий стрік: {user.max_streak} днів\n"
        f"🛡 Бронежилети: {user.streak_shields}"
    )

    await message.answer(
        f"<b>Твій профіль</b>\n\n{body}{badge_part}{streak_part}"
    )
