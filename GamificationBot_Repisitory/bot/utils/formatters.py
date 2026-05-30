"""Допоміжні форматери для повідомлень."""
from __future__ import annotations


def progress_bar(value: int, total: int, size: int = 10,
                 fill: str = "▰", empty: str = "▱") -> str:
    """Текстовий прогрес-бар."""
    if total <= 0:
        return empty * size
    filled = int(size * value / total)
    filled = max(0, min(size, filled))
    return fill * filled + empty * (size - filled)


def stars(n: int, max_stars: int = 5) -> str:
    """⭐ … для відображення складності."""
    n = max(0, min(max_stars, n))
    return "⭐" * n + "☆" * (max_stars - n)
