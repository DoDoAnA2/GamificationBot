"""Завантаження ftl-локалей для подальшого використання у обробниках."""
from __future__ import annotations

from pathlib import Path

LOCALES_DIR = Path(__file__).parent.parent / "locales"


def available_languages() -> list[str]:
    return [p.stem for p in LOCALES_DIR.glob("*.ftl")]


def load_ftl(lang: str) -> str:
    """Повертає сирий вміст ftl-файлу мови."""
    path = LOCALES_DIR / f"{lang}.ftl"
    if not path.exists():
        path = LOCALES_DIR / "uk.ftl"
    return path.read_text(encoding="utf-8")
