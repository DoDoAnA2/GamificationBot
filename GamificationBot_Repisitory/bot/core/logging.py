"""Структуроване логування на базі structlog."""
from __future__ import annotations

import logging
import sys

import structlog

from bot.core.config import get_settings


def setup_logging() -> None:
    """Налаштовує structlog у JSON-форматі для продакшну і console для dev."""
    settings = get_settings()
    level = getattr(logging, settings.app.log_level.upper(), logging.INFO)

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Повертає bound-логер з вказаною назвою."""
    return structlog.get_logger(name)
