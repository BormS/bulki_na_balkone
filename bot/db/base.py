"""Подключение к БД: engine, session factory, базовый класс моделей."""
from __future__ import annotations

import os

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from bot.config import config


class Base(DeclarativeBase):
    pass


def _ensure_sqlite_dir(database_url: str) -> None:
    """Если это sqlite-файл, убеждаемся, что папка под него существует."""
    if not database_url.startswith("sqlite"):
        return
    # sqlite+aiosqlite:////absolute/path.db  или  sqlite+aiosqlite:///./relative/path.db
    path_part = database_url.split(":///", 1)[-1]
    directory = os.path.dirname(path_part)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)


_ensure_sqlite_dir(config.database_url)

engine = create_async_engine(config.database_url, echo=False)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    """Создаёт таблицы, если их ещё нет (без миграций — для MVP этого достаточно)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    await engine.dispose()
