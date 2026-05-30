"""Спільні фікстури для тестів."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from bot.models.base import Base


@pytest.fixture(scope="session")
def event_loop():
    """Один event loop на сесію тестів — для testcontainers."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def in_memory_engine() -> AsyncGenerator[AsyncEngine, None]:
    """In-memory SQLite engine для швидких unit/integration тестів.

    Деякі специфічні для PostgreSQL фічі (JSONB-індекси, ROW_NUMBER з partitioning,
    enum-типи) у SQLite симулюються; пишіть тести з огляду на це.
    """
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session(
    in_memory_engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession, None]:
    factory = async_sessionmaker(
        in_memory_engine, class_=AsyncSession, expire_on_commit=False,
    )
    async with factory() as session:
        yield session
        await session.rollback()
